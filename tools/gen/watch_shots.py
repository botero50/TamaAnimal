#!/usr/bin/env python3
"""Screenshots of the 2.06 watch layout: the whole 410x502 glass, bands included.

    python tools/gen/watch_shots.py [out_dir]     # default: build/watch-shots

Builds tools/emu/screens.cpp with -DTP_LAYOUT_206 (the emulator's watch layout) and writes one PNG
per screen. Needs g++ and the SD sprites in build/sdcard/mons, the same as make_docs.py.
"""
import concurrent.futures as cf
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_docs as md  # noqa: E402

W, H = 410, 502


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(md.ROOT, 'build', 'watch-shots')
    build = os.path.join(md.ROOT, 'build', 'docs206')
    os.makedirs(build, exist_ok=True)
    flags = ['-std=c++17', '-O1', '-w', '-DTP_LAYOUT_206', '-I' + md.EMU, '-I' + md.ROOT,
             '-DSPRITE_DIR="' + os.path.join(md.ROOT, 'build', 'sdcard', 'mons').replace(chr(92), '/') + '"']
    with open(os.path.join(md.EMU, 'sketch.cpp'), 'w', encoding='utf-8', newline='\n') as f:
        subprocess.check_call([sys.executable, 'genproto.py', os.path.join(md.ROOT, 'Tamanimals.ino')], cwd=md.EMU, stdout=subprocess.DEVNULL)
        f.write('#include "proto.h"\n' + open(os.path.join(md.ROOT, 'Tamanimals.ino'), encoding='utf-8').read())
    srcs = [os.path.join(md.ROOT, c + '.cpp') for c in md.CORE] + \
           [os.path.join(md.EMU, x) for x in ('sketch.cpp', 'host_impl.cpp', 'font.cpp', 'clock.cpp', 'screens.cpp')]

    def obj(s):
        o = os.path.join(build, os.path.basename(s) + '.o')
        subprocess.check_call(['g++', *flags, '-c', s, '-o', o])
        return o
    with cf.ThreadPoolExecutor() as ex:
        objs = list(ex.map(obj, srcs))
    exe = os.path.join(build, 'screens206.exe')
    subprocess.check_call(['g++', *flags, '-Wl,--stack,16777216', '-o', exe, *objs])
    raws = os.path.join(build, 'raw')
    os.makedirs(raws, exist_ok=True)
    subprocess.check_call([exe, raws], cwd=build, stdout=subprocess.DEVNULL)

    os.makedirs(out, exist_ok=True)
    n = 0
    for p in sorted(glob.glob(os.path.join(raws, '*.raw'))):
        b = open(p, 'rb').read()
        rgba = bytearray(W * H * 4)
        for i in range(W * H):
            c = b[2 * i] | (b[2 * i + 1] << 8)
            rgba[4 * i:4 * i + 4] = bytes(((((c >> 11) & 31) << 3), (((c >> 5) & 63) << 2), ((c & 31) << 3), 255))
        md.png(os.path.join(out, os.path.splitext(os.path.basename(p))[0] + '.png'), W, H, rgba)
        n += 1
    print(n, 'watch screens in', out)


if __name__ == '__main__':
    main()
