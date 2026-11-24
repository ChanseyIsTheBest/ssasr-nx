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
- 07:00-07:35 Renut's Direct3D hooks moved: three references (Katamari, N&B TU3, ilomilo) paired with this game
  (tools/d3d_propagate.py), 279 hooks on agreeing routes, 26 on one, 3 by hand, every device function checked by hand
  (Swap the only VdSwap caller, CreateDevice's 0x5F00 device and its init chain, Clear, Resolve, predicated tiling,
  the locks). Present is not linked: the game calls Swap itself. The device layout measured (ilomilo's 20209 layout to
  the ring words, then 4 and 8 bytes shorter): 168 renderer lines rewritten; eight guest data addresses.
- 07:40 The game's archive format read (.xpac: 20-byte entries, zlib): 6,681 shader containers in the data files
  (tools/ssasr_file_shaders.py; packfile.xpac 5,777, the Metal Sonic pack 757, the frontend shader caches 122).
- 07:45 The game opens `Update:\Resource\patch1.xpac` (the SDK mounts the update folder as update:) and its DLC as
  `%s%i:\*.xpac` with `Private\*.edat` flags.
- 07:50 The register diet audited on scratch code generations: 55 functions read a non-volatile register before
  writing it with the diet on (most on paths their compiler knew dead): the diet stays off until each is checked.
- Ryujinx data folder `D:\New folder\ryu-data\ssasr` made (bis, system, profiles, Config.json from katamari's; its own
  SD with `switch\ssasr-nx\{game_root,update,dlc}` junctions to the game, the update and the DLC packages).
- The PC build waits for the build slot (Poker Smash's release build, then ilomilo's PC build).
- 07:20-07:45 (the clock above ran ahead in my notes; these are the real times) the hook remap, the offsets, the
  occlusion-query GetData, the three locks' unused second argument (ilomilo's wrappers), the gamma Flags forms;
  0 of 338 hooks bypassed (tools/hook_bypass_check.py); arg-register check: 300 of 305 hooked functions read
  Katamari's registers, the 5 others explained.
- 07:36 First PC build started (D:\ssasr-nx, RENUT=ON, the xex's 57 shaders and the frontend's 232). XenosRecomp:
  332 DXC errors of two kinds (POSITION1 as an interpolator, getWeights3D), fixed after the build.
- The calling-convention censuses: entry none; exit reads only `twi 31,r0,22`.
