#!/usr/bin/env python3
"""ssasr-nx (2026-11-30, the user: "Build and work on the read census"): the read census's block at the end of the
generated pch (app/src/cpu/ssasr_read_census.h has what the census records and why).

With REX_SSASR_READ_CENSUS (CMake SSASR_READ_CENSUS, a PC census build) the block makes every guest access of the
generated code and of the copies tell the census, while this thread is inside a recorded root call (one thread_local
test otherwise):
  - the scalar loads and stores (REX_LOAD_U8..U64, REX_STORE_U8..U64: on the PC every D-form, float and any-mode form
    is built on these); a store's value is worked out before the census hears of the write, so a store of a load of the
    same word still counts the load as a read;
  - the vector loads and stores (simde_mm_load_si128 / store_si128 / loadu / storeu and the _ps forms: through
    REX_RAW_ADDR, and the census tells guest pointers from host ones by their place);
  - the conditional stores (REX_GUEST_CAS_C) as writes;
  - the constant-size memcpy / memset (tools/inline_memcalls.py) go to the guest functions again (their loads are the
    generated code's; run with the hand-written memcpy native off).
Without the definition the block is nothing. SSASR_STALE_CENSUS redefines the same loads: the block stops the build
when both are on.

Run by tools/post_codegen.py, last (after every step that writes the load and store macros). Idempotent.

  python tools/ssasr_read_census.py --gen app/generated [--check]
"""
import argparse
import glob
import os
import sys

MARKER = '// ssasr-nx: the read census (tools/ssasr_read_census.py)'
END = '// (end of tools/ssasr_read_census.py)\n'
BLOCK = MARKER + r'''
#if defined(REX_SSASR_READ_CENSUS) && !defined(__SWITCH__)
#if defined(REX_SSASR_STALE_CENSUS)
#error "SSASR_READ_CENSUS and SSASR_STALE_CENSUS both redefine the guest loads: build one at a time"
#endif
extern thread_local int g_rex_read_census;
extern "C" void RexReadCensusAccess(uint32_t ea, uint32_t n, int write);
extern "C" void RexReadCensusPtr(const void* p, uint32_t n, int write);
#define REX_RC_(ea, n, w) (g_rex_read_census ? RexReadCensusAccess((u32)(ea), (n), (w)) : (void)0)
#undef REX_LOAD_U8
#define REX_LOAD_U8(x) (REX_RC_(x, 1, 0), (*(REX_GUEST_VOLATILE u8*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x))))
#undef REX_LOAD_U16
#define REX_LOAD_U16(x) (REX_RC_(x, 2, 0), \
    __builtin_bswap16(*(REX_GUEST_VOLATILE u16*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x))))
#undef REX_LOAD_U32
#define REX_LOAD_U32(x) (REX_RC_(x, 4, 0), \
    __builtin_bswap32(*(REX_GUEST_VOLATILE u32*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x))))
#undef REX_LOAD_U64
#define REX_LOAD_U64(x) (REX_RC_(x, 8, 0), \
    __builtin_bswap64(*(REX_GUEST_VOLATILE u64*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x))))
#undef REX_STORE_U8
#define REX_STORE_U8(x, y) ({ const u8 rex_rc_v_ = (u8)(y); REX_RC_(x, 1, 1); \
    *(REX_GUEST_VOLATILE u8*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x)) = rex_rc_v_; })
#undef REX_STORE_U16
#define REX_STORE_U16(x, y) ({ const u16 rex_rc_v_ = (u16)(y); REX_RC_(x, 2, 1); \
    *(REX_GUEST_VOLATILE u16*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x)) = __builtin_bswap16(rex_rc_v_); })
#undef REX_STORE_U32
#define REX_STORE_U32(x, y) ({ const u32 rex_rc_v_ = (u32)(y); REX_RC_(x, 4, 1); \
    *(REX_GUEST_VOLATILE u32*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x)) = __builtin_bswap32(rex_rc_v_); })
#undef REX_STORE_U64
#define REX_STORE_U64(x, y) ({ const u64 rex_rc_v_ = (u64)(y); REX_RC_(x, 8, 1); \
    *(REX_GUEST_VOLATILE u64*)(base + (u32)(x) + REX_PHYS_HOST_OFFSET(x)) = __builtin_bswap64(rex_rc_v_); })
#undef REX_GUEST_CAS_C
#define REX_GUEST_CAS_C(ea, p, e, d) (REX_RC_(ea, (uint32_t)sizeof(*(p)), 1), REX_CARD(ea), REX_GUEST_CAS(p, e, d))
#undef REX_MEMCPY_CONST
#define REX_MEMCPY_CONST(n, call) call
#undef REX_MEMSET_CONST
#define REX_MEMSET_CONST(n, call) call
[[gnu::always_inline]] static inline simde__m128i rex_rc_load_si128_(const void* p) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 0);
  return (simde_mm_load_si128)((const simde__m128i*)p);
}
[[gnu::always_inline]] static inline simde__m128i rex_rc_loadu_si128_(const void* p) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 0);
  return (simde_mm_loadu_si128)((const simde__m128i*)p);
}
[[gnu::always_inline]] static inline void rex_rc_store_si128_(void* p, simde__m128i v) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 1);
  (simde_mm_store_si128)((simde__m128i*)p, v);
}
[[gnu::always_inline]] static inline void rex_rc_storeu_si128_(void* p, simde__m128i v) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 1);
  (simde_mm_storeu_si128)((simde__m128i*)p, v);
}
[[gnu::always_inline]] static inline simde__m128 rex_rc_load_ps_(const void* p) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 0);
  return (simde_mm_load_ps)((const simde_float32*)p);
}
[[gnu::always_inline]] static inline void rex_rc_store_ps_(void* p, simde__m128 v) {
  if (g_rex_read_census) [[unlikely]] RexReadCensusPtr(p, 16, 1);
  (simde_mm_store_ps)((simde_float32*)p, v);
}
#define simde_mm_load_si128(p) rex_rc_load_si128_((const void*)(p))
#define simde_mm_loadu_si128(p) rex_rc_loadu_si128_((const void*)(p))
#define simde_mm_store_si128(p, v) rex_rc_store_si128_((void*)(p), (v))
#define simde_mm_storeu_si128(p, v) rex_rc_storeu_si128_((void*)(p), (v))
#define simde_mm_load_ps(p) rex_rc_load_ps_((const void*)(p))
#define simde_mm_store_ps(p, v) rex_rc_store_ps_((void*)(p), (v))
#endif
''' + END


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gen', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app',
                                                  'generated'))
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    pchs = glob.glob(os.path.join(a.gen, '*_pch.h'))
    if not pchs:
        sys.exit('no *_pch.h in ' + a.gen)
    for p in pchs:
        text = open(p, encoding='utf-8').read()
        new = text
        if MARKER in new:
            start = new.index(MARKER)
            new = new[:start] + new[new.index(END, start) + len(END):]
        # last in the file, after every macro it replaces (the pch is #pragma once: no closing include guard)
        new = new.rstrip('\n') + '\n' + BLOCK
        if new != text and not a.check:
            open(p, 'w', encoding='utf-8', newline='\n').write(new)
        print(f'ssasr_read_census: {p}: {"updated" if new != text else "unchanged"}{" (check only)" if a.check else ""}')


if __name__ == '__main__':
    main()
