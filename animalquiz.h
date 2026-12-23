#pragma once
// The animal quiz: questions made from the encyclopedia's sheets. Pure rules, no Arduino, for the tests.
// A wrong answer must be wrong beyond doubt, so near misses (Madagascar for an African animal, "meat" for one
// that hunts birds) are never offered.
#include <stdint.h>
#include "facts.h"

#define AQ_QUESTIONS 10
enum AqKind : uint8_t { AQ_NAME, AQ_PLACE, AQ_FOOD, AQ_HEAVY, AQ_DANGER, AQ_KINDS };
struct AqQuestion {
  uint8_t kind, right;     // right: 0..2
  int16_t animal;          // the one in the picture; for HEAVY and DANGER the right one
  int16_t opt[3];          // animals (NAME, HEAVY, DANGER), a place 0..8 or a food 1..18
};

// Places that are easy to mix up share a group: Africa and Madagascar, the three Americas.
static inline uint16_t aqPlaceGroup(uint8_t p) { return p == 0 || p == 7 ? 0x081 : p >= 3 && p <= 5 ? 0x038 : (uint16_t)(1u << p); }
static inline bool aqPlant(uint8_t food) { return food <= 6 || food >= 16; }
static inline bool aqEndangered(const FactSheet &f) { return f.status == 3 || f.status == 4; }

// ok(id): may this animal be asked about? rnd(n): 0..n-1. False when these animals give no such question.
template <class Ok, class Rnd> bool aqMake(uint8_t kind, Ok ok, Rnd rnd, AqQuestion &q) {
  auto any = [&]() -> int16_t {
    for (int t = 0; t < 60; t++) { const int16_t c = (int16_t)(1 + rnd(FACT_SHEETS)); if (ok(c)) return c; }
    return 0;
  };
  for (int t = 0; t < 80; t++) {
    const int16_t a = any();
    if (!a) return false;
    const FactSheet &f = *factSheet(a);
    if ((kind == AQ_PLACE && (f.status == 6 || f.status == 8)) || (kind == AQ_FOOD && f.status == 6)) continue;
    if (kind == AQ_DANGER && !aqEndangered(f)) continue;
    int16_t r = a, w[2] = { 0, 0 };
    int n = 0;
    if (kind == AQ_PLACE) {
      uint16_t used = 0; int k = 0;
      for (uint8_t p = 0; p < 9; p++) if (f.place >> p & 1) { used |= aqPlaceGroup(p); if (rnd(++k) == 0) r = p; }
      if (!k) continue;
      for (int u = 0; u < 40 && n < 2; u++) {
        const uint8_t p = (uint8_t)rnd(9);
        if (!(used & aqPlaceGroup(p))) { used |= aqPlaceGroup(p); w[n++] = p; }
      }
    } else if (kind == AQ_FOOD) {
      int k = 0; bool plants = false, meat = false;
      for (uint8_t i = 0; i < 5; i++) if (f.food[i]) { (aqPlant(f.food[i]) ? plants : meat) = true; if (rnd(++k) == 0) r = f.food[i]; }
      if (!k || plants == meat) continue;                  // it eats a bit of both: no clear wrong answer
      for (int u = 0; u < 40 && n < 2; u++) {
        const uint8_t c = (uint8_t)(1 + rnd(18));
        if (aqPlant(c) != plants && !(n && w[0] == c)) w[n++] = c;
      }
    } else {
      for (int u = 0; u < 60 && n < 2; u++) {
        const int16_t c = any();
        if (!c || c == a || (n && w[0] == c)) continue;
        const FactSheet &g = *factSheet(c);
        if (kind == AQ_HEAVY && g.gHi >= f.gLo / 2) continue;       // at least twice the weight
        if (kind == AQ_DANGER && g.status != 0) continue;
        w[n++] = c;
      }
    }
    if (n < 2) continue;
    q.kind = kind; q.animal = a; q.right = (uint8_t)rnd(3);
    for (int i = 0, k = 0; i < 3; i++) q.opt[i] = i == q.right ? r : w[k++];
    return true;
  }
  return false;
}
