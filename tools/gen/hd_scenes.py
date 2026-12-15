#!/usr/bin/env python3
"""Paints the ten Terror sceneries and the two Christmas ones with ComfyUI (FLUX Klein) and makes the board's files.

    python tools/gen/hd_scenes.py            paint what is missing, then write every file
    python tools/gen/hd_scenes.py --only 2   paint scenery 2 again (the dream world)

Output: build/scenes/raw/scnNN.png (the painting), build/scenes/scnNN.png (as the board shows it) and
build/scenes/scnNN.bin, which goes on the card as /animals/scnNN.bin with the Terror packs.

The file (sdmon.h, PaintedScene): "TSCN", u16 w, u16 h, u16 runs, then runs x { u16 y, u16 x, u16 n,
u8 group, u8 0 }, then w*h RGB565 pixels. A run is a row of lit pixels (a window, a candle, a lamp):
the firmware dims each group now and then so the lights flicker. Lightning and mist are drawn by the
firmware over the picture. Needs ComfyUI at http://127.0.0.1:8188 (see tools/gen/hd_poses.py).
"""
import argparse
import colorsys
import os
import random
import struct
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import hd_poses as hp     # noqa: E402  (the ComfyUI client and the Klein workflow)

ROOT = hp.ROOT
OUT = os.path.join(ROOT, 'build', 'scenes')
RAW = os.path.join(OUT, 'raw')
SIZE = 466
PIXEL = 2            # painted at 233 px, shown at 466: the same chunky pixels as the creatures

# in the firmware's order (SCENERY_PAINTED + k, PAINTED_FX)
SCENES = [
    'a haunted Victorian house on a hill at night, broken shutters, a few windows glowing warm yellow with candle light, '
    'a full moon behind dead trees, a crooked iron gate, a dirt yard in front',
    'a cursed dark forest at night, twisted black trees with faces in the bark, hanging moss, glowing green will-o-wisps '
    'and a few lanterns hanging from branches, a mossy clearing in front',
    'a surreal nightmare dream world: floating stairs and doors drifting in a swirling purple and pink sky, melting clocks, '
    'a giant pale moon with a face, glowing stars, a checkered floor fading into mist in front',
    'an abandoned old asylum building at night, cracked walls, barred windows, one flickering fluorescent light inside, '
    'a broken wheelchair, an overgrown courtyard in front',
    'an abandoned dark circus at night, a torn striped big top tent, strings of coloured light bulbs, a creepy broken '
    'carousel, popcorn stand, a dusty ground in front',
    'a gloomy vampire castle on a cliff at night, tall towers, red glowing windows, bats in the sky, torches by the gate, '
    'a stone courtyard in front',
    'a lonely summer camp by a dark lake at night, wooden cabins with one lit window, a wooden dock, a campfire, a canoe, '
    'pine trees, fog on the water, a sandy shore in front',
    'a misty haunted swamp at night, dead cypress trees, a rotting wooden shack on stilts with a lit lantern, fireflies, '
    'murky water, a muddy bank in front',
    'a ruined gothic abbey at night, broken arches and a rose window, candles flickering on an old altar, gravestones, '
    'ivy, a cracked stone floor in front',
    'a dusty western ghost town at night, an old saloon with a dim lit sign, a water tower, tumbleweeds, a few oil lamps '
    'on the porches, a dirt road in front',
    # 10 and 11: Christmas (the firmware draws the fireworks of the first and makes the lights of the second twinkle)
    'the main square of a small Colombian mountain town on Christmas Eve at night: a white church with a bell tower and colourful '
    'colonial houses with balconies, all outlined with strings of small warm and coloured Christmas lights, paper lanterns and '
    'candles along the pavement, a big empty dark starry sky above the roofs, a cobblestone square in front',
    'the inside of a cosy family living room on Christmas Eve at night: a tall green Christmas tree on the left full of coloured '
    'lights, baubles and a golden star, wrapped presents under it, a brick fireplace with a warm fire and hanging stockings on the '
    'right, garlands of lights on the wall, a window with snow outside in the middle, an empty wooden floor with a rug in front',
]
PROMPT = ('A detailed pixel art background for a retro horror video game: {what}. Spooky and atmospheric, dark night colours, '
          'deep blues, purples and greens with warm glowing lights. A wide view, the building or the main place in the upper half, '
          'the lower third is open empty ground in the foreground, completely deserted: nobody is there, no figure, no person, no '
          'character, no creature and no animal anywhere in the picture. No text, no border, no frame.')

PROMPT_XMAS = ('A detailed pixel art background for a retro virtual pet video game: {what}. Cheerful, warm and festive, a night scene '
               'with deep blue and warm golden colours and many small glowing lights. A wide view, everything in the upper two thirds, '
               'the lower third is open empty ground in the foreground, completely deserted: no figure, no person, no character, no '
               'creature and no animal anywhere in the picture. No text, no border, no frame.')


def paint(k):
    raw = os.path.join(RAW, 'scn%02d.png' % k)
    seed = random.Random('scene-%d-empty' % k).randint(1, 2 ** 31)
    part = raw.replace('.png', '.part')
    wf = hp.redraw.klein_workflow(None, (PROMPT if k < 10 else PROMPT_XMAS).format(what=SCENES[k]), seed, cut_out=False, prefix='tamanimals/scenes')
    hp.comfy.fetch(hp.comfy.run(wf)[0], part)
    os.replace(part, raw)
    print('painted', k, flush=True)


def light_test(small):
    """A light is among the brightest pixels of its own picture (the top 2%) and has colour: warm windows,
    candles and fire, or vivid bulbs and will-o-wisps. The pale moon and the stars, which have none, stay still."""
    lum = sorted(0.3 * r + 0.59 * g + 0.11 * b for r, g, b in small.get_flattened_data())
    cut = lum[int(len(lum) * 0.98)]

    def lit(r, g, b):
        if 0.3 * r + 0.59 * g + 0.11 * b < cut:
            return False
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        return s > 0.28
    return lit


def build(k):
    raw = Image.open(os.path.join(RAW, 'scn%02d.png' % k)).convert('RGB')
    w = SIZE // PIXEL
    if k == 11:                                   # the lit room: darker behind the clock and the name
        shade = Image.new('L', (1, w))
        shade.putdata([max(0, 150 - max(0, y - 34) * 5) for y in range(w)])
        raw = Image.composite(Image.new('RGB', raw.size, (14, 10, 26)), raw, shade.resize(raw.size))
    small = raw.resize((w, w), Image.BOX).quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    small.resize((SIZE, SIZE), Image.NEAREST).save(os.path.join(OUT, 'scn%02d.png' % k))
    px = small.load()
    lit = light_test(small)
    runs = []
    for y in range(w):
        x = 0
        while x < w:
            if lit(*px[x, y]):
                x0 = x
                while x < w and lit(*px[x, y]):
                    x += 1
                group = ((x0 // 10) * 7 + (y // 10) * 13) % 16     # nearby pixels share a group: a window flickers as one
                for dy in range(PIXEL):
                    runs.append((y * PIXEL + dy, x0 * PIXEL, (x - x0) * PIXEL, group))
            else:
                x += 1
    runs = runs[:4000]
    big = small.resize((SIZE, SIZE), Image.NEAREST).load()
    data = bytearray(b'TSCN' + struct.pack('<HHH', SIZE, SIZE, len(runs)))
    for y, x, n, g in runs:
        data += struct.pack('<HHHBB', y, x, n, g, 0)
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b = big[x, y]
            data += struct.pack('<H', ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
    with open(os.path.join(OUT, 'scn%02d.bin' % k), 'wb') as f:
        f.write(data)
    print('scn%02d.bin: %d light runs, %d KB' % (k, len(runs), len(data) // 1024))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', type=int, nargs='+')
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    for k in range(len(SCENES)):
        if (a.only and k in a.only) or (not a.only and not os.path.exists(os.path.join(RAW, 'scn%02d.png' % k))):
            paint(k)
    for k in range(len(SCENES)):
        if os.path.exists(os.path.join(RAW, 'scn%02d.png' % k)):
            build(k)


if __name__ == '__main__':
    main()
