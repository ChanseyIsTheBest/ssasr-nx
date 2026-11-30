#!/usr/bin/env python3
"""ssasr-nx (2026-11-30): the read census's report (app/src/cpu/ssasr_read_census.h has what is recorded and why).

  python tools/ssasr_read_census_report.py <folder with rc_w*.bin> [--top 25] [--md out.md]

For each window and for all windows together:
  A. the calls: a frame, and a call's inputs (words read before written), outputs (words written, the device words
     changed), Direct3D hook calls and copies entered;
  B. where the inputs and outputs are (the caller's stack, the device, the image's data, the heaps, physical memory);
  C. the Direct3D hooks the calls make (named from the hook tables in app/src/renut_engine/gpu/d3d/hooks);
  D. the determinism check: calls with the same arguments and the same input values must have the same outputs (a
     group that differs means an input the census cannot see: host code reading guest memory);
  E. frame to frame: a call matched to the previous frame's call with the same arguments (the n-th such call of the
     frame to the n-th); how often its inputs, and its outputs, are the same as that call's: the most a cache keyed
     by everything read could answer, and the most one keyed by the arguments alone could (when the outputs repeat);
  F. the inputs that change between matched calls (by address) and the outputs that change with them: what a key
     would have to hold beyond the arguments, and what a cached answer would have to recompute;
  G. the side effects outside the call's stack and the device (writes to the game's own memory a replay would have to
     make too).
"""
import argparse
import collections
import glob
import hashlib
import os
import re
import struct
import sys

HEAD = struct.Struct('<IIIIQQ4I')
CALL = struct.Struct('<8I8Q8QQ5I')
WORD1 = struct.Struct('<II4s')     # version 1
HOOK1 = struct.Struct('<II6QQ')
WORD2 = struct.Struct('<II4sI')    # version 2 (2026-11-30): each access tagged with the copy that made it
HOOK2 = struct.Struct('<IIII6QQ')
WORD, HOOK = WORD2, HOOK2          # the layout of the file being read (load sets them)
DEV = struct.Struct('<I4s4s')
CALL_MAGIC = 0x4C4C4143
DEVICE_BYTES = 0x5F00


class Call:
    __slots__ = ('window', 'root', 'frame', 'seq', 'thread', 'r1', 'device', 'flags', 'regs', 'fregs', 'r3_out',
                 'reads', 'writes', 'hooks', 'enters', 'dev', 'in_key', 'out_key', 'arg_key')


def load(path, window):
    data = open(path, 'rb').read()
    magic, version, wnum, frames, first_swap, t_ms, *roots = HEAD.unpack_from(data, 0)
    if magic != 0x43525353 or version not in (1, 2):
        sys.exit(f'{path}: not a read census file')
    global WORD, HOOK
    WORD, HOOK = (WORD1, HOOK1) if version == 1 else (WORD2, HOOK2)
    pos = HEAD.size
    calls = []
    while pos < len(data):
        v = CALL.unpack_from(data, pos)
        if v[0] != CALL_MAGIC:
            sys.exit(f'{path}: lost the record at {pos}')
        pos += CALL.size
        c = Call()
        c.window = window
        (_, c.root, c.frame, c.seq, c.thread, c.r1, c.device, c.flags) = v[:8]
        c.regs = v[8:16]
        c.fregs = v[16:24]
        c.r3_out = v[24]
        nr, nw, nh, ne, nd = v[25:30]
        rb = data[pos:pos + nr * WORD.size]; pos += len(rb)
        wb = data[pos:pos + nw * WORD.size]; pos += len(wb)
        hb = data[pos:pos + nh * HOOK.size]; pos += len(hb)
        eb = data[pos:pos + ne * 4]; pos += len(eb)
        db = data[pos:pos + nd * DEV.size]; pos += len(db)
        c.reads, c.writes, c.hooks, c.enters, c.dev = rb, wb, hb, eb, db
        # the arguments: r3-r10 (the float registers hold what earlier code left: not part of the key)
        c.arg_key = (c.root, c.regs)
        c.in_key = hashlib.blake2b(repr(c.arg_key).encode() + rb, digest_size=16).digest()
        # the hooks: each one's address and own arguments (its 'at', caller and unused registers left out)
        hooks_wo_at = repr([(h[0],) + tuple(h[2:2 + hook_args(h[0])]) for h in hooks_of(hb)]).encode()
        if WORD is WORD2:  # the writers are not outputs either
            wb_cmp = b''.join(wb[i:i + 12] for i in range(0, len(wb), WORD.size))
        else:
            wb_cmp = wb
        c.out_key = hashlib.blake2b(wb_cmp + hooks_wo_at + db + struct.pack('<Q', c.r3_out), digest_size=16).digest()
        if WORD is WORD2:  # the input key without the readers (the same values read by other code are the same inputs)
            rb_cmp = b''.join(rb[i:i + 12] for i in range(0, len(rb), WORD.size))
            c.in_key = hashlib.blake2b(repr(c.arg_key).encode() + rb_cmp, digest_size=16).digest()
        calls.append(c)
    return dict(window=wnum, frames=frames, first_swap=first_swap, t_ms=t_ms, roots=roots, calls=calls)


NAMES = {}


def hook_args(addr):
    """The argument registers a Renut hook reads (by its Direct3D name)."""
    n = NAMES.get(addr, '')
    if 'SetRenderState' in n or 'SetPixelShader' in n or 'SetVertexShader' in n:
        return 2
    if 'SetTexture' in n or 'SetSamplerState' in n or 'SetStreamSource' in n:
        return 3
    return 6


def words(blob):
    """(address, mask, value) of each word."""
    return [WORD.unpack_from(blob, i)[:3] for i in range(0, len(blob), WORD.size)]


def words_who(blob):
    """(address, mask, value, the copy that read or wrote it: 0 before version 2)."""
    if WORD is WORD1:
        return [WORD1.unpack_from(blob, i) + (0,) for i in range(0, len(blob), WORD1.size)]
    return [WORD2.unpack_from(blob, i) for i in range(0, len(blob), WORD2.size)]


def hooks_of(blob):
    """(address, at, r3-r8, f1) of each hook call, the version 1 shape."""
    if HOOK is HOOK1:
        return [HOOK1.unpack_from(blob, i) for i in range(0, len(blob), HOOK1.size)]
    out = []
    for i in range(0, len(blob), HOOK2.size):
        v = HOOK2.unpack_from(blob, i)
        out.append((v[0], v[1]) + v[4:])
    return out


def hook_callers(blob):
    if HOOK is HOOK1:
        return [0] * (len(blob) // HOOK1.size)
    return [HOOK2.unpack_from(blob, i)[2] for i in range(0, len(blob), HOOK2.size)]


def region(ea, c):
    if c.device and c.device <= ea < c.device + DEVICE_BYTES:
        return 'device'
    if c.r1 <= ea < c.r1 + 0x100000:
        return 'stack (callers)'
    if 0x82000000 <= ea < 0x83000000:
        return 'image 0x82'
    if 0x83000000 <= ea < 0x84000000:
        return 'image 0x83'
    if ea < 0x40000000:
        return 'low'
    if ea < 0x80000000:
        return 'heap 0x4-0x7'
    if ea < 0x90000000:
        return 'image/other 0x8'
    if ea < 0xA0000000:
        return 'kernel/other 0x9'
    if ea < 0xC0000000:
        return 'physical 64K 0xA-0xB'
    if ea < 0xE0000000:
        return 'physical 16M 0xC-0xD'
    return 'physical 4K 0xE-0xF'


def hook_names(root):
    names = {}
    for p in glob.glob(os.path.join(root, 'app', 'src', 'renut_engine', 'gpu', 'd3d', 'hooks', '*.cpp')):
        for line in open(p, encoding='utf-8', errors='replace'):
            m = re.match(r'\s*BANJO_RENUT_HOOK(?:_RAW|_SHARED)?\((sub_[0-9A-F]{8})(?:,\s*([^)]+))?\);?\s*(?://\s*(\S+))?', line)
            if m:
                names[int(m.group(1)[4:], 16)] = m.group(3) or m.group(2) or m.group(1)
    return names


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 0


def pct(a, b):
    return f'{100.0 * a / b:.1f} %' if b else '-'


def report(label, calls, names, top, out):
    p = out.append
    p(f'\n## {label}\n')
    if not calls:
        p('no calls\n')
        return
    frames = sorted({(c.window, c.frame) for c in calls})
    p(f'**A. Calls:** {len(calls):,} in {len(frames)} frames ({len(calls) / len(frames):.0f} a frame); overflows '
      f'{sum(c.flags & 1 for c in calls)}.')
    p(f'A call (median / largest): inputs {median(len(c.reads) // 12 for c in calls)} / {max(len(c.reads) // 12 for c in calls)} words, '
      f'outputs {median(len(c.writes) // 12 for c in calls)} / {max(len(c.writes) // 12 for c in calls)} words written, '
      f'{median(len(c.dev) // 12 for c in calls)} / {max(len(c.dev) // 12 for c in calls)} device words changed, '
      f'{median(len(c.hooks) // HOOK.size for c in calls)} / {max(len(c.hooks) // HOOK.size for c in calls)} hook calls, '
      f'{median(len(c.enters) // 4 for c in calls)} / {max(len(c.enters) // 4 for c in calls)} copies entered.\n')

    reg_in, reg_out = collections.Counter(), collections.Counter()
    for c in calls:
        for ea, mask, val in words(c.reads):
            reg_in[region(ea, c)] += 1
        for ea, mask, val in words(c.writes):
            reg_out[region(ea, c)] += 1
    p('**B. Where (words, all calls):**\n')
    p('| region | inputs | outputs |')
    p('|---|---|---|')
    for r in sorted(set(reg_in) | set(reg_out), key=lambda r: -(reg_in[r] + reg_out[r])):
        p(f'| {r} | {reg_in[r]:,} ({pct(reg_in[r], sum(reg_in.values()))}) | {reg_out[r]:,} ({pct(reg_out[r], sum(reg_out.values()))}) |')
    p('')

    hk = collections.Counter()
    for c in calls:
        for h in hooks_of(c.hooks):
            hk[h[0]] += 1
    p(f'**C. Direct3D hooks** ({sum(hk.values()):,} calls, {sum(hk.values()) / len(calls):.1f} a call):\n')
    for a, n in hk.most_common(top):
        p(f'- sub_{a:08X} {names.get(a, "")}: {n:,} ({n / len(calls):.2f} a call)')
    p('')

    groups = collections.defaultdict(set)
    for c in calls:
        groups[c.in_key].add(c.out_key)
    multi = sum(1 for k, v in groups.items() if len(v) > 1)
    repeats = sum(1 for c in calls) - len(groups)
    p(f'**D. Determinism:** {len(groups):,} distinct input sets for {len(calls):,} calls ({repeats:,} calls repeat an '
      f'earlier one exactly); {multi} input sets with more than one output '
      f'({"none: every input the outputs depend on is seen" if not multi else "an unseen input (host code reading guest memory)"}).\n')

    by_frame = collections.defaultdict(list)
    for c in calls:
        by_frame[(c.window, c.frame)].append(c)
    matched = same_in = same_out = same_hooks_dev = total = 0
    in_diff = collections.Counter()
    out_diff = collections.Counter()
    in_diff_region = collections.Counter()
    n_in_diff, n_out_diff = [], []
    pairs = []
    for (w, f) in frames:
        prev = by_frame.get((w, f - 1))
        if prev is None:
            continue
        index = collections.defaultdict(list)
        for c in prev:
            index[c.arg_key].append(c)
        seen = collections.Counter()
        for c in by_frame[(w, f)]:
            total += 1
            k = c.arg_key
            n = seen[k]
            seen[k] += 1
            if n >= len(index[k]):
                continue
            o = index[k][n]
            matched += 1
            same_in += c.in_key == o.in_key
            same_out += c.out_key == o.out_key
            pairs.append((o, c))
    p(f'**E. Frame to frame** ({total:,} calls with a previous frame): {matched:,} ({pct(matched, total)}) have a call '
      f'with the same arguments in the previous frame; of those, the same inputs {same_in:,} ({pct(same_in, matched)}), '
      f'the same outputs {same_out:,} ({pct(same_out, matched)}).')
    p(f'Of all calls: a cache keyed by every input would answer {pct(same_in, total)} from the previous frame; one '
      f'keyed by the arguments alone would be right for {pct(same_out, total)}.\n')

    sample = pairs if len(pairs) <= 4000 else pairs[::len(pairs) // 4000]
    pair_in, pair_out = [], []
    for o, c in sample:
        a = {ea: (m, v) for ea, m, v in words(o.reads)}
        b = {ea: (m, v) for ea, m, v in words(c.reads)}
        d = 0
        diff_in = set()
        for ea in a.keys() | b.keys():
            if a.get(ea) != b.get(ea):
                d += 1
                diff_in.add(ea)
                in_diff[ea] += 1
                in_diff_region[region(ea, c)] += 1
        n_in_diff.append(d)
        pair_in.append(diff_in)
        oa = {('w', ea): v for ea, m, v in words(o.writes)}
        ob = {('w', ea): v for ea, m, v in words(c.writes)}
        for i in range(0, len(o.dev), DEV.size):
            off, bef, aft = DEV.unpack_from(o.dev, i)
            oa[('dev', off)] = aft
        for i in range(0, len(c.dev), DEV.size):
            off, bef, aft = DEV.unpack_from(c.dev, i)
            ob[('dev', off)] = aft
        ha = [(h[0],) + tuple(h[2:2 + hook_args(h[0])]) for h in hooks_of(o.hooks)]
        hb = [(h[0],) + tuple(h[2:2 + hook_args(h[0])]) for h in hooks_of(c.hooks)]
        for i in range(max(len(ha), len(hb))):
            x = ha[i] if i < len(ha) else None
            y = hb[i] if i < len(hb) else None
            if x != y:
                oa[('hook', i)] = x
                ob[('hook', i)] = y
        e = 0
        diff_out = set()
        for k in oa.keys() | ob.keys():
            if oa.get(k) != ob.get(k):
                e += 1
                if k[0] == 'hook':
                    hx = (oa.get(k) or ob.get(k))
                    key = ('hook', hx[0] if hx else 0)
                else:
                    key = k
                out_diff[key] += 1
                diff_out.add(key)
        n_out_diff.append(e)
        pair_out.append(diff_out)
    if sample:
        p(f'**F. What changes between matched calls** ({len(sample):,} pairs): inputs median {median(n_in_diff)} words '
          f'(largest {max(n_in_diff)}); outputs median {median(n_out_diff)} (largest {max(n_out_diff)}).\n')
        # The words that change in nearly every pair (counters, list heads, frame numbers): a cache would have to
        # handle them apart. Set aside, how often is the rest the same?
        v_in = {ea for ea, n in in_diff.items() if n >= 0.9 * len(sample)}
        v_out = {k for k, n in out_diff.items() if n >= 0.9 * len(sample)}
        rest_in = sum(1 for s in pair_in if s <= v_in)
        rest_out = sum(1 for s in pair_out if s <= v_out)
        both = sum(1 for si, so in zip(pair_in, pair_out) if si <= v_in and so <= v_out)
        p(f'Setting aside the {len(v_in)} inputs and {len(v_out)} outputs that change in 90 % of the pairs or more: the '
          f'rest of the inputs is the same in {pct(rest_in, len(sample))} of the pairs, the rest of the outputs in '
          f'{pct(rest_out, len(sample))}, both in {pct(both, len(sample))}.\n')
        if v_in or v_out:
            c0 = sample[0][1]
            p('Set aside: inputs ' + (', '.join(f'0x{ea:08X} ({region(ea, c0)})' for ea in sorted(v_in)[:12]) or 'none') +
              '; outputs ' + (', '.join(
                  (f'device +0x{k[1]:X}' if k[0] == 'dev' else f'hook sub_{k[1]:08X}' if k[0] == 'hook'
                   else f'0x{k[1]:08X} ({region(k[1], c0)})') for k in sorted(v_out)[:12]) or 'none') + '.\n')
        p('The changing inputs by region (words a pair): ' + ', '.join(
            f'{r} {n / len(sample):.1f}' for r, n in in_diff_region.most_common()) + '.\n')
        p(f'The inputs that change most often (of {len(sample):,} pairs):\n')
        c0 = sample[0][1]
        for ea, n in in_diff.most_common(top):
            p(f'- 0x{ea:08X} ({region(ea, c0)}{", +0x%X" % (ea - c0.device) if region(ea, c0) == "device" else ""}): {n:,} ({pct(n, len(sample))})')
        p('\nThe outputs that change most often:\n')
        for k, n in out_diff.most_common(top):
            if k[0] == 'hook':
                p(f'- a hook call (sub_{k[1]:08X} {names.get(k[1], "")}): {n:,} ({pct(n, len(sample))})')
            elif k[0] == 'dev':
                p(f'- device +0x{k[1]:X}: {n:,} ({pct(n, len(sample))})')
            else:
                p(f'- 0x{k[1]:08X} ({region(k[1], c0)}): {n:,} ({pct(n, len(sample))})')
        p('')

    if WORD is WORD2:
        dev_by = collections.Counter()
        other_by = collections.Counter()
        reads_by = collections.Counter()
        hooks_by = collections.Counter()
        for c in calls:
            for ea, m, v, who in words_who(c.writes):
                (dev_by if c.device <= ea < c.device + DEVICE_BYTES else other_by)[who] += 1
            for ea, m, v, who in words_who(c.reads):
                reads_by[who] += 1
            for who in hook_callers(c.hooks):
                hooks_by[who] += 1
        p('**H. Who does what** (the innermost copy; words a call):\n')
        p('| copy | device words written | other words written | words read | hook calls |')
        p('|---|---|---|---|---|')
        for who in sorted(set(dev_by) | set(other_by) | set(reads_by) | set(hooks_by),
                          key=lambda w: -(dev_by[w] + other_by[w] + reads_by[w]))[:top]:
            p(f'| sub_{who:08X} | {dev_by[who] / len(calls):.1f} | {other_by[who] / len(calls):.1f} | '
              f'{reads_by[who] / len(calls):.1f} | {hooks_by[who] / len(calls):.2f} |')
        p('')

    side = collections.Counter()
    side_calls = collections.Counter()
    for c in calls:
        seen = set()
        for ea, m, v in words(c.writes):
            r = region(ea, c)
            if r in ('device', 'stack (callers)'):
                continue
            side[ea] += 1
            seen.add(r)
        for r in seen:
            side_calls[r] += 1
    p(f'**G. Side effects** (writes outside the callers\' stack and the device): ' + (', '.join(
        f'{r} in {pct(n, len(calls))} of the calls' for r, n in side_calls.most_common()) or 'none') + '.\n')
    for ea, n in side.most_common(top):
        p(f'- 0x{ea:08X} ({region(ea, calls[0])}): written by {n:,} calls ({pct(n, len(calls))})')
    p('')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--top', type=int, default=25)
    ap.add_argument('--md', default='')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    names = hook_names(root)
    NAMES.update(names)
    files = sorted(glob.glob(os.path.join(a.folder, 'rc_w*.bin')), key=lambda s: int(re.findall(r'(\d+)\.bin$', s)[0]))
    if not files:
        sys.exit('no rc_w*.bin in ' + a.folder)
    out = [f'# Read census: {a.folder}']
    everything = []
    for k, f in enumerate(files):
        w = load(f, k)
        everything += w['calls']
        report(f'Window {w["window"]} ({w["t_ms"] / 1000:.0f} s, {w["frames"]} frames from Swap {w["first_swap"]}, '
               f'roots {" ".join("%08X" % r for r in w["roots"] if r)})', w['calls'], names, a.top, out)
    if len(files) > 1:
        report('All windows', everything, names, a.top, out)
    text = '\n'.join(out) + '\n'
    print(text)
    if a.md:
        open(a.md, 'w', encoding='utf-8').write(text)


if __name__ == '__main__':
    main()
