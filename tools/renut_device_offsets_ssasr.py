#!/usr/bin/env python3
"""ssasr-nx (2026-11-25, from ilomilo-nx's tools/renut_device_offsets_ilomilo.py): rewrites Renut's hard-coded Direct3D
device offsets and guest data addresses from Beautiful Katamari's (XDK 2.0.5632, the base's layout) to Sonic & SEGA
All-Stars Racing's (XDK 2.0.9328). docs/ssasr-notes.md, "The device layout", has the evidence.

The zones come from tools/device_offset_votes.py over the 305 paired hooks (out/renut_map/device_votes_kat_ssasr.txt):
ilomilo's XDK 20209 layout up to the ring words, then 4 bytes shorter from the command buffer and 8 from the swap
bookkeeping on (the same 0x5F00 device). Values that fall in no zone are reported, not rewritten.

The sites are out/renut_map/offset_sites.txt (tools/renut_offset_sites.py: literals 10944..24191 / 0x2AC0..0x5E7F in
Renut's code). Data addresses are rewritten wherever they appear in code. Lines already rewritten carry `ssasr-nx`
and are skipped.

  python tools/renut_device_offsets_ssasr.py [--dry-run]
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu')
NUM = re.compile(r'(?<![0-9A-Za-z_.])(0x[0-9A-Fa-f]+|\d+)((?:u|U)?)(?![0-9A-Za-z_.])')

ZONES = [
    (0, 10943, 0),            # the public part, the fences and flags: the same (votes all 0)
    (10944, 11811, 12),       # 10996 -> 11008, 11000 -> 11012 (as ilomilo's XDK 20209)
    (11812, 11812, 180),      # the vertex declaration 0x2E24 -> 0x2ED8 (as ilomilo's)
    (11813, 13183, 184),      # the private render state, the snapshot's tail, tiling: 11816 -> 12000 ... 13172 -> 13356
    (13184, 13351, 192),      # clear colour / Z / stencil 13184 -> 13376, 13200 / 13204, InKickOff 13216 -> 13408
    (13352, 13352, 216),      # KickOff / KickOffSegment (5 votes)
    (13360, 13360, 220),      # KickOffSegment (3 votes)
    (13428, 13447, 224),      # VerticesRingEnd 13428 -> 13652
    # From here this game's device is 4 bytes shorter than ilomilo's (no +236 step at the command buffer) and 8 from
    # 16517 on (no +240 step after the gamma ramp): KickOffSegment's CommandBuffer 13492 -> 13724, 13512 / 13516 ->
    # 13744 / 13748, 14904 -> 15136; 13500 -> 13732 (6 votes), 13572 -> 13804, 14800-14808 -> 15032-15040 (the auto
    # surfaces InitializePresentationParameters makes), the gamma ramp 14980 -> 15212, SwapCount 16536 -> 16768,
    # 16544 -> 16776, 16684 -> 16916, 21508 -> 21740 (Swap).
    (13480, 21511, 232),
    (21512, 21564, 236),      # display mode 21516 -> 21752, 21524 -> 21760 (InitializePresentationParameters)
    (21590, 21639, 240),      # 21592 -> 21832, 21596 -> 21836 (Swap)
    (21640, 22259, 1920),     # 21640 -> 23560 (Swap), 22244 / 22248 -> 24164 / 24168 (8 votes)
    (22260, 22271, 1928),     # 22260 -> 24188, BehaviorFlags 22264 -> 24192 (InitializeApiState reads 24192)
]
EXPLICIT = {
    0x5700: 0x5F00,  # kDeviceAllocSize: Direct3D_CreateDevice sub_8217FCC0 allocates 0x5F00 (li r3,24320; li r4,128)
    0x2DF8: 0x2EAC,  # draw.h's end of the unread words: ilomilo's / bangaio-nx's 0x2EAC (the declaration moved as there)
    11776: 11904,    # the delta chain's private unread end, a 64-byte chunk boundary (ilomilo's, bangaio-nx's 11904)
}
NOT_OFFSETS = {0x3FFF, 0x4000, 0x3C00, 0x2B00}  # masks, sizes, Renut's own struct split (d3d.h pad_2AA4)
SKIP_FILES = {'banjo_renut_tuning.cpp', 'banjo_renut_record.cpp', 'render/pipeline.cpp', 'render/surfaces.cpp',
              'render/textures.cpp'}
# kStateTagChunks' range (d3d_native.h:82) is rewritten by hand, its start and size together; queued.cpp:106 is text about
# N&B's and SA2's numbers.
SKIP_LINES = {('d3d/d3d_native.h', 82), ('backend/queued.cpp', 106)}

# Beautiful Katamari's guest data -> this game's (tools/d3d_data_addrs.py: the address constants of paired functions,
# by Katamari's and ilomilo's pairs; constants checked byte for byte).
DATA = {
    0x82AD93F8: 0x82660A90,  # the XDK build qword (0x0002000024704000: 2.0.9328.0; the device init sub_82188E38)
    0x82000750: 0x820005FC,  # VdGlobalDevice's import record (15 / 15 aligned uses, ilomilo's pairs)
    0x820FAEB4: 0x82000D94,  # the full viewport constant, 24 bytes (the same bytes)
    0x8315DFE0: 0x826A6B9C,  # XPhysicalAlloc's no-large-pages flag (both references)
    0x820FA9D0: 0x82002EC8,  # the format table, 128 bytes (10 / 10 votes, the same bytes)
    0x8315E830: 0x826A6BC8,  # the HiZ owner (3 / 3)
    0x82AD8E48: 0x826604D8,  # the render state table
    0x82AD9308: 0x82660998,  # the sampler state table
    # D3DCAPS9 (0x820FC1F8): GetDeviceCaps is not linked in this game (no `li r5,304` copy in Direct3D's code), and
    # no 304 bytes equal to Katamari's or ilomilo's caps are in the image: left as it is, the hook unbound.
}


def ssasr_offset(v):
    if v in EXPLICIT:
        return EXPLICIT[v]
    for lo, hi, d in ZONES:
        if lo <= v <= hi:
            return v + d
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    by_file = {}
    for line in open(os.path.join(ROOT, 'out', 'renut_map', 'offset_sites.txt'), encoding='utf-8'):
        rel, num = line.split(':', 2)[:2]
        if rel in SKIP_FILES or (rel, int(num)) in SKIP_LINES:
            continue
        by_file.setdefault(rel, set()).add(int(num))
    files = set(by_file)
    for dirpath, _, names in os.walk(GPU):
        for n in names:
            if n.endswith(('.cpp', '.h', '.inc')):
                files.add(os.path.relpath(os.path.join(dirpath, n), GPU).replace('\\', '/'))
    report, unknown = [], []
    for rel in sorted(files):
        path = os.path.join(GPU, rel)
        raw = open(path, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in raw else '\n'
        lines = raw.split(nl)
        changed = False
        for i, line in enumerate(lines):
            if 'ssasr-nx' in line:
                continue
            cut = line.find('//')
            head, tail = (line, '') if cut < 0 else (line[:cut], line[cut:])
            new_head = head
            what = []
            for old, new in DATA.items():
                for s in ('0x%08X' % old, '0x%08x' % old):
                    if s in new_head:
                        new_head = new_head.replace(s, '0x%08X' % new)
                        what.append(f'{s}->0x{new:08X}')
            if (i + 1) in by_file.get(rel, ()):
                def sub(m):
                    s, suffix = m.group(1), m.group(2)
                    hexa = s.lower().startswith('0x')
                    v = int(s, 16) if hexa else int(s)
                    in_range = (0x2AC0 <= v < 0x5E80) if hexa else (10944 <= v < 24192)
                    if not in_range or v in NOT_OFFSETS:
                        return m.group(0)
                    k = ssasr_offset(v)
                    if k is None:
                        unknown.append(f'{rel}:{i + 1}: {s} has no zone: {line.strip()[:120]}')
                        return m.group(0)
                    if k == v:
                        return m.group(0)
                    what.append(f'{s}->{("0x%X" % k) if hexa else k}')
                    return (('0x%X' % k) if hexa else str(k)) + suffix
                new_head = NUM.sub(sub, new_head)
            if new_head != head:
                if tail:
                    lines[i] = new_head + tail + ' (ssasr-nx: ' + ', '.join(what) + ')'
                else:
                    lines[i] = new_head.rstrip() + '  // ssasr-nx: ' + ', '.join(what)
                changed = True
                report.append(f'{rel}:{i + 1}: {", ".join(what)}')
        if changed and not a.dry_run:
            open(path, 'w', encoding='utf-8', newline='').write(nl.join(lines))
    out = os.path.join(ROOT, 'out', 'renut_map', 'offsets_report_ssasr.txt')
    open(out, 'w', encoding='utf-8').write('\n'.join(report + ['', '# no zone:'] + unknown) + '\n')
    print(f'{len(report)} lines rewritten{" (dry run)" if a.dry_run else ""}, {len(unknown)} literals with no zone; {out}')
    for u in unknown:
        print('  ' + u)


if __name__ == '__main__':
    main()
