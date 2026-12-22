// Every scenery the shop sells looks like itself, bought and picked as a player does: with the Terror
// pack on the card, and without it. Without it the painted ones used to draw the same graveyard.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "party.h"
#include "sdmon.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
uint32_t g_seed = 31; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false;
void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }
void setup(); void render(); void emuSetSpriteDir(const char *); void emuSetMillis(uint32_t);
extern Pet pet;
extern PaintedScene gPainted;
extern Arduino_Canvas *gfx;
static int bad = 0;
static void ck(bool ok, const char *w) { printf("%s  %s\n", ok ? "PASS" : "FAIL", w); if (!ok) bad++; }

// the picture behind the creature, as 16 px blocks of colour
static std::vector<int> look() {
  std::vector<int> v;
  const uint16_t *b = gfx->buffer();
  for (int y = 112; y < 400; y += 16) for (int x = 64; x < 400; x += 16) {
    int r = 0, g = 0, bl = 0;
    for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++) {
      const uint16_t c = b[(y + j) * 466 + x + i];
      r += c >> 11; g += (c >> 6) & 31; bl += c & 31;
    }
    v.push_back(r / 256); v.push_back(g / 256); v.push_back(bl / 256);
  }
  return v;
}

// the white flash of a lightning strike, with the animal and the buttons over it: open spots all in its colour
static bool flash() {
  static const int P[4][2] = { { 60, 340 }, { 130, 350 }, { 330, 345 }, { 233, 455 } };
  const uint16_t c = (uint16_t)(((0xf4 >> 3) << 11) | ((0xf2 >> 2) << 5) | (0xff >> 3));
  int n = 0;
  for (auto &p : P) if (gfx->getFramebuffer()[p[1] * 466 + p[0]] == c) n++;
  return n >= 3;
}

static void walk(const char *what, bool pack) {
  std::vector<std::vector<int>> seen;
  bool bought = true, drawn = true, apart = true;
  for (uint8_t s = 0; s < SCENERY_COUNT; s++) {
    pet.coins = 1000;
    if (!pet.ownsScenery(s)) pet.buyScenery(s);
    pet.pickScenery((int8_t)s);
    pet.pickScenery((int8_t)s);   // the shop puts it up when bought; selecting it after must not take it down
    if (!pet.ownsScenery(s) || pet.sceneryPick != (int8_t)s) bought = false;
    render(); render();
    for (int k = 0; k < 8 && flash(); k++) { emuSetMillis(millis() + 100); render(); }   // lightning whites out the screen for 70 ms
    if (s >= SCENERY_PAINTED && (gPainted.id != (int8_t)picOfPainted(s - SCENERY_PAINTED) || gPainted.small == pack)) drawn = false;
    seen.push_back(look());
    if (getenv("SCN_OUT")) {
      const std::string p = std::string(getenv("SCN_OUT")) + "/" + (pack ? "pack" : "bare") + std::to_string(s) + ".raw";
      if (FILE *f = fopen(p.c_str(), "wb")) { fwrite(gfx->buffer(), 2, 466 * 466, f); fclose(f); }
    }
  }
  for (size_t a = 0; a < seen.size(); a++) for (size_t b = a + 1; b < seen.size(); b++) {
    long d = 0;
    for (size_t i = 0; i < seen[a].size(); i++) d += abs(seen[a][i] - seen[b][i]);
    if (d * 10 < (long)seen[a].size() * 3) { printf("      sceneries %d and %d look the same (%ld)\n", (int)a, (int)b, d); apart = false; }
  }
  char m[120];
  snprintf(m, sizeof(m), "%s: every scenery can be bought and picked", what); ck(bought, m);
  snprintf(m, sizeof(m), "%s: each painted one draws its own picture", what); ck(drawn, m);
  snprintf(m, sizeof(m), "%s: no two of the %d look the same", what, SCENERY_COUNT); ck(apart, m);
}

int main() {
  setup(); for (int i = 0; i < 4; i++) render();
  if (pet.awaitingStarter()) pet.chooseStarter(4);
  if (pet.isEgg()) pet.dbgHatchAs(6, false);
  pet.ageMinutes = 50UL * MINUTES_PER_LEVEL;
  pet.relearnFromLevel();
  while (pet.hasLearnOffer()) pet.declineLearn();
  { PaintedScene s; if (s.load(0) && !s.small) walk("Terror pack", true); else printf("      no build/scenes here: only the small pictures are checked\n"); s.unload(); }
  emuSetSpriteDir("nowhere/at/all");
  gPainted.unload(); gPainted.forget();
  walk("no pack", false);
  gPainted.forget();
  ck(gPainted.id == -1, "a pack that arrives later replaces the small picture");
  printf(bad ? "%d FAILED\n" : "ALL PASSED\n", bad);
  return bad ? 1 : 0;
}
