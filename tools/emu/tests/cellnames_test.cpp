// Every creature's name fits its cell in the party and in the box, whole, in every language.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "party.h"
#include "i18n.h"
#include <cstdio>
uint32_t g_seed = 31; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false;
void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }
void setup(); void render();
bool drawCellName(int x, int y, const char *s, uint16_t color, int maxW);
extern bool partyOpen; extern Party party; extern Pet pet; extern Arduino_Canvas *gfx;
#define CELL_W 170   // PARTY_CELL_W
int main() {
  setup(); render();
  int bad = 0;
  for (int l = 0; l < LANG_COUNT; l++) {
    setLang((Lang)l);
    for (int d = 1; d <= DEX_COUNT; d++) {
      if (dexRetired(d)) continue;
      if (!drawCellName(0, 100, dexName(d), 0, CELL_W - 54) || !drawCellName(0, 100, dexName(d), 0, CELL_W - 58)) { printf("FAIL: %s is cut\n", dexName(d)); bad++; }
    }
  }
  if (getenv("NAMES_OUT")) {
    if (pet.awaitingStarter()) pet.chooseStarter(4);
    if (pet.isEgg()) pet.dbgHatchAs(6, false);
    setLang(LANG_ES);
    int D[6] = { 260, 202, 93, 21, 0, 0 };
    for (int d = 1; d <= DEX_COUNT; d++) { if (!strcmp(dexName(d), "EL ESPANTAPAJAROS")) D[4] = d; if (!strcmp(dexName(d), "RINOCERONTE INDIO")) D[5] = d; }
    for (int i = 0; i < 6; i++) { party.box[i] = PartyMon(); party.box[i].dex = D[i]; party.box[i].level = 73; }
    for (int i = 0; i < 6; i++) { party.slots[i] = PartyMon(); party.slots[i].dex = D[i]; party.slots[i].level = i == 3 ? 100 : 88; party.slots[i].shiny = i == 3; }
    partyOpen = true; render(); render();
    FILE *f = fopen(getenv("NAMES_OUT"), "wb"); fwrite(gfx->buffer(), 2, 466 * 466, f);
    extern bool boxOpen; boxOpen = true; render(); render(); fwrite(gfx->buffer(), 2, 466 * 466, f); fclose(f);
  }
  printf(bad ? "%d FAILED\n" : "ALL PASSED\n", bad);
  return bad ? 1 : 0;
}
