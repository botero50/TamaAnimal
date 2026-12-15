#!/usr/bin/env python3
"""Paints the HD art of the Memes (386-396) and Terror (409-435) regions with ComfyUI (FLUX Klein).

    python tools/gen/hd_extra.py --count      what is missing
    python tools/gen/hd_extra.py              paint it all; finished pictures are skipped, so it can be stopped and run again
    python tools/gen/hd_extra.py --ids 409    only these

Stop: create the file build/hd-poses/stop (it stops after the picture in progress).

The animals come from Fauna Pals' paintings; these two regions are not in Fauna Pals, so this paints
them from scratch. First one still per age (cub, juvenile, adult), guided by the region's SD sprite so
each keeps its costume and colours, then the same poses tools/gen/hd_poses.py paints (walk, happy, eat,
sleep, sad, sick, tired) with that still as the reference.

Output: build/hd-stills/NNN_<age>.png (112 px) and build/hd-poses/NNN_<age>_<pose>.png, where
tools/gen/hd_fauna.py picks them up. The paintings themselves are in build/hd-stills/raw.
Needs ComfyUI at http://127.0.0.1:8188 with the FLUX Klein models (see tools/gen/hd_poses.py).
"""
import argparse
import ctypes
import json
import os
import random
import shutil
import struct
import sys
import time
import urllib.error

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import hd_poses as hp     # noqa: E402  (the pose list, the ComfyUI client and the Klein workflow)

ROOT = hp.ROOT
comfy, redraw = hp.comfy, hp.redraw
STILLS = os.path.join(ROOT, 'build', 'hd-stills')
RAW = os.path.join(STILLS, 'raw')
SD = os.path.join(ROOT, 'build', 'sdcard', 'mons')
POSES_OUT = hp.OUT
N = 112
AGES = hp.AGES
STAGE = {'adult': 'p', 'juvenile': 'j', 'cub': 'c'}
# the adult is seen most: all its poses; the young ones get the four that show most, the rest are made from the still
POSES = {'adult': hp.POSES, 'juvenile': ('walk', 'happy', 'eat', 'sleep'), 'cub': ('walk', 'happy', 'eat', 'sleep')}

DATA = (json.load(open(os.path.join(HERE, 'memes.json'), encoding='utf-8')) +
        json.load(open(os.path.join(HERE, 'horror.json'), encoding='utf-8')))
BY_ID = {a['id']: a for a in DATA if not a.get('retired')}

COLOUR = {'k': 'black', 'w': 'white', 'y': 'cream', 'Y': 'golden', 'o': 'orange', 'O': 'dark orange', 'r': 'red',
          'R': 'dark red', 'f': 'yellow', 't': 'mint green', 'T': 'teal', 'g': 'green', 'G': 'dark green',
          'd': 'deep green', 'p': 'pink', 'P': 'magenta', 'b': 'light blue', 'B': 'blue', 'N': 'navy blue',
          'M': 'dark blue', 'c': 'brown', 'C': 'dark brown', 'l': 'lavender', 'L': 'purple', 's': 'light grey',
          'S': 'grey'}
SKIN = {'y': 'light', 'Y': 'tan', 'c': 'brown', 'C': 'dark brown', 'w': 'very pale', 's': 'pale grey', 't': 'pale green',
        'g': 'green', 'k': 'shadowy'}


def describe(a, age='adult'):
    """Words for the model. Terror characters carry their own; a meme is described from its sprite's look."""
    if age != 'adult' and a.get('hd_young'):     # grown-up words would paint a grown-up with a child next to them
        return a['hd_young']
    if a.get('hd'):
        return a['hd']
    lk = a.get('look', {})
    bits = ['a cheerful cartoon person, a character inspired by a Colombian internet meme, with %s skin' % SKIN.get(lk.get('skin', 'y'), 'light')]
    style = lk.get('style', 'short')
    bits.append('bald' if style == 'bald' else '%s %s hair' % (style, COLOUR.get(lk.get('hair', 'k'), 'black')))
    top = COLOUR.get(lk.get('col', 'w'), 'white')
    bits.append(('a %s dress' % top) if lk.get('dress') else ('a %s shirt and %s trousers' % (top, COLOUR.get(lk.get('pants', 'N'), 'blue'))))
    for k, words in (('stripes', 'stripes on the shirt'), ('vest', 'vest'), ('sash', 'beauty queen sash'), ('helmet', 'motorbike helmet'),
                     ('mask', 'face mask pulled up over the eyes')):
        if lk.get(k):
            bits.append('a %s %s' % (COLOUR.get(lk[k], ''), words))
    if lk.get('hat'):
        bits.append({'straw': 'a straw hat', 'wide': 'a wide hat'}.get(lk['hat'], 'a hat'))
    if lk.get('crown'):
        bits.append('a small crown')
    if lk.get('halo'):
        bits.append('a golden halo')
    if lk.get('glasses'):
        bits.append('glasses')
    if lk.get('tie'):
        bits.append('a %s tie' % COLOUR.get(lk['tie'], ''))
    if lk.get('stache'):
        bits.append('a moustache')
    if lk.get('bottle'):
        bits.append('a small bottle in one hand')
    if lk.get('mic'):
        bits.append('a microphone')
    if lk.get('wave'):
        bits.append('waving one arm')
    return ', '.join(bits) + '. A generic made-up face, not any real person'


def mood(a):
    """Terror is a horror pack (its owner asked for weapons and blood): creepy cartoon horror. The memes stay cheerful."""
    if a['id'] >= 409:
        return ('A creepy horror video game character, dark and menacing, cartoon horror pixel art with blood where described, '
                'in the style of a spooky retro horror game. ')
    return 'Cheerful and funny. '


def person(a):
    return a['arch'] == 'person'


def age_words(a, age):
    if a.get('hd_young'):
        return {'cub': 'a tiny chibi toddler with a very big round head and a small short body',
                'juvenile': 'about ten years old, a big head and a slim small body', 'adult': 'fully grown'}[age]
    if person(a) or a['arch'] == 'spirit':
        return {'cub': 'as a tiny chibi child version, a big round head and a small body',
                'juvenile': 'as a young teenage version, slimmer and smaller than the grown-up',
                'adult': 'fully grown'}[age]
    return {'cub': 'as a small round baby with a big head, big eyes and short legs',
            'juvenile': 'half-grown, slimmer than the adult', 'adult': 'fully grown'}[age]


STILL_PROMPT = ('A detailed, high-resolution pixel art game character: '
                '{desc}, {age}. {mood}Facing right, full body, centered, on a plain white '
                'background. A fine pixel grid with many small pixels, a clean dark outline, soft light from the top left. Only '
                'one character, drawn once. No text, no border, no ground, no shadow.')
POSE_PROMPT = ('This picture shows {desc}, {age}, in detailed, high-resolution pixel art. Draw the same character, with the '
               'same colours, costume, age and style, now {pose}. Facing right, full body, centered, on a plain white background. '
               'A fine pixel grid with many small pixels, a clean dark outline, soft light from the top left. Only one character. '
               'No text, no border, no ground, no shadow.')
PERSON_POSE = {
    'happy': 'jumping with joy, both arms up, eyes closed in a big happy smile',
    'walk': 'walking, in the middle of a step',
    'sleep': 'lying curled up asleep on the ground, eyes closed, peaceful',
    'eat': 'eating happily from a small bowl of food held in its hands',
    'sick': 'feeling sick, sitting weak with a tired face and a thermometer in its mouth',
    'sad': 'sitting sadly with its head down and a small tear',
    'tired': 'sitting very tired, eyes half closed, yawning',
}


def pose_words(a, pose):
    if person(a) or a['arch'] == 'spirit':
        w = PERSON_POSE[pose]
        if a['arch'] == 'spirit':
            w = w.replace('walking, in the middle of a step', 'floating forward').replace('jumping', 'floating up')
        return w
    plan = {'bat': 'bat', 'bird': 'bird', 'wisp': 'wisp', 'spider': 'spider'}.get(a['arch'], '')
    if plan == 'wisp':
        return {'walk': 'bouncing forward', 'happy': 'bouncing with joy, a big happy grin'}.get(pose, hp.WHAT[pose])
    return hp.what(pose, plan)


def sd_frame(num, age):
    """The idle frame of the SD sprite (build/sdcard/mons, TPK2) as an image: the reference and the footprint."""
    b = open(os.path.join(SD, '%s%03d.bin' % (STAGE[age], num)), 'rb').read()
    assert b[:4] == b'TPK2'
    npal = struct.unpack('<H', b[5:7])[0]
    pal = struct.unpack('<%dH' % npal, b[7:7 + 2 * npal])
    p = 7 + 2 * npal
    act, w, h, nf = b[p:p + 4]
    p += 4 + 2 * nf
    im = Image.new('RGBA', (w, h))
    px = im.load()
    for i in range(w * h):
        v = b[p + i]
        if v != 0xFF:
            c = pal[v]
            px[i % w, i // w] = (((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31, 255)
    return im


def footprint(num, age):
    im = sd_frame(num, age)
    l, t, r, b = im.getchannel('A').getbbox() or (2, 2, im.width - 2, im.height - 2)
    k = N / im.width
    box = [round(l * k), round(t * k), round(r * k), round(b * k)]
    # a little more room than the SD figure: the painting has finer detail and reads better a bit bigger
    w, h = box[2] - box[0], box[3] - box[1]
    grow = 1.35
    cx = (box[0] + box[2]) / 2
    nw, nh = min(N - 4, w * grow), min(box[3] - 2, h * grow)
    return (int(max(2, cx - nw / 2)), int(box[3] - nh), int(min(N - 2, cx + nw / 2)), box[3])


def sd_ref(num, age):
    im = sd_frame(num, age)
    big = Image.new('RGBA', (1024, 1024), (255, 255, 255, 255))
    s = 896 // im.width
    big.alpha_composite(im.resize((im.width * s, im.height * s), Image.BICUBIC), ((1024 - im.width * s) // 2, (1024 - im.height * s) // 2))
    path = os.path.join(STILLS, 'ref', 'sd_%03d_%s.png' % (num, age))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # blurred, as Fauna Pals does: the sprite guides the colours and the costume, and the model redraws instead of copying its big pixels
    big.convert('RGB').filter(ImageFilter.GaussianBlur(10)).save(path)
    return path


def still_path(num, age):
    return os.path.join(STILLS, '%03d_%s.png' % (num, age))


def paint_still(num, age):
    a = BY_ID[num]
    prompt = STILL_PROMPT.format(desc=describe(a, age), age=age_words(a, age), mood=mood(a))
    seed = random.Random('still-%d-%s' % (num, age)).randint(1, 2 ** 31)
    # text only: with the SD sprite as a reference, even blurred, the model copies its crude look
    raw = os.path.join(RAW, '%03d_%s.png' % (num, age))
    part = raw.replace('.png', '.part')
    comfy.fetch(comfy.run(redraw.klein_workflow(None, prompt, seed, prefix='tamanimals/stills'))[0], part)
    os.replace(part, raw)
    tmp = still_path(num, age).replace('.png', '.tmp.png')
    redraw.pixelize(raw, tmp, N, footprint(num, age))
    os.replace(tmp, still_path(num, age))
    log(num, age, 'still', seed, prompt)


def paint_pose(num, age, pose):
    a = BY_ID[num]
    prompt = mood(a) + POSE_PROMPT.format(desc=describe(a, age), age=age_words(a, age), pose=pose_words(a, pose))
    seed = random.Random('pose-%d-%s-%s-0' % (num, age, pose)).randint(1, 2 ** 31)
    big = Image.new('RGBA', (1024, 1024), (255, 255, 255, 255))
    big.alpha_composite(Image.open(still_path(num, age)).convert('RGBA').resize((896, 896), Image.NEAREST), (64, 64))
    ref = os.path.join(STILLS, 'ref', 'still_%03d_%s.png' % (num, age))
    big.convert('RGB').save(ref)
    up = comfy.upload(ref)
    raw = os.path.join(hp.RAW, '%03d_%s_%s.png' % (num, age, pose))
    part = raw.replace('.png', '.part')
    comfy.fetch(comfy.run(redraw.klein_workflow(up, prompt, seed, prefix='tamanimals/poses'))[0], part)
    os.replace(part, raw)
    out = hp.out_path(num, age, pose)
    tmp = out.replace('.png', '.tmp.png')
    box = Image.open(still_path(num, age)).getchannel('A').getbbox() or (2, 2, N - 2, N - 2)
    redraw.pixelize(raw, tmp, N, box)
    os.replace(tmp, out)
    log(num, age, pose, seed, prompt)


def log(num, age, what, seed, prompt):
    with open(os.path.join(STILLS, 'painted.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'id': num, 'age': age, 'what': what, 'model': redraw.KLEIN, 'seed': seed, 'prompt': prompt},
                           ensure_ascii=False) + '\n')


def say(text):
    print(text, flush=True)
    with open(os.path.join(STILLS, 'batch.log'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + text + '\n')


def todo(ids):
    jobs = []
    # every still first (the packs can be built from those alone), then the adults' poses, then the young ones'
    for age in AGES:
        for n in ids:
            if not hp.whole(still_path(n, age)):
                jobs.append((n, age, None))
    for age in AGES:
        for pose in POSES[age]:
            for n in ids:
                if not hp.whole(hp.out_path(n, age, pose)):
                    jobs.append((n, age, pose))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', action='store_true')
    ap.add_argument('--ids', type=int, nargs='+')
    a = ap.parse_args()
    for d in (STILLS, RAW, hp.RAW):
        os.makedirs(d, exist_ok=True)
    ids = a.ids or sorted(BY_ID)
    jobs = todo(ids)
    print('to paint %d (about %.1f hours)' % (len(jobs), len(jobs) * 18 / 3600))
    if a.count:
        return
    if os.name == 'nt':
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    if os.path.exists(hp.STOP):
        os.remove(hp.STOP)
    say('start: %d to paint' % len(jobs))
    failed = 0
    for i, (n, age, pose) in enumerate(jobs):
        tries = 0
        while True:
            if os.path.exists(hp.STOP):
                say('stopped by the stop file')
                return
            if pose and not hp.whole(still_path(n, age)):
                say('skipped %03d %s %s: no still' % (n, age, pose))
                break
            try:
                paint_still(n, age) if pose is None else paint_pose(n, age, pose)
                say('%d/%d done %03d %s %s' % (i + 1, len(jobs), n, age, pose or 'still'))
                break
            except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
                say('waiting for ComfyUI (%s)' % str(e)[:80])
                time.sleep(60)
            except Exception as e:
                tries += 1
                say('failed %03d %s %s: %s' % (n, age, pose or 'still', str(e)[:200]))
                if tries >= 2:
                    failed += 1
                    break
                time.sleep(20)
    say('finished; %d failed' % failed)


if __name__ == '__main__':
    main()
