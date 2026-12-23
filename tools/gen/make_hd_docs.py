#!/usr/bin/env python3
"""The README's pictures of the HD animals.

    python tools/gen/make_hd_docs.py

docs/sd-vs-hd.png   the same animals in the SD packs (drawn by code) and the HD packs (painted)
docs/hd-animals.gif HD animals going through their painted poses
docs/legends.gif    twelve of the legends, still and happy

Reads the drawn art from tools/gen/hdlib.py and the painted art from the Fauna Pals folder (the stills)
and build/hd-poses (the poses, from tools/gen/hd_poses.py).
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
FAUNA = os.path.normpath(os.path.join(ROOT, '..', 'FaunaPals'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import hd_fauna as hf   # noqa: E402
import hdlib            # noqa: E402
import spritelib as sl  # noqa: E402

DOCS = os.path.join(ROOT, 'docs')
STILLS = os.path.join(FAUNA, 'game', 'art', 'hd', 'creatures')
POSES = os.path.join(ROOT, 'build', 'hd-poses')
BG, PANEL, INK, GOLD, MUTE = (22, 26, 32), (242, 239, 225), (22, 26, 32), (242, 193, 78), (160, 168, 178)
FONT = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\seguibl.ttf', s)
ALL = (json.load(open(os.path.join(HERE, 'animals.json'), encoding='utf-8'))
       + json.load(open(os.path.join(HERE, 'legends.json'), encoding='utf-8')))
ACT = {a: p for a, p, _ in sl.ACTIONS}
STAGE = {'cub': 0, 'juvenile': 1, 'adult': 2}


def nice(num):
    return ALL[num - 1]['name'].title().replace('Silbon', 'Silbón').replace('Mohan', 'Mohán')


def drawn(num, age):
    """The SD art: the game's own code-drawn sprite (56 px)."""
    a = ALL[num - 1]
    g = hdlib.draw_hd(a['name'], a['arch'], ACT[0][0], stage=STAGE[age], extra=a.get('look'))
    n = hdlib.HD_SIZE
    im = Image.new('RGBA', (n, n))
    for y in range(n):
        for x in range(n):
            c = hdlib.to_rgb(g[y][x])
            if c:
                im.putpixel((x, y), c + (255,))
    return im


def painted(num, age, pose='still'):
    """The HD art (112 px): the still, or one of the painted poses."""
    p = (os.path.join(STILLS, '%03d_%s.png' % (num, age)) if pose == 'still'
         else os.path.join(POSES, '%03d_%s_%s.png' % (num, age, pose)))
    if num in hf.REDRAWN:
        p = hf.redrawn(num, age, None if pose == 'still' else pose)
    return Image.open(p).convert('RGBA')


def fit(label, width, size):
    while FONT(size).getlength(label) > width and size > 10:
        size -= 1
    return FONT(size)


def compare():
    picks = [(1, 'adult'), (4, 'cub'), (150, 'adult'), (301, 'adult'), (210, 'juvenile'), (366, 'adult')]
    S, pad, lab, top, left = 224, 14, 40, 70, 150
    w = left + len(picks) * (S + pad) + pad
    h = top + 2 * (S + pad) + lab + pad
    im = Image.new('RGB', (w, h), BG)
    d = ImageDraw.Draw(im)
    for r, (title, sub) in enumerate((('SD', 'drawn by code'), ('HD', 'painted'))):
        y = top + r * (S + pad) + S // 2
        d.text((left // 2, y - 16), title, font=FONT(44), fill=GOLD, anchor='mm')
        d.text((left // 2, y + 24), sub, font=FONT(17), fill=MUTE, anchor='mm')
    for i, (num, age) in enumerate(picks):
        x = left + i * (S + pad)
        f = fit(nice(num), S - 8, 22)
        d.text((x + S // 2, top // 2 + 6), nice(num), font=f, fill=PANEL, anchor='mm')
        for r, art in enumerate((drawn(num, age), painted(num, age))):
            y = top + r * (S + pad)
            d.rounded_rectangle((x, y, x + S, y + S), 16, fill=PANEL)
            big = art.resize((S, S), Image.NEAREST)
            im.paste(big, (x, y), big)
        d.text((x + S // 2, h - lab // 2 - pad // 2), age, font=FONT(18), fill=MUTE, anchor='mm')
    im.save(os.path.join(DOCS, 'sd-vs-hd.png'), optimize=True)
    print('docs/sd-vs-hd.png', im.size, os.path.getsize(os.path.join(DOCS, 'sd-vs-hd.png')) // 1024, 'KB')


def save_gif(path, frames, ms):
    """One palette for the whole GIF, so the colours don't flicker."""
    tall = Image.new('RGB', (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        tall.paste(f, (0, i * f.height))
    pal = tall.quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False, disposal=1)
    print(os.path.relpath(path, ROOT), frames[0].size, len(frames), 'frames', os.path.getsize(path) // 1024, 'KB')


def poses_gif():
    cells = [(1, 'adult'), (4, 'cub'), (150, 'adult'), (210, 'adult'),
             (301, 'adult'), (60, 'adult'), (146, 'juvenile'), (370, 'adult')]
    steps = [('still', 'Hello'), ('walk', 'Walk'), ('happy', 'Happy'), ('eat', 'Eat'),
             ('sad', 'Sad'), ('tired', 'Tired'), ('sick', 'Sick'), ('sleep', 'Sleep')]
    cols, S, pad, lab, top = 4, 224, 14, 36, 84
    rows = -(-len(cells) // cols)
    w, h = pad + cols * (S + pad), top + rows * (S + lab + pad) + pad
    frames = []
    for pose, word in steps:
        im = Image.new('RGB', (w, h), BG)
        d = ImageDraw.Draw(im)
        d.text((w // 2, top // 2 + 2), 'HD animals: ' + word, font=FONT(40), fill=GOLD, anchor='mm')
        for i, (num, age) in enumerate(cells):
            x, y = pad + (i % cols) * (S + pad), top + (i // cols) * (S + lab + pad)
            d.rounded_rectangle((x, y, x + S, y + S + lab), 16, fill=PANEL)
            big = painted(num, age, pose).resize((S, S), Image.NEAREST)
            im.paste(big, (x, y), big)
            d.text((x + S // 2, y + S + lab // 2 - 4), nice(num), font=fit(nice(num), S - 12, 20), fill=INK, anchor='mm')
        frames.append(im)
    save_gif(os.path.join(DOCS, 'hd-animals.gif'), frames, 900)


def legends_gif():
    ids = [329, 331, 333, 326, 332, 348, 366, 367, 369, 372, 375, 376]
    cols, S, pad, lab = 6, 168, 10, 30
    w, h = pad + cols * (S + pad), pad + -(-len(ids) // cols) * (S + lab + pad)
    frames = []
    for pose in ('still', 'happy'):
        im = Image.new('RGB', (w, h), BG)
        d = ImageDraw.Draw(im)
        for i, num in enumerate(ids):
            x, y = pad + (i % cols) * (S + pad), pad + (i // cols) * (S + lab + pad)
            d.rounded_rectangle((x, y, x + S, y + S + lab), 14, fill=PANEL)
            big = painted(num, 'adult', pose).resize((S, S), Image.NEAREST)
            im.paste(big, (x, y), big)
            d.text((x + S // 2, y + S + lab // 2 - 3), nice(num), font=fit(nice(num), S - 12, 17), fill=INK, anchor='mm')
        frames.append(im)
    save_gif(os.path.join(DOCS, 'legends.gif'), frames, 900)


if __name__ == '__main__':
    compare()
    poses_gif()
    legends_gif()
