#pragma once
// Charge current choices for the watch's battery (AXP2101). The owner picks one in Settings; 0 means "never
// touched": the chip's own default. 500 mA is the top on purpose: the chip can do
// more, but a higher current can brown the board out on a USB port that cannot feed it. The stock watch battery is
// 400 mAh, so 400 mA is 1C.
#define CHARGE_MIN_MA 100
#define CHARGE_MAX_MA 500
#define CHARGE_STEP_MA 100
#define CHARGE_DEFAULT_MA 200   // the chip's own default

// the next choice up from what the chip does now, wrapping to the lowest after the top
static inline int chargeNextMa(int cur) {
  int n = (cur / CHARGE_STEP_MA + 1) * CHARGE_STEP_MA;
  return n > CHARGE_MAX_MA || n < CHARGE_MIN_MA ? CHARGE_MIN_MA : n;
}
// a saved value (0 = untouched, else a number of hundreds of mA) as a safe mA, 0 if it must be left alone
static inline int chargeSavedToMa(uint8_t v) {
  if (v == 0) return 0;
  int ma = (int)v * CHARGE_STEP_MA;
  return ma < CHARGE_MIN_MA ? CHARGE_MIN_MA : ma > CHARGE_MAX_MA ? CHARGE_MAX_MA : ma;
}
// What to set at every boot. The charger chip sits on the battery, so what it was told outlives a flash erase and a
// reinstall: with nothing chosen it goes back to the default, and after a crash or a brownout a high choice is not trusted.
static inline int chargeBootMa(uint8_t saved, bool crashed) {
  const int ma = chargeSavedToMa(saved);
  return !ma || (crashed && ma > CHARGE_DEFAULT_MA) ? CHARGE_DEFAULT_MA : ma;
}
