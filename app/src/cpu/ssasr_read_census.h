// ssasr-nx (2026-11-30, the user: "Build and work on the read census"): the read census of a game function's call
// tree, for the question of docs/ssasr-notes.md "The read census": can the material set-up (sub_8246AC00) be answered
// from a cache keyed by a few of its inputs instead of running it at every draw?
//
// CMake SSASR_READ_CENSUS (a PC census build; nothing in any other build). For each call of a root function
// (ssasr_read_census_roots, default the material set-up) made in a capture window (ssasr_read_census_at, seconds after
// start, ssasr_read_census_frames frames each), the census keeps:
//   - every guest word the call tree read before it wrote it (the word's address, which bytes, their value at the
//     read): the call's inputs, outside its own stack frame;
//   - every guest word it wrote (the bytes, their value when the call returned): its outputs to memory;
//   - every Renut Direct3D hook it called (address, r3-r8, f1): its calls into the renderer, in order;
//   - every native copy it entered (address): its call tree as far as the copies show it; and (version 2) each read,
//     write and hook call tagged with the innermost copy that made it (code outside the copies counts as its caller's);
//   - the D3D device's words it changed (the hooks write the device from host code, which no macro sees);
//   - its argument registers (r3-r10, f1-f8), its r3 at return, its entry r1.
// The loads and stores are seen through the generated code's macros (tools/ssasr_read_census.py redefines them at the
// end of the generated pch), so host code that reads guest memory itself is not seen: the hand-written natives (run
// the census with every banjo_hand_* / ssasr_hand_* key off: their copies run instead) and the hooks' own reads (the
// texture headers SetTexture reads, for example: the hook's arguments are logged instead). The report's determinism
// check (calls with the same inputs must have the same outputs) shows whether something an input depends on was missed.
//
// The files: <ssasr_read_census_dir>/rc_w<N>.bin, one a window; tools/ssasr_read_census_report.py reads them.
#pragma once

#include <cstdint>

#if defined(REX_SSASR_READ_CENSUS) && !defined(__SWITCH__)

#include <rex/ppc/context.h>

// > 0 while this thread is inside a root call that is being recorded (the macros' one test).
extern thread_local int g_rex_read_census;
extern "C" void RexReadCensusAccess(uint32_t ea, uint32_t n, int write);
extern "C" void RexReadCensusPtr(const void* p, uint32_t n, int write);

namespace ssasr::read_census {

// The roots (guest addresses; 0 = none): the copies' scope tests these before anything else.
extern uint32_t g_roots[4];

// 0: nothing to do at the copy's return; 1: a root's record ends there (ExitSlow); 2: a copy inside a record returns
// (PopCopy: the census tags each access with the copy that made it, 2026-11-30 version 2).
uint8_t EnterSlow(uint32_t addr, const PPCContext& ctx, uint8_t* base);
void ExitSlow(const PPCContext& ctx);
void PopCopy();
void NoteHookSlow(const char* name, const PPCContext& ctx);

// At the top of every native copy's running form (REX_SSASR_MEMO_NOTE, tools/ssasr_memo_census.py's line): a root's
// outermost call starts a record (in a window); inside one, the copy's entry is noted.
struct Scope {
  const PPCContext* ctx;
  uint8_t kind;
  [[gnu::always_inline]] Scope(uint32_t addr, const PPCContext& c, uint8_t* base)
      : ctx(&c),
        kind((g_rex_read_census || addr == g_roots[0] || addr == g_roots[1] || addr == g_roots[2] ||
              addr == g_roots[3]) && addr != 0 ? EnterSlow(addr, c, base) : uint8_t(0)) {}
  [[gnu::always_inline]] ~Scope() {
    if (kind == 1) [[unlikely]]
      ExitSlow(*ctx);
    else if (kind == 2) [[unlikely]]
      PopCopy();
  }
  Scope(const Scope&) = delete;
  Scope& operator=(const Scope&) = delete;
};

// At the top of every Renut Direct3D hook (banjo_renut_select.h): inside a record, the hook and its arguments.
[[gnu::always_inline]] inline void NoteHook(const char* name, const PPCContext& ctx) {
  if (g_rex_read_census) [[unlikely]] NoteHookSlow(name, ctx);
}

}  // namespace ssasr::read_census

#endif
