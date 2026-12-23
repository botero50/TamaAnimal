#!/usr/bin/env python3
"""Every creature's own place: the "Default background" the screen shows behind it.

    python tools/gen/habitats.py            paint the habitats that are missing, then write every file
    python tools/gen/habitats.py --only 3   paint habitat 3 again
    python tools/gen/habitats.py --table    only write habitats.h

Output: build/habitats/raw/habNN.png (the painting), build/habitats/habNN.png (as the board shows it),
build/habitats/habNN.bin (the TSCN file of tools/gen/hd_scenes.py, no light runs), which goes on the card
as /animals/habNN.bin with the region packs that use it, and habitats.h, the firmware's table of which
place each creature lives in. The Terror characters live in the ten painted Terror sceneries.
Needs ComfyUI at http://127.0.0.1:8188 (see tools/gen/hd_poses.py).
"""
import argparse
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import hd_scenes as hs    # noqa: E402  (the scenery file writer and the ComfyUI client)

ROOT = hs.ROOT
OUT = os.path.join(ROOT, 'build', 'habitats')
RAW = os.path.join(OUT, 'raw')
TOP_WASH = 110  # pixels of the top band washed pale, under the HUD's text
FIRST = 10     # the firmware's scenery number of habitat 0 (0..9 are the Terror sceneries)

# (key, what to paint, where the creature stands)
LAND = 'the lower third is open empty ground in the foreground'
HABITATS = [
    ('savanna', 'the African savanna: golden grass, flat-topped acacia trees, a far line of hills, a big blue sky with a few clouds', LAND),
    ('jungle', 'a dense tropical rainforest: huge trees with vines and lianas, ferns, big leaves, rays of sunlight through the canopy', LAND),
    ('amazon', 'the Amazon rainforest by a wide brown river: tall jungle trees with vines on both banks, a muddy riverbank', LAND),
    ('forest', 'a green temperate forest: oak and beech trees, moss, mushrooms, ferns, soft sunlight, a forest path', LAND),
    ('bamboo', 'a misty Chinese bamboo forest: tall green bamboo stalks, soft mist, a far mountain', LAND),
    ('desert', 'the Sahara desert: rolling golden sand dunes, a clear hot sky, a far oasis with palm trees', LAND),
    ('canyon', 'a red rock desert canyon: mesas, cacti, dry bushes, orange cliffs, a clear sky', LAND),
    ('mountains', 'high rocky mountains: snowy peaks, grey cliffs, alpine meadow, clouds below the summits', LAND),
    ('paramo', 'the Andean paramo highlands of Colombia: frailejon plants with fuzzy leaves, green hills, a misty lagoon, mountains', LAND),
    ('snow', 'a snowy arctic tundra: snowfield, snow covered pine trees, a pale blue sky, soft falling snow', LAND),
    ('polar', 'the polar sea: floating ice floes, icebergs, cold blue water, a white ice shelf', 'the lower third is a flat snowy ice shelf in the foreground'),
    ('ocean', 'underwater in the open ocean: deep blue water, sun rays from the surface, a few bubbles, far rocks', 'the lower third is an empty sandy sea floor'),
    ('deepsea', 'the deep dark sea: very dark blue water, glowing jellyfish lights in the distance, dark rocks', 'the lower third is an empty dark sea floor'),
    ('freshwater', 'underwater in a clear river: green water plants, smooth river stones, sun rays from the surface, bubbles', 'the lower third is an empty pebbly river bed'),
    ('river', 'an African river: a wide calm river, reeds, papyrus, muddy banks, trees on the far shore', 'the lower third is an empty muddy riverbank'),
    ('lake', 'a calm lake: still blue water with reflections, reeds, water lilies, far green hills', 'the lower third is an empty lake shore'),
    ('swamp', 'a sunny tropical wetland: shallow water, reeds, water lilies, floating plants, a few trees', 'the lower third is an empty grassy bank'),
    ('coast', 'a rocky sea coast: cliffs, waves breaking on the rocks, the open sea, seagull sky', 'the lower third is empty flat rocks'),
    ('sky', 'high in the sky: big fluffy white clouds, a bright blue sky, the sun, the land far below', 'the lower third is the soft flat top of a big white cloud'),
    ('grassland', 'a wide grassland prairie: tall green and yellow grass, wildflowers, a few trees, a big sky', LAND),
    ('steppe', 'the Mongolian steppe: endless green rolling hills, a white yurt far away, a huge sky', LAND),
    ('cave', 'inside a big cave: stalactites, stalagmites, glowing crystals, a light coming from the entrance', 'the lower third is an empty rocky cave floor'),
    ('kopje', 'a rocky outcrop in the African savanna: big round granite boulders, dry grass, a few small trees', LAND),
    ('iceage', 'an ice age landscape: a cold grassy steppe, glaciers and snowy mountains, a few pine trees', LAND),
    ('prehistoric', 'a prehistoric land: lush giant ferns, palm trees, a smoking volcano far away, a warm hazy sky', LAND),
    ('temple', 'ancient Mayan temple ruins in the jungle: a stepped stone pyramid, carved stones, vines, jungle trees', LAND),
    ('greek', 'an ancient Greek temple on a mountain top: white marble columns, olive trees, clouds, a blue sea far away', LAND),
    ('egypt', 'ancient Egypt: the great pyramids, a sphinx far away, palm trees by the Nile, golden sand, a clear sky', LAND),
    ('nordic', 'a Norse fjord: dark blue water between steep snowy mountains, pine trees, a wooden longhouse far away', LAND),
    ('japan', 'a Japanese shrine garden: a red torii gate, cherry blossom trees, stone lanterns, a small pond', LAND),
    ('volcano', 'a volcano: rivers of glowing lava, black rocks, smoke and sparks in a red orange sky', 'the lower third is empty dark volcanic rock'),
    ('colombia', 'the Colombian countryside: green coffee mountains, a white farmhouse with red doors and windows, banana trees, a wooden fence', LAND),
    ('loch', 'a Scottish loch: a long dark lake between green highland hills, an old castle ruin on the shore, grey clouds', 'the lower third is an empty grassy lake shore'),
    ('city', 'a colourful Colombian city street: houses painted in bright colours, balconies with flowers, a cable car going up the hills', 'the lower third is an empty sidewalk and street'),
    ('carnival', 'the Barranquilla carnival: a street full of colourful flags, streamers and confetti, painted houses', 'the lower third is an empty street'),
    ('underworld', 'the underworld: a dark cavern with a river of glowing green water, old stone gates, purple mist', 'the lower third is an empty dark stone floor'),
]
H = {k: i for i, (k, _, _) in enumerate(HABITATS)}

# What moves over each picture (habfx.h, drawn by the firmware): wind, water, and a few particles
FX = {
    'savanna': 'SWAY BIRDS', 'jungle': 'SWAY LEAVES FIREFLIES', 'amazon': 'SWAY GLINT BIRDS',
    'forest': 'SWAY LEAVES FIREFLIES', 'bamboo': 'SWAY LEAVES', 'desert': 'SAND', 'canyon': 'SAND BIRDS',
    'mountains': 'SWAY BIRDS', 'paramo': 'SWAY BIRDS', 'snow': 'SNOW', 'polar': 'SNOW GLINT',
    'ocean': 'WAVE BUBBLES', 'deepsea': 'WAVE BUBBLES', 'freshwater': 'WAVE BUBBLES',
    'river': 'SWAY GLINT BIRDS', 'lake': 'SWAY GLINT BIRDS', 'swamp': 'SWAY GLINT FIREFLIES',
    'coast': 'GLINT BIRDS', 'sky': 'BIRDS', 'grassland': 'SWAY BIRDS', 'steppe': 'SWAY BIRDS', 'cave': 'DUST',
    'kopje': 'SWAY BIRDS', 'iceage': 'SNOW', 'prehistoric': 'SWAY BIRDS', 'temple': 'SWAY DUST',
    'greek': 'SWAY BIRDS', 'egypt': 'SAND GLINT', 'nordic': 'SNOW GLINT', 'japan': 'SWAY PETALS',
    'volcano': 'EMBERS', 'colombia': 'SWAY BIRDS FIREFLIES', 'loch': 'SWAY GLINT BIRDS', 'city': 'BIRDS',
    'carnival': 'CONFETTI', 'underworld': 'EMBERS DUST',
}

PROMPT = ('A detailed pixel art background for a retro video game: {what}. Bright cheerful colours, soft daylight, '
          'a wide view, {floor}, completely deserted: nobody is there, no animal, no creature, no person and no '
          'figure anywhere in the picture. No text, no border, no frame.')

# Who lives where, by dex number. Anyone not listed lives in DEFAULT_BY_BIOME (by its drawn biome).
PLACES = {
    'savanna': '1-6 10 12-16 18-20 21 22 23-27 49 37 38 42 47 48 50-54 57 66-70 74 80 92 95-97 99 103 110-112 180',
    'kopje': '11 36 39 41 76',
    'desert': '28-31 72 85 98 341',
    'canyon': '83 84 293 294 358 370 371',
    'jungle': '32-35 40 43 44 75 77-79 86 87 89-91 93 94 113-115 145 146 150-152 154 156 161 170 178 179 181-185 190 196-198 257 327 336 346 363',
    'amazon': '100 101 201 202 204 205 207 213-220 226-232 234 256 258-260 263 264 266 269 272 277 279 283 285 287-292 295-297 299-302 310-312 315 347 360 364 365',
    'forest': '73 104 106-108 155 157 166 169 171 177 194 270 280 286 304-306 308 309 313 314 326 366 377',
    'bamboo': '147 148 172',
    'mountains': '144 149 160 164 168 211 361 362',
    'paramo': '208-210 221 340',
    'snow': '368',
    'polar': '323',
    'ocean': '356 385',
    'deepsea': '369',
    'freshwater': '102 189 191-193 212 223 236',
    'river': '7 8 46 58 71 81 119 123 139 186 328 333',
    'lake': '9 17 45 59-61 105 116-118 124-128 173-175 188 275 281 316 338 355',
    'swamp': '82 88 129 130 162 187 203 206 225 261 262 268 271 273 274 276 282 284 321 353 375',
    'coast': '120 121 317 319 320 322 324 325',
    'sky': '55 56 62-65 122 176 195 265 267 298 318 339 384',
    'grassland': '109 158 163 222 224 233 235 278 303 307 337',
    'steppe': '167 199 200',
    'cave': '143 350',
    'iceage': '135',
    'prehistoric': '131-134 136-138 140-142 237-255',
    'temple': '342 343 348 349 351 352 357 359',
    'greek': '372 373',
    'egypt': '378 379',
    'nordic': '380 381',
    'japan': '153 159 165 382 383',
    'volcano': '376',
    'colombia': '329-331 334 335',
    'loch': '367',
    'city': '332 386-408',                 # El Sombreron serenades in the old towns; the rest are retired numbers
    'carnival': '344 345',
    'underworld': '354 374',
}
# the Terror characters, in the painted Terror sceneries (0 haunted house, 1 cursed woods, 2 dream world,
# 3 asylum, 4 dark circus, 5 castle, 6 lake camp, 7 swamp, 8 ruined abbey, 9 ghost town)
TERROR = {409: 0, 410: 8, 411: 5, 412: 3, 413: 8, 414: 1, 415: 1, 416: 7, 417: 9, 418: 8, 419: 0, 420: 4, 421: 5,
          422: 1, 423: 9, 424: 8, 425: 8, 426: 9, 427: 0, 428: 0, 429: 2, 430: 6, 431: 2, 432: 3, 433: 1, 434: 4, 435: 2}
DEX = 435


def ids(spec):
    out = []
    for part in spec.split():
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return out


def table():
    """dex number -> firmware scenery number (0..9 a Terror scenery, FIRST + h a habitat)."""
    t = {}
    for key, spec in PLACES.items():
        for n in ids(spec):
            assert n not in t, f'{n} is in two places'
            t[n] = FIRST + H[key]
    for n, k in TERROR.items():
        assert n not in t
        t[n] = k
    missing = [n for n in range(1, DEX + 1) if n not in t]
    assert not missing, f'no place for {missing}'
    return t


def write_header(t):
    rows = []
    for a in range(1, DEX + 1, 20):
        rows.append('  ' + ' '.join(f'{t[n]},' for n in range(a, min(a + 20, DEX + 1))))
    names = ', '.join(k for k, _, _ in HABITATS)
    with open(os.path.join(ROOT, 'habitats.h'), 'w', newline='\n') as f:
        f.write('#pragma once\n// Generated by tools/gen/habitats.py: do not edit.\n'
                '// Each creature\'s own place, the "Default background": 0..9 a painted Terror scenery\n'
                f'// (/animals/scnNN.bin), {FIRST}.. a habitat (/animals/habNN.bin, NN = value - {FIRST}): {names}.\n'
                f'#define HABITAT_FIRST {FIRST}\n#define HABITAT_COUNT {len(HABITATS)}\n'
                '// what moves over each habitat (habfx.h)\n'
                f'#define HABITAT_FX_TABLE {{ ' + ', '.join(' | '.join('HFX_' + w for w in FX[k].split()) for k, _, _ in HABITATS) + ' }\n'
                f'static const uint8_t HABITAT_OF[{DEX + 1}] = {{\n  0,\n' + '\n'.join(rows) + '\n};\n')
    print('habitats.h written')


def users(t):
    """habitat index -> the dex numbers that live there"""
    u = {}
    for n, k in t.items():
        if k >= FIRST:
            u.setdefault(k - FIRST, []).append(n)
    return u


def paint(h):
    key, what, floor = HABITATS[h]
    raw = os.path.join(RAW, 'hab%02d.png' % h)
    seed = random.Random('habitat-' + key).randint(1, 2 ** 31)
    part = raw.replace('.png', '.part')
    wf = hs.hp.redraw.klein_workflow(None, PROMPT.format(what=what, floor=floor), seed, cut_out=False,
                                     prefix='tamanimals/habitats')
    hs.hp.comfy.fetch(hs.hp.comfy.run(wf)[0], part)
    os.replace(part, raw)
    print('painted', h, key, flush=True)


def build(h):
    import struct
    raw = Image.open(os.path.join(RAW, 'hab%02d.png' % h)).convert('RGB')
    w = hs.SIZE // hs.PIXEL
    small = raw.resize((w, w), Image.BOX).quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    big = small.resize((hs.SIZE, hs.SIZE), Image.NEAREST)
    # a soft pale wash over the top band, where the name, the mood and the clock are written
    wash = Image.new('RGB', big.size, (250, 248, 240))
    mask = Image.new('L', big.size, 0)
    for y in range(TOP_WASH):
        mask.paste(int(150 * (1 - y / TOP_WASH) ** 1.5), (0, y, hs.SIZE, y + 1))
    big = Image.composite(wash, big, mask)
    big.save(os.path.join(OUT, 'hab%02d.png' % h))
    px = big.load()
    data = bytearray(b'TSCN' + struct.pack('<HHH', hs.SIZE, hs.SIZE, 0))
    for y in range(hs.SIZE):
        for x in range(hs.SIZE):
            r, g, b = px[x, y]
            data += struct.pack('<H', ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
    with open(os.path.join(OUT, 'hab%02d.bin' % h), 'wb') as f:
        f.write(data)


def pack_files(lo, hi):
    """The habitat files the creatures lo..hi live in, for their region's pack (gen_sprites/hd_fauna)."""
    t = table()
    hs_ = sorted({t[n] - FIRST for n in range(lo, hi + 1) if t[n] >= FIRST})
    out = []
    for h in hs_:
        p = os.path.join(OUT, 'hab%02d.bin' % h)
        if os.path.exists(p):
            out.append(('animals/hab%02d.bin' % h, open(p, 'rb').read()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', type=int, nargs='+')
    ap.add_argument('--table', action='store_true')
    a = ap.parse_args()
    t = table()
    write_header(t)
    if a.table:
        return
    os.makedirs(RAW, exist_ok=True)
    u = users(t)
    for h in range(len(HABITATS)):
        assert h in u, f'nobody lives in {HABITATS[h][0]}'
        if (a.only and h in a.only) or (not a.only and not os.path.exists(os.path.join(RAW, 'hab%02d.png' % h))):
            paint(h)
    for h in range(len(HABITATS)):
        if os.path.exists(os.path.join(RAW, 'hab%02d.png' % h)):
            build(h)
    print(len(HABITATS), 'habitats built')


if __name__ == '__main__':
    main()
