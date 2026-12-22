#!/usr/bin/env python3
"""Makes web/sprites-backgrounds.pak.gz: every painted background in one pack for the installer.

    python tools/gen/gen_backgrounds.py

The 12 painted sceneries the shop sells, Terror and Christmas (scnNN.bin, from hd_scenes.py) and the 36 places the creatures
live in (habNN.bin, from habitats.py), and the seven landscapes (bioN.bin, from gen_biomes.py). The region packs carry the ones they need; this one is for a
card sent before 1.10, or for somebody who wants every scenery without the Terror characters.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import gen_biomes   # noqa: E402
import gen_sprites  # noqa: E402
import habitats     # noqa: E402
import hd_fauna     # noqa: E402


def main():
    entries = gen_sprites.scenes(12)
    assert len(entries) == 12, 'build/scenes is incomplete: run hd_scenes.py'
    for h in range(len(habitats.HABITATS)):
        entries.append(('animals/hab%02d.bin' % h, open(os.path.join(habitats.OUT, 'hab%02d.bin' % h), 'rb').read()))
    entries += gen_biomes.pack_files()
    out = os.path.join(hd_fauna.ROOT, 'web', 'sprites-backgrounds.pak.gz')
    raw = hd_fauna.write_pak(out, entries)
    print(f'{out}: {len(entries)} files, {raw / 1048576:.1f} MB on the card, {os.path.getsize(out) / 1048576:.1f} MB download')


if __name__ == '__main__':
    main()
