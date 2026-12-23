#!/usr/bin/env python3
"""Makes the README's pictures: screen captures from the real firmware, and animated GIFs.

    python tools/gen/make_docs.py

Needs g++ (the same as the tests) and the HD sprites from hd_fauna.py. Writes docs/screens/*.png
and docs/*.gif. Standard library only: the PNG and GIF encoders are below.
"""
import concurrent.futures as cf
import glob
import json
import os
import struct
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

EMU = os.path.join(ROOT, 'tools', 'emu')
BUILD = os.path.join(ROOT, 'build', 'docs')
DOCS = os.path.join(ROOT, 'docs')
HD = os.path.join(ROOT, 'build', 'sdcard-hd', 'animals')     # the README shows the painted animals (tools/gen/hd_fauna.py)
N = 466
BG = (0xf2, 0xef, 0xe1)
CORE = ['gbsynth', 'pet', 'i18n', 'party', 'battle', 'link', 'save', 'steps', 'talk', 'album', 'weather']


# ---------------------------------------------------------------- image writers
def png(path, w, h, rgba):
    raw = b''.join(b'\0' + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def lzw(indices, min_size):
    """GIF's variable-width LZW."""
    clear, eoi = 1 << min_size, (1 << min_size) + 1
    out, bits, nbits = bytearray(), 0, 0
    size, table, nxt = min_size + 1, {}, eoi + 1

    def emit(code):
        nonlocal bits, nbits
        bits |= code << nbits
        nbits += size
        while nbits >= 8:
            out.append(bits & 255)
            bits >>= 8
            nbits -= 8
    emit(clear)
    cur = None
    for px in indices:
        key = (cur, px) if cur is not None else None
        if cur is None:
            cur = px
        elif key in table:
            cur = table[key]
        else:
            emit(cur)
            if nxt < 4096:
                table[key] = nxt
                nxt += 1
                if nxt > (1 << size) and size < 12:
                    size += 1
            else:
                emit(clear)
                table, nxt, size = {}, eoi + 1, min_size + 1
            cur = px
    if cur is not None:
        emit(cur)
    emit(eoi)
    if nbits:
        out.append(bits & 255)
    return bytes(out)


def gif(path, frames, w, h, delays, transparent=None):
    """frames: lists of (r,g,b) tuples or None (transparent). One shared palette, quantised by frequency."""
    from collections import Counter
    count = Counter(px for f in frames for px in f if px is not None)
    pal = [c for c, _ in count.most_common(255 if transparent is not None else 256)]
    index = {c: i for i, c in enumerate(pal)}
    cache = {}

    def near(c):
        if c in index:
            return index[c]
        if c not in cache:
            cache[c] = min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
        return cache[c]
    tidx = len(pal) if transparent is not None else None
    full = pal + [(0, 0, 0)] * (256 - len(pal))
    out = bytearray(b'GIF89a' + struct.pack('<HHBBB', w, h, 0xF7, 0, 0))
    out += bytes(v for c in full for v in c)
    out += b'\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00'          # loop forever
    for f, d in zip(frames, delays):
        flags = 0x09 if tidx is not None else 0x08                    # restore to background
        out += b'\x21\xF9\x04' + bytes([flags]) + struct.pack('<H', d) + bytes([tidx or 0]) + b'\x00'
        out += b'\x2C' + struct.pack('<HHHHB', 0, 0, w, h, 0)
        data = lzw([tidx if px is None else near(px) for px in f], 8)
        out += b'\x08'
        for i in range(0, len(data), 255):
            out += bytes([len(data[i:i + 255])]) + data[i:i + 255]
        out += b'\x00'
    out += b'\x3B'
    with open(path, 'wb') as fh:
        fh.write(out)


# ---------------------------------------------------------------- screens
def raw_to_rgb(path):
    b = open(path, 'rb').read()
    px = []
    for i in range(N * N):
        c = b[2 * i] | (b[2 * i + 1] << 8)
        px.append((((c >> 11) & 31) << 3, ((c >> 5) & 63) << 2, (c & 31) << 3))
    return px


def round_rgba(px, size):
    """Shrinks a capture and makes the corners outside the round panel transparent."""
    out = bytearray(size * size * 4)
    r = size / 2
    for y in range(size):
        for x in range(size):
            if (x + .5 - r) ** 2 + (y + .5 - r) ** 2 > r * r:
                continue
            c = px[int(y * N / size) * N + int(x * N / size)]
            o = (y * size + x) * 4
            out[o:o + 4] = bytes((*c, 255))
    return out


def capture():
    os.makedirs(BUILD, exist_ok=True)
    flags = ['-std=c++17', '-O1', '-w', '-I' + EMU, '-I' + ROOT, '-DSPRITE_DIR="' + HD.replace('\\', '/') + '"']
    with open(os.path.join(EMU, 'sketch.cpp'), 'w', encoding='utf-8', newline='\n') as f:
        subprocess.check_call([sys.executable, 'genproto.py', os.path.join(ROOT, 'Tamanimals.ino')], cwd=EMU, stdout=subprocess.DEVNULL)
        f.write('#include "proto.h"\n' + open(os.path.join(ROOT, 'Tamanimals.ino'), encoding='utf-8').read())
    srcs = [os.path.join(ROOT, c + '.cpp') for c in CORE] + [os.path.join(EMU, x) for x in ('sketch.cpp', 'host_impl.cpp', 'font.cpp', 'clock.cpp', 'screens.cpp')]

    def obj(s):
        o = os.path.join(BUILD, os.path.basename(s) + '.o')
        subprocess.check_call(['g++', *flags, '-c', s, '-o', o])
        return o
    with cf.ThreadPoolExecutor() as ex:
        objs = list(ex.map(obj, srcs))
    exe = os.path.join(BUILD, 'screens.exe')
    subprocess.check_call(['g++', *flags, '-o', exe, *objs])
    raws = os.path.join(BUILD, 'raw')
    os.makedirs(raws, exist_ok=True)
    subprocess.check_call([exe, raws], cwd=BUILD, stdout=subprocess.DEVNULL)
    return raws


def screens(raws):
    out = os.path.join(DOCS, 'screens')
    os.makedirs(out, exist_ok=True)
    shots = {}
    for p in sorted(glob.glob(os.path.join(raws, '*.raw'))):
        name = os.path.splitext(os.path.basename(p))[0]
        shots[name] = raw_to_rgb(p)
        if not name.startswith(('fx_', 'all_', 'gm_')):   # gif frames and review shots stay in build/
            png(os.path.join(out, name + '.png'), 320, 320, round_rgba(shots[name], 320))
    print(len(shots), 'screens')
    return shots


def alive(shots, path, size=200, cols=3):
    """The habitats moving (1.10.1): the fx_<place>_<frame> shots, one cell per place, all playing at once."""
    places = sorted({n[3:].rsplit('_', 1)[0] for n in shots if n.startswith('fx_')},
                    key=lambda p: min(i for i, n in enumerate(shots) if n.startswith('fx_' + p + '_')))
    nf = len([n for n in shots if n.startswith('fx_' + places[0] + '_')])
    rows = -(-len(places) // cols)
    W, H = size * cols, size * rows
    frames = []
    for f in range(nf):
        px = [None] * (W * H)
        for k, pl in enumerate(places):
            rgba = round_rgba(shots[f'fx_{pl}_{f}'], size)
            ox, oy = (k % cols) * size, (k // cols) * size
            for y in range(size):
                for x in range(size):
                    i = (y * size + x) * 4
                    if rgba[i + 3]:
                        px[(oy + y) * W + ox + x] = tuple(rgba[i:i + 3])
        frames.append(px)
    gif(path, frames, W, H, [20] * nf, transparent=True)
    print(os.path.relpath(path, ROOT), nf, 'frames')


def tour(shots, names, path, size=300, delay=170):
    frames = []
    for n in names:
        rgba = round_rgba(shots[n], size)
        frames.append([None if rgba[i * 4 + 3] == 0 else tuple(rgba[i * 4:i * 4 + 3]) for i in range(size * size)])
    gif(path, frames, size, size, [delay] * len(frames), transparent=True)
    print(os.path.relpath(path, ROOT), len(frames), 'frames')


# ---------------------------------------------------------------- sprite GIFs
def hd_action(num, stage, act):
    """The frames of one action of the board's own HD file, as (width, height, pixels)."""
    b = open(os.path.join(HD, 'cjp'[stage] + '%03d.bin' % num), 'rb').read()
    n = struct.unpack_from('<H', b, 5)[0]
    pal = [((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31) for c in struct.unpack_from(f'<{n}H', b, 7)]
    p = 7 + 2 * n
    for _ in range(b[4]):
        a, w, h, k = b[p:p + 4]
        p += 4 + 2 * k
        if a == act:
            return [(w, h, [None if v == 255 else pal[v] for v in b[p + f * w * h:p + (f + 1) * w * h]]) for f in range(k)]
        p += k * w * h
    raise KeyError((num, stage, act))


def sprite_gif(path, cells, cols, steps=8, ms=16, bg=BG):
    """cells: (number, stage, action). Every one plays the action as the board does, painted."""
    acts = [hd_action(*c) for c in cells]
    cw, ch_ = 120, max(f[1] for a in acts for f in a) + 8
    w, h = cols * cw, -(-len(cells) // cols) * ch_
    frames = []
    for k in range(steps):
        img = [bg] * (w * h)
        for i, a in enumerate(acts):
            fw, fh, px = a[k % len(a)]
            ox, oy = (i % cols) * cw + 4, (i // cols) * ch_ + ch_ - 4 - fh
            for q, c in enumerate(px):
                if c:
                    img[(oy + q // fw) * w + ox + q % fw] = c
        frames.append(img)
    gif(path, frames, w, h, [ms] * len(frames))
    print(os.path.relpath(path, ROOT), len(frames), 'frames')


def sheet(shots, names, path, size=232, cols=4):
    """Screens side by side."""
    w, h = cols * (size + 1), -(-len(names) // cols) * (size + 1)
    out = bytearray(w * h * 4)
    for k, n in enumerate(names):
        rgba, ox, oy = round_rgba(shots[n], size), (k % cols) * (size + 1), (k // cols) * (size + 1)
        for y in range(size):
            o = ((oy + y) * w + ox) * 4
            out[o:o + size * 4] = rgba[y * size * 4:(y + 1) * size * 4]
    png(path, w, h, out)
    print(os.path.relpath(path, ROOT))


def main():
    os.makedirs(DOCS, exist_ok=True)
    num = {a['name']: a['id'] for a in json.load(open(os.path.join(HERE, 'animals.json')))}
    WALK = 2
    growth = ['LION', 'ELEPHANT', 'GIRAFFE', 'FLAMINGO', 'CROCODILE', 'GIANT PANDA']
    sprite_gif(os.path.join(DOCS, 'growing-up.gif'), [(num[n], s, WALK) for n in growth for s in (0, 1, 2)], cols=6)
    parade = ['LION', 'ZEBRA', 'TIGER', 'SCARLET MACAW', 'RHINOCEROS', 'KING COBRA', 'JAGUAR', 'TOCO TOUCAN',
              'HIPPOPOTAMUS', 'RED PANDA', 'OSTRICH', 'DART FROG']
    sprite_gif(os.path.join(DOCS, 'animals.gif'), [(num[n], 2, WALK) for n in parade], cols=6)
    # the moods: sad, sick, tired, hungry, dirty, happy (actions 12-17), for a cub and two adults
    moods = [(num[n], s, act) for n, s in (('LION', 0), ('GIANT PANDA', 2), ('TOCO TOUCAN', 2)) for act in range(12, 18)]
    sprite_gif(os.path.join(DOCS, 'moods.gif'), moods, cols=6, steps=6, ms=45, bg=(0x86, 0xa8, 0x8e))   # the pale Z shows on it

    shots = screens(capture())
    alive(shots, os.path.join(DOCS, 'habitats-alive.gif'))
    sheet(shots, ['hab_savanna', 'hab_amazon', 'hab_freshwater', 'hab_polar', 'hab_bamboo', 'hab_paramo', 'hab_loch',
                  'hab_volcano', 'hab_city', 'hab_temple', 'hab_terror', 'regions_page'], os.path.join(DOCS, 'habitats.png'))
    tour(shots, ['main_cub', 'card_growth', 'main_juvenile', 'main_adult', 'card_growth'], os.path.join(DOCS, 'tour-growth.gif'))
    tour(shots, ['main_adult', 'guide_africa', 'ranger_ladder', 'battle_ranger', 'battle_wild', 'map', 'shop', 'game_whois'], os.path.join(DOCS, 'tour-play.gif'))
    tour(shots, ['guide_regions', 'guide_legends', 'guide_legend_detail', 'ranger_legends', 'battle_legend'], os.path.join(DOCS, 'tour-legends.gif'))
    tour(shots, ['mood_happy', 'mood_hungry', 'mood_dirty', 'mood_tired', 'mood_sad', 'mood_sick'], os.path.join(DOCS, 'tour-moods.gif'), delay=120)


if __name__ == '__main__':
    main()
