"""Writes build/voices/index.html: every creature's 3 takes to listen to, the kept one ticked.
Pick another take (or "silent") and press "Save my choices": it downloads picks.json; then
  python tools/gen/voices_page.py --apply path/to/picks.json
updates build/voices/picked.json, and gen_voices.py --pack rewrites the .snd files."""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'voices')
GEN = os.path.join(ROOT, 'tools', 'gen')


def names():
    n = {}
    for f in ('animals', 'legends', 'memes', 'horror'):
        for a in json.load(open(os.path.join(GEN, f + '.json'), encoding='utf-8')):
            n[a['id']] = a['name']
    return n


def page():
    picked = json.load(open(os.path.join(OUT, 'picked.json')))
    nm = names()
    rows = []
    for k in sorted(picked, key=int):
        n = int(k)
        cells = ''.join(
            f'<label><input type="radio" name="v{n}" value="{t}"{" checked" if picked[k]["take"] == t else ""}>'
            f'<audio controls preload="none" src="takes/{n:03d}_{t}.wav"></audio></label>' for t in range(3)
            if os.path.exists(os.path.join(OUT, 'takes', f'{n:03d}_{t}.wav')))
        cells += f'<label><input type="radio" name="v{n}" value="mute"> silent</label>'
        rows.append(f'<tr><td>#{n}</td><td><b>{html.escape(nm.get(n, ""))}</b><br><small>'
                    f'{html.escape(picked[k]["prompt"].split(",")[0])}</small></td><td>{cells}</td></tr>')
    doc = f'''<!doctype html><meta charset="utf-8"><title>Tamanimals voices</title>
<style>body{{font-family:sans-serif;background:#1d1f24;color:#eee}}td{{padding:4px 8px;border-bottom:1px solid #333}}
label{{margin-right:10px;white-space:nowrap}}audio{{height:28px;vertical-align:middle;width:190px}}
#bar{{position:sticky;top:0;background:#1d1f24;padding:8px}}button{{font-size:16px;padding:6px 14px}}</style>
<div id="bar">Listen to the 3 takes of each creature and tick the best (or "silent"). Then:
<button onclick="save()">Save my choices</button> (downloads picks.json)</div>
<table>{''.join(rows)}</table>
<script>
document.addEventListener('play', e => {{ for (const a of document.querySelectorAll('audio')) if (a !== e.target) a.pause(); }}, true);
function save() {{
  const out = {{}};
  for (const r of document.querySelectorAll('input[type=radio]:checked')) out[r.name.slice(1)] = r.value;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {{type: 'application/json'}}));
  a.download = 'picks.json'; a.click();
}}
</script>'''
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(doc)
    print(len(rows), 'creatures on the page')


def apply(path):
    picked = json.load(open(os.path.join(OUT, 'picked.json')))
    picks = json.load(open(path))
    for k, v in picks.items():
        if k in picked:
            if v == 'mute':
                picked[k]['take'] = 'mute'
            else:
                picked[k]['take'] = int(v)
    json.dump(picked, open(os.path.join(OUT, 'picked.json'), 'w'), indent=1)
    print(len(picks), 'choices applied')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--apply':
        apply(sys.argv[2])
    else:
        page()
