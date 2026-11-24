#!/usr/bin/env python3
"""ssasr-nx (2026-11-25): every Xbox 360 shader container (magic 0x102A11xx, tools/renut_shader_dump.py's checks) in
Sonic & SEGA All-Stars Racing's data files, written as <out>/{vs,ps}_<xxh3_64>.bin (the name Renut looks shaders up by),
so the build carries every shader and no draw is skipped for a missing one (porting-guide-renderer.md section 2).

The game's archives (`.xpac`: packfile.xpac on the disc, the title update's patch1.xpac, the Metal Sonic pack's
dlc0.xpac) are a 24-byte header (big-endian words: 0, 0, the data start, the entry count, 0, 0) and 20-byte entries
{name hash, offset, size, stored size, flag}: flag 1 is a zlib stream of `stored size` bytes that inflates to `size`.
Many entries are themselves one zlib stream (Sumo's chunk files: SH01 shaders, TRAK, FORE ...), inflated here too.
Every other file of the game folder (but the audio and the movies) is scanned as it is and, when it is one zlib stream,
inflated. Containers are matched at any byte (unaligned), as katamari-nx's model scan.

  python -I tools/ssasr_file_shaders.py --game "D:/sonic & sega all star racing/game" \
      --extra "D:/sonic & sega all star racing/update" "D:/sonic & sega all star racing/dlc" \
      --out out/ssasr_file_shaders [--known out/renut_shader_dump]
Writes the containers found and prints counts per source; --known copies the new ones into that folder too.
"""
import argparse
import collections
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from renut_shader_dump import find_shader_headers  # noqa: E402

import xxhash  # noqa: E402

SKIP_EXT = {'.str', '.usm', '.abc', '.wav', '.xma'}
SKIP_DIRS = {'$systemupdate', 'avatarassetpack', 'nxeart'}


def inflate_all(data):
    """The blob itself, plus its inflation when it is a zlib stream (and that stream's own, once)."""
    out = [data]
    for _ in range(2):
        d = out[-1]
        if len(d) >= 2 and d[0] == 0x78 and d[1] in (0x01, 0x5E, 0x9C, 0xDA):
            try:
                o = zlib.decompressobj()
                u = o.decompress(d)
                out.append(u)
                continue
            except zlib.error:
                pass
        break
    return out


def xpac_entries(path):
    with open(path, 'rb') as f:
        h = struct.unpack('>6I', f.read(24))
        for _ in range(h[3]):
            yield struct.unpack('>5I', f.read(20))


def blobs(path):
    """(label, bytes) for every file inside the path (an archive's entries) or the file itself."""
    if path.lower().endswith('.xpac'):
        with open(path, 'rb') as f:
            for e in xpac_entries(path):
                h, off, size, stored, flag = e
                f.seek(off)
                d = f.read(stored if flag else size)
                if flag:
                    try:
                        d = zlib.decompress(d)
                    except zlib.error:
                        pass
                yield f'{os.path.basename(path)}#{h:08X}', d
    else:
        with open(path, 'rb') as f:
            yield os.path.basename(path), f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--extra', nargs='*', default=[])
    ap.add_argument('--out', required=True)
    ap.add_argument('--known', default='')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    seen = set(os.listdir(a.out))
    per_source = collections.Counter()
    kinds = collections.Counter()
    for root in [a.game] + a.extra:
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and 'movie' not in d.lower() and d.lower() != 'audio']
            for fn in files:
                if os.path.splitext(fn)[1].lower() in SKIP_EXT or fn.lower() in ('default.xex', 'default.xexp'):
                    continue
                path = os.path.join(dirpath, fn)
                for label, data in blobs(path):
                    for d in inflate_all(data):
                        for o in find_shader_headers(d, aligned=False):
                            virt, phys = struct.unpack_from('>II', d, o + 4)
                            blob = d[o:o + virt + phys]
                            if len(blob) != virt + phys:
                                continue
                            kind = 'vs' if struct.unpack_from('>I', d, o)[0] & 1 else 'ps'
                            name = f'{kind}_{xxhash.xxh3_64_hexdigest(blob)}.bin'
                            if name not in seen:
                                open(os.path.join(a.out, name), 'wb').write(blob)
                                seen.add(name)
                                kinds[kind] += 1
                                per_source[os.path.relpath(path, root).split(os.sep)[0] + ':' + fn] += 1
    print(f'ssasr_file_shaders: {kinds["vs"]} vertex and {kinds["ps"]} pixel shader containers new in {a.out} '
          f'({len(seen)} in all)')
    for k, v in per_source.most_common(40):
        print(f'  {v:5} {k}')
    if a.known:
        os.makedirs(a.known, exist_ok=True)
        have = set(os.listdir(a.known))
        n = 0
        for name in seen:
            if name.endswith('.bin') and name not in have:
                open(os.path.join(a.known, name), 'wb').write(open(os.path.join(a.out, name), 'rb').read())
                n += 1
        print(f'  {n} copied into {a.known}')


if __name__ == '__main__':
    main()
