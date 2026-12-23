// The encyclopedia's texts (facts_data.h, packed by tools/gen/gen_facts.py). No Arduino in here.
#pragma once
#include <stddef.h>
#include "facts_data.h"

// The scientific name twice, or where a story is from; the first page; then pairs English, Spanish: an animal's young,
// or a legend's looks, deeds, origin, real part and question.
enum FactPart : uint8_t { FACT_FROM_EN, FACT_FROM_ES, FACT_EN, FACT_ES, FACT_MORE };

// the sheet of a real animal; the legends and Terror have none
static inline const FactSheet *factSheet(int id) { return id >= 1 && id <= FACT_SHEETS ? &FACT_SHEET[id - 1] : nullptr; }

// Unpacks one text. Returns its length, 0 if there is none. Bytes 1..8 are accents (encText).
static inline size_t factText(int id, uint8_t part, char *out, size_t n) {
  out[0] = 0;
  if (id < 1 || id > FACT_LAST || FACT_AT[id - 1] == 0xFFFFFFFFu || n < 2) return 0;
  const uint8_t *p = FACT_TEXT + FACT_AT[id - 1];
  for (; part; p++) if (!*p) part--;
  size_t k = 0;
  uint8_t st[24]; int s = 0;                 // a pair can hold pairs: a small stack instead of recursion
  for (; *p && k + 1 < n; p++) {
    st[s++] = *p;
    while (s && k + 1 < n) {
      const uint8_t c = st[--s];
      if (c < 128 || s + 2 > (int)sizeof(st)) { out[k++] = (char)c; continue; }
      st[s++] = FACT_PAIR[c - 128][1];
      st[s++] = FACT_PAIR[c - 128][0];
    }
  }
  out[k] = 0;
  return k;
}
