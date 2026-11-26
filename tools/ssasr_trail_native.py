#!/usr/bin/env python3
"""ssasr-nx (2026-11-26, the user: "give every function 0.9ms or over a hand written native ... do not give up"): the
hand-written native of the trail vertex writer, sub_8262A918 (1.14 ms a game frame on the console's main thread in
rc7's race), made from its machine copy's text as tools/ssasr_reverb_native.py makes the reverb's (the guide's method,
docs/hand-and-machine-optimising-guide.md 3.2).

    python tools/ssasr_trail_native.py           # writes app/generated/hot/ssasr_trail.h (game code: not committed)
    python tools/ssasr_trail_native.py --check   # 1 when the header is not what the copy gives now

The function walks a ring of trail points (80-byte records) and writes two 52-byte vertices a point into a vertex
buffer it locks (__imp__sub_82632FD8): position, the point's tangent, the scaled normal, 1.0, the colour, u, v. Its
loop (loc_8262ACA0) stores each vertex's first nine words with stvewx of a splatted vector (the lane picked from the
address at run time, a card mark at every store: 18 a vertex), reloads the point's tangent vector six times (a store
might alias it), and reloads the two rings' fields and three stack words at every point.

The change, and only it: a second loop beside the copy's, entered where the copy's is (loc_F0000001), in which
  - each stvewx of a splat stores the splat's lane 0 (every lane holds the same word) without its card;
  - the tangent's six reloads take the first load's value;
  - the rings' fields (+0, +4, +16 of r23 and of r23 + 20) and the stack words 80, 84, 108 are loaded once;
  - the cards of each point's 104 bytes are marked once, after its stores.
Every register is computed by the copy's own statements, so the loop leaves them as the copy's does.
Checked when the loop starts (otherwise the copy's loop runs): r20 = 4, r21 = 8, r9 = r11 + 12, r8 = r11 + 24, r11
4-aligned, at least one point; the points' ring indices stay below the ring's size (one wrap, as the loop does it);
the vertices [r11, r11 + 104 n) one stretch of memory and clear of the point records, the flags, the ring header
(r23 .. r23 + 112) and the frame's words 80..112. The splats and the reload are checked in the text (the script stops).
"""
import argparse
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY = os.path.join(ROOT, 'app', 'generated', 'hot', 'n_8262A918.h')
OUT = os.path.join(ROOT, 'app', 'generated', 'hot', 'ssasr_trail.h')  # generated (the copy's game code: not committed)
FN = 'sub_8262A918'
HEAD, BODY = 'loc_8262ACA0', 'loc_8262ACA8'
ENTRY = 'loc_F0000001'
LANE_STORE = re.compile(r'BANJO_HOT_STORE_U32_C\(ea, REX_LANE_U32\((\w+), 3 - \(\(ea & 0xF\) >> 2\)\)\);$')
SPLAT = re.compile(r'simde_mm_store_si128\(\(simde__m128i\*\)(\w+)\.u32, simde_mm_shuffle_epi32\(simde_mm_load_si128'
                   r'\(\(simde__m128i\*\)(\w+)\.u32\), (0x[0-9A-F]+)\)\);$')
VLOAD = re.compile(r'simde_mm_store_si128\(\(simde__m128i\*\)(\w+)\.u8, REX_BSWAP128\(simde_mm_load_si128\('
                   r'\(simde__m128i\*\)REX_RAW_ADDR\(ea\)\)\)\);$')
ASSIGN_V = re.compile(r'simde_mm_store_(?:si128|ps)\((?:\(simde__m128i\*\))?(\w+)\.(?:u8|u32|f32), ')
CARD = re.compile(r'REX_CARD\(\(u32\)\(ll_r11\.u32\) \+ \(u32\)\(\d+\)\);$')
FIELD = re.compile(r'REX_LOAD_D_U32\((r23|ll_r3|ll_r1)\.u32, (\d+)\)')
SPLATS = {'0xFF', '0xAA', '0x55', '0x00'}
CALLED = set()  # the copy's callees the native calls (hand.txt's calls= must name them)


def body_lines(text):
    lines = text.split('\n')
    head = re.compile(r'(\[\[[\w:, ]+\]\] )?static void f_' + FN +
                      r'\(PPCContext& __restrict ctx, uint8_t\* base, \[\[maybe_unused\]\] S& s\) \{$')
    i = next(k for k, l in enumerate(lines) if head.match(l))
    j = next(k for k in range(i + 1, len(lines)) if lines[k] == '}')
    # only a call of its own native (none in the body); a callee's native line is the callee's call
    return [l for l in lines[i + 1:j] if '::banjo::hand::n_8262A918::' not in l]


def fail(msg):
    sys.exit('ssasr_trail_native: ' + msg)


def fast_loop(lines, head, end):
    """The loop's statements with the changes of the docstring; counts what it changed."""
    out = []
    last_def = {}  # vector -> its last assignment's line (within the loop)
    first_tangent = None
    n_lane = n_reload = n_card = n_field = 0
    fields = set()
    prev_ea_r10 = False
    for i in range(head, end + 1):
        raw = lines[i]
        line = raw.strip()
        ind = raw[:len(raw) - len(raw.lstrip())]
        if line.startswith('s.Hit('):
            continue
        m = re.fullmatch(r'(loc_\w+):', line)
        if m:
            out.append(f'fast_{m.group(1)}:')
            continue
        if line.startswith('if (') and ' goto ' in line or line.startswith('goto '):
            if i == end:
                # the points' cards, once a point, before the jump back
                out.append(ind + '::banjo::hot::Card(base, ll_r11.u32 - 104u, 104u);')
            out.append(ind + re.sub(r'goto (loc_\w+);', r'goto fast_\1;', line))
            continue
        if CARD.fullmatch(line):
            n_card += 1
            continue
        m = LANE_STORE.fullmatch(line)
        if m:
            v = m.group(1)
            d = last_def.get(v)
            sm = SPLAT.fullmatch(d) if d else None
            if not sm or sm.group(3) not in SPLATS:
                fail(f'line {i}: {v} is not a splat where it is stored ({d})')
            out.append(ind + f'BANJO_HOT_STORE_U32(ea, {v}.u32[0]);')
            n_lane += 1
            continue
        if line == 'ea = (ll_r10.u32) & ~0xF;':
            prev_ea_r10 = True
            out.append(raw)
            continue
        m = VLOAD.fullmatch(line)
        if m and prev_ea_r10:
            prev_ea_r10 = False
            v = m.group(1)
            if first_tangent is None:
                first_tangent = v
                out.append(raw)
            else:
                # the same 16 bytes as the first load (ll_r10 is not written after it: checked below)
                out.append(ind + f'simde_mm_store_si128((simde__m128i*){v}.u8, simde_mm_load_si128((simde__m128i*)'
                                 f'{first_tangent}.u8));')
                n_reload += 1
            last_def[v] = line
            continue
        prev_ea_r10 = False
        if first_tangent is not None and re.match(r'll_r10\.\w+ = ', line):
            fail(f'line {i}: ll_r10 written after the tangent\'s first load')
        mv = ASSIGN_V.match(line)
        if first_tangent is not None and mv and mv.group(1) == first_tangent:
            fail(f'line {i}: {first_tangent} written again in the loop')

        def sub(mm):
            fields.add((mm.group(1), int(mm.group(2))))
            return f'F_{mm.group(1)}_{mm.group(2)}'
        new, k = FIELD.subn(sub, raw)
        n_field += k
        mm = ASSIGN_V.match(line)
        if mm:
            last_def[mm.group(1)] = line
        if line.startswith('BANJO_HOT_STORE_D_U32_C(ll_r11.u32, '):
            # a copy written with a card at each store (not grouped): the point's cards are marked once below
            new = new.replace('BANJO_HOT_STORE_D_U32_C(ll_r11.u32, ', 'BANJO_HOT_STORE_D_U32(ll_r11.u32, ')
            n_card += 1
        elif 'BANJO_HOT_STORE' in line and not line.startswith('BANJO_HOT_STORE_D_U32(ll_r11.u32, '):
            fail(f'line {i}: a store this script does not know: {line}')
        if 'REX_STORE' in line:
            fail(f'line {i}: a store this script does not know: {line}')
        if line == 'if (s.Stopped()) return;':
            new = ind + 'if (s.Stopped()) return true;'
        out.append(new)
    return out, dict(lanes=n_lane, reloads=n_reload, cards=n_card, fields=n_field), sorted(fields)


VAR = re.compile(r'(?<![.\w])(ll_[rfv]\d+|r\d+|f\d+|v\d+|cr\d|xer|ctr|temp|ea|fb\d+)\b(?!\()')


def loop_vars(lines, head, end):
    """Every variable the loop's statements name (read or written), in first-seen order: the self-check's state."""
    seen = []
    for i in range(head, end + 1):
        text = re.sub(r'"[^"]*"', '', lines[i])
        for n in VAR.findall(text):
            if n not in seen:
                seen.append(n)
    return seen


def save_vars(names, buf):
    parts = ['{ size_t o = 0;']
    for n in names:
        parts.append(f'std::memcpy({buf} + o, &{n}, sizeof({n})); o += sizeof({n});')
    parts.append('}')
    return ' '.join(parts)


def load_vars(names, buf):
    parts = ['{ size_t o = 0;']
    for n in names:
        parts.append(f'std::memcpy(&{n}, {buf} + o, sizeof({n})); o += sizeof({n});')
    parts.append('}')
    return ' '.join(parts)


def ref_loop(lines, head, end):
    """The copy's loop as it is (labels ref_), for the self-check."""
    out = []
    for i in range(head, end + 1):
        raw = lines[i]
        line = raw.strip()
        ind = raw[:len(raw) - len(raw.lstrip())]
        if line.startswith('s.Hit('):
            continue
        m = re.fullmatch(r'(loc_\w+):', line)
        if m:
            out.append(f'ref_{m.group(1)}:')
            continue
        if line.startswith('if (') and ' goto ' in line or line.startswith('goto '):
            out.append(ind + re.sub(r'goto (loc_\w+);', r'goto ref_\1;', line))
            continue
        out.append(raw.replace('if (s.Stopped()) return;', 'if (s.Stopped()) return true;'))
    return out


def generate(lines, src_hash):
    head = next(i for i, l in enumerate(lines) if l.strip() == f'{HEAD}:')
    end = next(i for i in range(head, len(lines)) if lines[i].strip() == f'if (!cr6.eq) goto {HEAD};')
    entry = next(i for i, l in enumerate(lines) if l.strip() == f'{ENTRY}:')
    jump = next(i for i in range(entry, head) if lines[i].strip() == f'goto {BODY};')
    loop, counts, fields = fast_loop(lines, head, end)
    # cards: the 4 REX_CARD lines of a grouped copy, or the 8 carded D-form stores of a per-store one
    if counts != dict(lanes=18, reloads=6, cards=counts['cards'], fields=9) or counts['cards'] not in (4, 8):
        fail(f'not the loop this script was written for: {counts}')
    want = {('r23', 0), ('r23', 4), ('r23', 16), ('ll_r3', 0), ('ll_r3', 4), ('ll_r3', 16), ('ll_r1', 80),
            ('ll_r1', 84), ('ll_r1', 108)}
    if set(fields) != want:
        fail(f'other fields than expected: {fields}')
    o = []
    w = o.append
    w('// GENERATED by tools/ssasr_trail_native.py from app/generated/hot/n_8262A918.h (its f_sub_8262A918, sha1')
    w(f'// {src_hash}). Do not edit: change the script and run it again (it stops when the copy is not what it expects).')
    w('// The trail vertex writer\'s native: the copy\'s function with a second loop (the script\'s docstring: what changes,')
    w(f'// what is checked): {counts["lanes"]} single-lane stores of splats as word stores, {counts["reloads"]} reloads of '
      f'the tangent taken from the first load,')
    w(f'// {counts["fields"]} ring and stack words loaded once, the cards of each point\'s 104 bytes marked once.')
    w('#pragma once')
    w('')
    # the real calls the copy makes (the copy's header declares them too; this header comes before it)
    real = sorted(set(re.findall(r'\b((?:__imp__)?sub_[0-9A-F]{8})\(ctx, base\)', '\n'.join(lines))))
    for name in real:
        w(f'REX_EXTERN({name});')
    w('')
    w('#include <atomic>')
    w('#include <type_traits>')
    w('#include <vector>')
    w('#include <rex/cvar.h>')
    w('REXCVAR_DECLARE(bool, ssasr_hand_trail_verify);')
    w('')
    w('namespace banjo::hand::n_8262A918 {')
    w('')
    w('inline std::atomic<bool> g_trail_off{false};      // a self-check found a difference: the copy\'s loop from then on')
    w('inline std::atomic<uint64_t> g_trail_checked{0};  // passes the self-check compared')
    w('inline std::atomic<uint64_t> g_trail_passes{0};')
    w('// ssasr_hand_trail_verify: every pass; without it the first 2,000 passes of the run, then one in 256.')
    w('[[gnu::always_inline]] inline bool VerifyNow() {')
    w('  static const bool all = REXCVAR_GET(ssasr_hand_trail_verify);')
    w('  const uint64_t k = g_trail_passes.fetch_add(1, std::memory_order_relaxed);')
    w('  return all || k < 2000 || (k & 255u) == 0;')
    w('}')
    w('')
    w('[[gnu::always_inline]] inline bool Clear(uint64_t a, uint64_t n, uint64_t b, uint64_t m) {  // [a, a+n) vs [b, b+m)')
    w('  return n == 0 || m == 0 || a + n <= b || b + m <= a;')
    w('}')
    w('')
    w('template <class C, class S>')
    w('[[gnu::noinline]] bool Native(PPCContext& __restrict ctx, uint8_t* base, [[maybe_unused]] S& s) {')
    w('  if (!On(kTrail)) [[unlikely]] return false;')
    for i, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith('s.Hit('):
            continue
        if i == jump:
            w('\t{')
            w('\t\t// the second loop (tools/ssasr_trail_native.py)')
            w('\t\tconst uint32_t F_r23_0 = REX_LOAD_D_U32(r23.u32, 0), F_r23_4 = REX_LOAD_D_U32(r23.u32, 4),')
            w('\t\t\tF_r23_16 = REX_LOAD_D_U32(r23.u32, 16);')
            w('\t\tconst uint32_t F_ll_r3_0 = REX_LOAD_D_U32(ll_r3.u32, 0), F_ll_r3_4 = REX_LOAD_D_U32(ll_r3.u32, 4),')
            w('\t\t\tF_ll_r3_16 = REX_LOAD_D_U32(ll_r3.u32, 16);')
            w('\t\tconst uint32_t F_ll_r1_80 = REX_LOAD_D_U32(ll_r1.u32, 80), F_ll_r1_84 = REX_LOAD_D_U32(ll_r1.u32, 84),')
            w('\t\t\tF_ll_r1_108 = REX_LOAD_D_U32(ll_r1.u32, 108);')
            w('\t\tconst int32_t first = ll_r7.s32, stop = r31.s32;')
            w('\t\tconst int64_t points = int64_t(stop) - first;')
            w('\t\tconst int32_t size1 = int32_t(F_r23_0), head1 = int32_t(F_r23_4), size2 = int32_t(F_ll_r3_0),')
            w('\t\t\thead2 = int32_t(F_ll_r3_4);')
            w('\t\tconst uint64_t vb = ll_r11.u32, vbn = uint64_t(points > 0 ? points : 0) * 104u;')
            w('\t\tconst uint64_t rec = F_r23_16 & ~0xFu, recn = uint64_t(size1 > 0 ? size1 : 0) * 80u + 16u;')
            w('\t\tconst uint64_t flg = F_ll_r3_16, flgn = uint64_t(size2 > 0 ? size2 : 0) * 4u;')
            w('\t\tbool fast = ll_r3.u32 == r23.u32 + 20u && r20.u32 == 4u && r21.u32 == 8u &&')
            w('\t\t\tll_r9.u32 == ll_r11.u32 + 12u && ll_r8.u32 == ll_r11.u32 + 24u && (ll_r11.u32 & 3u) == 0 &&')
            w('\t\t\tpoints > 0 && first >= 0 && head1 >= 0 && head2 >= 0 && size1 > 0 && size2 > 0 &&')
            w('\t\t\tint64_t(stop) - 1 + head1 < 2 * int64_t(size1) && int64_t(first) + head1 >= 0 &&')
            w('\t\t\tint64_t(stop) - 1 + head2 < 2 * int64_t(size2) && int64_t(first) + head2 >= 0 &&')
            w('\t\t\tvb + vbn <= 0x100000000ull && detail::Straight(uint32_t(vb), uint32_t(vbn)) &&')
            w('\t\t\trec + recn <= 0x100000000ull && flg + flgn <= 0x100000000ull &&')
            w('\t\t\tClear(vb, vbn, rec, recn) && Clear(vb, vbn, flg, flgn) && Clear(vb, vbn, r23.u32 & ~0xFu, 128u) &&')
            w('\t\t\tClear(vb, vbn, ll_r1.u32 + 80u, 32u);')
            w('\t\tfast = fast && !g_trail_off.load(std::memory_order_relaxed);')
            w('\t\tif (fast) {')
            w('\t\t\ts.Hand(kTrail, uint32_t(points));')
            w('\t\t\tstatic std::atomic<bool> told{false};')
            w('\t\t\tif (!told.load(std::memory_order_relaxed) && !told.exchange(true))')
            w('\t\t\t\tREXLOG_INFO("[hand] trail vertices (sub_8262A918, ssasr_hand_trail): its own loop runs (first '
              'pass: {} points, vertices at {:08X})", points, uint32_t(vb));')
            # the self-check: no guard can repeat this function (its real calls come before the loop)
            names = loop_vars(lines, head, end)
            w('\t\t\t// the self-check (ssasr_hand_trail_verify): the copy\'s loop, then this one from the same state')
            w('\t\t\tconstexpr size_t kVars = ' + ' + '.join(f'sizeof({n})' for n in names) + ';')
            w('\t\t\t[[maybe_unused]] uint8_t at_entry[kVars], by_copy[kVars], now[kVars];')
            w('\t\t\t[[maybe_unused]] std::vector<uint8_t> vb_entry, vb_copy;')
            w('\t\t\tbool verifying = false;')
            w('\t\t\tif constexpr (std::is_same_v<S, ::banjo::hot::Fast>) {')
            w('\t\t\t\tif (VerifyNow()) {')
            w('\t\t\t\t\tverifying = true;')
            w('\t\t\t\t\t' + save_vars(names, 'at_entry'))
            w('\t\t\t\t\tvb_entry.assign(::banjo::hot::Raw(base, uint32_t(vb)), ::banjo::hot::Raw(base, uint32_t(vb)) + vbn);')
            w(f'\t\t\t\t\tgoto ref_{BODY};')
            w('\t\t\t\t}')
            w('\t\t\t}')
            w(f'\t\t\tgoto fast_{BODY};')
            for l in ref_loop(lines, head, end):
                w('\t\t' + l if not l.endswith(':') else l)
            w('\t\t\tgoto ssasr_trail_ref_done;')
            w('ssasr_trail_ref_done:')
            w('\t\t\t' + save_vars(names, 'by_copy'))
            w('\t\t\tvb_copy.assign(::banjo::hot::Raw(base, uint32_t(vb)), ::banjo::hot::Raw(base, uint32_t(vb)) + vbn);')
            w('\t\t\t' + load_vars(names, 'at_entry'))
            w('\t\t\tstd::memcpy(::banjo::hot::Raw(base, uint32_t(vb)), vb_entry.data(), vbn);')
            w(f'\t\t\tgoto fast_{BODY};')
            for l in loop:
                w('\t\t' + l if not l.endswith(':') else l)
            w('\t\t\tif (verifying) {')
            w('\t\t\t\t' + save_vars(names, 'now'))
            w('\t\t\t\tconst bool regs_same = std::memcmp(now, by_copy, kVars) == 0;')
            w('\t\t\t\tconst bool bytes_same = std::memcmp(::banjo::hot::Raw(base, uint32_t(vb)), vb_copy.data(), vbn) == 0;')
            w('\t\t\t\tif (!regs_same || !bytes_same) {')
            w('\t\t\t\t\t// keep the copy\'s result; this loop off for the rest of the run')
            w('\t\t\t\t\t' + load_vars(names, 'by_copy'))
            w('\t\t\t\t\tstd::memcpy(::banjo::hot::Raw(base, uint32_t(vb)), vb_copy.data(), vbn);')
            w('\t\t\t\t\tg_trail_off.store(true);')
            w('\t\t\t\t\tsize_t at = 0;')
            w('\t\t\t\t\twhile (at < vbn && ::banjo::hot::Raw(base, uint32_t(vb))[at] == vb_entry[at]) ++at;')
            w('\t\t\t\t\tREXLOG_ERROR("[hand] DIFFERENCE trail vertices (sub_8262A918): registers {}, vertex bytes {} '
              '({} points from {}, vertices {:08X}); the copy\'s result kept, ssasr_hand_trail off for the rest of the '
              'run", regs_same ? "same" : "differ", bytes_same ? "same" : "differ", points, first, uint32_t(vb));')
            w('\t\t\t\t} else {')
            w('\t\t\t\t\tconst uint64_t k = g_trail_checked.fetch_add(1, std::memory_order_relaxed) + 1;')
            w('\t\t\t\t\tif ((k & (k - 1)) == 0 || k % 4096 == 0)')
            w('\t\t\t\t\t\tREXLOG_INFO("[hand] trail vertices (sub_8262A918): {} passes checked against the copy\'s '
              'loop, 0 differ", k);')
            w('\t\t\t\t}')
            w('\t\t\t}')
            w('\t\t\tgoto ssasr_trail_done;')
            w('\t\t}')
            w('\t\tstatic std::atomic<bool> told_copy{false};')
            w('\t\tif (!told_copy.load(std::memory_order_relaxed) && !told_copy.exchange(true))')
            w('\t\t\tREXLOG_INFO("[hand] trail vertices (sub_8262A918): a pass runs the copy\'s loop ({} points from {}, '
              'vertices {:08X}, rings {}+{} / {}+{}, r20 {} r21 {})", points, first, uint32_t(vb), head1, size1, head2, '
              'size2, r20.u32, r21.u32);')
            w('\t}')
        out = raw.replace('if (s.Stopped()) return;', 'if (s.Stopped()) return true;')
        out = out.replace('if (s.Open()) return;', 'if (s.Open()) return true;')
        out = re.sub(r'\breturn; \}', 'return true; }', out)
        # the indirect call without its site cache: the cache's static is in a named section, and in this inline
        # template GCC (the Switch) puts it in a COMDAT group, a section type conflict with the copies' own sites. One
        # indirect call a pass.
        out = re.sub(r'REX_CALL_INDIRECT_FUNC_AT\([^,()]+, [^,()]+, ', 'REX_CALL_INDIRECT_FUNC(', out)
        # the copy's own callees (its closure) through the native's Calls struct (hand.txt calls=)
        for c in re.findall(r'\bf_(\w+)\(ctx, base, s\)', out):
            CALLED.add(c)
        out = re.sub(r'\bf_(\w+)\(ctx, base, s\)', r'C::\1(ctx, base, s)', out)
        w(out)
        if i == end:
            w('ssasr_trail_done:')
    w('}')
    w('')
    w('}  // namespace banjo::hand::n_8262A918')
    return '\n'.join(o) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    lines = body_lines(open(COPY, encoding='utf-8').read())
    src_hash = hashlib.sha1('\n'.join(lines).encode()).hexdigest()
    hdr = generate(lines, src_hash)
    if a.check:
        cur = open(OUT, encoding='utf-8').read() if os.path.isfile(OUT) else ''
        sys.exit(0 if cur == hdr else 1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(hdr)
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({hdr.count(chr(10))} lines); its calls: '
          + ','.join(sorted(c[4:] if c.startswith('sub_') else c for c in CALLED)))


if __name__ == '__main__':
    main()
