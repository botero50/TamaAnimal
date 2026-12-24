// A board with nothing saved, just erased and reinstalled, comes up with a lit screen and keeps it: plugged in or on
// battery, by day and by night, for well over the standby and desk delays.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include <cstdio>
uint32_t g_seed = 0xF4E5; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false;
void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }
void setup(); void loop(); void emuSetMillis(uint32_t);
extern Pet pet; extern bool screenOff, g_emuUsb, gDesk; extern uint32_t lastInteract;
extern Arduino_CO5300 *panel; extern Arduino_Canvas *gfx;
static int bad = 0;
static void ck(bool ok, const char *w) { printf("%s  %s\n", ok ? "PASS" : "FAIL", w); if (!ok) bad++; }
static int lit() { const uint16_t *fb = gfx->getFramebuffer(); int n = 0; for (int i = 0; i < 466 * 466; i += 13) n += fb[i] != 0; return n; }
int main() {
  setup();
  ck(gDesk && pet.deskMode, "desk mode is on from the factory");
  for (int mode = 0; mode < 4; mode++) {
    g_emuUsb = mode & 1;
    const uint32_t hour = (mode & 2) ? 23 : 12, day = 20400UL * 86400UL;
    emuSetMillis(10000 + mode * 1000000); lastInteract = 10000 + mode * 1000000;   // just touched: at 3 minutes it goes dark on purpose
    if (screenOff) { screenOff = false; pet.setScreenOff(false); }
    for (int i = 0; i < 170; i++) { pet.lastSeenEpoch = day + hour * 3600UL; emuSetMillis(10000 + mode * 1000000 + i * 1000); loop(); }
    char w[80]; snprintf(w, sizeof(w), "usb=%d hour=%u: screen on and lit", (int)(mode & 1), (unsigned)hour);
    ck(!screenOff && panel->brightness > 0 && lit() > 500, w);
  }
  printf(bad ? "%d FAILED\n" : "ALL PASSED\n", bad);
  return bad ? 1 : 0;
}
