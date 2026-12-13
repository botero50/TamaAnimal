"""Chooses each creature's final voice from what tools/gen/fetch_voices.py found (a real recording)
and what tools/gen/gen_voices.py painted (rated by rate_voices.py), into build/voices/picked.json:
  a real recording CLAP agrees with (>= 0.5)                    -> 'r'
  a real animal with none: a painted take only if CLAP is sure  -> its number (>= 0.9), else 'synth'
  a spirit, a meme, a Terror character: the best painted take   -> its number (>= 0.15), else 'synth'
'synth' keeps the synthesised call; silent animals stay silent. Then gen_voices.py --pack."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice_sources  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'voices')


def main():
    picked = json.load(open(os.path.join(OUT, 'picked.json')))
    real = json.load(open(os.path.join(OUT, 'real.json')))
    count = {}
    for k, v in picked.items():
        n = int(k)
        r = real.get(k, {})
        best = max(v.get('rates', {}).values() or [0])
        animal = n <= 325 or n in voice_sources.REAL
        if r.get('rate', 0) >= 0.5 and os.path.exists(os.path.join(OUT, 'takes', f'{n:03d}_r.wav')):
            v['take'], v['source'] = 'r', 'recording'
        elif best >= (0.9 if animal else 0.15):
            v['take'] = int(max(v['rates'].items(), key=lambda kv: kv[1])[0])
            v['source'] = 'painted'
        else:
            v['take'], v['source'] = 'synth', 'synth'
        count[v['source']] = count.get(v['source'], 0) + 1
    json.dump(picked, open(os.path.join(OUT, 'picked.json'), 'w'), indent=1)
    print(count)


if __name__ == '__main__':
    main()
