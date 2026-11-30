// ssasr-nx (2026-11-30): memo natives (cpu/ssasr_memo.h has the design).
#include "cpu/ssasr_memo.h"

#include <rex/frame_latency.h>
#include <rex/logging.h>
#include <rex/system/xmemory.h>

#include <algorithm>
#include <cctype>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <map>

#if defined(__clang__) || defined(__GNUC__)
#pragma GCC diagnostic ignored "-Winvalid-offsetof"
#endif

namespace ssasr::memo {

std::atomic<HookObserver*> g_hook_observer{nullptr};
// The recording under way (one at a time, on the thread that runs the recorded copy): the Recording policy's stores.
Recorder* g_active_recorder = nullptr;

void ObserveEnter(HookObserver* o, uint32_t addr, HookFn fn, const PPCContext& ctx) { o->Enter(addr, fn, ctx); }
void ObserveExit(HookObserver* o, const PPCContext& ctx) { o->Exit(ctx); }
void NoteRecordedStore(uint32_t ea, uint32_t n) {
  if (g_active_recorder) g_active_recorder->NoteStore(ea, n);
}

namespace {

PPCRegister& Gpr(PPCContext& c, unsigned n) {
  switch (n) {
    case 0: return c.r0;   case 1: return c.r1;   case 2: return c.r2;   case 3: return c.r3;
    case 4: return c.r4;   case 5: return c.r5;   case 6: return c.r6;   case 7: return c.r7;
    case 8: return c.r8;   case 9: return c.r9;   case 10: return c.r10; case 11: return c.r11;
    case 12: return c.r12; case 13: return c.r13; case 14: return c.r14; case 15: return c.r15;
    case 16: return c.r16; case 17: return c.r17; case 18: return c.r18; case 19: return c.r19;
    case 20: return c.r20; case 21: return c.r21; case 22: return c.r22; case 23: return c.r23;
    case 24: return c.r24; case 25: return c.r25; case 26: return c.r26; case 27: return c.r27;
    case 28: return c.r28; case 29: return c.r29; case 30: return c.r30; default: return c.r31;
  }
}
PPCRegister& Fpr(PPCContext& c, unsigned n) {
  switch (n) {
    case 0: return c.f0;   case 1: return c.f1;   case 2: return c.f2;   case 3: return c.f3;
    case 4: return c.f4;   case 5: return c.f5;   case 6: return c.f6;   case 7: return c.f7;
    case 8: return c.f8;   case 9: return c.f9;   case 10: return c.f10; case 11: return c.f11;
    case 12: return c.f12; case 13: return c.f13; case 14: return c.f14; case 15: return c.f15;
    case 16: return c.f16; case 17: return c.f17; case 18: return c.f18; case 19: return c.f19;
    case 20: return c.f20; case 21: return c.f21; case 22: return c.f22; case 23: return c.f23;
    case 24: return c.f24; case 25: return c.f25; case 26: return c.f26; case 27: return c.f27;
    case 28: return c.f28; case 29: return c.f29; case 30: return c.f30; default: return c.f31;
  }
}
const PPCRegister& Gpr(const PPCContext& c, unsigned n) { return Gpr(const_cast<PPCContext&>(c), n); }
const PPCRegister& Fpr(const PPCContext& c, unsigned n) { return Fpr(const_cast<PPCContext&>(c), n); }

uint32_t LoadBE32(uint8_t* base, uint32_t ea) {
  uint32_t v;
  std::memcpy(&v, GuestHost(base, ea), 4);
  return __builtin_bswap32(v);
}

// The callee-saved fields' byte ranges in PPCContext (rex/ppc/context.h's non-volatile set, and r1, r2, r13, lr, msr).
struct Range {
  size_t begin, end;
};
std::vector<Range> CalleeSavedRanges() {
  std::vector<Range> r;
  auto field = [&](size_t off, size_t size) { r.push_back({off, off + size}); };
  field(offsetof(PPCContext, r1), sizeof(PPCRegister));
  field(offsetof(PPCContext, r2), sizeof(PPCRegister));
  field(offsetof(PPCContext, r13), sizeof(PPCRegister));
  field(offsetof(PPCContext, r14), offsetof(PPCContext, r31) + sizeof(PPCRegister) - offsetof(PPCContext, r14));
  field(offsetof(PPCContext, lr), sizeof(uint64_t));
  field(offsetof(PPCContext, msr), sizeof(uint32_t));
  field(offsetof(PPCContext, cr2), offsetof(PPCContext, cr4) + sizeof(PPCCRRegister) - offsetof(PPCContext, cr2));
  field(offsetof(PPCContext, fpscr), sizeof(PPCFPSCRRegister));
  field(offsetof(PPCContext, last_indirect_target), sizeof(uint32_t));
  field(offsetof(PPCContext, f14), offsetof(PPCContext, f31) + sizeof(PPCRegister) - offsetof(PPCContext, f14));
  field(offsetof(PPCContext, v14), offsetof(PPCContext, v31) + sizeof(PPCVRegister) - offsetof(PPCContext, v14));
  field(offsetof(PPCContext, v64), offsetof(PPCContext, v127) + sizeof(PPCVRegister) - offsetof(PPCContext, v64));
  return r;
}
bool InRanges(const std::vector<Range>& rs, size_t off) {
  for (const Range& x : rs)
    if (off >= x.begin && off < x.end) return true;
  return false;
}
const std::vector<Range>& Saved() {
  static const std::vector<Range> r = CalleeSavedRanges();
  return r;
}

// Recursive descent over one item's text (no spaces): an address expression is a term with an optional +/- offset;
// a term is rN, a hex constant, or [address expression] (a pointer loaded there).
struct Parser {
  const std::string& s;
  size_t i = 0;
  std::string error;
  bool Eat(char ch) {
    if (i < s.size() && s[i] == ch) {
      ++i;
      return true;
    }
    return false;
  }
  bool Number(int64_t& v) {
    const size_t start = i;
    bool hex = false;
    if (s.compare(i, 2, "0x") == 0 || s.compare(i, 2, "0X") == 0) {
      i += 2;
      hex = true;
    }
    const size_t digits = i;
    while (i < s.size() && (std::isxdigit(uint8_t(s[i])))) ++i;
    if (i == digits) {
      i = start;
      return false;
    }
    v = int64_t(std::stoull(s.substr(digits, i - digits), nullptr, hex ? 16 : 10));
    return true;
  }
  bool Reg(char letter, uint8_t& n) {
    if (i + 1 < s.size() && s[i] == letter && std::isdigit(uint8_t(s[i + 1]))) {
      ++i;
      int64_t v = 0;
      const size_t start = i;
      while (i < s.size() && std::isdigit(uint8_t(s[i]))) ++i;
      v = std::stoll(s.substr(start, i - start));
      if (v > 31) {
        error = "register past 31";
        return false;
      }
      n = uint8_t(v);
      return true;
    }
    return false;
  }
  // Fills the item's base and its offset chain; 'offs' gets one offset per load and the last one.
  bool Address(Item& it, std::vector<int32_t>& offs) {
    if (Eat('[')) {
      std::vector<int32_t> inner;
      if (!Address(it, inner) || !Eat(']')) {
        if (error.empty()) error = "a bracket not closed";
        return false;
      }
      offs = inner;
      offs.push_back(0);  // the loaded pointer's own offset follows
    } else if (Reg('r', it.reg)) {
      offs.push_back(0);
    } else {
      int64_t v = 0;
      if (!Number(v)) {
        error = "expected rN, a constant or [";
        return false;
      }
      it.reg = 0xFF;
      it.addr = uint32_t(v);
      offs.push_back(0);
    }
    if (i < s.size() && (s[i] == '+' || s[i] == '-')) {
      const bool minus = s[i] == '-';
      ++i;
      int64_t v = 0;
      if (!Number(v)) {
        error = "expected an offset";
        return false;
      }
      offs.back() += int32_t(minus ? -v : v);
    }
    return true;
  }
};

}  // namespace

size_t RegBegin() { return offsetof(PPCContext, r3); }
size_t RegEnd() { return offsetof(PPCContext, v127) + sizeof(PPCVRegister); }
bool CalleeSaved(size_t off) { return InRanges(Saved(), off); }

bool Item::Address(const PPCContext& ctx, uint8_t* base, uint32_t& ea) const {
  uint32_t v = reg == 0xFF ? addr : Gpr(ctx, reg).u32;
  for (uint8_t d = 0; d < derefs; ++d) {
    v = LoadBE32(base, v + uint32_t(off[d]));
    if (!v) return false;
  }
  ea = v + uint32_t(off[derefs]);
  return true;
}

bool ItemList::Parse(const std::string& spec, std::string* error) {
  items.clear();
  text = spec;
  std::string clean;
  for (char ch : spec)
    if (ch != ' ' && ch != '\t') clean += ch;
  size_t start = 0;
  while (start < clean.size()) {
    size_t end = start;
    int depth = 0;
    while (end < clean.size() && (clean[end] != ',' || depth)) {
      if (clean[end] == '[') ++depth;
      if (clean[end] == ']') --depth;
      ++end;
    }
    std::string one = clean.substr(start, end - start);
    start = end + 1;
    if (one.empty()) continue;
    Item it;
    if (one.rfind("always", 0) == 0) {
      it.always = true;
      one = one.substr(6);
    }
    Parser p{one};
    if (p.Reg('r', it.reg)) {
      it.kind = Item::kGpr;
    } else if (p.Reg('f', it.reg)) {
      it.kind = Item::kFpr;
    } else if (p.Eat('[')) {
      it.kind = Item::kMem;
      std::vector<int32_t> offs;
      if (!p.Address(it, offs) || !p.Eat(']')) {
        if (error) *error = "'" + one + "': " + (p.error.empty() ? "a bracket not closed" : p.error);
        return false;
      }
      if (offs.size() > 3) {
        if (error) *error = "'" + one + "': more than two loaded pointers";
        return false;
      }
      it.derefs = uint8_t(offs.size() - 1);
      for (size_t k = 0; k < offs.size(); ++k) it.off[k] = offs[k];
      if (p.Eat(':')) {
        int64_t n = 0;
        if (!p.Number(n) || n <= 0 || n > 65536) {
          if (error) *error = "'" + one + "': a size of 1 to 65536 bytes";
          return false;
        }
        it.size = uint32_t(n);
      }
    } else {
      if (error) *error = "'" + one + "': expected rN, fN or [address]";
      return false;
    }
    if (p.i != one.size()) {
      if (error) *error = "'" + one + "': text after the item";
      return false;
    }
    items.push_back(it);
  }
  return true;
}

void BuildKey(const ItemList& spec, const PPCContext& ctx, uint8_t* base, std::vector<uint8_t>& out) {
  out.clear();
  for (const Item& it : spec.items) {
    if (it.kind == Item::kGpr || it.kind == Item::kFpr) {
      const uint64_t v = it.kind == Item::kGpr ? Gpr(ctx, it.reg).u64 : Fpr(ctx, it.reg).u64;
      const auto* p = reinterpret_cast<const uint8_t*>(&v);
      out.insert(out.end(), p, p + 8);
      continue;
    }
    uint32_t ea = 0;
    if (!it.Address(ctx, base, ea)) {
      out.push_back(0);  // a null pointer on the way
      continue;
    }
    out.push_back(1);
    const uint8_t* p = GuestHost(base, ea);
    out.insert(out.end(), p, p + it.size);
  }
}

uint64_t Hash(const std::vector<uint8_t>& bytes) {
  uint64_t h = 0x9E3779B97F4A7C15ull ^ bytes.size();
  size_t i = 0;
  for (; i + 8 <= bytes.size(); i += 8) {
    uint64_t w;
    std::memcpy(&w, bytes.data() + i, 8);
    h = (h ^ w) * 0xFF51AFD7ED558CCDull;
    h ^= h >> 32;
  }
  for (; i < bytes.size(); ++i) h = (h ^ bytes[i]) * 0x100000001B3ull;
  return h ^ (h >> 29);
}

bool HookCall::operator==(const HookCall& o) const {
  return fn == o.fn && addr == o.addr && f1 == o.f1 && std::memcmp(r, o.r, sizeof(r)) == 0;
}
bool MemWord::operator==(const MemWord& o) const {
  return ea == o.ea && mask == o.mask && std::memcmp(value, o.value, 4) == 0;
}

// ---------------------------------------------------------------------------------------------------------------
// The recorder

void Recorder::Start(Site& site, const PPCContext& ctx, uint8_t* base) {
  site_ = &site;
  ctx_ = &ctx;
  base_ = base;
  depth_ = 0;
  const auto* c = reinterpret_cast<const uint8_t*>(&ctx);
  entry_regs_.assign(c + RegBegin(), c + RegEnd());
  regions_.clear();
  for (const Item& it : site.outputs.items) {
    if (it.kind != Item::kMem) continue;
    Region r;
    if (!it.Address(ctx, base, r.ea)) continue;
    r.ea &= ~3u;
    r.size = (it.size + 3) & ~3u;
    r.always = it.always;
    if (!r.always) {
      const uint8_t* p = GuestHost(base, r.ea);
      r.before.assign(p, p + r.size);
      r.hook_owned.assign(r.size / 4, 0);
    }
    regions_.push_back(std::move(r));
  }
  stores_.clear();
  hooks_.clear();
  g_active_recorder = this;
  g_hook_observer.store(this, std::memory_order_release);
}

void Recorder::Enter(uint32_t addr, HookFn fn, const PPCContext& ctx) {
  if (&ctx != ctx_) return;
  if (depth_++ != 0) return;  // a hook a hook called: the outer one's replay makes it again
  HookCall h;
  h.fn = fn;
  h.addr = addr;
  h.r[0] = ctx.r3.u64;
  h.r[1] = ctx.r4.u64;
  h.r[2] = ctx.r5.u64;
  h.r[3] = ctx.r6.u64;
  h.r[4] = ctx.r7.u64;
  h.r[5] = ctx.r8.u64;
  h.f1 = ctx.f1.u64;
  hooks_.push_back(h);
  for (Region& r : regions_) {
    if (r.always) continue;
    const uint8_t* p = GuestHost(base_, r.ea);
    r.at_hook.assign(p, p + r.size);
  }
}

void Recorder::Exit(const PPCContext& ctx) {
  if (&ctx != ctx_ || depth_ <= 0) return;
  if (--depth_ != 0) return;
  for (Region& r : regions_) {
    if (r.always || r.at_hook.size() != r.size) continue;
    const uint8_t* now = GuestHost(base_, r.ea);
    for (uint32_t o = 0; o < r.size; o += 4)
      if (std::memcmp(now + o, r.at_hook.data() + o, 4) != 0) r.hook_owned[o / 4] = 1;
  }
}

void Recorder::NoteStore(uint32_t ea, uint32_t n) {
  if (site_) stores_.emplace_back(ea, n);
}

bool Recorder::Stop(const PPCContext& ctx, Effect& out, std::string* why) {
  g_hook_observer.store(nullptr, std::memory_order_release);
  g_active_recorder = nullptr;
  Site* site = site_;
  site_ = nullptr;
  out = Effect{};
  if (!site) {
    if (why) *why = "no recording";
    return false;
  }
  if (depth_ != 0) {
    if (why) *why = "a hook did not return";
    return false;
  }
  out.hooks = std::move(hooks_);
  // the registers
  const auto* c = reinterpret_cast<const uint8_t*>(&ctx);
  const size_t b = RegBegin(), e = RegEnd();
  out.regs.bytes.assign(c + b, c + e);
  out.regs.write.assign(e - b, 0);
  for (size_t k = 0; k < e - b; ++k) {
    if (CalleeSaved(b + k)) continue;
    if (out.regs.bytes[k] != entry_regs_[k]) out.regs.write[k] = 1;
  }
  // the memory: the regions' words (the ones that changed, or all of an "always" region) and the stores the store
  // log saw (outside the call's own frames: [r1 - 256 KB, r1) at its entry)
  std::map<uint32_t, uint8_t> masks;
  for (const Region& r : regions_) {
    const uint8_t* now = GuestHost(base_, r.ea);
    for (uint32_t o = 0; o < r.size; o += 4) {
      if (!r.always && r.hook_owned[o / 4]) continue;  // a hook's own output: the replay's hook call makes it
      uint8_t m = 0;
      for (uint32_t k = 0; k < 4; ++k)
        if (r.always || now[o + k] != r.before[o + k]) m |= uint8_t(1u << k);
      if (m) masks[r.ea + o] |= m;
    }
  }
  const uint32_t r1 = ctx.r1.u32, frames = r1 >= 0x40000u ? r1 - 0x40000u : 0u;
  for (const auto& [ea, n] : stores_) {
    if (ea < r1 && ea >= frames) continue;
    const uint64_t end = uint64_t(ea) + n;
    for (uint64_t w = ea & ~3u; w < end; w += 4) {
      const uint32_t lo = uint32_t(std::max<uint64_t>(ea, w) - w);
      const uint32_t hi = uint32_t(std::min<uint64_t>(end, w + 4) - w);
      masks[uint32_t(w)] |= uint8_t(((1u << hi) - 1) & ~((1u << lo) - 1));
    }
  }
  out.words.reserve(masks.size());
  for (const auto& [ea, m] : masks) {
    MemWord w;
    w.ea = ea;
    w.mask = m;
    std::memcpy(w.value, GuestHost(base_, ea), 4);
    out.words.push_back(w);
  }
  stores_.clear();
  return true;
}

// ---------------------------------------------------------------------------------------------------------------
// The site

Site::Site(const char* name_, uint32_t addr_) : name(name_), addr(addr_) {}

bool Site::Configure(const std::string& key_text, const std::string& output_text, Mode m, uint32_t sets_log2) {
  std::string error;
  if (!key.Parse(key_text, &error) || key.items.empty()) {
    REXLOG_WARN("[memo] {} (sub_{:08X}): its key \"{}\": {}: off", name, addr, key_text,
                error.empty() ? "empty" : error);
    mode = Mode::kOff;
    return false;
  }
  if (!outputs.Parse(output_text, &error)) {
    REXLOG_WARN("[memo] {} (sub_{:08X}): its outputs \"{}\": {}: off", name, addr, output_text, error);
    mode = Mode::kOff;
    return false;
  }
  sets_log2_ = std::min<uint32_t>(sets_log2, 20);
  ways_.clear();
  ways_.resize(size_t(2) << sets_log2_);
  recorder_ = std::make_unique<Recorder>();
  mode = m;
  REXLOG_INFO("[memo] {} (sub_{:08X}): {}, key \"{}\", outputs \"{}\", {} entries", name, addr,
              m == Mode::kOn ? "on" : m == Mode::kVerify ? "verify" : "off", key_text, output_text, ways_.size());
  return true;
}

Effect* Site::Lookup(const std::vector<uint8_t>& k, uint64_t h) {
  const size_t set = size_t(h & ((uint64_t(1) << sets_log2_) - 1)) * 2;
  for (size_t w = 0; w < 2; ++w) {
    Way& way = ways_[set + w];
    if (way.effect && way.key == k) return way.effect.get();
  }
  return nullptr;
}

const Effect* Site::LookupForTest(const std::vector<uint8_t>& k) { return Lookup(k, Hash(k)); }

void Site::Keep(const std::vector<uint8_t>& k, uint64_t h, std::unique_ptr<Effect> e) {
  const size_t set = size_t(h & ((uint64_t(1) << sets_log2_) - 1)) * 2;
  Way* target = &ways_[set];
  if (ways_[set].effect && ways_[set + 1].effect) {
    if (ways_[set + 1].effect->frame_used < ways_[set].effect->frame_used) target = &ways_[set + 1];
    stats.evicted.fetch_add(1, std::memory_order_relaxed);
  } else if (ways_[set].effect) {
    target = &ways_[set + 1];
  }
  target->key = k;
  target->effect = std::move(e);
}

Site::Answer Site::Front(PPCContext& ctx, uint8_t* base) {
  if ((stats.calls.fetch_add(1, std::memory_order_relaxed) & 4095) == 4095) MaybeReport(*this);
  if (mode == Mode::kOff || failed_.load(std::memory_order_relaxed)) return Answer::kRun;
  if (recorder_->Active() || g_hook_observer.load(std::memory_order_relaxed)) {
    stats.skipped_nested.fetch_add(1, std::memory_order_relaxed);
    return Answer::kRun;
  }
  BuildKey(key, ctx, base, scratch_key_);
  const uint64_t h = Hash(scratch_key_);
  Effect* e = Lookup(scratch_key_, h);
  const uint32_t frame = uint32_t(rex::latency::SwapCount());
  if (e && mode == Mode::kOn) {
    e->frame_used = frame;
    stats.hits.fetch_add(1, std::memory_order_relaxed);
    Replay(*e, ctx, base);
    return Answer::kAnswered;
  }
  (e ? stats.hits : stats.misses).fetch_add(1, std::memory_order_relaxed);
  if (e) e->frame_used = frame;
  pending_key_ = scratch_key_;
  pending_hash_ = h;
  pending_cached_ = e;
  pending_ctx_ = &ctx;
  pending_base_ = base;
  recorder_->Start(*this, ctx, base);
  return Answer::kRecord;
}

void Site::Back(const PPCContext& ctx) {
  if (!recorder_ || !recorder_->Active() || recorder_->Context() != &ctx) return;
  auto real = std::make_unique<Effect>();
  std::string why;
  const bool ok = recorder_->Stop(ctx, *real, &why);
  pending_ctx_ = nullptr;
  if (pending_cached_) {
    stats.verified.fetch_add(1, std::memory_order_relaxed);
    const std::string diff = ok ? Compare(*pending_cached_, *real, pending_base_) : "not recorded: " + why;
    pending_cached_ = nullptr;
    if (!diff.empty()) {
      stats.differed.fetch_add(1, std::memory_order_relaxed);
      if (logged_differences_++ < 8)
        REXLOG_WARN("[memo] {} (sub_{:08X}): a verified hit differs: {}", name, addr, diff);
      if (!failed_.exchange(true))
        REXLOG_WARN("[memo] {} (sub_{:08X}): OFF for the rest of the run (a cached answer was not the real one)", name,
                    addr);
    }
    return;
  }
  if (!ok) {
    stats.not_kept.fetch_add(1, std::memory_order_relaxed);
    return;
  }
  real->frame_used = uint32_t(rex::latency::SwapCount());
  Keep(pending_key_, pending_hash_, std::move(real));
  stats.kept.fetch_add(1, std::memory_order_relaxed);
}

void Site::Replay(const Effect& e, PPCContext& ctx, uint8_t* base) const {
  // the hook calls set r3-r8 and f1 (and a hook returns in r3): the registers as they were at the entry come back
  // after them, then the recorded call's changes go on top
  auto* c = reinterpret_cast<uint8_t*>(&ctx);
  const size_t b = RegBegin(), end = RegEnd();
  thread_local std::vector<uint8_t> saved;
  saved.assign(c + b, c + end);
  const uint64_t r1 = ctx.r1.u64;
  for (const HookCall& h : e.hooks) {
    ctx.r3.u64 = h.r[0];
    ctx.r4.u64 = h.r[1];
    ctx.r5.u64 = h.r[2];
    ctx.r6.u64 = h.r[3];
    ctx.r7.u64 = h.r[4];
    ctx.r8.u64 = h.r[5];
    ctx.f1.u64 = h.f1;
    h.fn(ctx, base);
    ctx.r1.u64 = r1;
  }
  for (const MemWord& w : e.words) {
    uint8_t* p = GuestHost(base, w.ea);
    for (uint32_t k = 0; k < 4; ++k)
      if (w.mask & (1u << k)) p[k] = w.value[k];
    rex::memory::MarkStoreCardsAt(base, w.ea, 4);
  }
  std::memcpy(c + b, saved.data(), end - b);
  for (size_t k = 0; k < e.regs.write.size(); ++k)
    if (e.regs.write[k]) c[b + k] = e.regs.bytes[k];
}

std::string Site::Compare(const Effect& cached, const Effect& real, uint8_t* base) {
  char line[320];
  if (cached.hooks.size() != real.hooks.size()) {
    std::snprintf(line, sizeof(line), "%zu hook calls cached, %zu made", cached.hooks.size(), real.hooks.size());
    return line;
  }
  for (size_t k = 0; k < cached.hooks.size(); ++k) {
    const HookCall &a = cached.hooks[k], &b = real.hooks[k];
    if (a.fn == b.fn && a.addr == b.addr && a.r[0] == b.r[0] && a.r[1] == b.r[1] && a.r[2] == b.r[2]) continue;
    std::snprintf(line, sizeof(line), "hook call %zu: sub_%08X r3-r5 %llX %llX %llX cached, sub_%08X %llX %llX %llX made",
                  k, a.addr, (unsigned long long)a.r[0], (unsigned long long)a.r[1], (unsigned long long)a.r[2],
                  b.addr, (unsigned long long)b.r[0], (unsigned long long)b.r[1], (unsigned long long)b.r[2]);
    return line;
  }
  // memory, byte by byte: a byte the cached answer writes must be what the real call left there; a byte the real call
  // wrote that the cached answer does not is a difference (the replay would leave the old byte)
  size_t i = 0, j = 0;
  while (i < cached.words.size() || j < real.words.size()) {
    const MemWord* a = i < cached.words.size() ? &cached.words[i] : nullptr;
    const MemWord* b = j < real.words.size() ? &real.words[j] : nullptr;
    uint32_t ea;
    if (a && (!b || a->ea <= b->ea)) ea = a->ea; else ea = b->ea;
    const bool has_a = a && a->ea == ea, has_b = b && b->ea == ea;
    uint8_t left[4];
    if (has_b)
      std::memcpy(left, b->value, 4);
    else
      std::memcpy(left, GuestHost(base, ea), 4);
    for (uint32_t k = 0; k < 4; ++k) {
      const bool by_a = has_a && (a->mask & (1u << k));
      const bool by_b = has_b && (b->mask & (1u << k));
      if ((by_a && a->value[k] != left[k]) || (!by_a && by_b)) {
        std::snprintf(line, sizeof(line), "memory: %08X byte %u: %s, the real call left %02X", ea, k,
                      by_a ? "the cached answer writes another value" : "the cached answer does not write it", left[k]);
        return line;
      }
    }
    if (has_a) ++i;
    if (has_b) ++j;
  }
  // registers: one the cached answer writes must hold what the real call left; one only the real call changed is a
  // difference (the replay would leave the entry's value)
  const size_t n = std::min(cached.regs.bytes.size(), real.regs.bytes.size());
  for (size_t k = 0; k < n; ++k) {
    const bool differs = cached.regs.write[k] ? cached.regs.bytes[k] != real.regs.bytes[k] : real.regs.write[k] != 0;
    if (differs) {
      std::snprintf(line, sizeof(line), "registers: context byte +0x%zX: %02X cached (%s), %02X left by the real call",
                    RegBegin() + k, cached.regs.bytes[k], cached.regs.write[k] ? "written" : "not written",
                    real.regs.bytes[k]);
      return line;
    }
  }
  return {};
}

// ---------------------------------------------------------------------------------------------------------------
// The self-test (a fake guest window: a host buffer, guest addresses from 0x10000): the parser, the keys, the recorder,
// the compare and the replay, without the game.

namespace {
uint32_t g_test_hook_calls = 0;
void TestHook(PPCContext& ctx, uint8_t* base) {
  ++g_test_hook_calls;
  const uint32_t ea = ctx.r3.u32;  // the hook writes r4 to [r3]
  const uint32_t v = __builtin_bswap32(ctx.r4.u32);
  std::memcpy(GuestHost(base, ea), &v, 4);
}
void StoreBE32(uint8_t* base, uint32_t ea, uint32_t v) {
  v = __builtin_bswap32(v);
  std::memcpy(GuestHost(base, ea), &v, 4);
}
}  // namespace

std::string SelfTest() {
  std::string fails;
  auto check = [&](bool ok, const char* what) {
    if (!ok) fails += std::string(fails.empty() ? "" : "; ") + what;
  };
  {
    ItemList l;
    std::string err;
    check(l.Parse("r3, f1, [r3+0x5C]:4, [[r3+8]+0x10]:16, [0x828C7238]:2, always [r4-4]:64, [[[r5]+4]+8]", &err),
          "parse a full spec");
    check(l.items.size() == 7, "seven items");
    if (l.items.size() == 7) {
      check(l.items[0].kind == Item::kGpr && l.items[0].reg == 3, "r3");
      check(l.items[1].kind == Item::kFpr && l.items[1].reg == 1, "f1");
      check(l.items[2].kind == Item::kMem && l.items[2].derefs == 0 && l.items[2].off[0] == 0x5C, "[r3+0x5C]");
      check(l.items[3].derefs == 1 && l.items[3].off[0] == 8 && l.items[3].off[1] == 0x10 && l.items[3].size == 16,
            "[[r3+8]+0x10]:16");
      check(l.items[4].reg == 0xFF && l.items[4].addr == 0x828C7238 && l.items[4].size == 2, "[0x828C7238]:2");
      check(l.items[5].always && l.items[5].off[0] == -4 && l.items[5].size == 64, "always [r4-4]:64");
      check(l.items[6].derefs == 2 && l.items[6].off[2] == 8, "two loads");
    }
    check(!l.Parse("[r3+", &err), "a bad item refused");
    check(!l.Parse("[[[[r3]]]]", &err), "three loads refused");
  }
  std::vector<uint8_t> mem(0x80000);
  uint8_t* base = mem.data();
  alignas(64) static PPCContext ctx;
  ctx = PPCContext{};
  ctx.r1.u64 = 0x70000;  // the call's own frames: [0x30000, 0x70000)
  ctx.r3.u64 = 0x10000;
  StoreBE32(base, 0x10008, 0x12000);  // a pointer
  StoreBE32(base, 0x12010, 0xCAFEF00D);
  StoreBE32(base, 0x1005C, 7);
  {
    ItemList k;
    k.Parse("r3, [r3+0x5C]:4, [[r3+8]+0x10]:4", nullptr);
    std::vector<uint8_t> a, b;
    BuildKey(k, ctx, base, a);
    check(a.size() == 8 + 5 + 5, "key size");
    StoreBE32(base, 0x12010, 0xCAFEF00E);
    BuildKey(k, ctx, base, b);
    check(a != b && Hash(a) != Hash(b), "a key follows the memory behind a pointer");
    StoreBE32(base, 0x10008, 0);
    BuildKey(k, ctx, base, b);
    check(b.size() == 8 + 5 + 1, "a null pointer on the way");
    StoreBE32(base, 0x10008, 0x12000);
  }
  {
    Site site("selftest", 0x1234);
    if (!site.Configure("r3, [r3+0x5C]:4", "[0x20000]:16, always [0x20100]:4", Site::Mode::kOn, 2))
      check(false, "configure");
    // a call: one hook (writes [0x20000] = 5), a store into the region, a store outside it seen by the store log,
    // r4 and f2 changed
    check(site.Front(ctx, base) == Site::Answer::kRecord, "the first call is recorded");
    PPCContext entry = ctx;
    if (HookObserver* o = g_hook_observer.load()) {
      ctx.r3.u64 = 0x20000;
      ctx.r4.u64 = 5;
      o->Enter(0xAAAA0000, &TestHook, ctx);
      TestHook(ctx, base);
      o->Exit(ctx);
    } else {
      check(false, "the observer installed");
    }
    StoreBE32(base, 0x20004, 0x11);
    StoreBE32(base, 0x20100, 0x22);
    StoreBE32(base, 0x15000, 0x33);
    NoteRecordedStore(0x15000, 4);  // as the Recording policy would
    NoteRecordedStore(0x6FFF0, 4);  // the call's own frame (below its entry r1): not an output
    StoreBE32(base, 0x6FFF0, 0x44);
    ctx.r3 = entry.r3;
    ctx.r4.u64 = 0x99;
    ctx.f2.u64 = 0x4000000000000000ull;
    ctx.r20.u64 = 0x5555;  // a callee-saved register: never restored
    site.Back(ctx);
    check(site.stats.kept.load() == 1, "kept");
    // the same key again: answered; the memory and registers as the call left them
    StoreBE32(base, 0x20000, 0);
    StoreBE32(base, 0x20004, 0);
    StoreBE32(base, 0x20100, 0);
    StoreBE32(base, 0x15000, 0);
    StoreBE32(base, 0x6FFF0, 0);
    ctx = entry;
    ctx.r20.u64 = 0x7777;
    g_test_hook_calls = 0;
    check(site.Front(ctx, base) == Site::Answer::kAnswered, "the second call is answered");
    check(g_test_hook_calls == 1, "the hook replayed once");
    check(LoadBE32(base, 0x20000) == 5 && LoadBE32(base, 0x20004) == 0x11 && LoadBE32(base, 0x20100) == 0x22,
          "the memory replayed");
    {
      const Effect* e = nullptr;
      std::vector<uint8_t> k;
      BuildKey(site.key, entry, base, k);
      e = site.LookupForTest(k);
      bool hook_word_kept = false;
      if (e)
        for (const MemWord& w : e->words) hook_word_kept |= w.ea == 0x20000;
      check(e && !hook_word_kept, "a hook's own write is not a replayed word");
    }
    check(LoadBE32(base, 0x15000) == 0x33, "the store log's word replayed");
    check(LoadBE32(base, 0x6FFF0) == 0, "the call's own frame left alone");
    check(ctx.r4.u64 == 0x99 && ctx.f2.u64 == 0x4000000000000000ull, "the registers replayed");
    check(ctx.r20.u64 == 0x7777 && ctx.r1.u64 == 0x70000 && ctx.r3.u64 == entry.r3.u64, "callee-saved left alone");
    // a different key: a miss
    StoreBE32(base, 0x1005C, 8);
    ctx = entry;
    check(site.Front(ctx, base) == Site::Answer::kRecord, "another key is recorded");
    site.Back(ctx);
    check(site.stats.kept.load() == 2, "kept again");
    // the compare
    Effect a, b;
    a.hooks.push_back(HookCall{&TestHook, 1, {1, 2, 3, 4, 5, 6}, 0});
    b = a;
    check(Site::Compare(a, b, base).empty(), "the same Effects compare the same");
    b.hooks[0].r[1] = 9;
    check(!Site::Compare(a, b, base).empty(), "a hook argument differs");
    b = a;
    b.hooks[0].r[4] = 9;  // r7: not a setter's argument: replayed, not compared
    check(Site::Compare(a, b, base).empty(), "r6-r8 are not compared");
    // memory: the same final bytes with different masks (a byte already equal before the real call) compare the same
    MemWord w;
    w.ea = 0x21000;
    w.mask = 0xF;
    w.value[0] = 1;
    w.value[1] = 2;
    w.value[2] = 3;
    w.value[3] = 4;
    a.words.assign(1, w);
    b = a;
    b.words[0].mask = 0xE;
    check(Site::Compare(a, b, base).empty(), "masks may differ where the final bytes agree");
    b.words[0].value[3] = 9;
    check(!Site::Compare(a, b, base).empty(), "a final byte differs");
    // a word only the cached answer writes: compared with the memory the real call left
    StoreBE32(base, 0x21000, 0x01020304);
    b.words.clear();
    check(Site::Compare(a, b, base).empty(), "a cached word the memory already holds");
    StoreBE32(base, 0x21000, 0x01020305);
    check(!Site::Compare(a, b, base).empty(), "a cached word the memory does not hold");
    // registers: one only the real call changed is a difference
    a.words.clear();
    b = a;
    a.regs.bytes.assign(16, 0);
    a.regs.write.assign(16, 0);
    b.regs = a.regs;
    b.regs.bytes[3] = 7;
    b.regs.write[3] = 1;
    check(!Site::Compare(a, b, base).empty(), "a register only the real call changed");
  }
  check(g_hook_observer.load() == nullptr, "the observer removed");
  return fails;
}

std::string Site::Report() {
  const uint64_t calls = stats.calls.exchange(0), hits = stats.hits.exchange(0), misses = stats.misses.exchange(0);
  char line[512];
  std::snprintf(line, sizeof(line),
                "[memo] %s (sub_%08X, %s%s): %llu calls, %llu hits (%.1f %%), %llu misses, %llu kept, %llu not kept, "
                "%llu verified, %llu differed, %llu evicted, %llu while recording",
                name, addr, mode == Mode::kOn ? "on" : mode == Mode::kVerify ? "verify" : "off",
                failed_.load() ? ", OFF after a difference" : "", (unsigned long long)calls, (unsigned long long)hits,
                calls ? 100.0 * double(hits) / double(calls) : 0.0, (unsigned long long)misses,
                (unsigned long long)stats.kept.exchange(0), (unsigned long long)stats.not_kept.exchange(0),
                (unsigned long long)stats.verified.exchange(0), (unsigned long long)stats.differed.exchange(0),
                (unsigned long long)stats.evicted.exchange(0), (unsigned long long)stats.skipped_nested.exchange(0));
  return line;
}

}  // namespace ssasr::memo
