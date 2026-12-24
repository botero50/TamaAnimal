// Host versions of the three hardware modules. The sprite loader is the real
// TPK2/TPTH parser, just reading from a directory instead of the SD card.
#include "Arduino.h"
#include "sdmon.h"
#include "scenetrim.h"
#include "scenesmall.h"
#include "rtcbat.h"
#include "imu.h"
#include "audio.h"
#include "cry.h"
#include "linknow.h"
#include <cstdio>
#include <string>

// Baked in by build.sh from the repo location; --sprites <dir> overrides it.
#ifndef SPRITE_DIR
#define SPRITE_DIR "../sdcard/mons"
#endif
static std::string g_spriteDir = SPRITE_DIR;
void emuSetSpriteDir(const char *d) { g_spriteDir = d; }

bool sdReady = true;
bool sdDirty = false;
// The firmware rescans region art when a pack lands over PUT. There is no card
// here and no PUT path, so the flag never sets and the scan is a no-op -- but both
// symbols are referenced from loop(), so they have to exist to link.
bool sdArtDirty = false;
void sdScanRegionArt(bool) {}
SdThumbs thumbs;

static uint8_t *slurp(const std::string &path, uint32_t *size) {
  FILE *f = fopen(path.c_str(), "rb");
  if (!f) return nullptr;
  fseek(f, 0, SEEK_END);
  long n = ftell(f);
  fseek(f, 0, SEEK_SET);
  if (n <= 0) { fclose(f); return nullptr; }
  uint8_t *b = (uint8_t *)malloc(n);
  if (!b || fread(b, 1, n, f) != (size_t)n) { free(b); fclose(f); return nullptr; }
  fclose(f);
  *size = (uint32_t)n;
  return b;
}

bool SprtMon::load(int16_t dexNum, bool shiny, uint8_t growth) {
  if (dexNum < 1 || dexNum > 999) return false;
  unload();
  char p[300];   // the sprite directory is a full host path here, unlike the card's /animals
  uint32_t size = 0;
  const char pre[2] = { growth == 0 ? 'c' : growth == 1 ? 'j' : 'p', 'p' };
  bool noShinyFile = true;
  for (int i = 0; i < 2 && !blob; i++) {
    if (i && pre[1] == pre[0]) break;
    if (shiny) {
      snprintf(p, sizeof(p), "%s/%cs%03u.bin", g_spriteDir.c_str(), pre[i], (unsigned)dexNum);
      blob = slurp(p, &size);
      if (blob) noShinyFile = false;
    }
    if (!blob) {
      snprintf(p, sizeof(p), "%s/%c%03u.bin", g_spriteDir.c_str(), pre[i], (unsigned)dexNum);
      blob = slurp(p, &size);
    }
  }
  if (!blob) return false;
  if (size < 7 || memcmp(blob, "TPK2", 4) != 0) { unload(); return false; }

  ownFood = false;
  uint8_t nActs = blob[4];
  memcpy(&palCount, blob + 5, 2);
  if (palCount > 256 || (uint32_t)7 + palCount * 2 > size) { unload(); return false; }
  memcpy(pal, blob + 7, palCount * 2);
  // no separate shiny file: show it by swapping red and blue across the palette
  if (shiny && noShinyFile)
    for (uint16_t i = 0; i < palCount; i++)
      pal[i] = (uint16_t)(((pal[i] & 0x1F) << 11) | (pal[i] & 0x07E0) | (pal[i] >> 11));

  const uint8_t *q = blob + 7 + palCount * 2, *end = blob + size;
  for (uint8_t i = 0; i < nActs && q + 4 <= end; i++) {
    uint8_t id = q[0], w = q[1], h = q[2], nf = q[3];
    q += 4;
    if (nf > 24) { unload(); return false; }
    uint32_t bytes = (uint32_t)nf * 2 + (uint32_t)w * h * nf;
    if (w == 0 || h == 0 || nf == 0 || q + bytes > end) { unload(); return false; }
    if (id == SPRT_MARK_OWN_FOOD) ownFood = true;
    if (id >= SPRT_NACTS) { q += bytes; continue; }   // an action from a newer card: skip it (as sdmon.cpp)
    SprtAct &a = acts[id];
    a.w = w; a.h = h; a.frames = nf;
    for (uint8_t k = 0; k < nf; k++) { a.ms[k] = sprtFrameMs(q[0] | (q[1] << 8)); q += 2; }
    a.data = q;
    q += (uint32_t)w * h * nf;
    uint8_t base = 1;
    for (uint8_t f = 0; f < nf; f++) {
      const uint8_t *fr = a.data + (uint32_t)f * w * h;
      for (int r = h - 1; r >= 0; r--) {
        bool any = false;
        for (int c = 0; c < w && !any; c++) if (fr[r * w + c] != 0xFF) any = true;
        if (any) { if (r + 1 > base) base = r + 1; break; }
      }
    }
    a.base = base;
  }
  dex = dexNum;
  loaded = true;
  return true;
}

void SprtMon::unload() {
  if (blob) { free(blob); blob = nullptr; }
  for (auto &a : acts) { a.w = a.h = a.frames = a.base = 0; a.data = nullptr; }
  loaded = false;
}

// The painted sceneries, from the scenery folder next to the sprites (build/scenes) when there is one.
// The habitats (k >= 10) from build/habitats, dimmed at night like on the board.
bool PaintedScene::load(uint8_t k, bool atNight) {
  const bool hab = picIsHabitat(k) || picIsBiome(k);
  if (!hab) atNight = false;
  if (id == (int8_t)k && night == atNight) return true;
  if (isMissing(k)) return false;
  unload();
  char p[300];
  if (picIsBiome(k)) snprintf(p, sizeof(p), "%s/../../biomes/bio%u.bin", g_spriteDir.c_str(), (unsigned)(k - PIC_BIO_FIRST));
  else if (hab) snprintf(p, sizeof(p), "%s/../../habitats/hab%02u.bin", g_spriteDir.c_str(), (unsigned)picFile(k));
  else snprintf(p, sizeof(p), "%s/../../scenes/scn%02u.bin", g_spriteDir.c_str(), (unsigned)picFile(k));
  uint32_t size = 0;
  uint8_t *b = slurp(p, &size);
  if (!b || size < 10 || memcmp(b, "TSCN", 4)) { if (b) free(b); if (!hab) return loadSmall(k); setMissing(k); return false; }
  uint16_t ww = b[4] | (b[5] << 8), hh = b[6] | (b[7] << 8), nr = b[8] | (b[9] << 8);
  size_t rb = (size_t)nr * sizeof(SceneRun), pb = (size_t)ww * hh * 2;
  if (size < 10 + rb + pb) { free(b); setMissing(k); return false; }
  runs = nr ? (SceneRun *)malloc(rb) : nullptr;
  px = (uint16_t *)malloc(pb);
  if (nr) memcpy(runs, b + 10, rb);
  memcpy(px, b + 10 + rb, pb);
  free(b);
  sceneTrimMargins(px, ww, hh);
  if (atNight)
    for (size_t i = 0; i < (size_t)ww * hh; i++) {
      const uint16_t c = px[i], r = (c >> 11) & 31, g = (c >> 5) & 63, bl = c & 31;
      px[i] = (uint16_t)(((r * 2 / 5 + 1) << 11) | ((g * 2 / 5 + 3) << 5) | (bl / 2 + 6));
    }
  w = ww; h = hh; nRuns = nr; id = (int8_t)k; night = atNight;
  return true;
}
void PaintedScene::unload() {
  if (px) free(px);
  if (runs) free(runs);
  px = nullptr; runs = nullptr; w = h = nRuns = 0; id = -1; small = false;
}
// No Terror pack on the card, or no card: the small copy inside the firmware, so each scenery the shop
// sells still looks like itself (they all used to fall back to the same graveyard).
bool PaintedScene::loadSmall(uint8_t k) {
  if (picIsHabitat(k) || picIsBiome(k) || picFile(k) >= SCENE_SMALL_COUNT) return false;
  const int side = 466;
  px = (uint16_t *)malloc((size_t)side * side * 2);
  if (!px) { setMissing(k); return false; }
  sceneSmallDraw(picFile(k), px, side);
  w = h = side; nRuns = 0; id = (int8_t)k; night = false; small = true;
  return true;
}
void PaintedScene::forget() { memset(missing, 0, sizeof(missing)); if (small) unload(); }

bool SdThumbs::load() {
  data = slurp(g_spriteDir + "/thumbs.bin", &size);
  if (!data) { Serial.println("emu: no thumbs.bin"); return false; }
  if (memcmp(data, "TPTH", 4) != 0) { free(data); data = nullptr; return false; }
  memcpy(&count, data + 4, 2);
  loaded = true;
  Serial.printf("emu: thumbnails loaded: %u\n", count);
  return true;
}

const uint8_t *SdThumbs::get(int16_t dex) const {
  return loaded ? thumbAt(data, size, count, dex) : nullptr;
}

bool SdMon::load(int16_t, bool) { return false; }   // legacy TPK1 path unused
void SdMon::unload() { if (data) { free(data); data = nullptr; } loaded = false; }
bool sdBegin() {
  Serial.printf("emu: sprites from %s\n", g_spriteDir.c_str());
  return true;
}
bool sdSerialCommand(const String &) { return false; }

// the save's safety copies: no card here, so they stay in memory
#include <vector>
std::vector<uint8_t> g_emuCopy[2];
bool sdCopyWrite(uint8_t slot, const uint8_t *data, size_t n) { g_emuCopy[slot & 1].assign(data, data + n); return true; }
size_t sdCopyRead(uint8_t slot, uint8_t *out, size_t cap) {
  const std::vector<uint8_t> &c = g_emuCopy[slot & 1];
  if (c.empty() || c.size() > cap) return 0;
  memcpy(out, c.data(), c.size());
  return c.size();
}
void sdCopyClear() { g_emuCopy[0].clear(); g_emuCopy[1].clear(); }
bool nvsUsage(uint16_t *, uint16_t *) { return false; }

// --- RTC / battery / PMU ---
static uint32_t g_epoch = 0;
bool rtcBegin() { return true; }
uint32_t rtcEpoch() { return g_epoch + millis() / 1000; }
void rtcSetEpoch(uint32_t e) { g_epoch = e - millis() / 1000; }
bool batBegin() { return true; }
void pmuEnablePanel() {}
bool boardIs175C() { return false; }
int g_emuBatPct = 87;   // tests set it
int batPercent() { return g_emuBatPct; }
int batSmoothMv() { return 3950; }
bool batCharging() { return false; }
int g_emuChargeMa = 200;   // the stubbed PMU's charge current
int batChargeMa() { return g_emuChargeMa; }
bool batSetChargeMa(int ma) { if (ma < 100 || ma > 500 || ma % 100) return false; g_emuChargeMa = ma; return true; }
int batLogCount() { return 0; }
bool batLogGet(int, uint16_t *, uint16_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *) { return false; }
bool g_emuUsb = false;   // tests set it: the standby clock and self-care need USB power
bool usbPresent() { return g_emuUsb; }
bool batShouldShutdown() { return false; }
void batPowerOff() {}
void pwrSetup() {}
bool pwrShortPressed() { return false; }

// --- IMU: no sensor in the emulator; steps arrive through the STEPS console command ---
bool imuBegin() { return true; }
void i2cLock() {}
void i2cUnlock() {}
bool imuReadAccel(float &, float &, float &) { return false; }
uint8_t imuReadBatch(float *, uint32_t *, uint8_t) { return 0; }
bool imuFifoOn() { return false; }
static bool g_emuFifo = false;
bool imuFifoEnter() { g_emuFifo = true; return true; }
void imuFifoExit() { g_emuFifo = false; }
bool imuFifoActive() { return g_emuFifo; }
uint32_t imuFifoFailCount() { return 0; }
uint32_t imuFifoSampleCount() { return 0; }
uint32_t imuDroppedCount() { return 0; }

// --- audio (silent) ---
void audioBegin() {}
uint8_t g_emuLastSfx = 255; int g_emuSfxCount = 0;
bool g_emuQuiet = false; int g_emuHeard = 0;   // cues asked for while not quiet: the ones a real board would sound
void sfxPlay(uint8_t id) { g_emuLastSfx = id; g_emuSfxCount++; if (!g_emuQuiet) g_emuHeard++; }
bool cryHas(int16_t d) { return (d >= 1 && d <= DEX_COUNT) || (d >= 1000 && d < 1008); }   // every animal has a call, every avatar a jingle
void audioSetQuiet(bool on) { g_emuQuiet = on; }
// remembers the last request so tests can see which creature was asked to cry
int16_t g_emuLastCry = 0; int g_emuCryCount = 0;
bool audioCry(int16_t dex) { g_emuLastCry = dex; g_emuCryCount++; return cryHas(dex); }
// no radio here; the protocol itself is exercised by tests/link_test.cpp
struct Link;
// No radio here at all, which is why lossy_test drives Link directly instead
// of going through this.
bool linkNowBegin(Link *) { return false; }
// no Wi-Fi either: the weather is set by tests and the preview harness
#include "wifisync.h"
void wifiBegin() {}
void wifiTick(uint32_t, bool) {}
bool wifiBusy() { return false; }
bool wifiTakeTime(uint32_t *) { return false; }
void wifiSetNetwork(const char *, const char *) {}
void wifiForget() {}
void wifiSetTz(int16_t) {}
void wifiSetPlace(float, float) {}
void wifiSyncNow() {}
#include "weather.h"
void wifiSetNySnow(bool on) { weatherSetNySnow(on); }
uint8_t wifiState() { return WIFI_ST_NONE; }
uint32_t wifiLastSync() { return 0; }
const char *wifiNetwork() { return ""; }
void wifiDiag(char *out, size_t n) { if (n) out[0] = 0; }
void wifiScanPrint() {}
void linkNowEnd() {}
bool linkNowUp() { return false; }
void linkNowPoll() {}
static LinkNowStats gNoStats;
const LinkNowStats &linkNowStats() { return gNoStats; }
// audio is silent here, but the sketch calls these, so they have to exist
static uint8_t g_emuVol = 50, g_emuMusic = 0;
void audioMusic(uint8_t id) { g_emuMusic = id; }
uint8_t audioMusicNow() { return g_emuMusic; }
void audioSetVolume(uint8_t v) { g_emuVol = v > 100 ? 100 : v; }
void audioSaveVolume() {}
uint8_t audioVolume() { return g_emuVol; }
void audioSetEnabled(bool on) { (void)on; }
bool audioEnabled() { return true; }

// Why the last run ended. The tests link this file but not main_sdl.cpp, so the
// state lives here and the GUI sets it after reading a simulated crash.
static int g_resetReason = ESP_RST_POWERON;
esp_reset_reason_t emuResetReason() { return g_resetReason; }
void emuSetResetReason(int r) { g_resetReason = r; }

// the photo album: the real slot rules (album.cpp), the pixels kept in memory
#include <vector>
static Album g_albumSlots;
static bool g_albumLoaded = false;
static std::vector<uint16_t> g_albumPix[ALBUM_MAX];
static Album &hostAlbum() {
  if (!g_albumLoaded) { g_albumSlots.load(); g_albumLoaded = true; }
  return g_albumSlots;
}
bool albumSave(const uint16_t *fb) {
  if (!fb) return false;
  int8_t slot = hostAlbum().pickForSave();
  if (slot < 0) return false;
  std::vector<uint16_t> &ph = g_albumPix[slot];
  ph.assign(ALBUM_W * ALBUM_W, 0);
  for (int y = 0; y < ALBUM_W; y++) for (int x = 0; x < ALBUM_W; x++) ph[y * ALBUM_W + x] = fb[(y * 2) * 466 + x * 2];
  hostAlbum().markSaved((uint8_t)slot);
  hostAlbum().save();
  return true;
}
uint8_t albumCount() { return hostAlbum().count(); }
bool albumLoad(uint8_t newest, uint16_t *out) {
  int8_t slot = hostAlbum().slotFor(newest);
  if (slot < 0 || !out || g_albumPix[slot].size() != ALBUM_W * ALBUM_W) return false;
  for (size_t i = 0; i < g_albumPix[slot].size(); i++) out[i] = g_albumPix[slot][i];
  return true;
}
bool albumIsFav(uint8_t newest) { int8_t s = hostAlbum().slotFor(newest); return s >= 0 && hostAlbum().isFav((uint8_t)s); }
bool albumToggleFav(uint8_t newest) {
  int8_t s = hostAlbum().slotFor(newest);
  if (s < 0 || !hostAlbum().toggleFav((uint8_t)s)) return false;
  hostAlbum().save();
  return true;
}
bool albumDelete(uint8_t newest) {
  int8_t s = hostAlbum().slotFor(newest);
  if (s < 0 || !hostAlbum().remove((uint8_t)s)) return false;
  g_albumPix[s].clear();
  hostAlbum().save();
  return true;
}
uint8_t albumDeleteAllButFav() {
  uint8_t gone[ALBUM_MAX];
  uint8_t n = hostAlbum().removeAllButFav(gone);
  for (uint8_t k = 0; k < n; k++) g_albumPix[gone[k]].clear();
  if (n) hostAlbum().save();
  return n;
}
void albumMigrate() {}
uint16_t *albumBuffer() { static std::vector<uint16_t> b(ALBUM_W * ALBUM_W); return b.data(); }
