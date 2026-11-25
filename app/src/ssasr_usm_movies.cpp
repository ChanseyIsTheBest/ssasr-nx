// ssasr-nx (2026-11-25, the user: "how big is the game with the compressed audio and video?", "work on the CRI stuff
// now"): the game's USM movies (CRI Movie 2.04, CRI MPV 2.067: MPEG-1 video, Resource\Movie\{Logos,Gameplay,Credits}.usm,
// 486 MiB) shown from H.265 when the web installer re-encoded them: NAME.usm.hevc (rr6-nx's RXSFDH01 format,
// sdk/include/rex/filesystem/sfd_hevc.h; made by sasrt-nx's tools/hevc_usm_pack.py or the installer's lib/usmh.js) is the
// USM byte for byte but each picture's slice data: one slice header, a 10-byte tag (the movie and the picture's display
// index) and zeros. sasrt-nx's app/src/cpu/sasrt_usm_ffmpeg.cpp (credit sasrt-nx, tw2de_nx, rr6-nx, culdcept-nx) with
// this game's functions and offsets, and without its FFmpeg MPEG-1 path (this SDK's FFmpeg has no MPEG video decoder):
// a picture whose first slice has no tag goes to Sofdec's own code as before, so the disc's own files play as they did.
//
// This game's MPV 2.067 (found by tools/func_match.py against sasrt-nx's MPV 2.082, 0.91 alike each):
//   sub_823EAEC8(dec, sj)      the picture's slices: to the thread pool (dec+5420), or one by one through the slice
//                              decoder = sasrt's sub_82EA4F08 (its frame 176 bytes: peek at +80, out at +96)
//   sub_823EABD8(dec, sj, out) one slice (GetChunk into dec+5292, the macroblocks)   = sasrt's sub_82EA4B88
//   sub_823E6E60(sj)           the macroblock decoders' last call: the next start code looked at = sasrt's sub_82E9A868
//   sub_823E8130(dec, -1, sj)  the next start code found: 0, or an error             = sasrt's sub_82E9BF10
//   sub_823E8698(p)            bit 0: p is a slice's start code                       = sasrt's sub_82E97710
//   sub_823E6308(dec, error)   the error path                                         = sasrt's sub_82E99660
// The decoder's fields past +5000 sit 4 bytes later than in sasrt's version (slice count +5040, last macroblock +5208,
// macroblock count +5220, chunk +5292, slice errors +5412, stop flag +5416, thread pool +5420); the error counter
// (+4968) is where sasrt's is. The picture being decoded is NOT sasrt's +4976+32: in this version the macroblock
// writers take its planes from +5044 / +5048 / +5052 (U, V, Y) and its pitches from +5056 / +5058 (the first build wrote
// to +5008, zero by then: green pictures in RenderDoc; kDecPlanes below).
#include <rex/cvar.h>
#include <rex/filesystem/sfd_hevc.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc.h>
#include <rex/ppc/func.h>
#include <rex/system/xmemory.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <cstring>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#if RENUT_NXVIDEO
#include <switch.h>  // threadCreate, svcGetThreadPriority / svcSetThreadPriority (ssasr_hevc_decode_priority)

#include "nxvideo.h"
#endif

REXCVAR_DEFINE_BOOL(ssasr_hevc_movies, true, "SSASR/Movies",
                    "The movies the installer made H.265 (NAME.usm.hevc beside the game files) shown from H.265 (the "
                    "Switch's video hardware); false: their tags are not looked for (such a movie then shows nothing)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(ssasr_hevc_nvdec, true, "SSASR/Movies",
                    "The H.265 movies on the Switch's video hardware (NVDEC); false: FFmpeg's software decoder (slow: for "
                    "an emulator, which has no H.265 NVDEC)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(ssasr_hevc_log, false, "SSASR/Movies",
                    "One [hevc] line every 300 pictures shown from H.265 (else every 3000): the time reading, decoding "
                    "and copying")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_INT32(ssasr_hevc_decode_priority, 0x2C, "SSASR/Movies",
                     "The thread's priority while it waits for an H.265 picture on NVDEC (0x1C-0x3B, lower runs first; "
                     "the game's threads 0x3B); 0 = the thread's own")
    .range(0, 0x3B)
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_STRING(ssasr_usm_planes, "UVY", "SSASR/Movies",
                      "Which picture plane each of Sofdec's three output planes (the picture's parameters +32, +36, +40) "
                      "is (+5044 Cb, +5048 Cr, +5052 Y in MPV 2.067)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

REXCVAR_DEFINE_INT32(ssasr_usm_diag, 0, "SSASR/Movies",
                     "Diagnostic: the first N movie pictures' plane addresses, pitches and each plane's first rows "
                     "(mean, minimum, maximum of their bytes): after Sofdec's decode for a picture without a tag, after "
                     "the H.265 picture's copy for a tagged one; 0 = none")
    .range(0, 64);

REX_EXTERN(__imp__sub_823EAEC8);
REX_EXTERN(sub_823E8130);  // the next start code (dec, -1, sj): 0 or an error
REX_EXTERN(sub_823E8698);  // bit 0 of r3: a slice start code at r3
REX_EXTERN(sub_823E6E60);  // the macroblock decoders' last call (sj)
REX_EXTERN(sub_823E6308);  // the error path (dec, error)

namespace {

// MPV 2.067 (unlike sasrt's 2.082, which writes through +4976+32): the picture being decoded is the block at +5044 (U,
// V, Y planes; the chroma and luma pitches at +5056 / +5058), which sub_823EB2B8 fills from +5008 before the slices and
// the macroblock writers read (+5008-+5020 are zero by the slice loop: ssasr_usm_diag's first run). The two reference
// pictures are at +4976 and +4992 in the same form; the three planes of each lie Y, U, V back to back.
constexpr uint32_t kDecPlanes = 5044;
constexpr uint32_t kDecPitches = 5056;
constexpr uint32_t kDecCounterA = 4968;
constexpr uint32_t kDecSliceCount = 5040;  // halfword
constexpr uint32_t kDecLastMb = 5208;
constexpr uint32_t kDecMbCount = 5220;
constexpr uint32_t kDecChunk = 5292;
constexpr uint32_t kDecSliceErrors = 5412;
constexpr uint32_t kDecStop = 5416;

uint32_t Ld32(const uint8_t *base, uint32_t va) {
  uint32_t v;
  std::memcpy(&v, base + va, 4);
  return __builtin_bswap32(v);
}
uint16_t Ld16(const uint8_t *base, uint32_t va) {
  uint16_t v;
  std::memcpy(&v, base + va, 2);
  return __builtin_bswap16(v);
}
void St32(uint8_t *base, uint32_t va, uint32_t v) {
  v = __builtin_bswap32(v);
  std::memcpy(base + va, &v, 4);
  rex::memory::MarkStoreCardsAt(base, va, 4);
}
void St16(uint8_t *base, uint32_t va, uint16_t v) {
  v = __builtin_bswap16(v);
  std::memcpy(base + va, &v, 2);
  rex::memory::MarkStoreCardsAt(base, va, 2);
}

// The next start code (00 00 01 xx) in [p + from, p + n): its offset, or n.
uint32_t NextStartCode(const uint8_t *p, uint32_t from, uint32_t n) {
  for (uint32_t i = from; i + 3 < n; ++i)
    if (p[i] == 0 && p[i + 1] == 0 && p[i + 2] == 1)
      return i;
  return n;
}

// A guest function through a pointer (the stream joint's vtable).
void CallGuest(PPCContext &ctx, uint8_t *base, uint32_t address) {
  PPCFunc *f = rex::runtime::ResolveIndirectFunction(address);
  f(ctx, base);
}
// The stream joint's GetChunk (slot 24) / UngetChunk (28) / PutChunk (32); a chunk is {pointer, length}; line 1 holds
// the data, line 0 takes what was consumed.
void Chunk(PPCContext &ctx, uint8_t *base, uint32_t sj, uint32_t slot, uint32_t line, uint32_t chunk) {
  const uint32_t vtable = Ld32(base, sj);
  ctx.r3.u64 = sj;
  ctx.r4.u64 = line;
  if (slot == 24) {
    ctx.r5.u64 = 0x7FFFFFFF;
    ctx.r6.u64 = chunk;
  } else {
    ctx.r5.u64 = chunk;
  }
  CallGuest(ctx, base, Ld32(base, vtable + slot));
}

// The tag after the first slice header in [p, p + n), if there is one there.
bool FindTag(const uint8_t *p, uint32_t n, uint32_t *id, uint32_t *index) {
  for (uint32_t i = 0; i + 4 + 4 + rex::filesystem::kSfdHevcTagBytes <= n; ++i) {
    if (p[i] != 0 || p[i + 1] != 0 || p[i + 2] != 1 || p[i + 3] < 0x01 || p[i + 3] > 0xAF)
      continue;
    for (uint32_t off = 4; off <= 8 && i + off + rex::filesystem::kSfdHevcTagBytes <= n; ++off)
      if (rex::filesystem::ParseSfdHevcTag(p + i + off, id, index))
        return true;
    return false;  // the first slice has none
  }
  return false;
}

int PlaneIndex(char c) { return c == 'Y' ? 0 : c == 'U' ? 1 : c == 'V' ? 2 : -1; }
const std::string &PlaneOrder() {
  static const std::string order = [] {
    std::string s = REXCVAR_GET(ssasr_usm_planes);
    return s.size() == 3 ? s : std::string("UVY");
  }();
  return order;
}

// The guest's output planes black (luma 0, chroma 128) at w x h: a tagged picture whose H.265 cannot be had.
void BlackPlanes(uint8_t *base, uint32_t dec, uint32_t w, uint32_t h) {
  if (!w || !h)
    return;
  const uint32_t pitch_c = Ld16(base, dec + kDecPitches), pitch_y = Ld16(base, dec + kDecPitches + 2);
  for (int g = 0; g < 3; ++g) {
    const uint32_t plane = Ld32(base, dec + kDecPlanes + uint32_t(g) * 4);
    const bool luma = PlaneIndex(PlaneOrder()[size_t(g)]) == 0;
    const uint32_t pw = luma ? w : w / 2, ph = luma ? h : h / 2;
    const uint32_t pitch = luma ? pitch_y : pitch_c;
    if (!plane || pitch < pw)
      continue;
    for (uint32_t y = 0; y < ph; ++y)
      std::memset(base + plane + y * pitch, luma ? 0 : 128, pw);
    rex::memory::MarkStoreCardsAt(base, plane, pitch * ph);
  }
}

std::atomic<uint64_t> g_hevc_shown{0}, g_hevc_missing{0}, g_tagged{0};

#if RENUT_NXVIDEO
// rr6-nx's / sasrt-nx's read-ahead and in-order H.265 decode (see sasrt_usm_ffmpeg.cpp for the reasoning).
constexpr int64_t kAhead = 45;       // frames read ahead: 1.5 s at 30 frames a second
constexpr size_t kKeptPictures = 5;  // MPEG's B pictures come at most a few pictures behind the decoder

struct Prefetch {
  std::shared_ptr<const rex::filesystem::SfdHevcMovie> movie;
  std::mutex m;
  int64_t want = 0;
  std::map<uint32_t, std::vector<uint8_t>> ready;
  uint64_t hits = 0, misses = 0;
};

std::mutex g_ahead_mutex;
std::condition_variable g_ahead_cv;
std::vector<std::weak_ptr<Prefetch>> g_ahead;

void AheadLoop() {
  std::vector<uint8_t> bytes;
  for (;;) {
    std::shared_ptr<Prefetch> job;
    uint32_t frame = 0;
    {
      std::unique_lock<std::mutex> lock(g_ahead_mutex);
      for (;;) {
        g_ahead.erase(std::remove_if(g_ahead.begin(), g_ahead.end(), [](const auto &w) { return w.expired(); }),
                      g_ahead.end());
        for (const auto &w : g_ahead) {
          auto p = w.lock();
          if (!p)
            continue;
          std::lock_guard<std::mutex> pl(p->m);
          const int64_t end = std::min<int64_t>(p->want + kAhead, int64_t(p->movie->frames.size()));
          for (int64_t f = std::max<int64_t>(p->want, 0); f < end; ++f) {
            if (!p->ready.count(uint32_t(f))) {
              job = std::move(p);
              frame = uint32_t(f);
              break;
            }
          }
          if (job)
            break;
        }
        if (job)
          break;
        g_ahead_cv.wait_for(lock, std::chrono::milliseconds(50));
      }
    }
    if (!job->movie->ReadFrame(frame, &bytes)) {
      std::this_thread::sleep_for(std::chrono::milliseconds(20));
      continue;
    }
    std::lock_guard<std::mutex> pl(job->m);
    if (int64_t(frame) >= job->want && int64_t(frame) < job->want + kAhead)
      job->ready[frame].swap(bytes);
  }
}

std::shared_ptr<Prefetch> StartAhead(std::shared_ptr<const rex::filesystem::SfdHevcMovie> movie) {
  static const bool running = [] {
    static Thread thread;
    const int prio = REXCVAR_GET(ssasr_hevc_decode_priority);
    const bool ok = R_SUCCEEDED(threadCreate(&thread, [](void *) { AheadLoop(); }, nullptr, nullptr, 256 * 1024,
                                             prio > 0 ? prio : 0x2C, -2)) &&
                    R_SUCCEEDED(threadStart(&thread));
    if (!ok)
      REXLOG_WARN("[hevc] the read-ahead thread did not start: the frames are read on the game's thread");
    return ok;
  }();
  if (!running)
    return nullptr;
  auto p = std::make_shared<Prefetch>();
  p->movie = std::move(movie);
  {
    std::lock_guard<std::mutex> lock(g_ahead_mutex);
    g_ahead.push_back(p);
  }
  g_ahead_cv.notify_one();
  return p;
}

bool TakeFrame(Prefetch &p, uint32_t f, std::vector<uint8_t> *out) {
  bool hit = false;
  {
    std::lock_guard<std::mutex> lock(p.m);
    p.want = int64_t(f) + 1;
    auto it = p.ready.find(f);
    if (it != p.ready.end()) {
      out->swap(it->second);
      hit = true;
    }
    for (auto i = p.ready.begin(); i != p.ready.end();) {
      if (int64_t(i->first) < p.want || int64_t(i->first) >= p.want + kAhead)
        i = p.ready.erase(i);
      else
        ++i;
    }
    ++(hit ? p.hits : p.misses);
  }
  g_ahead_cv.notify_one();
  return hit || p.movie->ReadFrame(f, out);
}

struct KeptPicture {
  int w = 0, h = 0;
  std::vector<uint8_t> yuv;  // Y (w x h), U, V (w/2 x h/2 each)
};

struct HevcDecoder {
  std::shared_ptr<const rex::filesystem::SfdHevcMovie> movie;
  std::shared_ptr<Prefetch> ahead;
  NxvDecoder *d = nullptr;
  int64_t next = 0;
  std::vector<uint8_t> bytes;
  std::map<uint32_t, KeptPicture> kept;
  std::chrono::steady_clock::time_point used;
  double decode_ms = 0, copy_ms = 0, read_ms = 0, nxv_ms = 0;
  uint64_t frames = 0, decoded = 0;
};

std::mutex g_hevc_mutex;
std::map<uint32_t, HevcDecoder> g_hevc_decoders;

void CloseIdleHevc() {
  const auto now = std::chrono::steady_clock::now();
  for (auto it = g_hevc_decoders.begin(); it != g_hevc_decoders.end();) {
    if (now - it->second.used > std::chrono::seconds(15)) {
      if (it->second.d)
        nxv_close(it->second.d);
      it = g_hevc_decoders.erase(it);
    } else {
      ++it;
    }
  }
}

int DecodeRaised(HevcDecoder &dc, NxvPicture *pic) {
  static const int boost = REXCVAR_GET(ssasr_hevc_decode_priority);
  s32 own = 0;
  const bool raised = boost > 0 && R_SUCCEEDED(svcGetThreadPriority(&own, CUR_THREAD_HANDLE)) && own > boost &&
                      R_SUCCEEDED(svcSetThreadPriority(CUR_THREAD_HANDLE, u32(boost)));
  const auto t0 = std::chrono::steady_clock::now();
  const int r = nxv_decode(dc.d, dc.bytes.data(), int(dc.bytes.size()), pic);
  dc.nxv_ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
  if (raised)
    svcSetThreadPriority(CUR_THREAD_HANDLE, u32(own));
  return r;
}

void Keep(KeptPicture &k, const NxvPicture &pic) {
  k.w = pic.width;
  k.h = pic.height;
  const size_t ys = size_t(k.w) * size_t(k.h), cs = size_t(k.w / 2) * size_t(k.h / 2);
  k.yuv.resize(ys + 2 * cs);
  uint8_t *y = k.yuv.data(), *u = y + ys, *v = u + cs;
  for (int r = 0; r < k.h; ++r)
    std::memcpy(y + size_t(r) * k.w, pic.data[0] + size_t(r) * size_t(pic.linesize[0]), size_t(k.w));
  for (int r = 0; r < k.h / 2; ++r) {
    uint8_t *ur = u + size_t(r) * (k.w / 2), *vr = v + size_t(r) * (k.w / 2);
    if (pic.nv12) {
      const uint8_t *s = pic.data[1] + size_t(r) * size_t(pic.linesize[1]);
      for (int x = 0; x < k.w / 2; ++x) {
        ur[x] = s[2 * x];
        vr[x] = s[2 * x + 1];
      }
    } else {
      std::memcpy(ur, pic.data[1] + size_t(r) * size_t(pic.linesize[1]), size_t(k.w / 2));
      std::memcpy(vr, pic.data[2] + size_t(r) * size_t(pic.linesize[2]), size_t(k.w / 2));
    }
  }
}

// Display picture `index`, decoded in order from the last one (or from the keyframe at or before it), the pictures on
// the way kept; null when it cannot be had.
const KeptPicture *PictureAt(HevcDecoder &dc, uint32_t index) {
  auto hit = dc.kept.find(index);
  if (hit != dc.kept.end())
    return &hit->second;
  const auto &frames = dc.movie->frames;
  if (index >= frames.size())
    return nullptr;
  if (!dc.d) {
    char why[256] = {};
    static const bool hw = REXCVAR_GET(ssasr_hevc_nvdec);
    dc.d = nxv_open(NXV_HEVC, nullptr, 0, int(dc.movie->width), int(dc.movie->height), hw ? 1 : 0, why, sizeof(why));
    REXLOG_INFO("[hevc] {}: {}", dc.movie->name, dc.d ? why : "the H.265 decoder did not open");
    if (!dc.d)
      return nullptr;
    dc.next = 0;
  }
  if (int64_t(index) < dc.next || int64_t(index) > dc.next + 120) {
    int64_t k = index;
    while (k > 0 && !frames[size_t(k)].keyframe)
      --k;
    if (!(int64_t(index) >= dc.next && k <= dc.next)) {
      nxv_flush(dc.d);
      dc.next = k;
      dc.kept.clear();
    }
  }
  while (dc.next <= int64_t(index)) {
    const uint32_t f = uint32_t(dc.next++);
    const auto t0 = std::chrono::steady_clock::now();
    if (!(dc.ahead ? TakeFrame(*dc.ahead, f, &dc.bytes) : dc.movie->ReadFrame(f, &dc.bytes)))
      return nullptr;
    dc.read_ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    NxvPicture pic{};
    const int r = DecodeRaised(dc, &pic);
    if (r < 0) {
      REXLOG_WARN("[hevc] {}: frame {} did not decode", dc.movie->name, f);
      return nullptr;
    }
    if (r == 1) {
      Keep(dc.kept[f], pic);
      ++dc.decoded;
    }
  }
  while (dc.kept.size() > kKeptPictures)
    dc.kept.erase(dc.kept.begin());
  auto it = dc.kept.find(index);
  return it == dc.kept.end() ? nullptr : &it->second;
}
#endif  // RENUT_NXVIDEO

// A tagged picture's H.265 picture into the guest's planes (black when it cannot be had).
void HevcPicture(uint8_t *base, uint32_t dec, uint32_t id, uint32_t index) {
#if RENUT_NXVIDEO
  using Clock = std::chrono::steady_clock;
  std::lock_guard<std::mutex> lock(g_hevc_mutex);
  auto it = g_hevc_decoders.find(id);
  if (it == g_hevc_decoders.end()) {
    CloseIdleHevc();
    auto movie = rex::filesystem::FindSfdHevcMovie(id);
    if (!movie) {
      if (g_hevc_missing.fetch_add(1, std::memory_order_relaxed) < 4)
        REXLOG_WARN("[hevc] a tagged picture of movie id {} that is not open: shown black", id);
      BlackPlanes(base, dec, 1280, 720);
      return;
    }
    it = g_hevc_decoders.emplace(id, HevcDecoder{}).first;
    it->second.ahead = StartAhead(movie);
    it->second.movie = std::move(movie);
  }
  HevcDecoder &dc = it->second;
  dc.used = Clock::now();
  const auto t0 = Clock::now();
  const KeptPicture *k = PictureAt(dc, index);
  const auto t1 = Clock::now();
  if (!k) {
    BlackPlanes(base, dec, dc.movie->width, dc.movie->height);
    return;
  }
  const uint32_t planes[3] = {Ld32(base, dec + kDecPlanes), Ld32(base, dec + kDecPlanes + 4),
                              Ld32(base, dec + kDecPlanes + 8)};
  const uint32_t pitch_c = Ld16(base, dec + kDecPitches), pitch_y = Ld16(base, dec + kDecPitches + 2);
  const int w = k->w, h = k->h;
  const uint8_t *src[3] = {k->yuv.data(), k->yuv.data() + size_t(w) * h,
                           k->yuv.data() + size_t(w) * h + size_t(w / 2) * (h / 2)};
  const std::string &order = PlaneOrder();
  for (int g = 0; g < 3; ++g) {
    const int c = PlaneIndex(order[size_t(g)]);
    if (c < 0 || !planes[g])
      continue;
    const int pw = c ? w / 2 : w, ph = c ? h / 2 : h;
    const uint32_t pitch = c ? pitch_c : pitch_y;
    if (pitch < uint32_t(pw))
      continue;
    for (int y = 0; y < ph; ++y)
      std::memcpy(base + planes[g] + uint32_t(y) * pitch, src[c] + size_t(y) * size_t(pw), size_t(pw));
    rex::memory::MarkStoreCardsAt(base, planes[g], pitch * uint32_t(ph));
  }
  const auto t2 = Clock::now();
  dc.decode_ms += std::chrono::duration<double, std::milli>(t1 - t0).count();
  dc.copy_ms += std::chrono::duration<double, std::milli>(t2 - t1).count();
  ++dc.frames;
  const uint64_t shown = g_hevc_shown.fetch_add(1, std::memory_order_relaxed) + 1;
  static const bool log = REXCVAR_GET(ssasr_hevc_log);
  if (shown == 1 || dc.frames % (log ? 300 : 3000) == 0) {
    uint64_t hits = 0, misses = 0;
    if (dc.ahead) {
      std::lock_guard<std::mutex> pl(dc.ahead->m);
      hits = dc.ahead->hits;
      misses = dc.ahead->misses;
    }
    REXLOG_INFO("[hevc] {}: picture {} of {} shown from H.265 ({}x{}); {} pictures, {:.2f} ms decoding ({:.2f} taking "
                "the frames: {} from the read-ahead, {} read here; {:.2f} in nxv_decode; {} decoded) and {:.2f} ms "
                "copying a picture",
                dc.movie->name, index, dc.movie->frames.size(), w, h, dc.frames, dc.decode_ms / double(dc.frames),
                dc.read_ms / double(dc.frames), hits, misses, dc.nxv_ms / double(dc.frames), dc.decoded,
                dc.copy_ms / double(dc.frames));
  }
#else
  if (g_hevc_missing.fetch_add(1, std::memory_order_relaxed) == 0)
    REXLOG_WARN("[hevc] movie id {}: an H.265 movie, and this build has no H.265 decoder (the Switch's nxvideo): black",
                id);
  (void)index;
  BlackPlanes(base, dec, 1280, 720);
#endif
}

// One slice taken off the stream joint as Sofdec's slice decoder consumes it, without decoding it, and what that decoder
// leaves in the decoder and in `out` (24 bytes; +20 the last-slice flag). sasrt-nx's TakeSlice (mode 1).
void TakeSlice(PPCContext &ctx, uint8_t *base, uint32_t dec, uint32_t sj, uint32_t out, uint32_t rest) {
  const uint32_t chunk = dec + kDecChunk;
  Chunk(ctx, base, sj, 24, 1, chunk);  // GetChunk(sj, 1, max, &dec->chunk)
  const uint32_t ptr = Ld32(base, chunk), len = Ld32(base, chunk + 4);
  uint32_t end = len;
  bool last = true;
  if (ptr && len >= 4) {
    end = NextStartCode(base + ptr, 4, len);
    if (end + 3 < len) {
      const uint8_t next = base[ptr + end + 3];
      last = !(next >= 0x01 && next <= 0xAF);
    }
  }
  // Consumed: {ptr, end} into line 0, the rest {ptr + end, len - end} back into line 1.
  St32(base, chunk, ptr);
  St32(base, chunk + 4, end);
  St32(base, rest, end < len ? ptr + end : 0);
  St32(base, rest + 4, len - end);
  Chunk(ctx, base, sj, 32, 0, chunk);  // PutChunk(sj, 0, &dec->chunk)
  Chunk(ctx, base, sj, 28, 1, rest);   // UngetChunk(sj, 1, &rest)
  ctx.r3.u64 = sj;
  sub_823E6E60(ctx, base);  // as the macroblock decoder ends: the next start code looked at
  // The slice's results as Sofdec leaves them: no errors, the picture done after its last slice.
  St32(base, dec + kDecSliceErrors, 0);
  const uint32_t mbs = Ld32(base, dec + kDecMbCount);
  St32(base, dec + kDecLastMb, last ? mbs : mbs - 1);
  St32(base, out + 0, 0);
  St32(base, out + 4, 0);
  St32(base, out + 8, 0);
  St32(base, out + 12, 0xFFFFFFFFu);
  St32(base, out + 16, 0xFFFFFFFFu);
  St32(base, out + 20, last ? 1u : 0u);
}

// sub_823EAEC8's one-by-one path (loc_823EAF68), each slice through TakeSlice. The guest calls get the frame at ctx.r1
// (the hook's, lowered by the original's 176): peek at +80 (8 bytes), out at +96 (24), the rest's chunk at +128.
uint64_t SliceLoop(PPCContext &ctx, uint8_t *base, uint32_t dec, uint32_t sj) {
  const uint32_t frame = ctx.r1.u32;
  const uint32_t peek = frame + 80, out = frame + 96, rest = frame + 128;
  int32_t errors = 0;
  uint32_t last_code = 257;
  St16(base, dec + kDecSliceCount, 0);
  if (Ld32(base, dec + kDecStop) != 0)
    return 0;
  for (;;) {
    ctx.r3.u64 = dec;
    ctx.r4.u64 = ~0ull;  // li r4,-1
    ctx.r5.u64 = sj;
    sub_823E8130(ctx, base);
    if (ctx.r3.u32 != 0) {  // loc_823EB05C: the error path's result
      ctx.r4.u64 = ctx.r3.u64;
      ctx.r3.u64 = dec;
      sub_823E6308(ctx, base);
      return ctx.r3.u64;
    }
    Chunk(ctx, base, sj, 24, 1, peek);  // a look at the next bytes: GetChunk, then UngetChunk
    Chunk(ctx, base, sj, 28, 1, peek);
    if (int32_t(Ld32(base, peek + 4)) < 4)
      break;
    ctx.r3.u64 = Ld32(base, peek);
    sub_823E8698(ctx, base);
    if (!(ctx.r3.u32 & 1))
      break;
    const uint32_t code = uint32_t(base[Ld32(base, peek) + 3]) | 256u;
    if (last_code > code) {  // loc_823EB06C: a slice out of order
      St32(base, dec + kDecCounterA, Ld32(base, dec + kDecCounterA) + 1);
      break;
    }
    St16(base, dec + kDecSliceCount, uint16_t(Ld16(base, dec + kDecSliceCount) + 1));
    last_code = code;
    TakeSlice(ctx, base, dec, sj, out, rest);
    errors += int32_t(Ld32(base, out + 8));
    if (Ld32(base, out + 20) != 0)
      break;
    if (Ld32(base, dec + kDecStop) != 0)
      return 0;
  }
  // loc_823EB078
  if (Ld32(base, dec + kDecLastMb) != Ld32(base, dec + kDecMbCount))
    St32(base, dec + kDecCounterA, Ld32(base, dec + kDecCounterA) + 1);
  if (errors)
    St32(base, dec + kDecCounterA, Ld32(base, dec + kDecCounterA) + uint32_t(errors));
  return 0;
}

// Whether the picture's first slice, at the stream joint's read position, carries a tag: a look at the bytes there
// (GetChunk, then UngetChunk: nothing consumed), the first slice start code within them, the tag after its header.
// ssasr_usm_diag: the picture block's planes and pitches, and each plane's first rows' bytes.
void DiagPlanes(uint8_t *base, uint32_t dec, const char *what) {
  static std::atomic<int> shown{0};
  static const int limit = REXCVAR_GET(ssasr_usm_diag);
  if (limit <= 0 || shown.fetch_add(1, std::memory_order_relaxed) >= limit)
    return;
  std::string words;
  for (uint32_t k = 0; k < 24; ++k)
    words += fmt::format(" {:08X}", Ld32(base, dec + 4976 + k * 4));
  std::string planes;
  for (uint32_t g = 0; g < 3; ++g) {
    const uint32_t p = Ld32(base, dec + kDecPlanes + g * 4);
    if (!p) {
      planes += fmt::format(" | {}: null", kDecPlanes + g * 4);
      continue;
    }
    uint64_t sum = 0;
    uint32_t lo = 255, hi = 0, n = 0;
    for (uint32_t y = 0; y < 64; y += 8)
      for (uint32_t x = 0; x < 256; ++x) {
        const uint8_t v = base[p + y * 640 + x];
        sum += v;
        lo = std::min<uint32_t>(lo, v);
        hi = std::max<uint32_t>(hi, v);
        ++n;
      }
    planes += fmt::format(" | {} {:08X}: mean {:.1f} min {} max {}", kDecPlanes + g * 4, p, double(sum) / n, lo, hi);
  }
  REXLOG_INFO("[usm] {} picture, decoder {:08X}: +4976{}; pitches {} {}{}", what, dec, words,
              Ld16(base, dec + kDecPitches), Ld16(base, dec + kDecPitches + 2), planes);
}

bool PeekTag(PPCContext &ctx, uint8_t *base, uint32_t sj, uint32_t scratch, uint32_t *id, uint32_t *index) {
  Chunk(ctx, base, sj, 24, 1, scratch);
  Chunk(ctx, base, sj, 28, 1, scratch);
  const uint32_t ptr = Ld32(base, scratch), len = Ld32(base, scratch + 4);
  if (!ptr || int32_t(len) < 4 + 4 + int32_t(rex::filesystem::kSfdHevcTagBytes))
    return false;
  return FindTag(base + ptr, std::min<uint32_t>(len, 256), id, index);
}

}  // namespace

// The picture's slices.
REX_HOOK_RAW(sub_823EAEC8) {
  static const bool on = REXCVAR_GET(ssasr_hevc_movies);
  const uint32_t dec = ctx.r3.u32, sj = ctx.r4.u32;
  uint32_t id = 0, index = 0;
  const uint32_t r1 = ctx.r1.u32;
  // The look uses 8 bytes of the frame the original would take (its peek slot), below the caller's.
  const bool tagged = on && PeekTag(ctx, base, sj, r1 - 176 + 80, &id, &index);
  ctx.r3.u64 = dec;
  ctx.r4.u64 = sj;
  if (!tagged) {
    __imp__sub_823EAEC8(ctx, base);  // Sofdec decodes the MPEG-1 picture as before
    DiagPlanes(base, dec, "Sofdec's");
    return;
  }
  if (g_tagged.fetch_add(1, std::memory_order_relaxed) == 0)
    REXLOG_INFO("[hevc] the first tagged movie picture (movie id {}, picture {}): its slices skipped, its H.265 picture "
                "shown (planes {})",
                id, index, PlaneOrder());
  ctx.r1.u64 = uint64_t(r1 - 176);  // the original's frame size: the loop's chunk, out and rest in it
  const uint64_t result = SliceLoop(ctx, base, dec, sj);
  ctx.r1.u64 = r1;
  HevcPicture(base, dec, id, index);
  DiagPlanes(base, dec, "an H.265");
  ctx.r3.u64 = result;
}
