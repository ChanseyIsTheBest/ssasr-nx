// ssasr-nx (2026-11-30): this game's memo sites (cpu/ssasr_memo.h has the machinery): the material set-up
// (sub_8246AC00), behind its hand-native slot (cpu/hot/banjo_hand_natives.h n_8246AC00). Off by default: its key and
// outputs come from the read census (docs/ssasr-notes.md, "The read census and memo natives").
#include "cpu/ssasr_memo.h"

#include <rex/cvar.h>
#include <rex/logging.h>

#include <chrono>
#include <mutex>

REXCVAR_DEFINE_STRING(ssasr_memo_material, "off", "SSASR/Memo",
                      "The material set-up's memo native (sub_8246AC00): off; on (a call whose key was seen before is "
                      "answered from what that call did: its Direct3D hook calls made again, its output words and "
                      "registers written back); verify (every such call runs for real too and is compared with the "
                      "cached answer; a difference turns the memo off for the run)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_STRING(ssasr_memo_material_key, "r3, r4, r5, r6, r7, r8, r9, r10", "SSASR/Memo",
                      "The material memo's key (cpu/ssasr_memo.h ItemList: registers and guest memory reached from "
                      "them, e.g. \"r3, [r3+0x5C]:4, [[r3+8]+0x10]:16\")")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_STRING(ssasr_memo_material_outputs, "", "SSASR/Memo",
                      "The material memo's output regions beyond its copy's own stores (which the recorded run notes): "
                      "guest memory the functions it calls write (\"[0x40001000]:0x3258, always [r4+0x20]:64\")")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_INT32(ssasr_memo_material_sets, 12, "SSASR/Memo",
                     "The material memo's cache: 2 x 2^N entries")
    .range(4, 20)
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(ssasr_memo_selftest, true, "SSASR/Memo",
                    "The memo machinery's self-test at the first memo call (a host buffer as the guest window; the "
                    "\"[memo] self-test\" line)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

namespace ssasr::memo {

namespace {
Site g_material("material set-up", 0x8246AC00u);
std::once_flag g_once;
std::chrono::steady_clock::time_point g_last_report;
std::mutex g_report_mutex;
}  // namespace

std::atomic<Site*> g_material_site{reinterpret_cast<Site*>(1)};

Site* InitMaterialSite() {
  std::call_once(g_once, [] {
    if (REXCVAR_GET(ssasr_memo_selftest)) {
      const std::string fails = SelfTest();
      if (fails.empty())
        REXLOG_INFO("[memo] self-test: passed");
      else
        REXLOG_WARN("[memo] self-test FAILED: {}", fails);
    }
    const std::string mode = REXCVAR_GET(ssasr_memo_material);
    const Site::Mode m = mode == "on" ? Site::Mode::kOn : mode == "verify" ? Site::Mode::kVerify : Site::Mode::kOff;
    Site* site = nullptr;
    if (m != Site::Mode::kOff &&
        g_material.Configure(REXCVAR_GET(ssasr_memo_material_key), REXCVAR_GET(ssasr_memo_material_outputs), m,
                             uint32_t(REXCVAR_GET(ssasr_memo_material_sets))))
      site = &g_material;
    g_last_report = std::chrono::steady_clock::now();
    g_material_site.store(site, std::memory_order_release);
  });
  return g_material_site.load(std::memory_order_acquire);
}

Site* MaterialSiteOrNull() { return MaterialSite(); }
int Front(Site* site, PPCContext& ctx, uint8_t* base) { return int(site->Front(ctx, base)); }
void Back(Site* site, const PPCContext& ctx) { site->Back(ctx); }

// Every few thousand calls: the 10 s report line.
void MaybeReport(Site& site) {
  std::lock_guard<std::mutex> lock(g_report_mutex);
  const auto now = std::chrono::steady_clock::now();
  if (now - g_last_report < std::chrono::seconds(10)) return;
  g_last_report = now;
  REXLOG_INFO("{}", site.Report());
}

}  // namespace ssasr::memo
