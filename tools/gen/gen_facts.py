"""Builds facts_data.h, the encyclopedia: tools/gen/facts/*.txt packed for the board.

africa/asia/americas.txt hold one real animal a line: codes for where it lives, habitat and food
(shown in the board's 8 languages), sizes, and a short text in English and Spanish. young.txt tells how
each is born and raised, and families.txt names the families. stories.txt holds the legends and
Terror, and legends.txt their other five pages. The texts are pair-compressed: bytes 128..255 each stand for two others.
Accents are written as a mark before the letter (see enc()), because the board's font is ASCII.

facts/sources.json keeps the scientific name, the family and the IUCN status of each animal, taken from Wikipedia
and Wikidata (December 2026). Run: python tools/gen/gen_facts.py
"""
import json, os, re, unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HAB, FOOD = 'SFDJMRWCOTBKVX', 'GLFSNRMCPIEHBAUYKV'
PLACE = ['AF', 'AS', 'EU', 'NA', 'CA', 'SA', 'OC', 'MG', 'AN']
STATUS = ['LC', 'NT', 'VU', 'EN', 'CR', 'EW', 'X', 'DD', 'D', '-']
MARK = {'\u0301': 1, '\u0303': 2, '\u0308': 3, '\u0300': 4, '\u0302': 5, '\u0327': 6}
MAX_TEXT = 180
CLASS = 'MBRAFS'
SNAKES = {'Boidae', 'Pythonidae', 'Viperidae', 'Elapidae', 'Colubridae', 'Anguidae'}   # drawn coiled up


def enc(s):
    out = []
    for ch in s:
        if ch in '¿¡':
            out.append(7 if ch == '¿' else 8)
            continue
        d = unicodedata.normalize('NFD', ch)
        assert ord(d[0]) < 127 and len(d) < 3, (ch, s)
        if len(d) == 2: out.append(MARK[d[1]])
        out.append(ord(d[0]))
    return out


def rows(name, n):
    for l in open(os.path.join(HERE, 'facts', name), encoding='utf-8'):
        if l.strip() and l[0] != '#':
            p = l.rstrip('\n').split('|')
            assert len(p) == n, l
            assert max(map(len, p[1:])) <= MAX_TEXT, ('too long', p[0], len(max(p, key=len)))
            yield p


def cstr(s):
    return '"' + ''.join('\\%03o' % c if c < 32 else chr(c) for c in enc(s)) + '"'


def relatives(src, fams):
    """Up to three other species for each animal: of its family, or else of its order. The nearest numbers first."""
    out = {}
    for i in range(1, 326):
        me = src[str(i)]; seen = {me['sci']}; out[i] = []
        order = lambda x: fams[x['family']][1]
        for same in (lambda x: x['family'] == me['family'], lambda x: order(x) == order(me)):
            for j in sorted(range(1, 326), key=lambda j: (abs(j - i), j)):
                x = src[str(j)]
                if len(out[i]) < 3 and same(x) and x['sci'] not in seen: out[i].append(j); seen.add(x['sci'])
            if out[i]: break
    return out


def main():
    src = json.load(open(os.path.join(HERE, 'facts', 'sources.json'), encoding='utf-8'))
    fams = {p[0]: p[1:] for p in rows('families.txt', 5)}
    names = list(fams); rel = relatives(src, fams)
    young = {int(p[0]): p[1:] for p in rows('young.txt', 4)}
    sheet, text = {}, {}
    for f in ('africa.txt', 'asia.txt', 'americas.txt'):
        for i, pl, hab, food, size, kg, years, st, en, es in rows(f, 10):
            i = int(i); s = src[str(i)]
            lo, hi = (float(x) for x in size[1:].split('-')); a, b = (float(x) for x in kg.split('-'))
            assert lo <= hi and a <= b and len(hab) <= 3 and len(food) <= 5, i
            st = st or s['status']
            sheet[i] = (sum(1 << PLACE.index(p) for p in pl.split()), [HAB.index(h) + 1 for h in hab], [FOOD.index(c) + 1 for c in food],
                        'LHW'.index(size[0]), round(lo * 10), round(hi * 10), round(a * 1000), round(b * 1000), int(years), STATUS.index(st),
                        names.index(s['family']), 'LE'.index(young[i][0]), 35 if s['family'] in SNAKES else 45 if size[0] == 'W' else 100, rel[i])
            text[i] = [enc(s['sci']), enc(s['sci']), enc(en), enc(es), enc(young[i][1]), enc(young[i][2])]
    for i, pen, pes, en, es in rows('stories.txt', 5):
        text[int(i)] = [enc(pen), enc(pes), enc(en), enc(es)]
    for p in rows('legends.txt', 11): text[int(p[0])] += [enc(t) for t in p[1:]]
    assert all(len(text[i]) == (6 if i < 326 else 14) for i in text), 'a page is missing'
    n = max(text)
    live = [i for i in range(1, n + 1) if not 386 <= i <= 408]
    assert sorted(text) == live and sorted(sheet) == list(range(1, 326)), 'an animal is missing'
    # one stream, each text closed by a 0 that no pair may swallow
    data, at = [], []
    for i in range(1, n + 1):
        at.append(None if i not in text else 1)
        for t in text.get(i, []): data += t + [0]
    raw = len(data); pairs = []
    while len(pairs) < 128:
        c = Counter(p for p in zip(data, data[1:]) if 0 not in p)
        (a, b), k = c.most_common(1)[0]
        if k < 4: break
        code = 128 + len(pairs); pairs.append((a, b)); out = []; j = 0
        while j < len(data):
            if j + 1 < len(data) and data[j] == a and data[j + 1] == b: out.append(code); j += 2
            else: out.append(data[j]); j += 1
        data = out
    off, k = [], 0
    for i in range(1, n + 1):
        off.append(k if i in text else 0xFFFFFFFF)
        if i in text:
            for _ in text[i]: k = data.index(0, k) + 1
    w = ['// Made by tools/gen/gen_facts.py from tools/gen/facts: do not edit by hand.', '#pragma once', '#include <stdint.h>',
         f'#define FACT_SHEETS {len(sheet)}', f'#define FACT_LAST {n}', f'#define FACT_TEXT_MAX {MAX_TEXT * 2 + 1}',
         'struct FactSheet { uint16_t place; uint8_t hab[3], food[5]; uint8_t kind; uint16_t mmLo, mmHi; uint32_t gLo, gHi; uint8_t years, status;',
         '  uint8_t fam, egg, wide; uint16_t rel[3]; };   // wide: how much of the size its picture takes, in %',
         'struct FactFamily { const char *name, *en, *es; uint8_t cls; };   // cls: mammal, bird, reptile, amphibian, fish, arachnid',
         'static const FactFamily FACT_FAMILY[] = {' + ','.join('{"%s",%s,%s,%d}' % (n, cstr(f[2]), cstr(f[3]), CLASS.index(f[0])) for n, f in fams.items()) + '};',
         'static const uint8_t FACT_PAIR[128][2] = {' + ','.join('{%d,%d}' % p for p in pairs) + '};',
         'static const FactSheet FACT_SHEET[FACT_SHEETS] = {']
    for i in range(1, 326):
        p, h, f, kind, lo, hi, a, b, y, st, fam, egg, wide, rl = sheet[i]
        w.append('{%d,{%s},{%s},%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,{%s}},' % (p, ','.join(map(str, h)), ','.join(map(str, f)), kind, lo, hi, a, b, y, st, fam, egg, wide, ','.join(map(str, rl))))
    w += ['};', 'static const uint32_t FACT_AT[FACT_LAST] = {' + ','.join(map(str, off)) + '};',
          'static const uint8_t FACT_TEXT[] = {']
    for j in range(0, len(data), 40): w.append(','.join(map(str, data[j:j + 40])) + ',')
    w.append('};')
    open(os.path.join(ROOT, 'facts_data.h'), 'w', newline='\n').write('\n'.join(w) + '\n')
    print(len(text), 'entries,', raw, 'letters in', len(data) + 256 + 4 * n + 40 * len(sheet), 'bytes')


if __name__ == '__main__':
    main()
