"""Paints again the voices of the characters still left on the synthesised call, with a new wording
and without "speech" in the negative prompt (it was fighting every laugh and every argument).
Run it with ComfyUI's Python, ComfyUI running:
  .../ComfyUI/.venv/Scripts/python.exe tools/gen/fix_voices.py
(env FIRST=26 ONLY=408 paints one again into takes 26..31)
Six takes each go to build/voices/takes/NNN_20..25.wav; CLAP picks one, picked.json and vNNN.snd
are updated. Nothing leaves this computer."""
import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_voices as gv  # noqa: E402
import rate_voices as rv  # noqa: E402

PROMPTS = {
    403: 'a woman laughing out loud, joyful giggles',
    408: 'a man and a woman yelling at each other angrily',   # took FIRST=26: the first wording failed
    409: 'a little girl giggling, creepy child laughter',
    411: 'a deep evil villain laughing, muahaha',
    415: 'a horse neighing loudly in the dark',
    429: 'a child laughing creepily, eerie kid laughter',
    431: 'a man laughing sinisterly, evil chuckle',
    383: 'a red deer stag bellowing loudly',
    333: 'a crocodile hissing and growling deep',
    360: 'a giant snake hissing loudly',
    366: 'a big ape roaring and howling in the woods',
}
FIRST = int(os.environ.get('FIRST', 20))
ONLY = os.environ.get('ONLY')
gv.NEG = 'music, melody, distorted, low quality, static noise, hum, reverb tail'


def main():
    pj = os.path.join(gv.OUT, 'picked.json')
    picked = json.load(open(pj))
    todo = {n: t for n, t in PROMPTS.items() if not ONLY or str(n) in ONLY.split(',')}
    for n, text in todo.items():
        if not os.path.exists(os.path.join(gv.TAKES, f'{n:03d}_{FIRST}.wav')):
            for half in (0, 1):
                items = gv.run(gv.workflow(text + ', sound effect, clean, no music', 5300 + n * 7 + half, 3))
                for j, it in enumerate(items):
                    gv.wav(os.path.join(gv.TAKES, f'{n:03d}_{FIRST + half * 3 + j}.wav'), gv.trim(gv.decode(it)))
            print(f'{n:03d} painted', flush=True)
    free()
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = rv.ClapModel.from_pretrained(rv.MODEL).to(dev).eval()
    proc = rv.ClapProcessor.from_pretrained(rv.MODEL)
    with torch.no_grad():
        for n, text in todo.items():
            ks = list(range(FIRST, FIRST + 6))
            ys = [rv.load(os.path.join(gv.TAKES, f'{n:03d}_{k}.wav')) for k in ks]
            ys = [y if len(y) >= 4800 else np.zeros(4800, np.float32) for y in ys]
            inp = proc(text=[text.split(',')[0]] + rv.DECOYS, audio=ys, sampling_rate=48000,
                       return_tensors='pt', padding=True).to(dev)
            pr = model(**inp).logits_per_audio.softmax(-1)[:, 0].tolist()
            k, r = max(zip(ks, pr), key=lambda kr: kr[1])
            v = picked[str(n)]
            print(f'{n:03d} best take {k} rate {r:.2f} (was {v["take"]})', flush=True)
            if r >= 0.3:
                v.update(take=k, rate=round(r, 3), prompt=text, by='clap', source='painted')
                gv.snd(n, gv.read_wav(os.path.join(gv.TAKES, f'{n:03d}_{k}.wav')))
    json.dump(picked, open(pj, 'w'), indent=1)


def free():
    """Frees the GPU for CLAP (ComfyUI keeps Stable Audio loaded otherwise)."""
    try:
        gv.post('/free', {'unload_models': True, 'free_memory': True})
    except Exception:
        pass


if __name__ == '__main__':
    main()
