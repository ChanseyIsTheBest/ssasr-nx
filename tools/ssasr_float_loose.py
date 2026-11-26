#!/usr/bin/env python3
"""ssasr-nx (2026-11-26, the non-exact batch; the user: "try as many non exact things we need as much performance as
we can get"): the single-precision operations tools/single_floats.py could not prove single, as macros.

single_floats.py turns fadds / fsubs / fmuls / fdivs / fsqrts whose inputs are proven singles into float arithmetic
(exact). The rest stay as the generator wrote them: the double operation, then a rounding to single,
    X.f64 = double(float(A.f64 + B.f64));
which keeps the chain in double registers with an fcvt pair around every operation (1,032 such sites in the hot copies
on 2026-11-26, against 4,656 proven ones). This step writes them as
    X.f64 = REX_FADDS_L(A.f64, B.f64);
whose default is the same expression (exact). With REX_SSASR_SINGLE_LOOSE (CMake SSASR_RELAXED_FLOATS) it is float
arithmetic on the inputs rounded to single first: different only when an input is not a single (a double result
reaching a single operation), where the Xenon rounds the exact result once and this rounds the inputs first. The PC
census (REX_NX_CENSUS 41 / 42, "[census] ssasr non-exact") counts how often an input is not a single. The fused
forms (fmadds and kin, rex/ppc/fma_single.h FmaddsSingle) take the same switch.

Run by tools/post_codegen.py after fnm_sign.py, before the copies (they take the same forms). Idempotent.

  python tools/ssasr_float_loose.py --gen app/generated [--check]
"""
import argparse
import glob
import os
import re
import sys

BINARY = re.compile(r'^(\t+)(\S+)\.f64 = double\(float\((\S+)\.f64 ([-+*/]) (\S+)\.f64\)\);$')
SQRT = re.compile(r'^(\t+)(\S+)\.f64 = double\(float\(sqrt\((\S+)\.f64\)\)\);$')
MACRO = {'+': 'REX_FADDS_L', '-': 'REX_FSUBS_L', '*': 'REX_FMULS_L', '/': 'REX_FDIVS_L'}
MARKER = '// ssasr-nx: the single operations single_floats.py could not prove (tools/ssasr_float_loose.py)'
END = '// (end of tools/ssasr_float_loose.py)\n'
BLOCK = MARKER + '''
#ifndef REX_FADDS_L
#if defined(REX_SSASR_SINGLE_LOOSE)
#define REX_FADDS_L(a, b) double(float(a) + float(b))
#define REX_FSUBS_L(a, b) double(float(a) - float(b))
#define REX_FMULS_L(a, b) double(float(a) * float(b))
#define REX_FDIVS_L(a, b) double(float(a) / float(b))
#define REX_FSQRTS_L(a) double(__builtin_sqrtf(float(a)))
#elif defined(REX_NX_CENSUS_ON)
static inline double rex_single_loose_count_(double a, double b, double r) {
  REX_NX_CENSUS(42);
  if ((a == a && double(float(a)) != a) || (b == b && double(float(b)) != b)) REX_NX_CENSUS(41);
  return r;
}
#define REX_FADDS_L(a, b) rex_single_loose_count_((a), (b), double(float((a) + (b))))
#define REX_FSUBS_L(a, b) rex_single_loose_count_((a), (b), double(float((a) - (b))))
#define REX_FMULS_L(a, b) rex_single_loose_count_((a), (b), double(float((a) * (b))))
#define REX_FDIVS_L(a, b) rex_single_loose_count_((a), (b), double(float((a) / (b))))
#define REX_FSQRTS_L(a) rex_single_loose_count_((a), 0.0, double(float(sqrt(a))))
#else
#define REX_FADDS_L(a, b) double(float((a) + (b)))
#define REX_FSUBS_L(a, b) double(float((a) - (b)))
#define REX_FMULS_L(a, b) double(float((a) * (b)))
#define REX_FDIVS_L(a, b) double(float((a) / (b)))
#define REX_FSQRTS_L(a) double(float(sqrt(a)))
#endif
#endif
''' + END
ANCHOR = '#define REX_LOAD_U8(x)'


def rewrite_line(line):
    m = BINARY.match(line)
    if m:
        ind, x, a, op, b = m.groups()
        return '%s%s.f64 = %s(%s.f64, %s.f64);' % (ind, x, MACRO[op], a, b)
    m = SQRT.match(line)
    if m:
        ind, x, a = m.groups()
        return '%s%s.f64 = REX_FSQRTS_L(%s.f64);' % (ind, x, a)
    return None


def patch_pch(path, check):
    text = open(path, encoding='utf-8').read()
    new = text
    if MARKER in new:
        start = new.index(MARKER)
        new = new[:start] + new[new.index(END, start) + len(END):]
    if ANCHOR not in new:
        sys.exit('%s: no %r to put the macros in front of' % (path, ANCHOR))
    new = new.replace(ANCHOR, BLOCK + ANCHOR, 1)
    if new != text and not check:
        open(path, 'w', encoding='utf-8', newline='\n').write(new)
    return new != text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gen', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app',
                                                  'generated'))
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    pchs = glob.glob(os.path.join(a.gen, '*_pch.h'))
    if not pchs:
        sys.exit('no *_pch.h in ' + a.gen)
    changed_pch = sum(patch_pch(p, a.check) for p in pchs)
    sites = files = 0
    for path in sorted(glob.glob(os.path.join(a.gen, '*_recomp.*.cpp'))):
        lines = open(path, encoding='utf-8').read().split('\n')
        n = 0
        for i, l in enumerate(lines):
            if 'double(float(' not in l:
                continue
            r = rewrite_line(l)
            if r is not None:
                lines[i] = r
                n += 1
        if n:
            files += 1
            sites += n
            if not a.check:
                open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print('ssasr_float_loose: %d single operations in %d files as REX_F*S_L%s; pch %s' %
          (sites, files, ' (check only)' if a.check else '', 'updated' if changed_pch else 'unchanged'))


if __name__ == '__main__':
    main()
