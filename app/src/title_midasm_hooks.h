/**
 * ssasr-nx (2026-11-27, the race-start crash): the functions this title's mid-asm hooks call (config/renut_hooks.toml's
 * [[midasm_hook]] entries), declared for the generated code (the codegen template's pch includes this header when the
 * include path has it). Implemented in src/cpu/title_midasm_hooks.cpp.
 *
 * The material cache's two entry pools (their heads at 0x828D8654 and 0x828D8658) are free lists. Their entries are
 * freed by sub_824628E8 / sub_82462F00, which push them back under the cache's critical section 0x828C7238, and taken
 * by sub_824619B0 / sub_82461728, which pop the head WITHOUT it. The main game thread takes entries while the cache's
 * own thread (started at 0x82463648) frees them: a free that lands inside a pop can link the entry just taken back
 * into the list, and the same entry is then handed out twice and freed twice. The list ends up pointing into an
 * entry's vtable (the main thread's write of 0x820F9DD4, read-only data) or an entry in use gets a list link for its
 * vtable (a call to guest 0x3 on another thread): the crash at the race start, 1 console race in 77 and one PC poison
 * race (docs/ssasr-notes.md, "The race-start crash").
 *
 * The hooks put the pop under the same critical section: taken before the pool's head is loaded, given back on the
 * pop's empty exit or after the new head is stored. Nothing inside calls anything. With ssasr_pool_lock off (or a
 * section not initialised yet) they do nothing: the game's code as it was.
 */
#pragma once

#include <rex/ppc.h>

// Before `lis r11,-32114` at 0x824619F8 / 0x82461770: the cache's critical section entered.
void SsasrPoolLock();
// Before the empty pool's `beq` at 0x82461A08 / 0x82461780: given back when the head (r28 / r27) is null.
void SsasrPoolUnlockIfEmpty(PPCRegister& head);
// Before the pop's last `beq` at 0x82461A24 / 0x8246179C (never taken: the head was not null): given back.
void SsasrPoolUnlock();

// ssasr-nx (2026-11-27, batch 5's N18; ssasr_tags_narrow): at the entry of the D3D library's two pending processors
// (sub_8212DAA8, sub_82134E60; r3 the device), which set dirty tags from run-time masks: the device's 17 render-state
// chunks marked, so the narrowed map of tags 2.10 and 2.17 never has to stand for their writes. Nothing when it is off.
// (Neither had a console sample in a race.)
void SsasrTagsWide(PPCRegister& r3);
