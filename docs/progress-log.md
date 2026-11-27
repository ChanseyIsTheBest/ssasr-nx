# ssasr-nx: progress log

Times are AEST. The session runs until 06:25 on Thursday 26 November 2026; no console work until the user says so.
Shared with the Poker Smash and ilomilo sessions (builds and Ryujinx taken in turns, announced).

## 2026-11-25

- 06:27 Start. Read the base's README, building.md, off-by-default.md, katamari-notes (first part), the sister port's
  sasrt-notes.md and ultimate-base.md, renut-nx's xdk-versions.md, ilomilo-nx's notes and progress log (the same base,
  the day before: its tools and order of work are this port's template).
- 06:30 Extracted the disc (17,271 files), the title update (default.xexp, Resource\patch1.xpac) and the three DLC
  packages with the base's tools. XDK 2.0.9328.
- 06:35 ssasr-nx created from the base's files at 5e318b38 (git archive, no history); first commit. The SDK host
  binaries, DXC, glslang and the deko3d tools copied from the base's working tree; `app/assets` a junction to the game.
- 06:40 Code generation on the patched image (TU2: 0.0.0.1 -> 0.0.2.1): one thunk declared; pointer sweep 89, gap sweep
  142, one built comparator; jump tables clean; setjmp / longjmp found.
- 06:50 Katamari's game layer out (hot lists, PGO profiles, movie hook, stage diagnostic, DLC pack list, tomls, icon);
  the game's name, NRO path, version 0.1.0.
- 06:55-07:15 Renut's Direct3D hooks moved: three references (Katamari, N&B TU3, ilomilo) paired with this game
  (tools/d3d_propagate.py), 279 hooks on agreeing routes, 26 on one, 3 by hand, every device function checked by hand
  (Swap the only VdSwap caller, CreateDevice's 0x5F00 device and its init chain, Clear, Resolve, predicated tiling,
  the locks). Present is not linked: the game calls Swap itself. The device layout measured (ilomilo's 20209 layout to
  the ring words, then 4 and 8 bytes shorter): 168 renderer lines rewritten; eight guest data addresses.
- 07:15 The game's archive format read (.xpac: 20-byte entries, zlib): 6,681 shader containers in the data files
  (tools/ssasr_file_shaders.py; packfile.xpac 5,777, the Metal Sonic pack 757, the frontend shader caches 122).
  The game opens `Update:\Resource\patch1.xpac` (the SDK mounts the update folder as update:) and its DLC as
  `%s%i:\*.xpac` with `Private\*.edat` flags.
- 07:20 The register diet audited on scratch code generations (55 functions; 5 left once the game's error raiser
  sub_8223E478 counts as no-return): the diet waits for a working baseline.
- Ryujinx data folder `D:\New folder\ryu-data\ssasr` made (bis, system, profiles, Config.json from katamari's; its own
  SD with `switch\ssasr-nx\{game_root,update,dlc}` junctions to the game, the update and the DLC packages).
- 07:20-07:35 The occlusion-query GetData, the three locks' unused second argument (ilomilo's wrappers), the gamma
  Flags forms; 0 of 338 hooks bypassed (tools/hook_bypass_check.py); arg-register check: 300 of 305 hooked functions
  read Katamari's registers, the 5 others explained. The calling-convention censuses: entry none; exit reads only
  `twi 31,r0,22`.
- 07:36-07:56 First PC build (D:\ssasr-nx, RENUT=ON, the xex's 57 shaders and the frontend's 232). XenosRecomp: 332 DXC
  errors of two kinds (POSITION1 as an interpolator, getWeights3D).
- 07:57 boot1: Renut's device made, the render thread up, five run-time shaders captured, then a guest access violation
  0.2 s in: the game's D3DVertexShader_Bind (sub_82180A18, unhooked) read a Renut declaration record and ran off the
  stack. Bound to the base's first-release form; 11 more found hook bodies turned on (their registers N&B's); the
  export switch words; the translator's POSITION1 interpolator and getWeights3D; every one of the 6,742 shaders into
  the dump. post_codegen again (the new hooks were bypassed by direct calls).
- 08:30-08:52 menu1-menu3: the script VM's invalid native call (the update not mounted: `--update_data_root` cured it),
  then the overlapped XamContentCreate's dangling root name (fixed in the SDK). tools/lldb_trap.ps1 for host
  backtraces at the dispatcher's trap and at C++ throws. tools/indirect_calls.py tagged no site in this tree (fixed).
- 08:52-09:21 builds 3 and 4 (each re-translated every shader: the gpu.cmake dependency on a BUILD_ALWAYS target,
  fixed after). The base never compiled or called title_update.cpp: wired in.
- 09:21 **menu5: the PC port reaches gameplay**: the CRIWARE logo, the attract movie, the front end, a new profile's
  first race (Seaside Hill / Whale Lagoon intro, Sonic's car) and the tutorial with its UI, shadows and HUD, 240 s,
  no crash, 60 fps. One run-time vertex shader (POSITION0-5) missing from the cache: POSITION5's location added.
- 09:30 Build 5: the register diet on (20 functions excluded, 130 kept), POSITION5, the shader-cache trigger fix.
  Handoffs 01-06 in D:\sonic & sega all star racing\out.
- From 09:10 the group's build-turn convention followed (docs/ssasr-notes.md, "Decisions").
- 09:53 Build 5 done (0 DXC errors over 6,745 shaders; its generated code has the diet: the stamp was deleted first).
- 09:56 cg13_census1 (330 s, the test drive): CG-13 17 of 26 windows, at most 182 of ~85,000 regions a second, sites
  read: the Switch keeps BLUR_FPCR_ONE_MODE on. The log-decided keys: inert draws skipped (stays true), the two
  command-buffer checks never run (false / 256 for the record), stream_redeem waits for a race. **The game froze at
  266 s** (game, render and XMA threads silent; audio and capture threads alive). hang1 (10:03, same script) did not.
  tools/hang_dump.ps1 (lldb backtraces at a gap in the 10 s reports) for every PC run from here.
- 10:09 Switch shader translation (tools/switch_shaders.ps1) and hang2 (the race script with the audio channel census
  and the PC profiler) at the same time.
- 10:12 / 10:21 **hang2 and hang3 caught it** (85 s and 45 s in, under the shader step's load): the game's audio thread
  F800004C spins in its own resampler (sub_82374AA0) on a NaN position step (xmm registers 0x7FC00000); the main
  thread waits on the audio lock while stopping a voice (sub_82430550). The generated loop is faithful (the Xenon's
  `bge` is taken for NaN too): the NaN's source is the question. src/ssasr_resample_diag.cpp (off by default) logs
  the voice object at the first NaN entry; tools/hang_dump.ps1 dumps the busy threads' registers.
- Audio channel census (hang2 / hang3): menus FL+FR only; from the race intro FL, FR, C, RL, RR (LFE never).
- 11:05-11:25 After a crash of this session's process: five orphaned uam.exe (45 GB of commit) found and stopped; 12
  shaders time out in uam (the switch(pc) ones); XenosRecomp structures do-while loops now (they compile in seconds).
  PC build 6 (the NaN wrapper) in 2 min: the shader-cache trigger fix holds.
- 11:25-12:15 The user: "lighting and shaders are a bit skewed up". The draw log: the three shadow cascades are depth
  resolves into slices 0-2 of one stacked texture, and Renut drew slice 0 only. Fixed (ssasr_renut_depth_slices).
  The freeze caught with the wrapper (XAudio2's converter given a NaN frequency ratio) and guarded
  (ssasr_resample_nan_guard). The emulated Xenos GPU as the reference: the fixed picture matches it
  (out/lighting_compare.jpg); the bright look is the game's own.
- 12:25-14:10 The user against console footage: the game's gamma ramp on (the 360's display applies it). The user: faint
  vertical stripes (the waterfall) through the right roof: the bloom source pass's half-res depth is the game's
  depth-as-colour copy into aliased EDRAM; fixed with the base's EDRAM depth restore (on for this game), the console's
  8-bit post buffers, and the copy's colour write counted after its stencil write. The first Switch NRO (12:51; nacptool
  needed the title's "&" kept away from cmd.exe): in Ryujinx the logos, title, profile and the test drive's loading
  screen, then a GPU stall ("Wait on syncpoint 1 ... took more than 1000ms") at the track load, about 156 s in.
- 14:20-15:30 The Switch: the stall was first-time uam compiles on the device (the watchdog); the DKSH cache (13,969
  variants, 0 failed) removes it. Ryujinx shows partial / black frames (RenderDoc in Ryujinx: the composite and the
  full-screen copies; 74 failed global loads in Ryujinx's translation of the 55 vertex shaders that read vertex data
  through a storage buffer; draw resolves off: most frames right). The PC is right throughout; the console decides.
- 14:30-15:00 The installer fork (ssasr-nx-installer): the shaders of the disc (records), the DLC (records inside the
  Metal Sonic pack's LIVE package), the 8 run-time ones in the NRO; game.json.
- 15:30-16:00 The 122 machine copies verified on the PC (0 differences); SMAA's composite set; the game ignores the
  stereo speaker setting. The Switch NRO with all of it building.
- 16:00-16:25 The console package rc1 (builds/2026-11-25_1619_rc1); the release NRO (installer shaders built in) and
  the installer's release/ files (make_release.py).
- 16:25-16:50 The installer's end-to-end test (test/full_node.mjs) failed: the page's translator was the template's,
  without this port's XenosRecomp changes (5,964 of 6,737 shaders rejected by the page's DXC). Rebuilt from the port's
  XenosRecomp; make_release.py now refuses a translator that is not the port's (handoff 12). The installer's Opus
  re-encode kept every .str as XMA: its RIFF reader did not know this game's 'fmt ' 0x0166 header (fixed, handoff 13;
  game.json sound ids and near_hz 256). The verify run of 15:45 sat on one screen with unreadable text from 30 s (the
  shipped build drives the test drive at the same point): its 0 differences cover start-up and that screen only.
- 16:50-17:20 The installer end to end, passed: test/full_node.mjs (6,737 shaders made, 4,376 the native GLSL byte for
  byte; a 4.66 GB zip, deleted after the check) and test/check_zip.py (every CRC, every game file, the update, the GLSL
  package the reference one: OK); release files committed in the fork (75b19ed). The Opus sounds checked on the Switch
  build in Ryujinx (emu_xmop2, a hard-link game folder): the music and voices play from Opus, aligned with the XMA to
  the sample. The early toml read of banjo_code_blocks looked for katamari.toml (the base's name): fixed, rebuilding.
- 17:20-17:50 A full race on the PC (race1: Grand Prix, Chao Cup race 1, lap 2 of 3; the picture right; the log keys
  agree; the resampler guard 28 times). The rebuilt NRO in Ryujinx (emu_race1, 600 s): starts and runs, but the blind
  script took the SEGA Shop's path there (the emulator's save differs), so no race. The user: "we only have 122
  machine copies? ... all should be machined if possible": the three profiles of the last two builds sampled about 500
  game functions; 191 added (313 copies); 145 small and 27 tiny stay generated (the base's console measurement: +188 %
  as copies), 12 cannot be copied (their own hooks, a refused form). post_codegen made them (12 shards); PC build.
- The white title card seen during test drives (cg13_census1, hang1 at 106 s, emu_race1 at 168 s) is the same frame in
  both renderers (Vulkan on the PC, deko3d in Ryujinx): the game's own logo wipe, most likely its reset transition;
  to compare with console footage.
- 17:50-20:15 The machine copies' guard runs stuck on one screen: the reverb's copy, guarded on every call, starves the
  audio thread (tools/guard_bisect.py); with it unguarded, 312 copies guarded through the race: 128 M calls, 0
  differences. The CRI USM movies as H.265 (the user: "work on the CRI stuff now"): this game's MPV 2.067 matched to
  sasrt-nx's by shape (tools/func_match.py); the hook (app/src/ssasr_usm_movies.cpp) and the installer's USM path
  (CRI Movie 2.04's 64-byte prefix); 508.9 -> 193.9 MB; shown in its colours on the Switch build in Ryujinx after the
  current picture's planes were found at +5044. ZXC for the movies, LZ4 for the rest (measured: ZXC nowhere
  significantly better). The PC rebooted once (19:58); nothing was left half-done.
- 20:25-21:15 rc2 (builds/2026-11-25_2023_rc2: commit 748f4b85's NRO). The installer end to end again with the final
  settings (test/full_node.mjs, the zip on C: and deleted after): the GLSL package the reference one, the movies
  ZXC-packed (Credits 97.8 %, Gameplay 98.6 %), packfile.xpac LZ4 (92.6 %), 4.65 GB; test/check_zip.py: every CRC,
  every game file, the ZXC movies block for block: OK. The user: "can you please clean up files on D": this port's
  emulator and PC run screenshots, RenderDoc captures, audio dumps, the H.265 test movies, RenderDoc exports, two
  tools' scratch folders and the superseded rc1 removed (about 5 GB; the logs, the build folders, the shader pipeline's
  files, the extracted DLC the record tools read, and the user's game, update and DLC files kept).
- 2026-11-25 23:28 to 2026-11-26 23:28, the GPU goal (the user: "work on pixel identical gpu changes no clock changes
  either to GPU ms down to 33.33ms for a total of 24 hours"; "work uninterrupted"). 23:35-23:55: the console's race had
  drawn most of its pixel shaders with their generic variants (rc2's cache: 6 of the top shaders' 80 race variants;
  the console compiled 2 more in the background in the whole race): out/dksh2 and out/dksh3 (every recorded race
  variant), tools/deko3d_cache_index.py, ssasr_gpu_round_urgent. 00:00-00:08 Ryujinx (emu_gpu1): no top race shader
  missed the cache. 00:17 rc3. 00:24 ssasr_depth_slice_direct (A/B 301), checked in Ryujinx (emu_slice1). 00:45 a
  long Ryujinx run through the Chao Cup for the other tracks' variants (emu_cup1). The console has been asleep since
  about 23:25 (sys-botbase and FTP do not answer): nothing measured on it yet.
- 2026-11-26 08:10-10:55, machine copies for every profiled function and hand-written natives for every game function
  at 0.9 ms or more (the user: "please give every profiled function a machine copy ... give every function 0.9ms or
  over a hand writte native", then "I don't want to test on console until you finish the natives ... then test"):
  699 more copies (1,012); the PC guard through the race (verify_race3: 226 M calls, 0 differences). Natives: the
  reverb (tools/ssasr_reverb_native.py), this game's memcpy for the engine constants' sixteen calls a draw, the trail
  vertex writer (tools/ssasr_trail_native.py, with its own self-check: no guard can repeat it). The guard found one
  gap (a native's callees' registers, fixed in localize_native.py) and, on ARM, three copies writing a NaN with the
  other sign (taken out). Checked on the PC (201.9 M calls, 0 differences; the reverb 25,531, memcpy 427,387, the trail
  57,344 passes) and on ARM in Ryujinx (the reverb 18,746, memcpy 6,778, 0 differences). Commit ccc6ef48; rc8
  (builds/2026-11-26_1053_rc8, NRO md5 eade0aff...). The console has not answered since: the race test waits for it.
- 2026-11-26 11:15-15:21, ten more natives on the main thread (the user: "can I have 10 more hand natives before testing
  on console again on the main game thread"): the tree lookup, the transform array inverse, and eight from their
  copies by tools/ssasr_native_gen.py; the derived-matrix cache and a transform builder written and off (a NaN's sign
  on ARM). Checked on the PC and in Ryujinx's ARM guard: 0 differences. Commit 243c2322; rc9
  (builds/2026-11-26_1455_rc9, NRO md5 f03c4775...). On the console (15:10-15:21, stock clocks, the 8-car Seaside
  Hill race, 200 s): 33.4 fps (rc7 34.1, a different stretch of track: lap 3 reached against lap 2), 1 % lows
  21.2 fps (19.7), GPU 25.0 ms (24.1), main thread 25.93 ms of CPU a frame (26.61), the reverb 4.39 ms (6.45). The
  main thread is still the race's limit (busy 93 % or more in 16 of 20 windows). docs/ssasr-notes.md has the table.
- 2026-11-26 16:30-19:00, the non-exact batch (the user: "do all 30 in one big batch please try as many non exact things
  we need as much performance as we can get"): 18 of the combined table's 30 rows done or switched on (SSASR_NON_EXACT,
  SSASR_RELAXED_FLOATS, the existing non-exact switches, ABI trust, r1 assumed, 251 guarded indirect calls, 101 more
  copies, the copy rewrites), one taken back after the PC census (denormal flush: integers ride float copies), the
  rest each a project of its own (docs/ssasr-notes.md). Console race: 34.9 fps against rc9's 32.7 on the same
  stretch, the main thread 25.90 ms of CPU a frame against 27.36. rc10b: builds/2026-11-26_1850_rc10b_nonexact.
- 2026-11-26 19:15-23:40, batch 4 (the user: "Work nonstop implement all those censuses please also implement the 10
  things you didnt implement in another big batch", then row 12, then "Do all 50 in current batch please"): the
  censuses (the differential float census: 2,292 of 112 M single operations a ulp apart, none more; the relaxed flags'
  guard census: zero signs, so -fno-signed-zeros came out; the stale-read census with its readers' addresses; the
  memo, compare-and-swap and underrun censuses), rows 15, 21 and 24 (row 24's barriers kept in the ten functions
  tools/find_self_loops.py found spinning), row 12 and the game thread's host code (gpu/ssasr_host50.h: 24 of the two
  tables' 50 in code, 6 there already, 20 not done with the reason in docs/ssasr-notes.md). Checked by the PC guard
  (four known artefacts), the delta verify (no difference), the marks' verify (4 misses, fixed) and the self-loop
  check. Console (normal clocks, the same Seaside Hill race): 36.2 fps against rc10b's 34.9, the game thread 24.69 ms
  of CPU a frame against 26.74, the render thread 14.70 against 16.43; the second MarkedDelta brought the capture back
  to 1.08 us a draw (rc10b 1.01, the first form 1.41). builds/2026-11-26_2245_batch4 (md5 9b583ab2) and
  2026-11-26_2320_batch4b (md5 2d5a472d). Disk: 9.6 GB of superseded packages, build trees and run captures deleted
  at the user's word.
- 2026-11-27 from 23:50, batch 5 (the user: "Work on all 190 ideas besides the one i exvluded you have 24 hours ...
  any ideas you find or come up along the way please add", the console exclusively for 24 hours): the host items in
  code (H2-H90 behind ssasr_renut_host50) and the N items found by new censuses (instruction classes, addressing
  forms, a false-sharing sweep, the dirty tags, the system allocations, the GPU breakdown); the codegen items the
  censuses showed empty marked with their numbers (out/batch5_plan.md). Thirteen console races of builds 5A-5J (one
  build raced twice for the spread): 34.4-35.0 fps over the race's 19 windows from the start, batch 4d 34.3: parity;
  N20 and N23 measured and off by default; the thread placement neutral. PC verify races (b5_verify, b5c_verify,
  b5g_verify): the four known artefacts, no delta or mark miss. Commits 9d3e9de3, 535f4e34 (local, not pushed).
  builds/2026-11-27_0235_batch5j (md5 bfc2230b).
- 2026-11-27 from 07:08, the loads batch (the user: "Please work on all 125 try and do a couple big batches your
  discretion unintrrtupted for 24 hours when waiting on builds or runs to finish come up with nore ideqs and inplement
  them"): L1-L125 (the four tables of load ideas) and M1... found on the way, in out/loads_plan.md. Batch A (one-line
  ring slots, a smaller ring, the capture record's hot fields first, its clear moved to the take): console race loadsA
  33.9 fps, 31.4 ms a frame at 1,200 draws (5J 31.7): parity; PC verify clean; commit c2d8711d. (The first PC
  "build" for it did not run: bare `cmd` in the PowerShell tool is devkitPro's msys2 shim; the verify race was redone
  on a real build of 07:43 and the commit message corrected.) M1, the address census in the SDK sampler
  (switch_profile_addresses): the game thread never reads the 0xE0000000 view (the one on 4 KB pages, +34 ns), 44.5 %
  of its loads and stores go to the physical heap through 0xA0000000. M4: PPCContext is 6.4 % of the game thread,
  mostly the copies' return write-backs and reloads of functions whose LiveOut was ALL only because a list, a toml
  keep-array or a comment names them (M3, 208 functions, 31.7 % of the samples).
  Batch B (M3's LiveOut fix, M12's copies, L103's six, M7/M8/L107, the data on 2 MB blocks which did not run): 30.33
  ms at 1,200 draws over four races (the baseline 30.72), one crash in a fifth (no report). Batch C (+ M16, the user's
  "knowing what a call can write": whole-program write summaries, 103 reloads forwarded, 2.4 M checked on PC with 0
  differences): 31.02 over five races; the functions that rose have the same code in both builds (placement or
  variance). Batch D (+ M17, the user's "pass guest registers in host registers": 2,067 inlined members take the
  registers by reference; + the data and bss on 2 MB blocks, which needed the relocation part between the read-only
  data and the data swapped too): 30.08 over five races (35.1-35.5 fps): -0.9 ms against C. The A/B (loadsD with the
  data on 4 KB pages, toml only: 30.43 over three): register passing about -0.6 ms, the data on 2 MB blocks about
  -0.35 (34 MB of heap: the loader's copy stays). M18 (M17 in the natives' headers too) and the address census's L80
  line: loadsE, built and checked on PC (219.5 M guarded calls, the 4 known differences). Commit 86c9d0e4 (local).
  The AMS crash reports (the user's word, read only): loadsB_r5's crash was the guest job worker calling a function
  pointer of 3 (a garbage job object; once in every run so far); a second report was the race script relaunching the
  dead game with the close's A (the script's third form presses A only while a title runs). The lows (24 fps in the
  slowest window, 1 % lows 13-15 in the worst) did not move. builds/2026-11-27_1136_loadsD (md5 381c5224),
  2026-11-27_1247_loadsE (md5 99bf3013).
