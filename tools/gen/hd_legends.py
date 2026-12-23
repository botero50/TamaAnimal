#!/usr/bin/env python3
"""Repaints the legends that looked like a stand-in animal, as what the stories tell (ComfyUI, FLUX Klein).

    python tools/gen/hd_legends.py --count
    python tools/gen/hd_legends.py --only adult         first the adults, to look at them
    python tools/gen/hd_legends.py                      stills of every age, then the poses
    python tools/gen/hd_legends.py --ids 326 --redo 2   paint these stills again with another seed

The designs are words in legends_hd.json, written from the legends themselves, not from anybody's drawing.
Everything goes to build/hd-legends (stills/, poses/, raw/); finished pictures are skipped.
Stop: create build/hd-legends/stop.
"""
import argparse
import json
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import hd_poses as hp    # noqa: E402
import hd_extra as hx    # noqa: E402

comfy, redraw = hp.comfy, hp.redraw
OUT = os.path.join(hp.ROOT, 'build', 'hd-legends')
STOP = os.path.join(OUT, 'stop')
N = 112
BY_ID = {a['id']: a for a in json.load(open(os.path.join(HERE, 'legends_hd.json'), encoding='utf-8'))}
AGES = ('adult', 'juvenile', 'cub')
# where each age stands in the 112 px frame (left, top, right, bottom)
BOX = {'adult': (10, 8, 102, 108), 'juvenile': (18, 24, 94, 108), 'cub': (26, 40, 86, 108)}
POSES = {'adult': hp.POSES, 'juvenile': ('walk', 'happy', 'eat', 'sleep'), 'cub': ('walk', 'happy', 'eat', 'sleep')}
UPRIGHT = ('person', 'spirit', 'rider')
STILL = ('Cute pixel art virtual pet character, chibi proportions with a BIG head and a small compact body, big round expressive eyes with a '
         'white glint, simple rounded shapes, few details, bold clean flat colours with soft shading: {desc}. {age}. {mood}Facing right, three-quarter side view, full '
         'body, centered, on a perfectly flat solid bright magenta background (#FF00FF). Crisp visible pixels, a clean thick dark outline, soft light '
         'from the top left. No magenta on the character. Only one character, drawn once. No blood, no text, no border, no ground, no shadow.')
ANIMAL_STILL = ('Cute pixel art animal for a virtual pet game, a slightly big head and friendly eyes with a white glint, simple rounded shapes, '
                'bold clean colours with soft shading: {desc}. {age}. {mood}An animal only, no person, no human face, no costume. Facing right, '
                'side view, full body, centered, on a perfectly flat solid bright magenta background (#FF00FF). Crisp visible pixels, a clean '
                'dark outline. Only one animal, drawn once. No text, no border, no ground, no shadow.')
MOOD = 'A character of a traditional legend for a virtual pet game for children: mysterious but friendly, appealing, fully clothed. '
ANIMAL_MOOD = 'A real animal, friendly and appealing. '


def age_words(a, age):
    if a['arch'] in UPRIGHT:
        return {'adult': 'A grown-up', 'juvenile': 'A young one, about ten years old, a big head and a slim small body',
                'cub': 'A tiny chibi toddler with a very big round head and a small short body'}[age]
    return {'adult': 'Fully grown', 'juvenile': 'Half-grown, slimmer and smaller than the adult',
            'cub': 'A small round baby with a big head and big eyes'}[age]


def desc(a, age):
    return a['hd'] if age == 'adult' else a['hd_young']


def mood(a):
    return ANIMAL_MOOD if a.get('animal') else MOOD


ONE_LEG = {   # La Patasola has a single leg: the ordinary words would give her two
    'walk': 'hopping forward on her ONLY leg, a single leg in the middle of the body, hair swinging',
    'happy': 'jumping with joy on her ONLY leg, a single leg in the middle, both arms up, a big happy smile',
    'eat': 'standing on her ONLY leg, a single leg in the middle, eating happily from a small bowl held in her hands',
    'sleep': 'asleep lying down on her side, wrapped in her long hair and her dress, eyes closed, her single foot showing',
    'sad': 'standing on her ONLY leg, a single leg in the middle, head down, with a small tear',
    'sick': 'standing weakly on her ONLY leg, a single leg in the middle, a tired face and a thermometer in her mouth',
    'tired': 'standing on her ONLY leg, a single leg in the middle, eyes half closed, yawning',
}


# poses painted again because the first one lost what makes the character: these words replace the ordinary ones
AGAIN = {
    (374, 'adult', 'eat'): 'standing, exactly THREE dog heads side by side, no more, all three looking at one bowl of food in front, eating happily',
    (374, 'juvenile', 'eat'): 'standing, exactly THREE puppy heads side by side on one body, all three looking at one bowl of food in front, eating happily',
    (365, 'juvenile', 'sleep'): 'asleep lying down curled up, its single eye CLOSED, only a curved line for the shut eyelid, no pupil',
    (362, 'adult', 'sleep'): 'asleep lying down curled up, eyes closed, its two white feathered WINGS folded on its back and clearly visible',
    (336, 'adult', 'sleep'): 'asleep, a rooster sitting down on its belly like a hen on a nest, only two bird feet, wings folded, eyes closed',
    (354, 'juvenile', 'sleep'): 'asleep lying down on his side, the whole body, arms and legs visible, eyes closed, the same clothes',
    (374, 'juvenile', 'sleep'): 'asleep lying down on its belly, exactly THREE puppy heads side by side resting on the ground, all six eyes closed',
    (374, 'cub', 'sleep'): 'asleep lying down on its belly, exactly THREE puppy heads side by side resting on the ground, all six eyes closed',
    (375, 'cub', 'sleep'): 'asleep, sitting curled up, the big head with closed eyes and its FOUR small snake heads on long necks still standing on top, their eyes closed too',
    (362, 'cub', 'sleep'): 'asleep lying down curled up, eyes closed, its two white feathered WINGS folded on its back and clearly visible',
    (354, 'cub', 'sleep'): 'asleep sitting down, the whole face seen from the front, eyes closed, the same clothes',
    (342, 'juvenile', 'sleep'): 'asleep, a stone eagle chick sitting with its wings folded, its round head and short hooked beak clearly visible, eyes closed',
}


def pose_words(a, pose, age=None):
    k = a['arch']
    if (a['id'], age, pose) in AGAIN:
        return AGAIN[a['id'], age, pose]
    if a['id'] == 327:
        return ONE_LEG[pose]
    if k in ('person', 'rider'):
        return hx.PERSON_POSE[pose]
    if k == 'spirit':
        return hx.PERSON_POSE[pose].replace('walking, in the middle of a step', 'floating forward').replace('jumping', 'floating up')
    if k == 'wisp':
        return {'walk': 'bouncing forward', 'happy': 'bouncing with joy, a big happy grin',
                'sleep': 'asleep, a small low flame with closed eyes'}.get(pose, hp.WHAT[pose])
    return hp.what(pose, {'serpent': 'snake', 'fish': 'fish', 'bird': 'bird', 'bat': 'bat'}.get(k, ''))


def path(kind, n, age, pose=None):
    return os.path.join(OUT, kind, '%03d_%s%s.png' % (n, age, '_' + pose if pose else ''))


def run(up, prompt, seed, raw):
    part = raw.replace('.png', '.part')
    comfy.fetch(comfy.run(redraw.klein_workflow(up, prompt, seed, cut_out=False, prefix='tamanimals/legends'))[0], part)
    cut(part, raw)
    os.remove(part)


def cut(src, dest):
    """Takes the magenta background off (the shared ComfyUI has no background-removal model), holes included."""
    im = Image.open(src).convert('RGB')
    a = np.asarray(im).astype(int)
    rim = np.concatenate([a[:12].reshape(-1, 3), a[:, :12].reshape(-1, 3), a[:, -12:].reshape(-1, 3)])
    bg = np.median(rim, axis=0)                                  # the model's own idea of magenta
    far = np.abs(a - bg).sum(axis=2)
    if bg[0] - bg[1] < 120 or bg[2] - bg[1] < 50 or (np.abs(rim - bg).sum(axis=1) < 70).mean() < .9:
        raise RuntimeError('the background is not flat magenta: %s' % (bg,))
    clear = far < 70
    top = np.maximum(a.max(axis=2), 1)                           # a shadow on the background: the same hue, darker
    hue = np.abs((a[..., 0] - a[..., 1]) / top - (bg[0] - bg[1]) / bg.max()) + np.abs((a[..., 2] - a[..., 1]) / top - (bg[2] - bg[1]) / bg.max())
    clear |= (hue < .22) & (top > 50)
    m = Image.fromarray((clear * 255).astype('uint8')).filter(ImageFilter.MaxFilter(7))
    edge = np.asarray(m) > 0                                     # the soft rim mixed with the background goes too
    alpha = np.where(clear | (edge & (far < 230)), 0, 255).astype('uint8')
    out = im.convert('RGBA')
    out.putalpha(Image.fromarray(alpha))
    out.save(dest, 'PNG')


def edit(n, age, src, words, seed, dest):
    """Changes one thing in a painting that is almost right (a leg too many, an eye too many)."""
    im = Image.open(src).convert('RGBA')
    big = Image.new('RGBA', im.size, (255, 0, 255, 255))
    big.alpha_composite(im)
    ref = os.path.join(OUT, 'ref', 'edit_%03d_%s.png' % (n, age))
    big.convert('RGB').save(ref)
    prompt = words + (' Keep the same pixel art style, on the same '
                      'perfectly flat solid bright magenta background (#FF00FF).')
    run(comfy.upload(ref), prompt, seed, dest)
    log(n, age, 'edit', seed, prompt)


def still(n, age, redo=0):
    a = BY_ID[n]
    prompt = (ANIMAL_STILL if a.get('animal') else STILL).format(desc=desc(a, age), age=age_words(a, age), mood=mood(a))
    seed = random.Random('legend-%d-%s-%d' % (n, age, redo)).randint(1, 2 ** 31)
    raw = path('raw', n, age)
    run(None, prompt, seed, raw)
    redraw.pixelize(raw, path('stills', n, age), N, BOX[age], colors=128)
    log(n, age, 'still', seed, prompt)


def pose(n, age, p):
    a = BY_ID[n]
    prompt = hx.POSE_PROMPT.format(desc=desc(a, age), age=age_words(a, age), pose=pose_words(a, p, age)).replace('No text', 'No blood, no text').replace(
        'on a plain white background', 'on a perfectly flat solid bright magenta background (#FF00FF)')
    seed = random.Random('legend-pose-%d-%s-%s' % (n, age, p)).randint(1, 2 ** 31) + ((n, age, p) in AGAIN)
    st = Image.open(path('stills', n, age)).convert('RGBA')
    big = Image.new('RGBA', (1024, 1024), (255, 0, 255, 255))
    big.alpha_composite(st.resize((896, 896), Image.NEAREST), (64, 64))
    ref = os.path.join(OUT, 'ref', 'legend_%03d_%s.png' % (n, age))
    big.convert('RGB').save(ref)
    raw = path('raw', n, age, p)
    run(comfy.upload(ref), prompt, seed, raw)
    redraw.pixelize(raw, path('poses', n, age, p), N, st.getchannel('A').getbbox(), colors=128)
    log(n, age, p, seed, prompt)


def log(n, age, what, seed, prompt):
    with open(os.path.join(OUT, 'painted.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'id': n, 'age': age, 'what': what, 'model': redraw.KLEIN, 'seed': seed, 'prompt': prompt}) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', action='store_true')
    ap.add_argument('--ids', type=int, nargs='+')
    ap.add_argument('--only', choices=AGES)
    ap.add_argument('--stills', action='store_true', help='no poses')
    ap.add_argument('--redo', type=int, default=0, help='paint the stills again; the number changes the seed')
    a = ap.parse_args()
    for d in ('stills', 'poses', 'raw', 'ref'):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    ids = a.ids or list(BY_ID)
    ages = (a.only,) if a.only else AGES
    jobs = [(n, g, None) for g in ages for n in ids if a.redo or not hp.whole(path('stills', n, g))]
    if not (a.stills or a.only or a.redo):
        jobs += [(n, g, p) for g in ages for p in POSES[g] for n in ids if not hp.whole(path('poses', n, g, p))]
    print('to paint', len(jobs), flush=True)
    if a.count:
        return
    if os.path.exists(STOP):
        os.remove(STOP)
    failed = 0
    for i, (n, g, p) in enumerate(jobs):
        t = time.time()
        for attempt in range(3):
            if os.path.exists(STOP):
                print('stopped', flush=True)
                return
            try:
                pose(n, g, p) if p else still(n, g, a.redo)
                print('%d/%d %03d %s %s %.0fs' % (i + 1, len(jobs), n, g, p or 'still', time.time() - t), flush=True)
                break
            except Exception as e:
                print('failed %03d %s %s: %s' % (n, g, p or 'still', str(e)[:200]), flush=True)
                time.sleep(20)
        else:
            failed += 1
    print('finished; %d failed' % failed, flush=True)


if __name__ == '__main__':
    main()
