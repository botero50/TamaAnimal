"""Paints every creature's voice with Stable Audio Open in the ComfyUI on this computer.

Run it with ComfyUI's own Python (it has `av` to read the FLAC the model writes):
  .../ComfyUI/.venv/Scripts/python.exe tools/gen/gen_voices.py [first last]

For each creature with a prompt in tools/gen/sounds.json it makes 3 takes, trims each to the call
(silence cut, at most MAX_S long, a short fade out), scores them and keeps the best:
  build/voices/takes/NNN_k.wav   every take, 16 kHz mono, to listen to
  build/voices/vNNN.snd          the kept one for the card: 'TVOX', u16 rate, u32 samples, mu-law bytes
  build/voices/picked.json       which take was kept and its score (edit it to pick another, then --pack)
Already made creatures are skipped, so it can be stopped and run again. `--pack` only rewrites the
.snd files from picked.json. Nothing leaves this computer."""
import json
import os
import struct
import sys
import time
import urllib.parse
import urllib.request
import wave

import av
import numpy as np

HOST = 'http://127.0.0.1:8188'
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'voices')
TAKES = os.path.join(OUT, 'takes')
RATE = 16000
MAX_S = 1.6
GEN_S = 3.0
NEG = 'music, melody, speech, talking, voice over, distorted, low quality, noise, hum, reverb tail'


def post(path, body):
    req = urllib.request.Request(HOST + path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def get(path):
    with urllib.request.urlopen(HOST + path, timeout=60) as r:
        return r.read()


def workflow(prompt, seed, n):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'stable-audio-open-1.0.safetensors'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 't5_base.safetensors', 'type': 'stable_audio'}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['2', 0]}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['2', 0]}},
        '5': {'class_type': 'ConditioningStableAudio', 'inputs': {'positive': ['3', 0], 'negative': ['4', 0],
                                                                  'seconds_start': 0.0, 'seconds_total': GEN_S}},
        '6': {'class_type': 'EmptyLatentAudio', 'inputs': {'seconds': GEN_S, 'batch_size': n}},
        '7': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'positive': ['5', 0], 'negative': ['5', 1],
                                                   'latent_image': ['6', 0], 'seed': seed, 'steps': 60, 'cfg': 6.0,
                                                   'sampler_name': 'dpmpp_3m_sde_gpu', 'scheduler': 'exponential',
                                                   'denoise': 1.0}},
        '8': {'class_type': 'VAEDecodeAudio', 'inputs': {'samples': ['7', 0], 'vae': ['1', 2]}},
        '9': {'class_type': 'SaveAudio', 'inputs': {'audio': ['8', 0], 'filename_prefix': 'tamanimals/voice'}},
    }


def run(wf, timeout=600):
    pid = post('/prompt', {'prompt': wf, 'client_id': 'tamanimals'})['prompt_id']
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = json.loads(get('/history/' + pid))
        if pid in h:
            st = h[pid].get('status', {})
            if st.get('status_str') == 'error':
                raise RuntimeError(json.dumps(st.get('messages', []))[:1500])
            out = []
            for node in h[pid].get('outputs', {}).values():
                out += node.get('audio', [])
            if out:
                return out
        time.sleep(1.0)
    raise TimeoutError('ComfyUI took too long')


def decode(item):
    q = urllib.parse.urlencode({'filename': item['filename'], 'subfolder': item.get('subfolder', ''),
                                'type': item.get('type', 'output')})
    path = os.path.join(OUT, '_tmp.flac')
    with open(path, 'wb') as f:
        f.write(get('/view?' + q))
    c = av.open(path)
    rs = av.AudioResampler(format='flt', layout='mono', rate=RATE)
    parts = []
    for fr in c.decode(audio=0):
        for o in rs.resample(fr):
            parts.append(o.to_ndarray().reshape(-1))
    for o in rs.resample(None):
        parts.append(o.to_ndarray().reshape(-1))
    c.close()
    return np.concatenate(parts).astype(np.float32)


def trim(x):
    """The call itself: from the first loud moment, at most MAX_S, quiet tail cut, faded out."""
    win = 160                                    # 10 ms
    n = len(x) // win
    if n == 0:
        return x[:0]
    env = np.sqrt((x[:n * win].reshape(n, win) ** 2).mean(1) + 1e-12)
    peak = env.max()
    loud = np.where(env > peak * 0.1)[0]         # -20 dB from the loudest moment
    if len(loud) == 0:
        return x[:0]
    a = max(0, loud[0] - 2) * win
    b = min(len(x), (loud[-1] + 4) * win, a + int(MAX_S * RATE))
    y = x[a:b].copy()
    y -= y.mean()
    fi = min(len(y), int(0.008 * RATE))
    y[:fi] *= np.linspace(0, 1, fi)
    fo = min(len(y), int(0.08 * RATE))
    y[-fo:] *= np.linspace(1, 0, fo)
    m = np.abs(y).max()
    return y * (0.89 / m) if m > 0 else y


def score(y):
    """Prefers a clear call of 0.4-1.6 s: active, not a flat hiss, not a wall of sound."""
    if len(y) < int(0.25 * RATE):
        return -1.0
    dur = len(y) / RATE
    win = 160
    n = len(y) // win
    env = np.sqrt((y[:n * win].reshape(n, win) ** 2).mean(1) + 1e-12)
    active = (env > env.max() * 0.15).mean()
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y)))) + 1e-9
    flat = np.exp(np.log(spec).mean()) / spec.mean()            # 1 = white noise, near 0 = tonal
    dyn = env.max() / (np.median(env) + 1e-6)                    # some shape over time
    s = 1.0
    s -= abs(dur - 1.0) * 0.4
    s += min(active, 0.8) * 0.6
    s -= flat * 0.8
    s += min(dyn, 8) * 0.03
    return float(s)


def wav(path, y):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())


def read_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768


def mulaw(y):
    mu = 255.0
    c = np.sign(y) * np.log1p(mu * np.abs(np.clip(y, -1, 1))) / np.log1p(mu)
    return ((c + 1) / 2 * 255 + 0.5).astype(np.uint8)


def snd(num, y):
    b = mulaw(y)
    with open(os.path.join(OUT, f'v{num:03d}.snd'), 'wb') as f:
        f.write(b'TVOX' + struct.pack('<HI', RATE, len(b)) + b.tobytes())


def mute(prompts):
    """The creatures that make no sound get an empty voice: the game then plays the heart chime
    instead of the old synthesised call."""
    for n, p in prompts.items():
        if p is None:
            snd(n, np.zeros(0, np.float32))


def main():
    os.makedirs(TAKES, exist_ok=True)
    prompts = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'tools', 'gen', 'sounds.json'))).items()}
    pj = os.path.join(OUT, 'picked.json')
    picked = json.load(open(pj)) if os.path.exists(pj) else {}
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    lo, hi = (int(args[0]), int(args[1])) if len(args) == 2 else (1, max(prompts))
    if '--pack' in sys.argv:
        for k, v in picked.items():
            if v['take'] == 'synth':          # no take sounded like it: keep the synthesised call. A file
                with open(os.path.join(OUT, f'v{int(k):03d}.snd'), 'wb') as f:   # at rate 0 says so, and
                    f.write(b'TVOX' + struct.pack('<HI', 0, 0))                  # replaces an older voice
                continue
            if v['take'] == 'mute':
                snd(int(k), np.zeros(0, np.float32))
            else:
                snd(int(k), read_wav(os.path.join(TAKES, f'{int(k):03d}_{v["take"]}.wav')))
        mute(prompts)
        print(len(picked), 'packed')
        return
    mute(prompts)
    if '--redo' in sys.argv:
        # the takes CLAP found weak (tools/gen/rate_voices.py): 3 more, worded as a plain sound effect
        weak = json.load(open(os.path.join(OUT, 'weak.json')))
        base = int(sys.argv[sys.argv.index('--redo') + 1]) if len(sys.argv) > sys.argv.index('--redo') + 1 else 3
        for i, k in enumerate(sorted(weak, key=int)):
            n = int(k)
            if os.path.exists(os.path.join(OUT, 'stop')):
                break
            if os.path.exists(os.path.join(TAKES, f'{n:03d}_{base}.wav')):
                continue
            words = prompts[n].split(',')[0]
            try:
                text = (words + ' sound effect, isolated, realistic') if base == 3 else \
                    ('The sound of ' + words + ', recorded up close, nothing else')   # a second wording
                items = run(workflow(text, 9100 + n * 17 + base, 3))
                for j, it in enumerate(items):
                    wav(os.path.join(TAKES, f'{n:03d}_{base + j}.wav'), trim(decode(it)))
                print(f'{n:03d} redone [{i + 1}/{len(weak)}]', flush=True)
            except Exception as e:
                print(f'{n:03d} failed: {e}', flush=True)
        return
    todo = [n for n in range(lo, hi + 1) if prompts.get(n) and str(n) not in picked]
    t0 = time.time()
    for i, n in enumerate(todo):
        if os.path.exists(os.path.join(OUT, 'stop')):
            print('stopped')
            break
        try:
            items = run(workflow(prompts[n], 7000 + n * 13, 3))
            best, bs = 0, -9
            for k, it in enumerate(items):
                y = trim(decode(it))
                wav(os.path.join(TAKES, f'{n:03d}_{k}.wav'), y)
                s = score(y)
                if s > bs:
                    best, bs = k, s
            picked[str(n)] = {'take': best, 'score': round(bs, 3), 'prompt': prompts[n]}
            snd(n, read_wav(os.path.join(TAKES, f'{n:03d}_{best}.wav')))
            json.dump(picked, open(pj, 'w'), indent=1)
            el = time.time() - t0
            print(f'{n:03d} take {best} score {bs:.2f}  [{i + 1}/{len(todo)}, {el / (i + 1):.1f} s each]', flush=True)
        except Exception as e:                                   # one bad call does not stop the batch
            print(f'{n:03d} failed: {e}', flush=True)


if __name__ == '__main__':
    main()
