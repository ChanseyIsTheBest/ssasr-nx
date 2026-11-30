// ssasr-nx (2026-11-30, the user: "work on all the new stuff we are missing"): memo natives, the shared machinery for
// answering a game function's call from a cache of what an earlier call with the same inputs did, instead of running
// it (docs/ssasr-notes.md, "The read census and memo natives"; the read census, cpu/ssasr_read_census.h, finds what a
// function's key and outputs are).
//
// The pieces:
//   - KeySpec: what a call's key is made of, as text: registers (r3-r10, f1-f8) and guest memory reached from them or
//     from fixed addresses ("r3, r4, [r3+0x5C]:4, [[r3+0x8]+0x10]:16, [0x828C7238]:4"). Built at the call's entry and
//     compared byte for byte (the hash only finds the slot).
//   - Effect: what one call did, as a memo replays it: the Renut Direct3D hook calls it made (in order, with r3-r8 and
//     f1; the replay calls the same hooks again, so every renderer-side effect is the hooks' own), the guest words it
//     wrote that the memo replays (the words of its output regions, and the words a store log saw), and the registers
//     it changed (the callee-saved ones are never touched; one it left alone the replay leaves alone too).
//   - Recorder: makes an Effect from a real call (Start at the entry, Stop at the return). The hook calls come from
//     the hook observer (banjo_renut_select.h); the memory from the site's output regions (a snapshot at Start, the words
//     that changed at Stop, or every word of an "always" region) and from NoteStore (a recording store policy).
//   - Cache: key -> Effect, bounded (two ways a set), with the frames an entry has gone unused.
//   - Site: one memoised function: its key and regions, its mode (off; on; verify: every hit is run for real too and
//     what it did is compared with the cached Effect, and a difference turns the site off for the run, as the guard
//     does), and its counts (the 10 s report line).
// A function becomes a memo native through its hand-native slot (the copy asks banjo::hand::n_<ID>::Native first):
// Front() answers a hit (kAnswered: the copy is skipped), starts a recording (kRecord: the native runs the copy with the
// Recording store policy, then Back() keeps the Effect, or compares it with the cached one in verify mode), or leaves
// the call alone (kRun: off, after a difference, or a nested call while one is being recorded).
#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include <rex/ppc/context.h>

#include "cpu/ssasr_memo_hook.h"

namespace ssasr::memo {

// Guest memory from the host (REX_PHYS_HOST_OFFSET's rule).
inline uint8_t* GuestHost(uint8_t* base, uint32_t ea) {
#if defined(_WIN32) || (defined(__APPLE__) && defined(__aarch64__))
  return base + ea + (ea >= 0xE0000000u ? 0x1000u : 0u);
#else
  return base + ea;
#endif
}

// One item of a key or an output region: a register's value, or 'size' bytes of guest memory at an address made from
// a register or a constant, through up to two loaded pointers.
struct Item {
  enum Kind : uint8_t { kGpr, kFpr, kMem } kind = kGpr;
  uint8_t reg = 0;        // kGpr / kFpr: the register; kMem: the base register (0xFF: 'addr' is the base)
  uint8_t derefs = 0;     // kMem: pointers loaded on the way (0-2)
  uint32_t size = 4;      // kMem: bytes
  uint32_t addr = 0;      // kMem with reg 0xFF: the address
  int32_t off[3] = {};    // kMem: the offset before each load, then the last one
  bool always = false;    // an output region whose every word is recorded (not only the ones that changed)
  // The guest address it reads, or false (a null pointer on the way).
  bool Address(const PPCContext& ctx, uint8_t* base, uint32_t& ea) const;
};

struct ItemList {
  std::vector<Item> items;
  std::string text;
  // "r3, f1, [r3+0x5C]:4, [[r3+8]+0x10]:16, [0x828C7238]:4, always [r4+0x20]:64"; false and 'error' on a mistake.
  bool Parse(const std::string& spec, std::string* error);
};

// A key: the items' bytes, in order (a null pointer on the way gives a marker byte instead of the bytes).
void BuildKey(const ItemList& spec, const PPCContext& ctx, uint8_t* base, std::vector<uint8_t>& out);

struct HookCall {
  HookFn fn = nullptr;
  uint32_t addr = 0;
  uint64_t r[6] = {};  // r3-r8
  uint64_t f1 = 0;
  bool operator==(const HookCall& o) const;
};
struct MemWord {
  uint32_t ea = 0;   // a word's address (4-aligned)
  uint8_t mask = 0;  // its bytes the call wrote (bit k = byte k)
  uint8_t value[4] = {};
  bool operator==(const MemWord& o) const;
};

// The guest registers the replay restores: every field of PPCContext from r3 through the vector registers, as bytes,
// with a mask of the ones to write back.
struct RegFile {
  std::vector<uint8_t> bytes;  // the record's exit context, [kRegBegin, kRegEnd)
  std::vector<uint8_t> write;  // per byte: 1 = restore it
};

struct Effect {
  std::vector<HookCall> hooks;
  std::vector<MemWord> words;  // sorted by address
  RegFile regs;
  uint32_t frame_used = 0;     // the last frame a lookup took it
};

// The registers' byte range in PPCContext and the callee-saved fields inside it (never restored).
size_t RegBegin();
size_t RegEnd();
bool CalleeSaved(size_t byte_offset);

// The hook observer (banjo_renut_select.h calls it at every Renut hook's entry and exit while one is installed).
struct HookObserver {
  virtual void Enter(uint32_t addr, HookFn fn, const PPCContext& ctx) = 0;
  virtual void Exit(const PPCContext& ctx) = 0;
  virtual ~HookObserver() = default;
};
extern std::atomic<HookObserver*> g_hook_observer;

class Site;

// One thread's recording (one call at a time; nested calls of the same site while recording run unanswered).
class Recorder final : public HookObserver {
 public:
  void Start(Site& site, const PPCContext& ctx, uint8_t* base);
  // The Effect of the call that has just returned; false when it cannot be kept (a reason in 'why').
  bool Stop(const PPCContext& ctx, Effect& out, std::string* why);
  void NoteStore(uint32_t ea, uint32_t n);
  bool Active() const { return site_ != nullptr; }
  const PPCContext* Context() const { return ctx_; }

  void Enter(uint32_t addr, HookFn fn, const PPCContext& ctx) override;
  void Exit(const PPCContext& ctx) override;

 private:
  Site* site_ = nullptr;
  const PPCContext* ctx_ = nullptr;
  uint8_t* base_ = nullptr;
  int depth_ = 0;
  std::vector<uint8_t> entry_regs_;
  struct Region {
    uint32_t ea = 0, size = 0;
    bool always = false;
    std::vector<uint8_t> before;
    // the words a Renut hook changed while it ran (its own outputs: the replay makes the hook again, so they are not
    // written back), from a snapshot at each outermost hook's entry
    std::vector<uint8_t> at_hook, hook_owned;
  };
  std::vector<Region> regions_;
  std::vector<std::pair<uint32_t, uint32_t>> stores_;  // NoteStore's (ea, n)
  std::vector<HookCall> hooks_;
};

struct Stats {
  std::atomic<uint64_t> calls{0}, hits{0}, misses{0}, kept{0}, not_kept{0}, verified{0}, differed{0}, evicted{0},
      skipped_nested{0};
};

class Site {
 public:
  enum class Mode : uint8_t { kOff, kOn, kVerify };
  Site(const char* name, uint32_t addr);
  // Reads the site's switches (its key, regions and mode); false leaves it off (the log says why).
  bool Configure(const std::string& key, const std::string& outputs, Mode mode, uint32_t ways_log2);

  enum class Answer : uint8_t { kAnswered, kRecord, kRun };
  // At the function's entry (its hand-native slot).
  Answer Front(PPCContext& ctx, uint8_t* base);
  // After the recorded run (kRecord): keeps or checks what the call did.
  void Back(const PPCContext& ctx);

  void Replay(const Effect& e, PPCContext& ctx, uint8_t* base) const;
  // What differs between two Effects (empty: the same), the hooks, words and registers.
  // The memory is compared as each path leaves it (the real call's words; the guest memory for a word only the cached
  // answer writes), the registers wherever either changed one, the hooks by address and r3-r5 (a setter's arguments:
  // r6-r8 and f1 are replayed as recorded, not compared).
  static std::string Compare(const Effect& cached, const Effect& real, uint8_t* base);

  std::string Report();
  void NextFrame() { ++frame_; }
  const Effect* LookupForTest(const std::vector<uint8_t>& k);

  const char* name;
  uint32_t addr;
  Mode mode = Mode::kOff;
  ItemList key, outputs;
  Stats stats;

 private:
  struct Way {
    std::vector<uint8_t> key;
    std::unique_ptr<Effect> effect;
  };
  Effect* Lookup(const std::vector<uint8_t>& key, uint64_t hash);
  void Keep(const std::vector<uint8_t>& key, uint64_t hash, std::unique_ptr<Effect> e);

  std::vector<Way> ways_;  // sets of two
  uint32_t sets_log2_ = 0;
  uint32_t frame_ = 0;
  std::vector<uint8_t> scratch_key_;
  // the call being recorded on the (one) thread that records: its key, and the cached Effect a verify compares with
  std::vector<uint8_t> pending_key_;
  uint64_t pending_hash_ = 0;
  Effect* pending_cached_ = nullptr;
  const PPCContext* pending_ctx_ = nullptr;
  uint8_t* pending_base_ = nullptr;
  std::unique_ptr<Recorder> recorder_;
  std::atomic<bool> failed_{false};
  uint32_t logged_differences_ = 0;
};

uint64_t Hash(const std::vector<uint8_t>& bytes);

// The machinery checked without the game (a host buffer as the guest window): the failures, or empty.
std::string SelfTest();

// This game's sites (cpu/ssasr_memo_sites.cpp): the material set-up's, read from its switches at its first call
// (nullptr: off).
extern std::atomic<Site*> g_material_site;
Site* InitMaterialSite();
inline Site* MaterialSite() {
  Site* s = g_material_site.load(std::memory_order_relaxed);
  return s == reinterpret_cast<Site*>(1) ? InitMaterialSite() : s;
}
// The 10 s report line (at most one every 10 s; Front asks every 4,096 calls).
void MaybeReport(Site& site);

}  // namespace ssasr::memo
