#!/usr/bin/env python3
"""ssasr-nx (2026-11-25): where the web installer finds Sonic & SEGA All-Stars Racing's shaders in the player's game
files (the installer's release/manifest.json "shaders" entry; renut_nx_ultimate_installer's tools/make_release.py
--records, lib/sources.js). katamari-nx's tools/katamari_shader_files.py is the model.

Every shader of the build (out/renut_shader_dump) is classed by where its container is:
  image   default.xex's image with Title Update #2's patch applied (out/renut_image.bin, as the runtime loads it)
  records the disc's own files: the entries of Resource/*.xpac (20-byte entries; flag 1: a zlib stream) and the other
          files, each decoded as `raw`, `zlib` (one zlib stream) or `zlib2` (a zlib stream holding another: an xpac
          entry stored with zlib that is itself Sumo's zlib-compressed chunk file); the fewest bytes to read that hold
          them all are chosen (greedy, by stored bytes), with each container's place in the decoded bytes and SHA-256
  update  only in the title update's patch1.xpac
  dlc     only in the DLC packages' archives
  runtime in none of the game's files: compiled by the game at run time through D3DX and captured by the PC runs
The last three are the ones the release NRO must carry itself (written as "nro_shaders"). The output holds numbers and
hashes only, no game data.

  python tools/ssasr_shader_records.py --game "D:/sonic & sega all star racing/game" \
      --update "D:/sonic & sega all star racing/update" --dlc "D:/sonic & sega all star racing/dlc" \
      --image out/renut_image.bin --wanted out/renut_shader_dump --out out/ssasr_shader_records.json
"""
import argparse
import collections
import hashlib
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from renut_shader_dump import find_shader_headers  # noqa: E402

import xxhash  # noqa: E402

SKIP_EXT = {'.str', '.usm', '.abc', '.wav', '.xma', '.xex', '.xexp'}
SKIP_DIRS = {'$systemupdate', '$titleupdate', 'avatarassetpack', 'nxeart'}


def is_zlib(d):
    return len(d) >= 2 and d[0] == 0x78 and d[1] in (0x01, 0x5E, 0x9C, 0xDA)


def inflate(d):
    try:
        return zlib.decompressobj().decompress(d)
    except zlib.error:
        return None


def containers(data):
    """(name, at, length, sha256) of every container in the bytes (any alignment)."""
    out = []
    for o in find_shader_headers(data, aligned=False):
        virt, phys = struct.unpack_from('>II', data, o + 4)
        blob = data[o:o + virt + phys]
        if len(blob) != virt + phys:
            continue
        kind = 'vs' if struct.unpack_from('>I', data, o)[0] & 1 else 'ps'
        out.append((f'{kind}_{xxhash.xxh3_64_hexdigest(blob)}', o, len(blob), hashlib.sha256(blob).hexdigest()))
    return out


def candidates(path, rel):
    """(record, decoded bytes) for every readable unit of the file: an xpac's entries, or the file itself."""
    if path.lower().endswith('.xpac'):
        with open(path, 'rb') as f:
            h = struct.unpack('>6I', f.read(24))
            entries = [struct.unpack('>5I', f.read(20)) for _ in range(h[3])]
            for _, off, size, stored, flag in entries:
                f.seek(off)
                raw = f.read(stored if flag else size)
                codec, data = 'raw', raw
                if flag:
                    data = inflate(raw)
                    if data is None:
                        continue
                    codec = 'zlib'
                if is_zlib(data):
                    inner = inflate(data)
                    if inner is not None:
                        codec, data = ('zlib2' if codec == 'zlib' else 'zlib'), inner
                yield {'file': rel, 'offset': off, 'stored': len(raw), 'size': len(data), 'codec': codec}, data
    else:
        with open(path, 'rb') as f:
            raw = f.read()
        data, codec = raw, 'raw'
        if is_zlib(raw):
            inner = inflate(raw)
            if inner is not None:
                data, codec = inner, 'zlib'
        yield {'file': rel, 'offset': 0, 'stored': len(raw), 'size': len(data), 'codec': codec}, data


def walk(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and 'movie' not in d.lower() and d.lower() != 'audio']
        for fn in sorted(files):
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            path = os.path.join(dirpath, fn)
            yield path, os.path.relpath(path, root).replace(os.sep, '/')


def names_in(root):
    found = set()
    for path, rel in walk(root):
        for _, data in candidates(path, rel):
            found.update(c[0] for c in containers(data))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game', required=True)
    ap.add_argument('--update', default='')
    ap.add_argument('--dlc', default='')
    ap.add_argument('--image', required=True)
    ap.add_argument('--wanted', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    wanted = {n[:-4].lower() for n in os.listdir(a.wanted) if n.endswith('.bin')}
    image = open(a.image, 'rb').read()
    in_image = {}
    for name, at, length, sha in containers(image):
        if name in wanted:
            in_image[name] = sha
    rest = wanted - set(in_image)
    print(f'{len(wanted)} shaders: {len(in_image)} in the patched image, {len(rest)} to find in the files')

    found = []  # (record, [(name, at, length, sha)])
    for path, rel in walk(a.game):
        for rec, data in candidates(path, rel):
            here = [c for c in containers(data) if c[0] in rest]
            if here:
                found.append((rec, here))
    in_game = {c[0] for _, cs in found for c in cs}
    missing = set(rest)
    chosen = []
    while missing:
        best = None
        for rec, cs in found:
            gain = len({c[0] for c in cs} & missing)
            if gain and (best is None or gain / max(rec['stored'], 1) > best[0]):
                best = (gain / max(rec['stored'], 1), rec, cs)
        if best is None:
            break
        _, rec, cs = best
        take = {}
        for c in cs:
            if c[0] in missing and c[0] not in take:
                take[c[0]] = c
        missing -= set(take)
        r = dict(rec)
        r['containers'] = [{'at': c[1], 'length': c[2], 'sha256': c[3]} for c in take.values()]
        chosen.append(r)
    chosen.sort(key=lambda r: (r['file'], r['offset']))

    in_update = names_in(a.update) & missing if a.update else set()
    # The DLC's: records too, of the file inside the LIVE package (each DLC folder is one package's files, as
    # tools/stfs_extract.py wrote them: `dlc0.xpac` at its root), marked "source": "dlc" with the package's folder
    # name; the page reads them from the packages the player gives (lib/stfs.js) and needs them only then.
    dlc_records = []
    in_dlc = set()
    if a.dlc:
        want = missing - in_update
        for pack in sorted(os.listdir(a.dlc)):
            root = os.path.join(a.dlc, pack)
            if not os.path.isdir(root):
                continue
            found_d = []
            for path, rel in walk(root):
                for rec, data in candidates(path, rel):
                    here = [c for c in containers(data) if c[0] in want]
                    if here:
                        found_d.append((rec, here))
            left = set(c[0] for _, cs in found_d for c in cs)
            in_dlc |= left
            while left:
                best = max(found_d, key=lambda rc: len({c[0] for c in rc[1]} & left) / max(rc[0]['stored'], 1))
                take = {}
                for c in best[1]:
                    if c[0] in left and c[0] not in take:
                        take[c[0]] = c
                if not take:
                    break
                left -= set(take)
                r = dict(best[0], source='dlc', package=pack)
                r['containers'] = [{'at': c[1], 'length': c[2], 'sha256': c[3]} for c in take.values()]
                dlc_records.append(r)
    runtime = missing - in_update - in_dlc
    out = {'image_sha256': sorted(set(in_image.values())), 'records': chosen + dlc_records,
           'nro_shaders': {'update': sorted(in_update), 'runtime': sorted(runtime)}}
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1)
    codecs = collections.Counter(r['codec'] for r in chosen)
    print(f'{len(in_game)} in the disc\'s files: {len(chosen)} records ({dict(codecs)}), '
          f'{sum(r["stored"] for r in chosen) / 1e6:.1f} MB to read, {sum(r["size"] for r in chosen) / 1e6:.1f} MB '
          f'decoded')
    print(f'{len(in_dlc)} only in the DLC: {len(dlc_records)} records of the packages\' files '
          f'({sum(r["stored"] for r in dlc_records) / 1e6:.1f} MB to read)')
    print(f'the NRO must carry {len(in_update) + len(runtime)}: {len(in_update)} only in the update, '
          f'{len(runtime)} made at run time -> {a.out}')


if __name__ == '__main__':
    main()
