#!/usr/bin/env python3
"""ssasr-nx (2026-11-26, the user: "give every function 0.9ms or over a hand written native ... do not give up"): the
hand-written native of the game's reverb, sub_8237BE40, made from its machine copy's text (the guide's method,
docs/hand-and-machine-optimising-guide.md 3.2: "SASRT's natives were made by small generator scripts from the copy's
text ... so everything outside the change is the copy by construction").

    python tools/ssasr_reverb_native.py           # writes app/generated/hot/ssasr_reverb.h (game code: not committed)
    python tools/ssasr_reverb_native.py --check   # 1 when the header is not what the copy gives now
    python tools/ssasr_reverb_native.py --report  # the analysis: fields, slots, buffers, index bounds

The reverb (6.45 ms a game frame on the console's audio thread, rc7's race; 62 % of that thread) runs a network of
delay lines over a block of samples: stereo in (8 bytes a sample), six channels out (24 bytes a sample). Each delay
line is a float buffer with a power-of-two mask and, after it, its fields: write and read indices, tap delays, gains,
the last outputs. Its loop (1,116 instructions a sample, at loc_8237C3CC) reloads every index, gain and last output
from the object at every sample, and the 61 pointers it keeps on the stack (the compiler ran out of registers), and
marks a store card at every store: in the copy about 300 loads, 160 stores and 92 card marks a sample around 63 buffer
loads and 41 buffer and output stores.

The change, and only it: a second loop beside the copy's, in which every field and stack slot that no buffer access can
reach is a C++ local: loaded once when the loop starts, stored once (noted for the guard, its card marked) when it
ends. Every other statement is the copy's own, in its order: the float operations with the copy's macros, every buffer
access, the input and output accesses, the registers. So the values are the copy's bit for bit.

Proved here, from the copy's text (the script stops otherwise):
  - every address the loop reaches through a fixed register is a fixed offset of the object (r31) or of the frame;
    the stack slots' contents at the loop head are the same constants at every iteration (a fixpoint over the loop);
  - every buffer access is base + (index << 2) with the base a fixed offset of the object and the index either masked
    (& mask) or a field the loop only ever stores masked ((x + 1) & mask) or never stores (INVARIANT below);
  - so each buffer access stays inside [base, base + mask + 4): a field in such a range stays a memory access, every
    other field is local; no index field is in any buffer's range.
Checked when the loop starts (otherwise the copy's loop runs, unchanged): each index field within its mask (or its
INVARIANT bound), the input [in, in + 8n) and the output [out, out + 24n) clear of the object's fields and the frame's
slots, no range wrapping or crossing a view of physical memory, the object's span clear of the frame.

Not the copy's: another thread changing a gain or a delay in the middle of a block (the copy would take it at the next
sample; the native at the next block). The game sets them from its main thread between blocks.
"""
import argparse
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY = os.path.join(ROOT, 'app', 'generated', 'hot', 'n_8237BE40.h')
OUT = os.path.join(ROOT, 'app', 'generated', 'hot', 'ssasr_reverb.h')  # generated (the copy's game code: not committed)
FN = 'sub_8237BE40'
LOOP = 'loc_8237C3CC'
CALLS = ['sub_82377080', 'sub_823769D8']
# The streams the loop walks: the frame's word that holds each pointer, the bytes a sample, the argument it came in.
STREAMS = {'in': (88, 8, 'r6'), 'in2': (796, 8, 'r4'), 'out': (804, 24, 'r5')}
# Indices the loop never stores, with the bound the start checks (index < bound): the two-word state pairs the
# filters read through a selector field (x = state[sel]); filled from --report's "invariant index" lines.
# All ten: x = z[sel] with z the two words right before sel (a one- or two-sample delay of a filter's state), so
# sel < 2; the two words stay memory accesses.
INVARIANT = {q: 2 for q in (0x15738, 0x1574C, 0x15768, 0x1979C, 0x1A7E0, 0x1A7F4, 0x1A810, 0x1E844, 0x298D8,
                            0x34970)}

TOP = ('top',)


def body_lines(text):
    lines = text.split('\n')
    # the definition (a hand native's copy is [[gnu::noinline, gnu::cold]]: the native runs instead)
    head = re.compile(r'(\[\[[\w:, ]+\]\] )?static void f_' + FN +
                      r'\(PPCContext& __restrict ctx, uint8_t\* base, \[\[maybe_unused\]\] S& s\) \{$')
    i = next(k for k, l in enumerate(lines) if head.match(l))
    j = next(k for k in range(i + 1, len(lines)) if lines[k] == '}')
    # only a call of its own native (none in the body); a callee's native line is the callee's call
    return [l for l in lines[i + 1:j] if '::banjo::hand::n_8237BE40::' not in l]


def add(v, k):
    if (v[0] in ('obj', 'frame', 'const') or v[0] in STREAMS) and v[1] is not None:
        return (v[0], v[1] + k)
    if v[0] == 'expr':
        return ('expr', ('add', v[1], k))
    return TOP


def merge(a, b):
    return a if a == b else TOP


class State:
    def __init__(self, env=None, mem=None):
        self.env = dict(env or {})
        self.mem = dict(mem or {})

    def copy(self):
        return State(self.env, self.mem)

    def merged(self, other):
        if other is None:
            return self.copy()
        st = State()
        for k in set(self.env) | set(other.env):
            st.env[k] = merge(self.env.get(k, TOP), other.env.get(k, TOP))
        for k in set(self.mem) | set(other.mem):
            st.mem[k] = merge(self.mem.get(k, TOP), other.mem.get(k, TOP))
        return st

    def __eq__(self, other):
        return isinstance(other, State) and self.env == other.env and self.mem == other.mem


R = r'(\w+)\.(?:u64|s64|u32)'


def val(st, reg):
    return st.env.get(reg, TOP)


def addr_of(st, reg, d):
    return add(val(st, reg), d)


def ev(st, rhs):
    m = re.fullmatch(R + r' \+ (-?\d+)', rhs)
    if m:
        return add(val(st, m.group(1)), int(m.group(2)))
    m = re.fullmatch(r'(-?\d+)', rhs)
    if m:
        return ('const', int(m.group(1)))
    m = re.fullmatch(R, rhs)
    if m:
        return val(st, m.group(1))
    if rhs == 'ea':
        return st.env.get('ea', TOP)
    m = re.fullmatch(r'REX_LOAD_D_(U32|U64)\((\w+)\.u32, (-?\d+)\)', rhs)
    if m:
        a = addr_of(st, m.group(2), int(m.group(3)))
        w = 4 if m.group(1) == 'U32' else 8
        if a[0] == 'frame':
            return st.mem.get((a[1], w), TOP)
        if a[0] == 'obj':
            return ('expr', ('ld', a[1]))
        return TOP
    m = re.fullmatch(r'\(\(uint32_t\)\((\w+)\.u32 << (\d+)\)\)', rhs)
    if m:
        v = val(st, m.group(1))
        return ('expr', ('shl', v, int(m.group(2))))
    m = re.fullmatch(r'\(\(uint32_t\)\((\w+)\.u32 << (\d+)\) & (0x[0-9A-F]+)u\)', rhs)
    if m:
        v = val(st, m.group(1))
        return ('expr', ('shlm', v, int(m.group(2)), int(m.group(3), 16)))
    m = re.fullmatch(r'(\w+)\.u32 & (0x[0-9A-F]+)', rhs)
    if m:
        return ('expr', ('and', val(st, m.group(1)), int(m.group(2), 16)))
    m = re.fullmatch(r'(\w+)\.u64 - (\w+)\.u64', rhs)
    if m:
        return ('expr', ('sub', val(st, m.group(1)), val(st, m.group(2))))
    return TOP


LABEL = re.compile(r'(loc_\w+):$')
IFGOTO = re.compile(r'if \((.*)\) goto (loc_\w+);$')
GOTO = re.compile(r'goto (loc_\w+);$')
ASSIGN = re.compile(r'(\w+)\.(u64|s64|u32|f64|f32) = (.+);$')
EA = re.compile(r'ea = (-?\d+) \+ (\w+)\.u32;$')
STORE_D = re.compile(r'BANJO_HOT_STORE_D_(U32|U64)(_C)?\((\w+)\.u32, (-?\d+), (\w+)\.(u32|u64)\);$')
STORE_X = re.compile(r'BANJO_HOT_STORE_U32(_C)?\((\w+)\.u32 \+ (\w+)\.u32, (\w+)\.u32\);$')
STORE_EA = re.compile(r'BANJO_HOT_STORE_U32_C\(ea, (\w+)\.u32\);$')
LOAD_D = re.compile(r'REX_LOAD_D_(U32|U64|F32)\((\w+)\.u32, (-?\d+)\)')
LOAD_X = re.compile(r'REX_LOAD_(U32|F32)\((\w+)\.u32 \+ (\w+)\.u32\)')
LOAD_EA = re.compile(r'REX_LOAD_(U32|F32)\(ea\)')
CARD = re.compile(r'REX_CARD\(\(u32\)\((\w+)\.u32\) \+ \(u32\)\((-?\d+)\)\);$')


def step(st, line):
    """One statement's effect on the tracked values (registers that hold fixed addresses, the frame's words)."""
    m = re.fullmatch(r'REX_LOOP_(?:LOCAL\(\w+, |IN\()(\w+), (\w+)\);', line)
    if m:
        st.env[m.group(1)] = val(st, m.group(2))
        return
    m = re.fullmatch(r'REX_LOOP_OUT\((\w+), (\w+)\);', line)
    if m:
        st.env[m.group(2)] = val(st, m.group(1))
        return
    if line.startswith('PPCRegister l_') or line.startswith('PPCRegister ') or line.startswith('PPCXERRegister') or \
            line.startswith('PPCCRRegister') or line.startswith('uint32_t ea'):
        m = re.match(r'PPCRegister (\w+) = ctx\.(\w+);', line)
        if m:
            st.env[m.group(1)] = val(st, 'ctx.' + m.group(2))
        else:
            m = re.match(r'\w+ (\w+)\{\};', line)
            if m:
                st.env[m.group(1)] = TOP
        return
    if line.startswith('{ ctx.') and 'f_sub_' in line:
        for reg in re.findall(r'(\w+) = ctx\.\w+;', line):
            st.env[reg] = TOP
        return
    m = EA.fullmatch(line)
    if m:
        st.env['ea'] = add(val(st, m.group(2)), int(m.group(1)))
        return
    m = STORE_D.fullmatch(line)
    if m:
        a = addr_of(st, m.group(3), int(m.group(4)))
        w = 4 if m.group(1) == 'U32' else 8
        if a[0] == 'frame':
            for k in list(st.mem):
                if k[0] < a[1] + w and a[1] < k[0] + k[1]:
                    del st.mem[k]
            st.mem[(a[1], w)] = val(st, m.group(5))
        return
    m = re.fullmatch(r'REX_CHAIN_STORE\(BANJO_HOT_STORE_U32\(ea, (\w+)\.u32\)\);', line)
    if m:
        a = st.env.get('ea', TOP)
        if a[0] == 'frame':
            st.mem[(a[1], 4)] = val(st, m.group(1))
        return
    m = ASSIGN.fullmatch(line)
    if m:
        st.env[m.group(1)] = ev(st, m.group(3)) if m.group(2) in ('u64', 's64', 'u32') else TOP
        return
    m = re.fullmatch(r'(temp|fb\d+)\.u32 = (.+);', line)
    if m:
        st.env[m.group(1)] = TOP
        return


def interpret(lines, loop_head, loop_end):
    """Forward over the statements, merging at labels, until the labels' states stop changing. Returns the state
    before each statement of the final pass."""
    at = {}
    before = [None] * len(lines)
    for _ in range(8):
        st = State({'ctx.r3': ('obj', 0), 'ctx.r1': ('frame', 768)})
        for name, (_, _, reg) in STREAMS.items():
            st.env['ctx.' + reg] = (name, 0)
        new_at = {}
        live = True
        for i, raw in enumerate(lines):
            line = raw.strip()
            m = LABEL.fullmatch(line)
            if m:
                lab = m.group(1)
                # forward jumps from this pass; the loop's back edge from the pass before
                incoming = at.get(lab) if lab == LOOP else new_at.get(lab)
                if live:
                    st = st.merged(incoming)
                elif incoming is not None:
                    st = incoming.copy()
                else:
                    sys.exit(f'ssasr_reverb_native: label {lab} reached by no jump the script follows')
                if lab == LOOP:
                    # the input and output pointers, per iteration: relative to the iteration's own
                    for name, (slot, _, _) in STREAMS.items():
                        st.mem[(slot, 4)] = (name, 0)
                live = True
                before[i] = st.copy()
                continue
            before[i] = st.copy() if live else None
            if not live:
                continue
            m = IFGOTO.fullmatch(line) or (re.fullmatch(r'if \(ctr\.u32 != 0\) goto (loc_\w+);', line) and None)
            if line.startswith('if (') and ' goto ' in line:
                lab = line.rsplit('goto ', 1)[1].rstrip(';')
                new_at[lab] = st.copy() if lab not in new_at else new_at[lab].merged(st)
                continue
            m = GOTO.fullmatch(line)
            if m:
                lab = m.group(1)
                new_at[lab] = st.copy() if lab not in new_at else new_at[lab].merged(st)
                live = False
                continue
            if line.startswith('{ ctx.') and 'return;' in line and 'f_sub_' not in line:
                live = False
                continue
            step(st, line)
        if new_at == at:
            return before, at
        at = new_at
    sys.exit('ssasr_reverb_native: no fixpoint')


def bound_of(e, field_max):
    """The largest byte offset an index expression gives (the access is base + it)."""
    if e[0] == 'expr':
        e = e[1]
    if e[0] == 'shlm':
        return e[3], None
    if e[0] == 'shl' and e[2] == 2:
        inner = e[1][1] if e[1][0] == 'expr' else e[1]
        if inner[0] == 'and':  # an index masked in this iteration, then scaled
            return 4 * inner[2], None
        if inner[0] == 'ld':
            q = inner[1]
            mx = field_max(q)
            return (None if mx is None else 4 * mx), q
    sys.exit(f'ssasr_reverb_native: an index this script cannot bound: {e}')


def analyse(lines):
    head = next(i for i, l in enumerate(lines) if l.strip() == f'{LOOP}:')
    end = next(i for i in range(head, len(lines)) if lines[i].strip() == f'if (ctr.u32 != 0) goto {LOOP};')
    before, at = interpret(lines, head, end)
    st_end = before[end]
    for name, (slot, stride, _) in STREAMS.items():
        if st_end.mem.get((slot, 4)) != (name, stride):
            sys.exit(f'ssasr_reverb_native: {name} does not advance by {stride}: {st_end.mem.get((slot, 4))}')
    acc = []  # (line, kind, info)
    field_stores = {}  # obj offset -> [stored values]
    for i in range(head, end + 1):
        line = lines[i].strip()
        st = before[i]
        if st is None:
            continue
        m = STORE_D.fullmatch(line)
        if m:
            a = addr_of(st, m.group(3), int(m.group(4)))
            w = 4 if m.group(1) == 'U32' else 8
            if a[0] == 'obj':
                if w != 4:
                    sys.exit(f'line {i}: an 8-byte field store')
                field_stores.setdefault(a[1], []).append(val(st, m.group(5)))
                acc.append((i, 'field_st', a[1], w))
            elif a[0] == 'frame':
                acc.append((i, 'slot_st', a[1], w))
            elif a[0] in STREAMS:
                acc.append((i, a[0] + '_st', a[1], w))
            else:
                sys.exit(f'line {i}: a store to an unknown address: {line}')
            continue
        m = STORE_X.fullmatch(line)
        if m:
            acc.append((i, 'dyn_st', (val(st, m.group(2)), val(st, m.group(3))), 4))
            continue
        m = STORE_EA.fullmatch(line)
        if m:
            a = st.env.get('ea', TOP)
            if a[0] not in STREAMS:
                sys.exit(f'line {i}: an ea store to {a}')
            acc.append((i, a[0] + '_st', a[1], 4))
            continue
        if 'BANJO_HOT_STORE' in line or 'REX_STORE' in line:
            sys.exit(f'line {i}: a store this script does not know: {line}')
        m = CARD.fullmatch(line)
        if m:
            a = addr_of(st, m.group(1), int(m.group(2)))
            if a[0] != 'obj':
                sys.exit(f'line {i}: a card of {a}')
            acc.append((i, 'card', a[1], 0))
            continue
        for m in LOAD_D.finditer(line):
            a = addr_of(st, m.group(2), int(m.group(3)))
            w = 8 if m.group(1) == 'U64' else 4
            if a[0] in ('obj', 'frame') or a[0] in STREAMS:
                kind = {'obj': 'field', 'frame': 'slot'}.get(a[0], a[0])
                acc.append((i, kind + '_ld', a[1], w))
            else:
                sys.exit(f'line {i}: a load from an unknown address: {line}')
        for m in LOAD_X.finditer(line):
            acc.append((i, 'dyn_ld', (val(st, m.group(2)), val(st, m.group(3))), 4))
        for m in LOAD_EA.finditer(line):
            a = st.env.get('ea', TOP)
            if a[0] not in STREAMS:
                sys.exit(f'line {i}: an ea load from {a}')
            acc.append((i, a[0] + '_ld', a[1], 4))

    def field_max(q):
        vals = field_stores.get(q)
        if not vals:
            if q not in INVARIANT:
                print(f'invariant index O[0x{q:X}]: never stored in the loop; give it a bound in INVARIANT')
                return None
            return INVARIANT[q] - 1
        mx = 0
        for v in vals:
            e = v[1] if v[0] == 'expr' else v
            if e[0] != 'and':
                sys.exit(f'ssasr_reverb_native: index O[0x{q:X}] stored unmasked: {v}')
            mx = max(mx, e[2])
        return mx

    regions = []  # (base, end) object offsets of the buffers
    index_checks = {}  # field -> largest value
    dyn = []
    for (i, kind, info, w) in acc:
        if kind not in ('dyn_ld', 'dyn_st'):
            continue
        a, b = info
        if a[0] == 'obj' and b[0] != 'obj':
            base_off, idx = a[1], b
        elif b[0] == 'obj' and a[0] != 'obj':
            base_off, idx = b[1], a
        else:
            sys.exit(f'line {i}: a buffer access without one fixed base: {info}')
        mx, q = bound_of(idx, field_max)
        if mx is None or (q is not None and field_max(q) is None):
            continue
        if q is not None:
            index_checks[q] = field_max(q)
        regions.append((base_off, base_off + mx + 4))
        dyn.append((i, kind, base_off, mx, q))
    if any(q is not None and field_max(q) is None for (_, _, _, _, q) in dyn):
        sys.exit('ssasr_reverb_native: fill INVARIANT')

    def in_region(off, w=4):
        return any(off < e and lo < off + w for (lo, e) in regions)

    fields = sorted({info for (_, kind, info, _) in acc if kind in ('field_ld', 'field_st')})
    local_fields = [f for f in fields if not in_region(f)]
    mem_fields = [f for f in fields if in_region(f)]
    for q in index_checks:
        if in_region(q):
            sys.exit(f'ssasr_reverb_native: index field O[0x{q:X}] inside a buffer')
    slots = sorted({(info, w) for (_, kind, info, w) in acc if kind in ('slot_ld', 'slot_st')})
    for a in slots:
        for b in slots:
            if a != b and a[0] < b[0] + b[1] and b[0] < a[0] + a[1]:
                sys.exit(f'ssasr_reverb_native: slots {a} and {b} overlap')
    written_fields = sorted({info for (_, kind, info, _) in acc if kind == 'field_st'} & set(local_fields))
    written_slots = sorted({(info, w) for (_, kind, info, w) in acc if kind == 'slot_st'})
    io = [(kind, info, w) for (_, kind, info, w) in acc if kind.rsplit('_', 1)[0] in STREAMS]
    for kind, off, w in io:
        stride = STREAMS[kind.rsplit('_', 1)[0]][1]
        if off is None or off < 0 or off + w > stride:
            sys.exit(f'ssasr_reverb_native: an {kind} access at {off} outside the sample\'s {stride} bytes')
    lo = min([f for f in fields] + [r[0] for r in regions])
    hi = max([f + 4 for f in fields] + [r[1] for r in regions])
    slo = min(s[0] for s in slots)
    shi = max(s[0] + s[1] for s in slots)
    # the register that holds the object and the frame at the loop head
    st_head = before[head]
    obj_reg = next(r for r in ('r31',) if st_head.env.get(r) == ('obj', 0))
    frame_reg = next(r for r in ('ll_r1',) if st_head.env.get(r) == ('frame', 0))
    return dict(head=head, end=end, acc=acc, before=before, local_fields=local_fields, mem_fields=mem_fields,
                written_fields=written_fields, slots=slots, written_slots=written_slots, regions=sorted(set(regions)),
                index_checks=index_checks, lo=lo, hi=hi, slo=slo, shi=shi, obj_reg=obj_reg, frame_reg=frame_reg,
                dyn=dyn)


def fname(off):
    return f'F_{off:05X}'


def sname(off, w):
    return f'S{w * 8}_{off}'


def rewrite_loop(lines, an):
    """The loop's statements with the local fields and slots as locals."""
    local = set(an['local_fields'])
    slots = set(an['slots'])
    out = []
    before = an['before']
    skip_stopped = False
    for i in range(an['head'], an['end'] + 1):
        raw = lines[i]
        line = raw.strip()
        ind = raw[:len(raw) - len(raw.lstrip())]
        st = before[i]
        if line.startswith('s.Hit('):
            continue
        if line == 'if (s.Stopped()) return;':
            if skip_stopped:
                skip_stopped = False
                continue
            out.append(ind + 'if (s.Stopped()) return true;')
            continue
        skip_stopped = False
        m = LABEL.fullmatch(line)
        if m:
            out.append(f'fast_{m.group(1)}:')
            continue
        if line.startswith('if (') and ' goto ' in line:
            out.append(ind + re.sub(r'goto (loc_\w+);', r'goto fast_\1;', line))
            continue
        m = GOTO.fullmatch(line)
        if m:
            out.append(ind + f'goto fast_{m.group(1)};')
            continue
        m = STORE_D.fullmatch(line)
        if m:
            a = addr_of(st, m.group(3), int(m.group(4)))
            w = 4 if m.group(1) == 'U32' else 8
            if a[0] == 'obj' and a[1] in local:
                out.append(ind + f'{fname(a[1])} = {m.group(5)}.u32;')
                skip_stopped = True
                continue
            if a[0] == 'frame' and (a[1], w) in slots:
                out.append(ind + f'{sname(a[1], w)} = {m.group(5)}.{m.group(6)};')
                skip_stopped = True
                continue
            out.append(raw)
            continue
        m = CARD.fullmatch(line)
        if m:
            a = addr_of(st, m.group(1), int(m.group(2)))
            if a[0] == 'obj' and a[1] in local:
                continue
            out.append(raw)
            continue

        def sub_load(mm):
            a = addr_of(st, mm.group(2), int(mm.group(3)))
            w = 8 if mm.group(1) == 'U64' else 4
            if a[0] == 'obj' and a[1] in local:
                if mm.group(1) == 'F32':
                    return f'std::bit_cast<float>({fname(a[1])})'
                return fname(a[1])
            if a[0] == 'frame' and (a[1], w) in slots:
                if mm.group(1) == 'F32':
                    return f'std::bit_cast<float>({sname(a[1], w)})'
                return sname(a[1], w)
            return mm.group(0)
        out.append(LOAD_D.sub(sub_load, raw))
    return out


def generate(lines, an, src_hash):
    head, end = an['head'], an['end']
    obj, frame = an['obj_reg'], an['frame_reg']
    o = []
    w = o.append
    w('// GENERATED by tools/ssasr_reverb_native.py from app/generated/hot/n_8237BE40.h (its f_sub_8237BE40, sha1')
    w(f'// {src_hash}). Do not edit: change the script and run it again (it stops when the copy is not what it proved).')
    w('// The reverb\'s native: the copy\'s function with a second loop in which the object\'s fields and the frame\'s')
    w('// slots that no buffer access reaches are locals (the script\'s docstring says what is proved and checked).')
    w(f'// {len(an["local_fields"])} fields local ({len(an["written_fields"])} written), '
      f'{len(an["mem_fields"])} kept in memory (inside a buffer\'s range), {len(an["slots"])} slots local '
      f'({len(an["written_slots"])} written), {len(an["regions"])} buffer ranges, '
      f'{len(an["index_checks"])} index fields checked.')
    w('#pragma once')
    w('')
    w('#include <bit>')
    w('')
    w('namespace banjo::hand::n_8237BE40 {')
    w('')
    w('// sasrt-nx: a range\'s guest address in one space, the views of physical memory (0xA0000000 and up) as the')
    w('// physical address (their host bytes are the same), so two ranges that alias through two views overlap here.')
    w('[[gnu::always_inline]] inline uint64_t Phys(uint32_t a) {')
    w('  return a >= 0xA0000000u ? 0x100000000ull + (a & 0x1FFFFFFFu) + (a >= 0xE0000000u ? 0x1000u : 0u) : a;')
    w('}')
    w('[[gnu::always_inline]] inline bool Plain(uint32_t a, uint64_t n) {  // one stretch of one space')
    w('  if (n == 0) return true;')
    w('  const uint64_t e = uint64_t(a) + n - 1;')
    w('  if (e > 0xFFFFFFFFull) return false;')
    w('  const uint32_t last = uint32_t(e);')
    w('  auto view = [](uint32_t x) { return x >= 0xE0000000u ? 3 : x >= 0xC0000000u ? 2 : x >= 0xA0000000u ? 1 : 0; };')
    w('  return view(a) == view(last);')
    w('}')
    w('[[gnu::always_inline]] inline bool Apart(uint32_t a, uint64_t n, uint32_t b, uint64_t m) {')
    w('  return n == 0 || m == 0 || !(Phys(a) < Phys(b) + m && Phys(b) < Phys(a) + n);')
    w('}')
    w('')
    w('template <class C, class S>')
    w('[[gnu::noinline]] bool Native(PPCContext& __restrict ctx, uint8_t* base, [[maybe_unused]] S& s) {')
    w('  if (!On(kReverb)) [[unlikely]] return false;')
    for i, raw in enumerate(lines):
        line = raw.strip()
        if i == head:
            # the second loop, in front of the copy's
            w('\t{')
            w(f'\t\tconst uint32_t obj = {obj}.u32, frame = {frame}.u32, n = ctr.u32;')
            objr = f'obj + 0x{an["lo"]:X}u, 0x{an["hi"] - an["lo"]:X}u'
            frr = f'frame + {an["slo"]}u, {an["shi"] - an["slo"]}u'
            checks = [f'Plain({objr})', f'Plain({frr})', f'Apart({objr}, {frr})']
            for name, (slot, stride, _) in STREAMS.items():
                w(f'\t\tconst uint32_t {name}_p = REX_LOAD_D_U32(frame, {slot});')
                rng = f'{name}_p, uint64_t(n) * {stride}'
                checks += [f'Plain({rng})', f'Apart({rng}, {objr})', f'Apart({rng}, {frr})']
            if an['lo'] > 0x7FFFFFFF:
                sys.exit('negative offsets')
            w(f'\t\tbool fast = n != 0 && obj <= 0xFFFFFFFFu - 0x{an["hi"]:X}u && frame <= 0xFFFFFFFFu - {an["shi"]}u')
            for c in checks:
                w(f'\t\t\t&& {c}')
            w('\t\t\t;')
            w('\t\tif (fast) {')
            for f in an['local_fields']:
                w(f'\t\t\tuint32_t {fname(f)} = REX_LOAD_D_U32(obj, 0x{f:X});')
            for (off, wd) in an['slots']:
                ty = 'uint32_t' if wd == 4 else 'uint64_t'
                w(f'\t\t\t{ty} {sname(off, wd)} = REX_LOAD_D_U{wd * 8}(frame, {off});')
            conds = [f'{fname(q)} <= 0x{m:X}u' for q, m in sorted(an['index_checks'].items())]
            w('\t\t\tfast = ' + '\n\t\t\t\t&& '.join(conds) + ';')
            w('\t\t\tif (fast) {')
            w('\t\t\t\ts.Hand(kReverb, n);')
            w('\t\t\t\tstatic std::atomic<bool> told{false};')
            w('\t\t\t\tif (!told.load(std::memory_order_relaxed) && !told.exchange(true))')
            w('\t\t\t\t\tREXLOG_INFO("[hand] reverb (sub_8237BE40, ssasr_hand_reverb): its own loop runs (first block: {} '
              'samples, object {:08X})", n, obj);')
            for l in rewrite_loop(lines, an):
                w('\t\t' + l if not l.endswith(':') else l)
            w('\t\t\t\t// the locals the loop wrote, into the object and the frame (noted, cards marked)')
            for f in an['written_fields']:
                w(f'\t\t\t\tBANJO_HOT_STORE_D_U32_C(obj, 0x{f:X}, {fname(f)});')
                w('\t\t\t\tif (s.Stopped()) return true;')
            for (off, wd) in an['written_slots']:
                w(f'\t\t\t\tBANJO_HOT_STORE_D_U{wd * 8}(frame, {off}, {sname(off, wd)});')
                w('\t\t\t\tif (s.Stopped()) return true;')
            w('\t\t\t\tgoto ssasr_reverb_done;')
            w('\t\t\t}')
            w('\t\t}')
            w('\t\tstatic std::atomic<bool> told_copy{false};')
            w('\t\tif (!told_copy.load(std::memory_order_relaxed) && !told_copy.exchange(true))')
            w('\t\t\tREXLOG_INFO("[hand] reverb (sub_8237BE40): a block runs the copy\'s loop (n {}, object {:08X}, frame '
              '{:08X}, in {:08X}, in2 {:08X}, out {:08X}: an index or a range is not what the native proved)", n, obj, '
              'frame, in_p, in2_p, out_p);')
            w('\t}')
        if line.startswith('s.Hit('):
            continue
        out = raw.replace('if (s.Stopped()) return;', 'if (s.Stopped()) return true;')
        out = re.sub(r'\breturn; \}', 'return true; }', out)
        for c in CALLS:
            out = out.replace(f'f_{c}(ctx, base, s)', f'C::{c}(ctx, base, s)')
        w(out)
        if i == end:
            w('ssasr_reverb_done:')
    w('}')
    w('')
    w('}  // namespace banjo::hand::n_8237BE40')
    return '\n'.join(o) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    text = open(COPY, encoding='utf-8').read()
    lines = body_lines(text)
    src_hash = hashlib.sha1('\n'.join(lines).encode()).hexdigest()
    an = analyse(lines)
    if a.report:
        print(f'loop lines {an["head"]}..{an["end"]}; object span 0x{an["lo"]:X}..0x{an["hi"]:X}, '
              f'frame slots {an["slo"]}..{an["shi"]}')
        print(f'{len(an["local_fields"])} local fields ({len(an["written_fields"])} written); '
              f'in memory: {", ".join(f"0x{f:X}" for f in an["mem_fields"])}')
        print(f'{len(an["slots"])} slots: {an["slots"]}')
        print('buffers: ' + ', '.join(f'0x{lo:X}..0x{e:X}' for lo, e in an['regions']))
        print('index checks: ' + ', '.join(f'O[0x{q:X}] <= 0x{m:X}' for q, m in sorted(an['index_checks'].items())))
        kinds = {}
        for (_, kind, _, _) in an['acc']:
            kinds[kind] = kinds.get(kind, 0) + 1
        print('accesses a sample: ' + ', '.join(f'{k} {v}' for k, v in sorted(kinds.items())))
        return
    hdr = generate(lines, an, src_hash)
    if a.check:
        cur = open(OUT, encoding='utf-8').read() if os.path.isfile(OUT) else ''
        sys.exit(0 if cur == hdr else 1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(hdr)
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({hdr.count(chr(10))} lines)')


if __name__ == '__main__':
    main()
