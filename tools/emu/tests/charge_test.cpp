// The watch's charge current: the choices, the wrap, the safe cap, and what a saved value turns into.
#include <Arduino.h>
#include <stdio.h>
#include <stdint.h>
#include "../../../charge.h"
#include "../../../rtcbat.h"
uint32_t g_seed = 5; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false;
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }
void FakeESP::restart() { exit(0); }
uint32_t millis() { return 0; }
extern int g_emuChargeMa;
static int fails = 0;
static void ck(bool ok, const char *what) { if (!ok) { printf("FAIL: %s\n", what); fails++; } }
int main() {
  ck(chargeNextMa(100) == 200 && chargeNextMa(200) == 300 && chargeNextMa(300) == 400, "steps up by 100 mA");
  ck(chargeNextMa(400) == 500 && chargeNextMa(500) == 100, "wraps from the top to the lowest");
  ck(chargeNextMa(125) == 200 && chargeNextMa(175) == 200, "an in-between chip value goes to the next choice up");
  ck(chargeNextMa(600) == 100 && chargeNextMa(0) == 100, "above the cap, or unknown, starts at the lowest");
  for (int ma = 0; ma <= 900; ma += 25) ck(chargeNextMa(ma) >= CHARGE_MIN_MA && chargeNextMa(ma) <= CHARGE_MAX_MA, "never offers more than 500 mA");
  ck(chargeSavedToMa(0) == 0, "an untouched save leaves the chip alone");
  ck(chargeSavedToMa(2) == 200 && chargeSavedToMa(4) == 400, "a saved value is hundreds of mA");
  ck(chargeSavedToMa(9) == 500 && chargeSavedToMa(255) == 500, "a corrupt saved value is clamped to the cap");
  ck(chargeBootMa(0, false) == 200 && chargeBootMa(0, true) == 200, "nothing chosen: the default at every boot, whatever the chip was left at");
  ck(chargeBootMa(3, false) == 300 && chargeBootMa(5, false) == 500 && chargeBootMa(1, false) == 100, "a chosen value comes back at boot");
  ck(chargeBootMa(4, true) == 200 && chargeBootMa(5, true) == 200 && chargeBootMa(1, true) == 100, "after a crash or a brownout a high value is not trusted, a low one stays");
  ck(batSetChargeMa(500) && batChargeMa() == 500, "the PMU takes the top value");
  ck(batSetChargeMa(300) && batChargeMa() == 300, "the PMU takes a valid value");
  ck(!batSetChargeMa(600) && !batSetChargeMa(250) && !batSetChargeMa(0) && batChargeMa() == 300, "an invalid value is refused and changes nothing");
  printf(fails ? "charge_test: %d FAILED\n" : "charge_test: ALL PASSED\n", fails);
  return fails ? 1 : 0;
}
