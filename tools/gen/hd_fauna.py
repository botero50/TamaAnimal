#!/usr/bin/env python3
"""HD animals: turns the Fauna Pals paintings (112 px) into the board's sprite files.

    python tools/gen/hd_fauna.py [--fauna PATH] [--only 1,2,330]

Reads, never writes, the Fauna Pals folder:
    game/art/hd/creatures/NNN_{cub,juvenile,adult}.png   one still per stage (all 385)
    game/art/hd/poses/NNN_{stage}_{pose}.png             finished poses, where they exist
and the poses tools/gen/hd_poses.py paints with ComfyUI, in build/hd-poses (those come first).
The Terror region is not in Fauna Pals: tools/gen/hd_extra.py paints their stills
(build/hd-stills) and poses with ComfyUI.
The 18 actions come from the real pose when there is one (walk, sleep, eat, happy, sad,
sick, tired), else they are made from the still: a bob, a squash, a tint, and a small
icon over the head (a tear, a Z, a heart...). As ComfyUI paints more poses, run this again.

Output:
    build/sdcard-hd/animals/{c,j,p}NNN.bin    the same names as the normal art, so they replace it
    web/hd/sprites-hd-<region>-<n>.pak.gz      TPAK bundles, gzipped, at most PER_PACK animals each

The firmware scales a sprite by its idle height, so 112 px art is drawn the same size on
screen as the 56 px art.
"""
import argparse
import gzip
import json
import os
import struct
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
FAUNA = os.path.normpath(os.path.join(ROOT, '..', 'FaunaPals'))
OUT_SD = os.path.join(ROOT, 'build', 'sdcard-hd', 'animals')
OUT_WEB = os.path.join(ROOT, 'web', 'hd')
REGIONS = [('africa', 1, 145), ('asia', 146, 200), ('americas', 201, 325), ('legends', 326, 385),
           ('terror', 409, 435)]
LAST = REGIONS[-1][2]
EXTRA_STILLS = os.path.join(ROOT, 'build', 'hd-stills')      # tools/gen/hd_extra.py: the Memes and Terror
PER_PACK = 32
STAGES = (('c', 'cub'), ('j', 'juvenile'), ('p', 'adult'))
N = 112
PAD = 22                      # room above the head for a hop or an icon (those actions are taller)

# --- small pixel icons, drawn at 3x so they read at the paintings' size (2x when made into 56 px SD art) ---
ICON_SCALE = 3
K = None
ICONS = {
    'tear': (['..b..', '.bbb.', 'bbwbb', 'bbbbb', '.bbb.'], {'b': (70, 140, 235), 'w': (220, 240, 255)}),
    'sweat': (['..g..', '.ggg.', 'ggwgg', '.ggg.'], {'g': (120, 200, 90), 'w': (230, 255, 220)}),
    'z': (['zzzz', '...z', '..z.', '.z..', 'zzzz'], {'z': (235, 235, 250)}),
    'heart': (['.rr.rr.', 'rrrrrrr', 'rrrrrrr', '.rrrrr.', '..rrr..', '...r...'], {'r': (235, 60, 90)}),
    'apple': (['...g.', '..g..', '.rrr.', 'rrrrr', 'rrrrr', '.rrr.'], {'r': (220, 50, 40), 'g': (80, 160, 60)}),
    'star': (['..y..', '.yyy.', 'yyyyy', '.yyy.', '..y..'], {'y': (255, 220, 80)}),
}


def icon(name):
    rows, pal = ICONS[name]
    im = Image.new('RGBA', (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                im.putpixel((x, y), pal[ch] + (255,))
    return im.resize((im.width * ICON_SCALE, im.height * ICON_SCALE), Image.NEAREST)


def solid(im):
    """Paintings have no half-transparent pixels, but a pose might: make it hard-edged."""
    a = im.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
    im = im.copy()
    im.putalpha(a)
    return im


def load(path):
    return solid(Image.open(path).convert('RGBA')) if os.path.exists(path) else None


def canvas(h=None):
    h = N if h is None else h   # read N now: gen_sprites sets it to 56 for the SD files
    return Image.new('RGBA', (N, h))


def place(src, h=None, dx=0, dy=0):
    """src (N x N) on a canvas h tall, feet kept at the bottom, moved by dx, dy."""
    h = N if h is None else h
    c = canvas(h)
    c.paste(src, (dx, h - N + dy), src)
    return c


def squash(src, px):
    """The body shorter by px rows, feet where they were: breathing, sitting, a nod."""
    box = src.getchannel('A').getbbox()
    if not box or px <= 0:
        return src.copy()
    l, t, r, b = box
    part = src.crop((l, t, r, b))
    part = part.resize((r - l, max(1, b - t - px)), Image.NEAREST)
    c = canvas()
    c.paste(part, (l, t + px), part)
    return c


def tint(src, rgb, amt):
    c = src.copy()
    px = c.load()
    for y in range(c.height):
        for x in range(c.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (int(r + (rgb[0] - r) * amt), int(g + (rgb[1] - g) * amt), int(b + (rgb[2] - b) * amt), 255)
    return c


def head(src):
    """About where the head is: the centre of the top rows (the paintings face right)."""
    a = src.getchannel('A')
    l, t, r, b = a.getbbox()
    xs = [x for y in range(t, min(t + 10, b)) for x in range(l, r) if a.getpixel((x, y))]
    return (sum(xs) // len(xs) if xs else (l + r) // 2), t


def with_icon(src, name, h=None, lift=0, dx=0, dy=0):
    h = N + PAD if h is None else h
    c = place(src, h, dx, dy)
    hx, ht = head(src)
    ic = icon(name)
    x = max(0, min(N - ic.width, hx + 6))
    y = max(0, ht + (h - N) + dy - ic.height - 3 - lift)
    c.alpha_composite(ic, (x, y))
    return c


def dirty(src, seed):
    """Brown mud spots on the body, only where there is body."""
    import random
    rnd = random.Random(seed)
    c = src.copy()
    a = c.getchannel('A')
    l, t, r, b = a.getbbox()
    px = c.load()
    for _ in range(9):
        x, y = rnd.randrange(l, r), rnd.randrange(t + (b - t) // 4, b)
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                if abs(dx) + abs(dy) < 4 and 0 <= x + dx < N and 0 <= y + dy < N and px[x + dx, y + dy][3]:
                    px[x + dx, y + dy] = (110, 78, 45, 255) if (dx + dy) % 3 else (85, 58, 32, 255)
    return c


def flies(c, t, seed):
    out = c.copy()
    for i in range(3):
        x = 20 + (seed * 13 + i * 31 + t * 7) % (N - 40)
        y = 4 + (seed * 5 + i * 11 + t * 3) % 14
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            out.putpixel((x + dx, y + dy), (30, 30, 30, 255))
    return out


def actions(still, pose, seed):
    """The 18 actions as lists of frames, in the firmware's order (see sdmon.h)."""
    S = still
    walk = pose('walk')
    up = lambda im, d: place(im, N + PAD, 0, -d)
    walk_r = [up(S, 0), up(walk or S, 2), up(S, 0), up(walk or S, 1)] if walk else \
        [up(S, 0), up(S, 2), up(S, 0), up(S, 1)]
    sleep = pose('sleep')
    eat = pose('eat')
    happy = pose('happy')
    sad, sick, tired = pose('sad'), pose('sick'), pose('tired')
    dim = tint(S, (20, 25, 60), 0.35)
    sl = sleep or squash(dim, 4)
    acts = [
        ([S, squash(S, 1)], 420),                                                  # 0 idle
        ([f.transpose(Image.FLIP_LEFT_RIGHT) for f in walk_r], 150),               # 1 walk left
        (walk_r, 150),                                                             # 2 walk right
        ([with_icon(sl, 'z'), with_icon(sl, 'z', lift=4)], 650),                   # 3 sleep
        ([eat, squash(eat, 2)] if eat else [S, squash(S, 3)], 240),                # 4 eat: the bowl stays, the head dips
        ([place(tint(S, (255, 255, 255), 0.55), dx=0), place(S, dx=0)], 180),      # 5 hurt
        ([S, place(S, dx=3), place(S, dx=1)], 130),                                # 6 attack
        ([happy or squash(S, 0), S], 320),                                         # 7 pose
        ([up(S, 0), up(S, 8), up(S, 3)], 130),                                     # 8 hop
        ([S, squash(S, 2)], 260),                                                  # 9 nod
        ([S, squash(S, 1)], 600),                                                  # 10 breathe
        ([squash(S, 4)], 900),                                                     # 11 sit
        ([with_icon(sad or tint(S, (60, 80, 160), 0.2), 'tear'),
          with_icon(sad or tint(S, (60, 80, 160), 0.2), 'tear', lift=-3, dy=1)], 520),   # 12 sad
        ([with_icon(sick or tint(S, (90, 170, 60), 0.3), 'sweat'),
          with_icon(sick or tint(S, (90, 170, 60), 0.3), 'sweat', dx=1, lift=2)], 260),  # 13 sick
        ([with_icon(tired or squash(dim, 2), 'z'), with_icon(tired or squash(dim, 3), 'z', lift=3)], 700),  # 14 tired
        ([with_icon(S, 'apple'), with_icon(squash(S, 1), 'apple', lift=2)], 380),  # 15 hungry
        ([flies(place(dirty(S, seed), N + PAD), t, seed) for t in range(2)], 520), # 16 dirty
        ([with_icon(happy or S, 'heart', lift=2 * t, dy=-2 * (t % 2)) for t in range(3)], 200),  # 17 happy
    ]
    return acts


def tpk2(acts, own_food=False):
    frames = [f for fr, _ in acts for f in fr]
    colors = {}
    for f in frames:
        for c in f.get_flattened_data():
            if c[3]:
                colors[c[:3]] = colors.get(c[:3], 0) + 1
    if len(colors) > 255:   # a pose with many colours: fold them all into one 255-colour palette
        sheet = Image.new('RGB', (N, sum(f.height for f in frames)))
        y = 0
        for f in frames:
            sheet.paste(f.convert('RGB'), (0, y))
            y += f.height
        q = sheet.quantize(255, dither=Image.Dither.NONE).getpalette()[:255 * 3]
        pal = [tuple(q[i:i + 3]) for i in range(0, len(q), 3)]
        cache = {}

        def near(c):
            if c not in cache:
                cache[c] = min(range(len(pal)), key=lambda i: sum((pal[i][k] - c[k]) ** 2 for k in range(3)))
            return cache[c]
    else:
        pal = sorted(colors)
        idx = {c: i for i, c in enumerate(pal)}
        near = idx.__getitem__
    out = bytearray(b'TPK2') + bytes([len(acts) + (1 if own_food else 0)]) + struct.pack('<H', len(pal))
    out += struct.pack(f'<{len(pal)}H', *[((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3) for r, g, b in pal])
    for act, (fr, ms) in enumerate(acts):
        out += bytes((act, N, fr[0].height, len(fr))) + struct.pack('<H', ms) * len(fr)
        for f in fr:
            assert f.size == (N, fr[0].height), (act, f.size)
            out += bytes(near(c[:3]) if c[3] else 0xFF for c in f.get_flattened_data())
    if own_food:      # the marker (sdmon.h SPRT_MARK_OWN_FOOD): the eat frames hold their own bowl
        out += bytes((200, 1, 1, 1)) + struct.pack('<H', 1000) + bytes((0xFF,))
    return bytes(out)


# The legends redrawn as the characters they are, and the fer-de-lance (tools/gen/hd_legends.py): their
# paintings come before anything else, and never mix with the poses of the animals they were before.
REDRAWN_DIR = os.path.join(ROOT, 'build', 'hd-legends')
REDRAWN = {a['id'] for a in json.load(open(os.path.join(HERE, 'legends_hd.json'), encoding='utf-8'))}


def redrawn(num, stage, pose=None):
    """The path of a redrawn creature's still, or of one of its poses."""
    return os.path.join(REDRAWN_DIR, 'poses', f'{num:03d}_{stage}_{pose}.png') if pose else \
        os.path.join(REDRAWN_DIR, 'stills', f'{num:03d}_{stage}.png')


def build(num, stage, fauna):
    if num in REDRAWN:
        still = load(redrawn(num, stage))
        assert still, f'{num} {stage}: run tools/gen/hd_legends.py'
        pose = lambda p: load(redrawn(num, stage, p))
        return tpk2(actions(still, pose, num), own_food=pose('eat') is not None)
    still = (load(os.path.join(fauna, 'game', 'art', 'hd', 'creatures', f'{num:03d}_{stage}.png'))
             or load(os.path.join(EXTRA_STILLS, f'{num:03d}_{stage}.png')))
    if still is None:
        return None
    # the poses tools/gen/hd_poses.py painted (and copied from Fauna Pals), else Fauna Pals' chosen ones
    pose = lambda p: (load(os.path.join(ROOT, 'build', 'hd-poses', f'{num:03d}_{stage}_{p}.png'))
                      or load(os.path.join(fauna, 'game', 'art', 'hd', 'poses', f'{num:03d}_{stage}_{p}.png')))
    return tpk2(actions(still, pose, num), own_food=pose('eat') is not None)


def write_pak(path, entries):
    raw = bytearray(b'TPAK' + struct.pack('<H', len(entries)))
    for n, blob in entries:
        nb = n.encode()
        raw += struct.pack('<B', len(nb)) + nb + struct.pack('<I', len(blob))
    for _, blob in entries:
        raw += blob
    with gzip.open(path, 'wb', compresslevel=9) as f:
        f.write(raw)
    return len(raw)


def still_path(num, stage, fauna):
    """The painting a creature's sprite is made from."""
    if num in REDRAWN:
        return redrawn(num, stage)
    p = os.path.join(fauna, 'game', 'art', 'hd', 'creatures', f'{num:03d}_{stage}.png')
    return p if os.path.exists(p) else os.path.join(EXTRA_STILLS, f'{num:03d}_{stage}.png')


def hd_thumbs(fauna):
    """The field guide's little pictures (animals/thumbs.bin), made from the paintings too. Every HD pack carries
    them, so a card with only HD packs has the field guide pictures the game also picks animals by."""
    import gen_sprites
    return gen_sprites.thumbs_file([b'' if a.get('retired') else
                                    gen_sprites.painted_thumb(a, path=still_path(a['id'], 'adult', fauna))
                                    for a in gen_sprites.ANIMALS])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fauna', default=FAUNA)
    ap.add_argument('--only', help='comma-separated animal numbers: write their files, no packs')
    ap.add_argument('--repack', action='store_true', help='only make the packs again from the files already built')
    args = ap.parse_args()
    os.makedirs(OUT_SD, exist_ok=True)
    only = [int(x) for x in args.only.split(',')] if args.only else None
    nums = only or range(1, LAST + 1)
    files = {}
    if args.repack:
        files = {f: open(os.path.join(OUT_SD, f), 'rb').read() for f in os.listdir(OUT_SD) if f.endswith('.bin')}
        nums = []
    for num in nums:
        for pre, stage in STAGES:
            data = build(num, stage, args.fauna)
            if data is None:
                print(f'{num:03d} {stage}: no painting, skipped')
                continue
            name = f'{pre}{num:03d}.bin'
            with open(os.path.join(OUT_SD, name), 'wb') as f:
                f.write(data)
            files[name] = data
        print(f'{num:03d} done', end='\r', flush=True)
    print()
    if only:
        return
    os.makedirs(OUT_WEB, exist_ok=True)
    index = []
    thumbs = hd_thumbs(args.fauna)
    with open(os.path.join(OUT_SD, 'thumbs.bin'), 'wb') as f:
        f.write(thumbs)
    for region, lo, hi in REGIONS:
        ids = list(range(lo, hi + 1))
        n = -(-len(ids) // PER_PACK)
        size = -(-len(ids) // n)
        for k in range(n):
            part = ids[k * size:(k + 1) * size]
            entries = [('animals/thumbs.bin', thumbs)] + [
                ('animals/' + f'{pre}{i:03d}.bin', files[f'{pre}{i:03d}.bin'])
                for i in part for pre, _ in STAGES if f'{pre}{i:03d}.bin' in files]
            if region == 'terror' and k == 0:
                import gen_sprites
                entries += gen_sprites.scenes()      # the painted sceneries go with Terror in both looks
            import gen_sprites
            entries += gen_sprites.voices(part[0], part[-1]) + gen_sprites.habitats(part[0], part[-1])
            name = f'sprites-hd-{region}-{k + 1}.pak.gz'
            raw = write_pak(os.path.join(OUT_WEB, name), entries)
            gz = os.path.getsize(os.path.join(OUT_WEB, name))
            index.append({'region': region, 'part': k + 1, 'file': name, 'first': part[0], 'last': part[-1],
                          'animals': len(part), 'bytes': raw, 'download': gz})
            print(f'{name}: animals {part[0]}-{part[-1]}, {raw / 1048576:.1f} MB on the card, {gz / 1048576:.1f} MB download')
    with open(os.path.join(OUT_WEB, 'index.json'), 'w') as f:
        json.dump(index, f, indent=1)


if __name__ == '__main__':
    main()
