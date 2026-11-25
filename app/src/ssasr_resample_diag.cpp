// ssasr-nx (2026-11-25): a diagnostic for the hang of docs/ssasr-notes.md ("A hang"): Sonic & SEGA All-Stars Racing's
// own s16 -> float resampler for a voice (sub_82374AA0, reached through the pointer at its voice object + 80 from
// sub_8235D550 on the audio thread F800004C) never returns when its state holds a NaN: its position step is
// `frac += rate - trunc(rate); while (frac >= 1) { frac -= 1; pos++; }`, and `bge` after `fcmpu` is taken for an
// unordered compare on the Xenon as here, so a NaN (or an infinite or a huge) rate or position loops for good while the
// thread holds the audio lock; the main thread then waits on it (seen under lldb in hang2 / hang3: xmm registers
// holding 0x7FC00000 in that loop).
//
// The state (r3) is the voice object + 40: +0 the s16 source, +4 the float destination, +8 a history buffer, +12 the
// position's fraction (float), +16 the rate (float), +24 a count, +28 the output count, +36 the integer position.
// With ssasr_diag_resample_nan on, each call first reads +12 and +16; the first ones that are NaN, infinite or past
// 2^24 are logged with the voice object's words (state - 40 .. state + 216) and the call's LR. Nothing is changed:
// the call goes on to the game's own function. Off by default (no cost in the shipped builds).
#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc.h>

#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string>

REXCVAR_DEFINE_BOOL(ssasr_diag_resample_nan, false, "SSASR/Diagnostics",
                    "Log the game's resampler (sub_82374AA0) being entered with a NaN, infinite or huge rate or "
                    "position, with its voice object's words (the audio-thread hang)");

namespace {

uint32_t GuestU32(uint8_t* base, uint32_t address) {
  uint32_t v;
  std::memcpy(&v, base + address, 4);
  return __builtin_bswap32(v);
}

float AsFloat(uint32_t bits) {
  float f;
  std::memcpy(&f, &bits, 4);
  return f;
}

bool Bad(float f) { return !std::isfinite(f) || std::fabs(f) >= 16777216.0f; }

std::atomic<uint32_t> g_logged{0};
std::atomic<uint64_t> g_calls{0};

}  // namespace

REX_EXTERN(__imp__sub_82374AA0);
REX_HOOK_RAW(sub_82374AA0) {
  if (REXCVAR_GET(ssasr_diag_resample_nan)) [[unlikely]] {
    const uint64_t n = g_calls.fetch_add(1, std::memory_order_relaxed) + 1;
    const uint32_t state = ctx.r3.u32;
    const uint32_t frac_bits = GuestU32(base, state + 12);
    const uint32_t rate_bits = GuestU32(base, state + 16);
    const float frac = AsFloat(frac_bits), rate = AsFloat(rate_bits);
    if ((Bad(frac) || Bad(rate)) && g_logged.fetch_add(1, std::memory_order_relaxed) < 8) {
      std::string words;
      const uint32_t object = state - 40;
      for (uint32_t off = 0; off < 256; off += 4) {
        if (off % 32 == 0) words += fmt::format("\n  +{:03X}:", off);
        words += fmt::format(" {:08X}", GuestU32(base, object + off));
      }
      REXLOG_ERROR("[ssasr diag] resampler sub_82374AA0 entered with rate {} ({:08X}) and position fraction {} "
                   "({:08X}) at call {}; voice object {:08X}, state {:08X}, LR {:08X}; the object's words:{}",
                   rate, rate_bits, frac, frac_bits, n, object, state, uint32_t(ctx.lr), words);
    }
  }
  __imp__sub_82374AA0(ctx, base);
}
