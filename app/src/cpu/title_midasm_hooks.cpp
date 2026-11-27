// ssasr-nx (2026-11-27, the race-start crash): the material cache's entry pools popped under the cache's own critical
// section (src/title_midasm_hooks.h says why).
#include "title_midasm_hooks.h"

#include <atomic>

#include <rex/cvar.h>
#include <rex/kernel/xboxkrnl/rtl.h>
#include <rex/logging.h>

#include "renut_engine/gpu/d3d/d3d_native.h"  // ssasr-nx (2026-11-27, N18): the touch marks

REXCVAR_DEFINE_BOOL(ssasr_pool_lock, true, "SSASR/Fixes",
                    "The material cache's entry pools (sub_824619B0, sub_82461728) popped under the critical section "
                    "their frees take (0x828C7238): the main thread's pops and the cache thread's frees no longer "
                    "interleave (the race-start crash). Off: the game's own unlocked pop")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

namespace {

constexpr uint32_t kCacheLock = 0x828C7238;

// Read once (the lock and its release must agree for the whole run).
bool PoolLockOn() {
  static const bool on = REXCVAR_GET(ssasr_pool_lock);
  return on;
}

// This thread holds the section for a pop (nothing calls out between the hooks, so one flag a thread is enough).
thread_local bool t_held = false;

}  // namespace

void SsasrPoolLock() {
  if (!PoolLockOn()) return;
  t_held = rex::kernel::xboxkrnl::xeRtlEnterCriticalSectionAt(kCacheLock);
  static std::atomic<bool> said{false};
  if (t_held && !said.exchange(true, std::memory_order_relaxed)) [[unlikely]]
    REXLOG_INFO("[fix] the material cache's entry pools are popped under their critical section {:08X} "
                "(ssasr_pool_lock; the race-start crash)",
                kCacheLock);
}

void SsasrPoolUnlockIfEmpty(PPCRegister& head) {
  if (t_held && head.u32 == 0) {
    t_held = false;
    rex::kernel::xboxkrnl::xeRtlLeaveCriticalSectionAt(kCacheLock);
  }
}

void SsasrPoolUnlock() {
  if (t_held) {
    t_held = false;
    rex::kernel::xboxkrnl::xeRtlLeaveCriticalSectionAt(kCacheLock);
  }
}

void SsasrTagsWide(PPCRegister& r3) {
  namespace native = ::renut::gpu::native;
  if (!native::g_tags_narrow) return;
  const u32 slot = native::TouchSlotOf(r3.u32);
  native::g_touch[slot].chunks |= native::kStateTagChunks;
  if (slot == native::g_log_slot) native::g_log_raw |= native::kStateTagChunks;  // (F1: copied raw)
}
