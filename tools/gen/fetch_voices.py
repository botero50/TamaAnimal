"""Real animal voices from Wikimedia Commons, for the creatures in voice_sources.REAL.

Run it with ComfyUI's Python (it has av, torch and transformers for CLAP):
  .../ComfyUI/.venv/Scripts/python.exe tools/gen/fetch_voices.py [first last]

For each creature: searches Commons for audio of its scientific name, keeps the files under a free
licence (public domain, CC0, CC BY, CC BY-SA) and not a spoken word or a song, downloads them
(cached in build/voices/commons/), cuts the three loudest 1.6 s moments of each, shifts the pitch
for the extinct ones and the legends, and lets CLAP pick the moment that sounds most like the
creature's words (tools/gen/sounds.json) and least like music, speech or noise. The pick becomes
build/voices/takes/NNN_r.wav, and its source, author and licence go to build/voices/real.json
(for docs/voices-credits.md). Nothing is sent but the searches and downloads themselves."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import av
import numpy as np
import torch
import torchaudio.functional as AF
from transformers import ClapModel, ClapProcessor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice_sources  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'voices')
CACHE = os.path.join(OUT, 'commons')
TAKES = os.path.join(OUT, 'takes')
API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'TamanimalsVoiceTool/1.0 (hobby virtual pet; https://github.com/botero50/TamaAnimal)'}
RATE = 16000
SEG = int(1.6 * RATE)
MAX_BYTES = 12 * 1024 * 1024
FREE = re.compile(r'^(public domain|pd|cc0|cc[- ]by( |-|$)|cc[- ]by-sa)', re.I)
SKIP = re.compile(r'(^File:LL-Q|^File:[A-Z][a-z]{1,2}-|pronunc|spoken|song|music|symphon|\.mid$|anthem|'
                  r'interview|lecture|podcast|radio|wiki)', re.I)
DECOYS = ['music', 'a melody played on an instrument', 'a person speaking', 'white noise static',
          'an electronic beep', 'wind blowing', 'silence']


def api(**q):
    q.update(format='json')
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(q), headers=UA)
    for t in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(3 + t * 5)
    return {}


def candidates(name, common=None):
    """Free-licensed audio files about `name` (or its common English name when that finds nothing),
    best first. A file's title must name the animal: the search alone also returns crickets."""
    titles = []
    for q, must in ((name, name.split()[0]), (common, common)):
        if not q:
            continue
        hits = api(action='query', list='search', srnamespace=6, srlimit=30,
                   srsearch=f'"{q}" filetype:audio').get('query', {}).get('search', [])
        titles += [h['title'] for h in hits if not SKIP.search(h['title'])
                   and must.lower() in h['title'].lower() and h['title'] not in titles]
    titles = titles[:16]
    if not titles:
        return []
    info = api(action='query', prop='imageinfo', iiprop='url|size|extmetadata', titles='|'.join(titles))
    out = []
    for p in info.get('query', {}).get('pages', {}).values():
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata', {})
        lic = md.get('LicenseShortName', {}).get('value', '')
        if not ii.get('url') or ii.get('size', 0) > MAX_BYTES or not FREE.search(lic.strip()):
            continue
        artist = re.sub('<[^>]+>', '', md.get('Artist', {}).get('value', 'unknown')).strip()
        out.append({'title': p['title'], 'url': ii['url'], 'license': lic, 'artist': artist[:120],
                    'page': 'https://commons.wikimedia.org/wiki/' + urllib.parse.quote(p['title'].replace(' ', '_'))})
    order = {t: i for i, t in enumerate(titles)}
    return sorted(out, key=lambda c: order.get(c['title'], 99))[:6]


def inat(name):
    """Field recordings of `name` on iNaturalist under CC0, CC BY or CC BY-SA (its open API)."""
    q = urllib.parse.urlencode({'taxon_name': name, 'sounds': 'true', 'per_page': 8,
                                'sound_license': 'cc0,cc-by,cc-by-sa', 'order_by': 'votes'})
    req = urllib.request.Request('https://api.inaturalist.org/v1/observations?' + q, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read())
    except Exception:
        return []
    time.sleep(1.0)
    out = []
    for o in d.get('results', []):
        for s in o.get('sounds', []):
            if s.get('file_url') and s.get('license_code'):
                out.append({'title': 'File:inat-%s' % s['id'] + os.path.splitext(s['file_url'].split('?')[0])[1],
                            'url': s['file_url'], 'license': s['license_code'].upper().replace('CC-', 'CC '),
                            'artist': (s.get('attribution') or '')[:120], 'page': o.get('uri', '')})
    return out[:6]


def download(c):
    path = os.path.join(CACHE, re.sub(r'[^\w.-]', '_', c['title'][5:])[:120])
    if not os.path.exists(path):
        req = urllib.request.Request(c['url'], headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        with open(path, 'wb') as f:
            f.write(data)
        time.sleep(1.0)                      # gently
    return path


def decode(path, shift):
    """Mono 16 kHz; `shift` semitones by resampling (deeper and slower for a bigger beast)."""
    src = int(RATE * 2 ** (shift / 12.0))     # read it as if recorded at another rate
    c = av.open(path)
    rs = av.AudioResampler(format='flt', layout='mono', rate=src)
    parts = []
    for fr in c.decode(audio=0):
        for o in rs.resample(fr):
            parts.append(o.to_ndarray().reshape(-1))
        if sum(len(p) for p in parts) > src * 120:   # two minutes is plenty
            break
    c.close()
    return np.concatenate(parts).astype(np.float32) if parts else np.zeros(0, np.float32)


def moments(y, n=3):
    """The n loudest SEG-long windows (not overlapping), trimmed and faded."""
    if len(y) < RATE // 4:
        return []
    win = 160
    k = len(y) // win
    env = np.sqrt((y[:k * win].reshape(k, win) ** 2).mean(1) + 1e-12)
    w = SEG // win
    if k <= w:
        starts = [0]
    else:
        tot = np.convolve(env, np.ones(w), 'valid')
        starts = []
        for _ in range(n):
            i = int(np.argmax(tot))
            if tot[i] <= 0:
                break
            starts.append(i)
            tot[max(0, i - w):i + w] = 0
    out = []
    for s in starts:
        seg = y[s * win:s * win + SEG].copy()
        e = env[s:s + w]
        loud = np.where(e > e.max() * 0.1)[0]
        if len(loud):
            seg = seg[max(0, loud[0] - 2) * win:min(len(seg), (loud[-1] + 4) * win)]
        seg -= seg.mean()
        fi, fo = min(len(seg), 128), min(len(seg), 1280)
        seg[:fi] *= np.linspace(0, 1, fi)
        seg[-fo:] *= np.linspace(1, 0, fo)
        m = np.abs(seg).max()
        if m > 0 and len(seg) > RATE // 4:
            out.append(seg * (0.89 / m))
    return out


COMMON = {}


def main():
    import wave
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(TAKES, exist_ok=True)
    prompts = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'tools', 'gen', 'sounds.json'))).items()}
    rj = os.path.join(OUT, 'real.json')
    real = json.load(open(rj)) if os.path.exists(rj) else {}
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    lo, hi = (int(args[0]), int(args[1])) if len(args) == 2 else (1, 999)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = ClapModel.from_pretrained('laion/larger_clap_general').to(dev).eval()
    proc = ClapProcessor.from_pretrained('laion/larger_clap_general')
    for f in ('animals', 'legends'):
        for a in json.load(open(os.path.join(ROOT, 'tools', 'gen', f + '.json'), encoding='utf-8')):
            if a['id'] in voice_sources.REAL and voice_sources.REAL[a['id']][1] == 0 and a['id'] <= 325:
                COMMON[a['id']] = a['name'].lower().replace(' ii', '')
    found = {}                                # search name -> candidate files (shared by relatives)
    for n, (name, shift) in sorted(voice_sources.REAL.items()):
        if not lo <= n <= hi or str(n) in real or not prompts.get(n):
            continue
        if os.path.exists(os.path.join(OUT, 'stop')):
            break
        try:
            if name not in found:
                found[name] = candidates(name, COMMON.get(n) or voice_sources.NAMES.get(name)) + inat(name)
            segs, srcs = [], []
            for c in found[name]:
                try:
                    y = decode(download(c), shift)
                except Exception:
                    continue
                for s in moments(y):
                    segs.append(s)
                    srcs.append(c)
            if not segs:
                real[str(n)] = {'rate': 0, 'why': 'nothing free found'}
                print(f'{n:03d} {name}: nothing free found', flush=True)
                continue
            words = prompts[n].split(',')[0]
            with torch.no_grad():
                ys = [AF.resample(torch.from_numpy(s), RATE, 48000).numpy() for s in segs]
                inp = proc(text=[words] + DECOYS, audio=ys, sampling_rate=48000, return_tensors='pt',
                           padding=True).to(dev)
                pr = model(**inp).logits_per_audio.softmax(-1)[:, 0].tolist()
            i = int(np.argmax(pr))
            with wave.open(os.path.join(TAKES, f'{n:03d}_r.wav'), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes((np.clip(segs[i], -1, 1) * 32767).astype('<i2').tobytes())
            real[str(n)] = dict(srcs[i], rate=round(pr[i], 3), search=name, shift=shift)
            print(f'{n:03d} {name}: {pr[i]:.2f} from {srcs[i]["title"][5:60]} ({srcs[i]["license"]})', flush=True)
        except Exception as e:
            print(f'{n:03d} {name}: failed {e}', flush=True)
        json.dump(real, open(rj, 'w'), indent=1)


if __name__ == '__main__':
    main()
