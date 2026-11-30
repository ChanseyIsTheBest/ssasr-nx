// ssasr-nx (2026-11-30): the light half of the memo natives (cpu/ssasr_memo.h has the design), for the places every
// call passes: the Renut hooks (banjo_renut_select.h: HookScope tells an installed observer about the hook's entry and
// exit) and the copies' store policy for a recording (Recording: every store of the copy's own tree noted).
#pragma once

#include <atomic>
#include <cstdint>

#include <rex/ppc/context.h>

namespace ssasr::memo {

using HookFn = void (*)(PPCContext&, uint8_t*);
struct HookObserver;
extern std::atomic<HookObserver*> g_hook_observer;
void ObserveEnter(HookObserver* o, uint32_t addr, HookFn fn, const PPCContext& ctx);
void ObserveExit(HookObserver* o, const PPCContext& ctx);

// "sub_8212EDA8" -> 0x8212EDA8 (a hook's own name, at compile time).
constexpr uint32_t SubAddr(const char* s) {
  uint32_t v = 0;
  const char* p = (s[0] == 's' && s[1] == 'u' && s[2] == 'b' && s[3] == '_') ? s + 4 : s;
  for (; *p; ++p) {
    const char c = *p;
    const int d = c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'F' ? c - 'A' + 10 : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
    if (d < 0) break;
    v = v << 4 | uint32_t(d);
  }
  return v;
}

// At a Renut hook's entry: nothing unless an observer is installed (a recording is under way somewhere).
struct HookScope {
  HookObserver* o;
  const PPCContext* c;
  [[gnu::always_inline]] HookScope(uint32_t addr, HookFn fn, const PPCContext& ctx)
      : o(g_hook_observer.load(std::memory_order_relaxed)), c(&ctx) {
    if (o) [[unlikely]] ObserveEnter(o, addr, fn, ctx);
  }
  [[gnu::always_inline]] ~HookScope() {
    if (o) [[unlikely]] ObserveExit(o, *c);
  }
  HookScope(const HookScope&) = delete;
  HookScope& operator=(const HookScope&) = delete;
};

// A memo native's three calls (cpu/ssasr_memo.h has the Site), out of line so that the copies, which include this
// header through the hand natives, do not depend on the machinery's own header:
//   MaterialSite(): this game's material set-up site, nullptr when off (cpu/ssasr_memo_sites.cpp);
//   Front(): 0 answered from the cache (the copy is skipped), 1 record (run the copy with Recording, then Back),
//            2 run as usual.
class Site;
Site* MaterialSiteOrNull();
int Front(Site* site, PPCContext& ctx, uint8_t* base);
void Back(Site* site, const PPCContext& ctx);

// The store policy of a recorded run of a memo root's copy (its hand-native slot runs the copy with it on a miss):
// as the production form (banjo::hot::Fast), and every store the copy's own tree makes (the natives in it included:
// they tell the policy too) noted for the recording.
void NoteRecordedStore(uint32_t ea, uint32_t n);
struct Recording {
  [[gnu::always_inline]] bool Note(uint32_t addr, uint32_t len) const {
    NoteRecordedStore(addr, len);
    return true;
  }
  [[gnu::always_inline]] constexpr bool Stopped() const { return false; }
  [[gnu::always_inline]] constexpr bool Open() const { return false; }
  [[gnu::always_inline]] constexpr void Hit(uint32_t) const {}
  [[gnu::always_inline]] constexpr void Hand(uint32_t, uint32_t) const {}
};

}  // namespace ssasr::memo
