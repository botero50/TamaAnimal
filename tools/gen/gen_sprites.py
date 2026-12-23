#!/usr/bin/env python3
"""Draws every animal, writes the microSD files and packs them for the web installer.

Output: build/sdcard/mons/{p,j,c}NNN.bin (the animals of animals.json, then the legends of legends.json) (adult, juvenile, cub) + thumbs.bin (scratch, gitignored) and
web/sprites-<region>.pak (published, one per region so a player can install a part).

TPAK format (little-endian): "TPAK", u16 count, count x { u8 nameLen, name, u32 size }, then the
data of each file in the same order. The installer splits it and sends each file to the board.

The card folder is /animals, on purpose: a reused card can hold other games' /mons files with the
same names, and those must never be drawn as animals.

    python tools/gen/gen_sprites.py
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
import spritelib as sl
import hdlib   # the packs are drawn in HD: 56 px, shaded, with coloured outlines

ANIMALS = json.load(open(os.path.join(HERE, 'animals.json')))
# the legends (Colombia at the heart, then the Americas and the world's best-known myths) carry their own look
ANIMALS += json.load(open(os.path.join(HERE, 'legends.json'), encoding='utf-8'))
ANIMALS += json.load(open(os.path.join(HERE, 'memes.json'), encoding='utf-8'))   # 386-408: retired numbers
ANIMALS += json.load(open(os.path.join(HERE, 'horror.json'), encoding='utf-8'))   # the Terror region (409-435)
REGIONS = [('africa', 1, 145), ('asia', 146, 200), ('americas', 201, 325), ('legends', 326, 385), ('terror', 409, 435)]
MONS = os.path.join(ROOT, 'build', 'sdcard', 'mons')
WEB = os.path.join(ROOT, 'web')


HD_STILLS = os.path.join(ROOT, 'build', 'hd-stills')
HD_POSES = os.path.join(ROOT, 'build', 'hd-poses')
PAINTED_FROM = 409     # the Terror region is drawn from its ComfyUI paintings (tools/gen/hd_extra.py), made small


def art(num, age, pose=None):
    """The painting of a creature: the redrawn legends have a folder of their own (hd_fauna.redrawn)."""
    import hd_fauna as hf
    if num in hf.REDRAWN:
        return hf.redrawn(num, age, pose)
    return os.path.join(HD_POSES, f'{num:03d}_{age}_{pose}.png') if pose else os.path.join(HD_STILLS, f'{num:03d}_{age}.png')


def painted(a):
    import hd_fauna as hf
    return (a['id'] >= PAINTED_FROM or a['id'] in hf.REDRAWN) and all(
        os.path.exists(art(a['id'], age)) for age in ('cub', 'juvenile', 'adult'))


def shrink(path, px):
    """A 112 px painting made px wide: averaged down, then hard-edged again."""
    from PIL import Image
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert('RGBA').resize((px, px), Image.BOX)
    im.putalpha(im.getchannel('A').point(lambda v: 255 if v >= 110 else 0))
    return im


def painted_sprite(a, stage):
    """The SD file made from the HD paintings: the same 18 actions as tools/gen/hd_fauna.py builds, at 56 px."""
    import hd_fauna as hf
    age = {'p': 'adult', 'j': 'juvenile', 'c': 'cub'}[stage]
    hf.N, hf.PAD, hf.ICON_SCALE = 56, 11, 2
    still = shrink(art(a['id'], age), 56)
    pose = lambda p: shrink(art(a['id'], age, p), 56)
    return hf.tpk2(hf.actions(still, pose, a['id']), own_food=pose('eat') is not None)


def painted_thumb(a, size=40, path=None):
    im = shrink(path or art(a['id'], 'adult'), 112)
    box = im.getchannel('A').getbbox()
    if box:                                        # the figure fills the thumbnail, as the drawn ones do
        im = im.crop(box)
    k = (size - 2) / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), 1)   # BOX
    from PIL import Image
    out = Image.new('RGBA', (size, size))
    out.paste(im, ((size - im.width) // 2, size - 1 - im.height))
    a_ = out.getchannel('A').point(lambda v: 255 if v >= 110 else 0)
    q = out.convert('RGB').quantize(64, dither=Image.Dither.NONE)
    pal = q.getpalette()[:64 * 3]
    used = sorted({q.getpixel((x, y)) for y in range(size) for x in range(size) if a_.getpixel((x, y))})
    idx = {v: i for i, v in enumerate(used)}
    rgb = [tuple(pal[3 * v:3 * v + 3]) for v in used]
    blob = struct.pack('<3B', size, size, len(used))
    blob += struct.pack(f'<{len(used)}H', *[((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3) for r, g, b in rgb])
    blob += bytes(idx[q.getpixel((x, y))] if a_.getpixel((x, y)) else 0xFF for y in range(size) for x in range(size))
    return blob


def scenes(count=10):
    """The ten painted Terror sceneries (tools/gen/hd_scenes.py) travel with the Terror packs;
    the Christmas ones (10 and 11) only with the Backgrounds pack."""
    d = os.path.join(ROOT, 'build', 'scenes')
    names = sorted(f for f in os.listdir(d) if f.startswith('scn') and f.endswith('.bin')) if os.path.isdir(d) else []
    return [('animals/' + f, open(os.path.join(d, f), 'rb').read()) for f in names[:count]]


def habitats(lo, hi):
    """The painted places creatures lo..hi live in (tools/gen/habitats.py), the Default background."""
    import habitats as hb
    return hb.pack_files(lo, hi)


def voices(lo, hi):
    """Each creature's voice (tools/gen/gen_voices.py) travels with its sprites, in both looks."""
    d = os.path.join(ROOT, 'build', 'voices')
    return [('animals/' + f'v{i:03d}.snd', open(os.path.join(d, f'v{i:03d}.snd'), 'rb').read())
            for i in range(lo, hi + 1) if os.path.exists(os.path.join(d, f'v{i:03d}.snd'))]


def thumb(a):
    if painted(a):
        return painted_thumb(a)
    return hdlib.thumb_hd(a['name'], a['arch'], a.get('look'))


def thumb_flat(a):
    g = sl.draw(a['name'], a['arch'], {}, extra=a.get('look'))
    used = sorted({c for row in g for c in row if c})
    idx = {c: i for i, c in enumerate(used)}
    blob = struct.pack('<3B', 40, 40, len(used))
    blob += struct.pack(f'<{len(used)}H', *[sl.rgb565(sl.PAL[c]) for c in used])
    blob += bytes(0xFF if c is None else idx[c] for row in g for c in row)
    return blob


def thumbs_file(blobs):
    """animals/thumbs.bin: one small picture per number, in order."""
    pos = 6 + 4 * len(blobs)
    offs = []
    for b in blobs:
        offs.append(pos if b else 0xFFFFFFFF)          # a retired number has no picture
        pos += len(b)
    return b'TPTH' + struct.pack('<H', len(blobs)) + struct.pack(f'<{len(offs)}I', *offs) + b''.join(blobs)


def main():
    os.makedirs(MONS, exist_ok=True)
    os.makedirs(WEB, exist_ok=True)
    files = {}
    # three files per animal: c = cub, j = juvenile, p = adult (the firmware falls back to p)
    for a in ANIMALS:
        if a.get('retired'):
            continue
        for stage, prefix in sl.STAGE_PREFIX.items():
            data = painted_sprite(a, prefix) if painted(a) else hdlib.tpk2_hd(a['name'], a['arch'], stage, a.get('look'))
            name = f'{prefix}{a["id"]:03d}.bin'
            with open(os.path.join(MONS, name), 'wb') as f:
                f.write(data)
            files[(a['id'], prefix)] = (name, data)
    th = thumbs_file([b'' if a.get('retired') else thumb(a) for a in ANIMALS])
    with open(os.path.join(MONS, 'thumbs.bin'), 'wb') as f:
        f.write(th)
    for region, lo, hi in REGIONS:
        entries = [('animals/thumbs.bin', th)] + [('animals/' + files[(i, pre)][0], files[(i, pre)][1]) for i in range(lo, hi + 1) for pre in 'pjc']
        if region == 'terror':
            entries += scenes()
        entries += voices(lo, hi) + habitats(lo, hi)
        out = os.path.join(WEB, f'sprites-{region}.pak')
        with open(out, 'wb') as o:
            o.write(b'TPAK' + struct.pack('<H', len(entries)))
            for n, blob in entries:
                nb = n.encode()
                o.write(struct.pack('<B', len(nb)) + nb + struct.pack('<I', len(blob)))
            for _, blob in entries:
                o.write(blob)
        print(f'{os.path.normpath(out)}: {len(entries)} files, {os.path.getsize(out) / 1048576:.1f} MB')


if __name__ == '__main__':
    main()
