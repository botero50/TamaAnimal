#!/usr/bin/env python3
"""Rebuilds everything the web installer serves: firmware parts, manifest and sprite packs.

Works on Windows, macOS and Linux. Needs arduino-cli with the esp32 core and these libraries:
GFX Library for Arduino, SensorLib, XPowersLib.

    python tools/build_web.py                 # firmware for both boards + manifests + checks
    python tools/build_web.py --sprites       # ...and redraw the sprite packs too
    python tools/build_web.py --libs206 DIR   # where Waveshare's Arduino_DriveBus library is

Two boards: the round 1.75 (web/firmware, manifest.json) and the 2.06 watch (web/firmware/206,
manifest-206.json, built with -DTP_BOARD_206 and 32 MB of flash). The watch's FT3168 touch chip needs
Waveshare's Arduino_DriveBus library, from the board's example package. Put it in your Arduino
libraries folder, or pass its parent folder with --libs206 (or the TAMA_LIBS206 variable). Without
it the watch firmware is left as it is and only the round board is rebuilt.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FQBN = 'esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB'
# the watch: 32 MB of flash, the SAME partition scheme, so the save sits at the same offsets on both boards
FQBN_206 = 'esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=32M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB'
# Only the compiler flags: build.extra_flags already carries the board's USB settings, and replacing it
# drops them (the serial port's TX timeout and the QSPI bus then fail to build).
FLAGS_206 = ['--build-property', 'compiler.cpp.extra_flags=-DTP_BOARD_206',
             '--build-property', 'compiler.c.extra_flags=-DTP_BOARD_206']
SKETCH = 'Tamanimals'


def boot_app0():
    roots = [os.path.expanduser('~/Library/Arduino15'), os.path.expanduser('~/.arduino15'), os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Arduino15')]
    for r in roots:
        hits = glob.glob(os.path.join(r, 'packages', 'esp32', 'hardware', 'esp32', '*', 'tools', 'partitions', 'boot_app0.bin'))
        if hits:
            return sorted(hits)[-1]
    raise SystemExit('boot_app0.bin not found: is the esp32 core installed?')


def drivebus_dir():
    """The folder that holds Arduino_DriveBus, or None."""
    args = sys.argv
    cands = []
    if '--libs206' in args and args.index('--libs206') + 1 < len(args):
        cands.append(args[args.index('--libs206') + 1])
    if os.environ.get('TAMA_LIBS206'):
        cands.append(os.environ['TAMA_LIBS206'])
    for c in cands:
        if os.path.isdir(os.path.join(c, 'Arduino_DriveBus')):
            return c
    try:   # already in the Arduino libraries folder: nothing extra to pass
        user = subprocess.run(['arduino-cli', 'config', 'get', 'directories.user'], capture_output=True, text=True).stdout.strip()
        if user and os.path.isdir(os.path.join(user, 'libraries', 'Arduino_DriveBus')):
            return ''
    except OSError:
        pass
    return None


def compile_board(sk, fqbn, out, extra):
    os.makedirs(out, exist_ok=True)
    subprocess.check_call(['arduino-cli', 'compile', '--fqbn', fqbn, '--output-dir', out] + extra + [sk])


def copy_parts(out, fw):
    # FOUR PARTS, each at its own offset, never one image from 0. A merged image pads the
    # gaps with 0xFF and would write straight over the NVS partition at 0x9000: the save.
    os.makedirs(fw, exist_ok=True)
    shutil.copy(os.path.join(out, SKETCH + '.ino.bootloader.bin'), os.path.join(fw, 'bootloader.bin'))
    shutil.copy(os.path.join(out, SKETCH + '.ino.partitions.bin'), os.path.join(fw, 'partitions.bin'))
    shutil.copy(os.path.join(out, SKETCH + '.ino.bin'), os.path.join(fw, 'app.bin'))
    ba = os.path.join(out, 'boot_app0.bin')
    shutil.copy(ba if os.path.exists(ba) else boot_app0(), os.path.join(fw, 'boot_app0.bin'))


def write_manifest(name, title, version, dex, sub):
    # new_install_prompt_erase must stay TRUE, whatever the name suggests. In esp-web-tools'
    # no-Improv path FALSE means "do not ask, just erase the whole chip", save included. TRUE
    # shows an "Erase device" box that starts unchecked, and leaving it unchecked keeps the save.
    d = 'firmware/' + sub
    manifest = {
        'name': title, 'version': version, 'dex_count': dex, 'new_install_prompt_erase': True,
        'builds': [{'chipFamily': 'ESP32-S3', 'parts': [
            {'path': d + 'bootloader.bin', 'offset': 0},
            {'path': d + 'partitions.bin', 'offset': 0x8000},
            {'path': d + 'boot_app0.bin', 'offset': 0xE000},
            {'path': d + 'app.bin', 'offset': 0x10000},
        ]}],
    }
    with open(os.path.join('web', name), 'w', newline='\n') as f:
        json.dump(manifest, f, indent=2)
        f.write('\n')


def main():
    os.chdir(ROOT)
    if '--sprites' in sys.argv:
        subprocess.check_call([sys.executable, 'tools/gen/gen_sprites.py'])
    # arduino-cli wants the folder named after the .ino, whatever the clone is called
    tmp = tempfile.mkdtemp()
    sk = os.path.join(tmp, SKETCH)
    os.makedirs(sk)
    for pat in ('*.ino', '*.cpp', '*.h'):
        for f in glob.glob(pat):
            shutil.copy(f, sk)
    version = re.search(r'#define FW_VERSION "([^"]+)"', open(SKETCH + '.ino', encoding='utf-8').read()).group(1)
    dex = int(re.search(r'#define DEX_COUNT (\d+)', open('dex.h', encoding='utf-8').read()).group(1))

    print('Compiling for the round 1.75...')
    out = os.path.join(ROOT, 'build', 'firmware')
    compile_board(sk, FQBN, out, [])
    copy_parts(out, os.path.join('web', 'firmware'))
    write_manifest('manifest.json', 'Tamanimals', version, dex, '')

    libs = drivebus_dir()
    if libs is None:
        print('Arduino_DriveBus not found: the 2.06 watch firmware is left as it is (see --libs206)')
    else:
        print('Compiling for the 2.06 watch...')
        out = os.path.join(ROOT, 'build', 'firmware-206')
        compile_board(sk, FQBN_206, out, FLAGS_206 + (['--libraries', libs] if libs else []))
        copy_parts(out, os.path.join('web', 'firmware', '206'))
        write_manifest('manifest-206.json', 'Tamanimals (2.06 watch)', version, dex, '206/')
    shutil.rmtree(tmp, ignore_errors=True)

    print('Checking the installer cannot erase a save...')
    subprocess.check_call([sys.executable, 'tools/check_installer.py'])
    print('OK: web/ is ready, firmware', version, 'with', dex, 'animals')


if __name__ == '__main__':
    main()
