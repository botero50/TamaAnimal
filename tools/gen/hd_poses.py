#!/usr/bin/env python3
"""Paints the poses of the HD animals with ComfyUI (FLUX Klein), for tools/gen/hd_fauna.py.

    python tools/gen/hd_poses.py --count     what is missing
    python tools/gen/hd_poses.py             paint it all; finished poses are skipped, so it can be stopped and run again
    python tools/gen/hd_poses.py --ids 1 2   only these animals

Stop: create the file build/hd-poses/stop (it stops after the picture in progress).

For each animal and age (cub, juvenile, adult) it paints walk, eat, sleep, happy, sad, sick and tired,
with the HD still as the reference, then makes it 112 px pixel art standing where the still stands.
Output: build/hd-poses/NNN_<age>_<pose>.png (112 px) and the painting in build/hd-poses/raw.
A pose Fauna Pals already painted is copied instead of painted again.

Needs ComfyUI running at http://127.0.0.1:8188 with the FLUX Klein models, and reads (never writes) the
Fauna Pals folder for the stills, the prompts and the ComfyUI workflow.
"""
import argparse
import ctypes
import json
import os
import random
import shutil
import sys
import time
import urllib.error

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
FAUNA = os.path.normpath(os.path.join(ROOT, '..', 'FaunaPals'))
sys.path.insert(0, os.path.join(FAUNA, 'tools', 'art'))
sys.dont_write_bytecode = True
import comfy      # noqa: E402  (Fauna Pals: the ComfyUI client)
import redraw     # noqa: E402  (Fauna Pals: the Klein workflow, pixelize, names)

OUT = os.path.join(ROOT, 'build', 'hd-poses')
RAW = os.path.join(OUT, 'raw')
STOP = os.path.join(OUT, 'stop')
LOG = os.path.join(OUT, 'batch.log')
STILLS = os.path.join(FAUNA, 'game', 'art', 'hd', 'creatures')
FAUNA_GAME = os.path.join(FAUNA, 'game', 'art', 'hd', 'poses')
FAUNA_BUILD = os.path.join(FAUNA, 'build', 'art', 'poses')
AGES = ('adult', 'juvenile', 'cub')     # the adult is seen most: first
POSES = ('walk', 'happy', 'eat', 'sleep', 'sad', 'sick', 'tired')
WHAT = {
    'sleep': 'curled up asleep on the ground, eyes closed, relaxed and peaceful',
    'eat': 'eating happily from a small bowl of food in front of it, head down to the bowl',
    'happy': 'jumping with joy, eyes closed in a big happy smile, front legs up',
    'walk': 'walking, in the middle of a step',
    'sick': 'feeling sick, lying down weak with a tired face and a thermometer in its mouth',
    'sad': 'sitting sadly with its head down and a small tear',
    'tired': 'sitting very tired, eyes half closed, yawning',
}
WINGED = {'bird', 'raptor', 'wader', 'parrot', 'flightless', 'penguin', 'bat'}
LEGLESS = {'snake', 'fish', 'dolphin', 'manatee', 'plesio', 'octopus'}
PROMPT = ('This picture shows a {name} in detailed, high-resolution pixel art. Draw the same {name}, with the same '
          'colours, markings, age and style, now {pose}. Facing right, full body, centered, on a plain white background. '
          'A fine pixel grid with many small pixels, a clean dark outline, soft light from the top left. Only one animal. '
          'No text, no border, no ground, no shadow.')
MIN_FREE_GB = 10


def plans():
    data = json.load(open(os.path.join(FAUNA, 'game', 'data', 'creatures.json'), encoding='utf-8'))
    items = data if isinstance(data, list) else data.get('creatures', data.values())
    return {int(c['id']): c.get('plan', '') for c in items}


def what(pose, plan):
    if pose == 'happy' and plan in WINGED:
        return 'jumping with joy, wings spread wide, eyes closed in a big happy smile, with its own feet and no arms'
    if pose == 'happy' and plan in LEGLESS:
        return 'leaping with joy, eyes closed in a big happy smile, with no legs and no arms'
    if pose == 'walk' and plan in LEGLESS:
        return 'moving forward in its own way, with no legs and no arms'
    return WHAT[pose]


def out_path(cid, age, pose):
    return os.path.join(OUT, '%03d_%s_%s.png' % (cid, age, pose))


def whole(path):
    try:
        with Image.open(path) as im:
            im.load()
        return True
    except Exception:
        return False


def from_fauna(cid, age, pose):
    """A pose Fauna Pals already has: the chosen one first, then the batch's first version."""
    for p in (os.path.join(FAUNA_GAME, '%03d_%s_%s.png' % (cid, age, pose)),
              os.path.join(FAUNA_BUILD, '%03d_%s_%s0_px.png' % (cid, age, pose))):
        if os.path.exists(p) and whole(p):
            return p
    return None


def jobs(ids):
    return [(c, a, p) for a in AGES for p in POSES for c in ids
            if os.path.exists(os.path.join(STILLS, '%03d_%s.png' % (c, a)))]


def ref(cid, age):
    """The HD still, big on white, as the model's reference."""
    still = Image.open(os.path.join(STILLS, '%03d_%s.png' % (cid, age))).convert('RGBA')
    big = Image.new('RGBA', (1024, 1024), (255, 255, 255, 255))
    big.alpha_composite(still.resize((896, 896), Image.NEAREST), (64, 64))
    path = os.path.join(OUT, 'ref', 'ref_%03d_%s.png' % (cid, age))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    big.convert('RGB').save(path)
    return path


def box(cid, age):
    """Where the still stands in its 112 px frame: the pose takes the same place, so each age keeps its size."""
    still = Image.open(os.path.join(STILLS, '%03d_%s.png' % (cid, age))).convert('RGBA')
    return still.getchannel('A').getbbox() or (2, 2, 110, 110)


def say(text):
    print(text, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + text + '\n')


def paint(job, plan):
    cid, age, pose = job
    raw = os.path.join(RAW, '%03d_%s_%s.png' % job)
    name = redraw.AGES[age] % redraw.species(cid)
    prompt = PROMPT.format(name=name, pose=what(pose, plan))
    seed = random.Random('pose-%d-%s-%s-0' % job).randint(1, 2 ** 31)    # the same seed Fauna Pals uses
    up = comfy.upload(ref(cid, age))
    part = raw.replace('.png', '.part')
    comfy.fetch(comfy.run(redraw.klein_workflow(up, prompt, seed, prefix='tamanimals/poses'))[0], part)
    os.replace(part, raw)
    tmp = out_path(*job).replace('.png', '.tmp.png')
    redraw.pixelize(raw, tmp, 112, box(cid, age))
    os.replace(tmp, out_path(*job))
    with open(os.path.join(OUT, 'poses.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'id': cid, 'age': age, 'pose': pose, 'model': redraw.KLEIN, 'seed': seed,
                            'prompt': prompt}, ensure_ascii=False) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', action='store_true')
    ap.add_argument('--ids', type=int, nargs='+')
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    all_jobs = jobs(a.ids or range(1, 386))
    # poses Fauna Pals already painted: copy them, no need to paint again
    copied = 0
    for j in all_jobs:
        if not os.path.exists(out_path(*j)):
            src = from_fauna(*j)
            if src:
                shutil.copy(src, out_path(*j))
                copied += 1
    todo = [j for j in all_jobs if not (os.path.exists(out_path(*j)) and whole(out_path(*j)))]
    print('wanted %d, copied from Fauna Pals now %d, to paint %d (about %.0f hours)'
          % (len(all_jobs), copied, len(todo), len(todo) * 18 / 3600))
    if a.count:
        return
    if os.name == 'nt':   # the PC does not go to sleep while this runs (the screen may still turn off)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    if os.path.exists(STOP):
        os.remove(STOP)
    plan = plans()
    say('start: %d to paint' % len(todo))
    failed = 0
    for n, job in enumerate(todo):
        tries = 0
        while True:
            if os.path.exists(STOP):
                say('stopped by the stop file')
                return
            if shutil.disk_usage(OUT).free < MIN_FREE_GB * 2 ** 30:
                say('stopped: less than %d GB free' % MIN_FREE_GB)
                return
            try:
                paint(job, plan.get(job[0], ''))
                say('%d/%d done %03d %s %s' % ((n + 1, len(todo)) + job))
                break
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
                say('waiting for ComfyUI (%s)' % str(e)[:80])     # closed or busy: try again for as long as it takes
                time.sleep(60)
            except Exception as e:
                tries += 1
                say('failed %03d %s %s: ' % job + str(e)[:200])
                if tries >= 2:
                    failed += 1
                    break
                time.sleep(20)
    say('finished; %d failed' % failed)


if __name__ == '__main__':
    main()
