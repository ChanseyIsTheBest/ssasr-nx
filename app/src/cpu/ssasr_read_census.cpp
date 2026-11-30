// ssasr-nx (2026-11-30): the read census (cpu/ssasr_read_census.h has what it records and why). PC census builds only
// (CMake SSASR_READ_CENSUS); empty otherwise.
#include "cpu/ssasr_read_census.h"

#if defined(REX_SSASR_READ_CENSUS) && !defined(__SWITCH__)

#include <rex/cvar.h>
#include <rex/frame_latency.h>
#include <rex/logging.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <mutex>
#include <string>
#include <vector>

REXCVAR_DEFINE_STRING(ssasr_read_census_roots, "8246AC00", "SSASR/Diagnostics",
                      "Read census (SSASR_READ_CENSUS builds): the root functions whose calls are recorded (up to four "
                      "guest addresses, comma-separated; read at the first call of sub_8246AC00 or of the list's own)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_STRING(ssasr_read_census_at, "", "SSASR/Diagnostics",
                      "Read census: the capture windows' start times, in seconds after the game started "
                      "(comma-separated, rising; empty: no window)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_INT32(ssasr_read_census_frames, 8, "SSASR/Diagnostics",
                     "Read census: the frames of each capture window (from the first Swap after its start)")
    .range(1, 600)
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_STRING(ssasr_read_census_dir, "read_census", "SSASR/Diagnostics",
                      "Read census: the folder of the window files rc_w<N>.bin (made if missing)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

thread_local int g_rex_read_census = 0;

namespace renut::gpu::native {
uint32_t GlobalDevice();  // d3d/hooks/device.cpp: the D3D device the game draws with (VdGlobalDevice)
}

namespace ssasr::read_census {

uint32_t g_roots[4] = {0x8246AC00u, 0, 0, 0};

namespace {

constexpr uint32_t kFileMagic = 0x43525353u;  // "SSRC"
constexpr uint32_t kCallMagic = 0x4C4C4143u;  // "CALL"
constexpr uint32_t kVersion = 2;  // 2026-11-30: each access tagged with the copy that made it
constexpr uint32_t kDeviceBytes = 0x5F00;      // d3d/d3d.h kDeviceAllocSize
constexpr uint32_t kStackBelow = 0x40000;      // the call's own frames: [r1 - 256 KB, r1) at its entry
constexpr uint32_t kSlotBits = 16;             // 65,536 words a call (an overflow is counted, its words left out)
constexpr uint32_t kProbeLimit = 64;

const auto g_t0 = std::chrono::steady_clock::now();
uint8_t* g_base = nullptr;

struct Slot {
  uint32_t word = 0, gen = 0;
  uint8_t rmask = 0, wmask = 0;
  uint32_t writer = 0;  // the copy that wrote it last
};
struct Word {  // a read (its bytes before the call wrote them) or a write (the bytes, their value at the return)
  uint32_t ea, mask;
  uint8_t value[4];
  uint32_t who;  // the copy that read it first / wrote it last
};
struct Hook {
  uint32_t addr, at;  // 'at': the reads recorded before it (the order of the hooks among the reads)
  uint32_t who, pad;  // the copy that called it
  uint64_t r[6];      // r3-r8
  uint64_t f1;
};
struct Dev {
  uint32_t offset;
  uint8_t before[4], after[4];
};

struct Call {
  std::vector<Slot> slots = std::vector<Slot>(size_t(1) << kSlotBits);
  uint32_t gen = 0;
  uint32_t root = 0, r1 = 0, device = 0, flags = 0, thread = 0;
  uint64_t regs[8] = {}, fregs[8] = {};
  std::vector<Word> reads, writes;
  std::vector<uint32_t> written, enters;
  std::vector<uint32_t> stack;  // the copies entered and not yet returned (the root first)
  std::vector<Hook> hooks;
  std::vector<uint8_t> device_before = std::vector<uint8_t>(kDeviceBytes);
};
thread_local Call* t_call = nullptr;
std::atomic<uint32_t> g_threads{0};
thread_local uint32_t t_thread = ~0u;

std::mutex g_mutex;
bool g_ready = false;
std::vector<double> g_at;
size_t g_next = 0;
uint32_t g_frames = 8;
std::string g_dir;
enum class State { kIdle, kArmed, kActive } g_state = State::kIdle;
uint64_t g_arm_frame = 0, g_first_frame = 0;
std::vector<uint8_t> g_buf;
uint64_t g_calls = 0, g_reads = 0, g_writes = 0, g_hooks = 0, g_overflows = 0;

double Elapsed() {
  return std::chrono::duration<double>(std::chrono::steady_clock::now() - g_t0).count();
}

uint8_t* Host(uint32_t ea) {
  return g_base + ea + (ea >= 0xE0000000u ? 0x1000u : 0u);  // REX_PHYS_HOST_OFFSET on the PC
}

std::vector<uint32_t> ParseHexList(const std::string& text) {
  std::vector<uint32_t> out;
  size_t i = 0;
  while (i < text.size()) {
    size_t j = text.find(',', i);
    if (j == std::string::npos) j = text.size();
    std::string item = text.substr(i, j - i);
    while (!item.empty() && item.front() == ' ') item.erase(item.begin());
    while (!item.empty() && item.back() == ' ') item.pop_back();
    if (item.rfind("sub_", 0) == 0) item = item.substr(4);
    if (item.rfind("0x", 0) == 0 || item.rfind("0X", 0) == 0) item = item.substr(2);
    if (!item.empty()) out.push_back(uint32_t(std::stoul(item, nullptr, 16)));
    i = j + 1;
  }
  return out;
}

void Init() {
  const auto roots = ParseHexList(REXCVAR_GET(ssasr_read_census_roots));
  for (size_t k = 0; k < 4; ++k) g_roots[k] = k < roots.size() ? roots[k] : 0;
  const std::string at = REXCVAR_GET(ssasr_read_census_at);
  size_t i = 0;
  while (i < at.size()) {
    size_t j = at.find(',', i);
    if (j == std::string::npos) j = at.size();
    const std::string item = at.substr(i, j - i);
    if (item.find_first_not_of(' ') != std::string::npos) g_at.push_back(std::stod(item));
    i = j + 1;
  }
  g_frames = uint32_t(REXCVAR_GET(ssasr_read_census_frames));
  g_dir = REXCVAR_GET(ssasr_read_census_dir);
  std::error_code ec;
  std::filesystem::create_directories(g_dir, ec);
  REXLOG_INFO("[census] read census: roots {:08X} {:08X} {:08X} {:08X}, {} windows of {} frames, into {}", g_roots[0],
              g_roots[1], g_roots[2], g_roots[3], g_at.size(), g_frames, g_dir);
  g_ready = true;
}

template <class T>
void Put(const T& v) {
  const auto* p = reinterpret_cast<const uint8_t*>(&v);
  g_buf.insert(g_buf.end(), p, p + sizeof(T));
}
template <class T>
void PutAll(const std::vector<T>& v) {
  const auto* p = reinterpret_cast<const uint8_t*>(v.data());
  g_buf.insert(g_buf.end(), p, p + v.size() * sizeof(T));
}

void StartWindow(uint64_t frame) {
  g_state = State::kActive;
  g_first_frame = frame;
  g_buf.clear();
  g_calls = g_reads = g_writes = g_hooks = g_overflows = 0;
  Put(kFileMagic);
  Put(kVersion);
  Put(uint32_t(g_next));
  Put(g_frames);
  Put(frame);
  Put(uint64_t(Elapsed() * 1000.0));
  for (uint32_t r : g_roots) Put(r);
}

void FlushWindow() {
  const std::string path = g_dir + "/rc_w" + std::to_string(g_next) + ".bin";
  FILE* f = std::fopen(path.c_str(), "wb");
  if (f) {
    std::fwrite(g_buf.data(), 1, g_buf.size(), f);
    std::fclose(f);
  }
  REXLOG_INFO("[census] read census window {} (at {:.0f} s, frames {}-{}): {} calls, {} reads, {} writes, {} hook calls, "
              "{} overflows; {} bytes {} {}",
              g_next, g_at[g_next], g_first_frame, g_first_frame + g_frames - 1, g_calls, g_reads, g_writes, g_hooks,
              g_overflows, g_buf.size(), f ? "into" : "NOT WRITTEN to", path);
  g_buf.clear();
  g_buf.shrink_to_fit();
  g_state = State::kIdle;
  ++g_next;
}

// Whether a root's outermost call now starts a record (the window's state moves at the roots' calls).
bool WindowWantsCall() {
  if (g_next >= g_at.size()) return false;
  const uint64_t frame = rex::latency::SwapCount();
  if (g_state == State::kIdle) {
    if (Elapsed() < g_at[g_next]) return false;
    g_state = State::kArmed;
    g_arm_frame = frame;
  }
  if (g_state == State::kArmed) {
    if (frame == g_arm_frame) return false;
    StartWindow(frame);
  }
  if (frame >= g_first_frame + g_frames) {
    FlushWindow();
    return false;
  }
  return true;
}

Slot* SlotOf(Call& c, uint32_t word) {
  uint32_t h = ((word >> 2) * 0x9E3779B1u) >> (32 - kSlotBits);
  for (uint32_t probe = 0; probe < kProbeLimit; ++probe, h = (h + 1) & ((1u << kSlotBits) - 1)) {
    Slot& s = c.slots[h];
    if (s.gen != c.gen) {
      s = Slot{word, c.gen, 0, 0};
      return &s;
    }
    if (s.word == word) return &s;
  }
  c.flags |= 1;  // overflow: this word is left out
  return nullptr;
}

void Access(Call& c, uint32_t ea, uint32_t n, bool write) {
  if (ea < c.r1 && ea >= c.r1 - kStackBelow) return;  // the call's own frames
  const uint64_t end = uint64_t(ea) + n;
  for (uint64_t w = ea & ~3u; w < end; w += 4) {
    const uint32_t lo = uint32_t(std::max<uint64_t>(ea, w) - w);
    const uint32_t hi = uint32_t(std::min<uint64_t>(end, w + 4) - w);
    const uint8_t mask = uint8_t(((1u << hi) - 1) & ~((1u << lo) - 1));
    Slot* s = SlotOf(c, uint32_t(w));
    if (!s) continue;
    const uint32_t who = c.stack.empty() ? 0 : c.stack.back();
    if (write) {
      if (!s->wmask) c.written.push_back(uint32_t(w));
      s->wmask |= mask;
      s->writer = who;
    } else {
      const uint8_t ext = uint8_t(mask & ~(s->rmask | s->wmask));
      if (ext) {
        Word r{uint32_t(w), ext, {}, who};
        std::memcpy(r.value, Host(uint32_t(w)), 4);
        c.reads.push_back(r);
      }
      s->rmask |= mask;
    }
  }
}

}  // namespace

uint8_t EnterSlow(uint32_t addr, const PPCContext& ctx, uint8_t* base) {
  if (g_rex_read_census) {  // inside a record on this thread: the copy's entry is noted and it tags what it does
    if (!t_call) return 0;
    t_call->enters.push_back(addr);
    t_call->stack.push_back(addr);
    return 2;
  }
  if (addr != g_roots[0] && addr != g_roots[1] && addr != g_roots[2] && addr != g_roots[3]) return 0;
  {
    std::lock_guard<std::mutex> lock(g_mutex);
    if (!g_ready) {
      Init();
      if (addr != g_roots[0] && addr != g_roots[1] && addr != g_roots[2] && addr != g_roots[3]) return 0;
    }
    if (!WindowWantsCall()) return 0;
  }
  g_base = base;
  if (!t_call) t_call = new Call();
  if (t_thread == ~0u) t_thread = g_threads.fetch_add(1);
  Call& c = *t_call;
  if (++c.gen == 0) {  // the generations wrapped: clear the table once
    for (Slot& s : c.slots) s.gen = 0;
    c.gen = 1;
  }
  c.root = addr;
  c.r1 = ctx.r1.u32;
  c.flags = 0;
  c.thread = t_thread;
  const uint64_t regs[8] = {ctx.r3.u64, ctx.r4.u64, ctx.r5.u64, ctx.r6.u64, ctx.r7.u64, ctx.r8.u64, ctx.r9.u64,
                            ctx.r10.u64};
  const uint64_t fregs[8] = {ctx.f1.u64, ctx.f2.u64, ctx.f3.u64, ctx.f4.u64, ctx.f5.u64, ctx.f6.u64, ctx.f7.u64,
                             ctx.f8.u64};
  std::memcpy(c.regs, regs, sizeof(regs));
  std::memcpy(c.fregs, fregs, sizeof(fregs));
  c.reads.clear();
  c.writes.clear();
  c.written.clear();
  c.enters.clear();
  c.hooks.clear();
  c.stack.assign(1, addr);
  c.device = renut::gpu::native::GlobalDevice();
  if (c.device) std::memcpy(c.device_before.data(), Host(c.device), kDeviceBytes);
  g_rex_read_census = 1;
  return 1;
}

void PopCopy() {
  if (t_call && t_call->stack.size() > 1) t_call->stack.pop_back();
}

void ExitSlow(const PPCContext& ctx) {
  g_rex_read_census = 0;
  Call& c = *t_call;
  for (uint32_t w : c.written) {
    Slot* s = SlotOf(c, w);
    Word out{w, s ? s->wmask : 0u, {}, s ? s->writer : 0u};
    std::memcpy(out.value, Host(w), 4);
    c.writes.push_back(out);
  }
  std::vector<Dev> dev;
  if (c.device) {
    const uint8_t* now = Host(c.device);
    for (uint32_t o = 0; o < kDeviceBytes; o += 4) {
      if (std::memcmp(now + o, c.device_before.data() + o, 4) == 0) continue;
      Dev d{o, {}, {}};
      std::memcpy(d.before, c.device_before.data() + o, 4);
      std::memcpy(d.after, now + o, 4);
      dev.push_back(d);
    }
  }
  std::lock_guard<std::mutex> lock(g_mutex);
  if (g_state != State::kActive) return;  // the window was written meanwhile (another thread's root)
  const uint64_t frame = rex::latency::SwapCount();
  Put(kCallMagic);
  Put(c.root);
  Put(uint32_t(frame - g_first_frame));
  Put(uint32_t(g_calls));
  Put(c.thread);
  Put(c.r1);
  Put(c.device);
  Put(c.flags);
  for (uint64_t r : c.regs) Put(r);
  for (uint64_t f : c.fregs) Put(f);
  Put(ctx.r3.u64);
  Put(uint32_t(c.reads.size()));
  Put(uint32_t(c.writes.size()));
  Put(uint32_t(c.hooks.size()));
  Put(uint32_t(c.enters.size()));
  Put(uint32_t(dev.size()));
  PutAll(c.reads);
  PutAll(c.writes);
  PutAll(c.hooks);
  PutAll(c.enters);
  PutAll(dev);
  ++g_calls;
  g_reads += c.reads.size();
  g_writes += c.writes.size();
  g_hooks += c.hooks.size();
  g_overflows += c.flags & 1;
}

void NoteHookSlow(const char* name, const PPCContext& ctx) {
  if (!t_call) return;
  uint32_t addr = 0;
  const char* p = std::strncmp(name, "sub_", 4) == 0 ? name + 4 : name;
  for (; *p; ++p) {
    const char ch = *p;
    const int v = ch >= '0' && ch <= '9' ? ch - '0' : ch >= 'A' && ch <= 'F' ? ch - 'A' + 10 : ch >= 'a' && ch <= 'f' ? ch - 'a' + 10 : -1;
    if (v < 0) break;
    addr = addr << 4 | uint32_t(v);
  }
  Hook h{addr, uint32_t(t_call->reads.size()), t_call->stack.empty() ? 0u : t_call->stack.back(), 0,
         {ctx.r3.u64, ctx.r4.u64, ctx.r5.u64, ctx.r6.u64, ctx.r7.u64, ctx.r8.u64}, ctx.f1.u64};
  t_call->hooks.push_back(h);
}

}  // namespace ssasr::read_census

extern "C" void RexReadCensusAccess(uint32_t ea, uint32_t n, int write) {
  if (ssasr::read_census::t_call) ssasr::read_census::Access(*ssasr::read_census::t_call, ea, n, write != 0);
}

extern "C" void RexReadCensusPtr(const void* p, uint32_t n, int write) {
  using namespace ssasr::read_census;
  if (!t_call || !g_base) return;
  const auto* b = static_cast<const uint8_t*>(p);
  if (b < g_base) return;
  const uint64_t off = uint64_t(b - g_base);
  if (off >= 0x100001000ull) return;  // host memory (a local vector)
  const uint32_t ea = uint32_t(off >= 0xE0001000ull ? off - 0x1000u : off);
  Access(*t_call, ea, n, write != 0);
}

#endif
