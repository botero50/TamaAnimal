"""Listens to every voice take with CLAP (laion/larger_clap_general, an audio-text model run on this
computer) and keeps, for each creature, the take that sounds most like its prompt and least like
music, speech or noise. Run it with ComfyUI's Python (it has torch and transformers):
  .../ComfyUI/.venv/Scripts/python.exe tools/gen/rate_voices.py [--ear 6=0,12=2]

--ear: takes picked by ear; they are kept.
Writes the choice and its rating into build/voices/picked.json and the ones that sound like nothing
of the kind into build/voices/weak.json (to paint again with gen_voices.py --redo)."""
import json
import os
import sys
import wave

import numpy as np
import torch
import torchaudio.functional as AF
from transformers import ClapModel, ClapProcessor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'voices')
TAKES = os.path.join(OUT, 'takes')
MODEL = 'laion/larger_clap_general'
# what a failed take sounds like. Not speech: the memes laugh and the monkeys chatter, and CLAP
# hears both as a person, so a speech decoy scored every good laugh as nothing.
DECOYS = ['music', 'a melody played on an instrument', 'white noise static', 'an electronic beep', 'silence']


def load(path):
    with wave.open(path) as w:
        y = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
    return AF.resample(torch.from_numpy(y), 16000, 48000).numpy()


def short(prompt):
    return prompt.split(',')[0]


def main():
    # --ear 6=0,12=2: takes picked by ear, kept as they are
    ear = {}
    if '--ear' in sys.argv:
        for kv in sys.argv[sys.argv.index('--ear') + 1].split(','):
            k, v = kv.split('=')
            ear[k] = int(v)
    keep = set(ear)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = ClapModel.from_pretrained(MODEL).to(dev).eval()
    proc = ClapProcessor.from_pretrained(MODEL)
    pj = os.path.join(OUT, 'picked.json')
    picked = json.load(open(pj))
    weak = {}
    with torch.no_grad():
        for k in sorted(picked, key=int):
            v = picked[k]
            n = int(k)
            files = sorted(f for f in os.listdir(TAKES) if f.startswith(f'{n:03d}_') and f.endswith('.wav') and f[4:-4].isdigit())   # the painted takes (NNN_r.wav is a recording)
            if not files:
                continue
            ys = [load(os.path.join(TAKES, f)) for f in files]
            ys = [y if len(y) >= 4800 else np.zeros(4800, np.float32) for y in ys]
            # the whole model at once (audio and text together): the separate get_*_features calls
            # of transformers 5 return unprojected embeddings that rate everything near zero
            inp = proc(text=[short(v['prompt'])] + DECOYS, audio=ys, sampling_rate=48000,
                       return_tensors='pt', padding=True).to(dev)
            pr = model(**inp).logits_per_audio.softmax(-1)[:, 0].tolist()
            rates = {int(f[4:-4]): round(r, 3) for f, r in zip(files, pr)}
            best = max(rates.items(), key=lambda kv: kv[1])
            v['rates'] = rates
            if k in keep:
                v['take'], v['by'] = ear[k], 'ear'
            else:
                v['take'], v['rate'] = best
                v['by'] = 'clap'
            if k not in keep and best[1] < 0.4:
                weak[k] = v['prompt']
            print(f'{n:03d} take {v["take"]} rate {best[1]:.2f} {short(v["prompt"])}', flush=True)
    json.dump(picked, open(pj, 'w'), indent=1)
    json.dump(weak, open(os.path.join(OUT, 'weak.json'), 'w'), indent=1)
    print(len(weak), 'weak')


if __name__ == '__main__':
    main()
