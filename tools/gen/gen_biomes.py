#!/usr/bin/env python3
"""The seven drawn landscapes as painted pictures: build/biomes/bio0.bin .. bio6.bin, for the card.

    python tools/gen/gen_biomes.py        then gen_backgrounds.py, which puts them in the Backgrounds pack

The pictures (tools/gen/biomes/bioN.png, 466 x 466, N in the order of the Biome enum: meadow, beach, forest,
volcano, mountain, snow, graveyard) were painted with ComfyUI (Z-Image Turbo), one in daylight for each: the
firmware dims it at night and moves things over it, as with the habitats. A card without them keeps the
landscape the firmware draws. The format is TSCN with no lamp runs (sdmon.h).
"""
import os
import struct

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'biomes')
OUT = os.path.join(HERE, '..', '..', 'build', 'biomes')
COUNT = 7
SIDE = 466


def tscn(path):
    im = Image.open(path).convert('RGB')
    assert im.size == (SIDE, SIDE), path
    raw = im.tobytes()
    px = [((raw[i] >> 3) << 11) | ((raw[i + 1] >> 2) << 5) | (raw[i + 2] >> 3) for i in range(0, len(raw), 3)]
    return b'TSCN' + struct.pack('<HHH', SIDE, SIDE, 0) + struct.pack('<%dH' % len(px), *px)


def pack_files():
    """(name on the card, bytes) for each, built now if needed."""
    os.makedirs(OUT, exist_ok=True)
    files = []
    for n in range(COUNT):
        data = tscn(os.path.join(SRC, 'bio%d.png' % n))
        with open(os.path.join(OUT, 'bio%d.bin' % n), 'wb') as f:
            f.write(data)
        files.append(('animals/bio%d.bin' % n, data))
    return files


if __name__ == '__main__':
    print(len(pack_files()), 'pictures in', os.path.normpath(OUT))
