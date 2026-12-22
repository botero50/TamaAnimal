// The seven landscapes as painted pictures (bio0..bio6.bin on the card): shown in place of the drawn ones, dimmed at
// night, with the drawn ones as before when the card does not have them. Every case is rendered both ways.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "sdmon.h"
#include "dex.h"
#include "habitats.h"
#include <cstdio>
#include <string>
#include <vector>
#include <sys/stat.h>
#ifdef _WIN32
#include <direct.h>
#define MKDIR(d) _mkdir(d)
#else
#define MKDIR(d) mkdir(d, 0755)
#endif
uint32_t g_seed = 7; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false;
void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }
void setup(); void render();
void emuSetSpriteDir(const char *);
extern Arduino_Canvas *gfx;
extern Pet pet;
extern PaintedScene gPainted;

static int bad = 0;
static void ck(bool ok, const char *w) { printf("%s  %s\n", ok ? "PASS" : "FAIL", w); if (!ok) bad++; }
static uint16_t C(int r, int g, int b) { return (uint16_t)(((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)); }
static const uint16_t COL[PIC_BIO_COUNT] = { C(200, 40, 40), C(40, 200, 40), C(40, 40, 200), C(200, 200, 40), C(40, 200, 200), C(200, 40, 200), C(240, 240, 240) };

static void writeBio(int n) {   // one flat colour, so the pixel says which picture is up
  std::vector<uint16_t> px(466 * 466, COL[n]);
  FILE *f = fopen(("biopic_with/biomes/bio" + std::to_string(n) + ".bin").c_str(), "wb");
  const uint8_t hd[10] = { 'T', 'S', 'C', 'N', 466 & 255, 466 >> 8, 466 & 255, 466 >> 8, 0, 0 };
  fwrite(hd, 1, 10, f); fwrite(px.data(), 2, px.size(), f); fclose(f);
}
static void card(bool with) {   // the loader looks two folders up from the sprites, as in build/
  emuSetSpriteDir(with ? "biopic_with/a/b" : "biopic_empty/a/b");
  gPainted.unload(); gPainted.forget();
}
static int count(uint16_t c) {  // how many of a few open spots show colour c (an effect may cross one)
  static const int P[6][2] = { { 60, 300 }, { 70, 340 }, { 410, 330 }, { 130, 350 }, { 330, 350 }, { 233, 455 } };
  int n = 0;
  for (auto &p : P) if (gfx->getFramebuffer()[p[1] * 466 + p[0]] == c) n++;
  return n;
}
static void frames(int n) { for (int i = 0; i < n; i++) render(); }

int main() {
  for (const char *d : { "biopic_with", "biopic_with/a", "biopic_with/a/b", "biopic_with/biomes", "biopic_empty", "biopic_empty/a", "biopic_empty/a/b" }) MKDIR(d);
  for (int n = 0; n < PIC_BIO_COUNT; n++) writeBio(n);
  int top = 0;
  for (int d = 1; d <= DEX_COUNT; d++) if (DEX_TBL[d].biome > top) top = DEX_TBL[d].biome;
  ck(top < PIC_BIO_COUNT, "one picture for every landscape the animals use");
  bool apart = true;
  for (int n = 0; n < PIC_BIO_COUNT; n++) {
    const uint8_t k = PIC_BIO_FIRST + n;
    if (picIsHabitat(k) || !picIsBiome(k) || k > 127) apart = false;
    for (int p = 0; p < SCENERY_PAINTED_COUNT; p++) if (picOfPainted(p) == k || picIsBiome(picOfPainted(p))) apart = false;
  }
  ck(apart, "their numbers are nobody else's, and fit the loader's int8_t");

  card(false);
  setup(); frames(3);
  pet.dbgHatchAs(1, false); pet.ceremony = CER_NONE;
  while (pet.hasLearnOffer()) pet.declineLearn();
  bool drawn = true, shown = true, dimmed = true, back = true;
  for (int n = 0; n < PIC_BIO_COUNT; n++) {
    pet.coins = 9999; pet.sceneryPick = n;                        // the shop's landscape n
    pet.setClock(1767225600UL + 12 * 3600UL);
    card(false); frames(2); if (count(COL[n]) > 1) drawn = false;
    card(true); frames(2); if (count(COL[n]) < 4) shown = false, printf("      landscape %d: %d of 6\n", n, count(COL[n]));
    pet.setClock(1767225600UL + 22 * 3600UL);
    const uint16_t c = COL[n];
    const uint16_t dim = (uint16_t)((((c >> 11) * 2 / 5 + 1) << 11) | (((((c >> 5) & 63) * 2 / 5) + 3) << 5) | ((c & 31) / 2 + 6));
    frames(2); if (count(dim) < 4) dimmed = false, printf("      landscape %d at night: %d of 6\n", n, count(dim));
    card(false); frames(2); if (count(dim) > 1 || count(COL[n]) > 1) back = false;
  }
  ck(drawn, "without the files the drawn landscape is up");
  ck(shown, "with them the picture of ITS landscape is, down to the bottom edge");
  ck(dimmed, "and at night the same one, dimmed as the habitats are");
  ck(back, "taking the files away brings the drawn one back");

  // The Default background with a card that has the landscapes but not this animal's own place
  pet.sceneryPick = -1; pet.setClock(1767225600UL + 12 * 3600UL);
  card(true); frames(1);
  const uint8_t own = HABITAT_OF[pet.speciesId];
  ck(count(COL[DEX_TBL[pet.speciesId].biome]) >= 4, "an animal whose place is not on the card stands in its landscape's picture");
  ck(gPainted.isMissing(own), "its place is remembered as missing");
  remove(("biopic_with/biomes/bio" + std::to_string((int)DEX_TBL[pet.speciesId].biome) + ".bin").c_str());
  frames(3);
  ck(count(COL[DEX_TBL[pet.speciesId].biome]) >= 4, "and the picture stays loaded: it is not read from the card again every frame");
  printf(bad ? "FAILURES: %d\n" : "ALL PASSED\n", bad);
  return bad != 0;
}
