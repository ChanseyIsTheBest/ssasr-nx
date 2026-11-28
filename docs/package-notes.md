ssasr-nx package notes (Sonic & SEGA All-Stars Racing, Switch) - 2026-11-25
==========================================================================

What this package is
--------------------
The everyday Switch build (app\out\switch: every game shader built in, the 313 machine copies in place: every
function three emulator profiles sampled that the copy tool takes and that is not under 40 instructions; no PGO, no
LTO) with this port's settings compiled in, the prebuilt shader cache (deko3d_shaders.bin, 13,969 variants), its ELF
and the source snapshot. Copy COPY_TO_SD_switch_ssasr-nx\ to sdmc:/switch/ssasr-nx/ and add your own files: the
extracted disc in game_root\ with Title Update #2's default.xexp beside default.xex, the update's Resource\patch1.xpac
in update\Resource\, and the DLC packages (optional) in dlc\. README.txt has the layout.

What was checked, and how
-------------------------
- PC (the same code, Renut on Vulkan): the logos, the title, the front end, a new profile, the test drive, and a full
  Grand Prix race (race1: Chao Cup race 1, Seaside Hill, 8 racers, lap 2 of 3 reached; the script drives blind, so
  the race's end was not reached); the picture side by side with the SDK's emulated Xenos GPU and the user's console
  footage (the shadow cascades, the game's gamma ramp, the waterfall glow behind the roofs fixed). The machine
  copies: see "The machine copies' check" below.
- Ryujinx (this build, the shipped settings, with the shader cache): the logos, the title, the front end, the loading
  screens and the test drive run without a freeze. Many frames there are drawn only in part (a diagonal half, a
  corner, black under the HUD); the PC never shows it, and Ryujinx fails 74 global-memory loads in its translation
  of this game's 55 vertex shaders that fetch vertices through a storage buffer (ilomilo-nx, the same base: none).
  Whether any of it happens on the console is the first thing to look at.
- The movies: with your own extracted files (this package's way) the game's USMs play through CRI's own MPEG decoder,
  as before. The web installer can make them H.265 instead (NAME.usm.hevc: 509 -> 194 MB), which this NRO shows on the
  console's video hardware; that path ran in Ryujinx (software H.265 there) with the right picture, not yet on a console.
  To try it with this package: on the PC, `python -P tools\hevc_usm_pack.py <game>\Resource\Movie\Logos.usm
  Logos.usm.hevc` (ffmpeg with libx265; the same for Gameplay.usm and Credits.usm), then put each NAME.usm.hevc beside
  its NAME.usm in game_root\Resource\Movie\ on the SD (the .hevc is read first; delete the .hevc to go back).
- No timing was compared between emulator runs (the console decides performance).

The machine copies' check
-------------------------
313 functions run as machine copies (in place: the generated function's symbol is the copy). On the PC (the same
copies behind hooks) the guard ran each copy and the generated original on the same inputs and compared every register
and every byte written, on every call, through the logos, the front end, the test drive, the menus and a race: 309 of
the 313 reached, 128,385,139 calls compared, 0 differences. The game's reverb (sub_8237BE40) was left unguarded in that
run, because guarding it on every call slows the audio thread so much that the game waits on it at the autosave notice;
its copy runs unguarded in every normal run. On ARM: a guard build of this NRO's code in Ryujinx (the copies and the originals both compiled for aarch64) compared 1,868,279 calls of 242 copies through the front end and the test drive: 0 differences. The Switch build with all 313 in Ryujinx: the logos, the intro movie, the
title and the front end (one earlier run stopped at the attract movie's start under heavy load; the next two played it
through).

What to test first on the console (in this order)
--------------------------------------------------
1. Start: the SEGA and Sumo Digital logos, the CRIWARE logo, the title. The first start compiles the shaders the cache
   does not have: expect pauses at the first loads.
2. The front end and a new profile, then the test drive (the game offers it on a new profile): is the picture whole
   (not cut diagonally or black under the HUD)? If it is cut, configs\: copy renut.toml over ssasr.toml with
   `banjo_deko3d_draw_resolves = false` added (Ryujinx drew most frames right that way) and compare.
3. A full race (the PC has run one; play one to the end): the stands' roof shadows, the waterfalls, the HUD, the
   results screen.
4. Audio: the engine and the 3D sounds. ssasr_resample_nan_guard catches a NaN frequency ratio the game sets on a
   voice (28 times in one PC race, 25 in a 300 s Ryujinx run, bursts of voices at once); each catch is logged
   ("[ssasr] resampler guard") in logs\rex\ when the log is on.
5. If it freezes: the stall watchdog (banjo_stall_watch_seconds, renut.toml) writes every thread's stack to
   logs\rex\banjo_profiler.log; tools\switch-cpu-profile.py --elf ssasr-nx.elf names them.
6. If it fails at the very start (before the logos): `banjo_code_blocks = false` in ssasr.toml turns off the 2 MB code
   blocks, the one start-up step no emulator runs. Before this package that key was read from katamari.toml (the
   base's name) and did nothing here.

Turning on a console profile
----------------------------
Copy configs\renut_profile.toml over ssasr.toml (the CPU sampler on, its stacks on, the stall watchdog off), play the
scene for 3-5 minutes, then send logs\rex\rex_profile.log with this package's ssasr-nx.elf. On the PC:
  python tools\switch_hot_bulk.py rex_profile.log ssasr-nx.elf --min-samples 1 --merge --write app\src\cpu\hot\localized_bulk.txt
for more machine copies, and tools\switch_hot_functions.py for the hottest functions (the hand-written natives' gate,
docs\optimising-functions.md). renut_ab.toml runs the in-run A/B targets in 30 s halves (target 1 is the do-nothing
control); stand still in one place for 10+ minutes.

Decisions left to you
---------------------
- MSAA: the base's one sample is shipped; the game's own 4x is configs\renut_msaa4.toml (2x: renut_msaa2.toml).
- 1080 lines docked or dynamic resolution: configs\renut_1080_docked.toml, renut_dynamic.toml (not pixel-identical).
- The game ignores the stereo speaker setting (it always mixes five channels): a stereo mix would need patching
  (worth it only if audio is near the top of a console CPU profile).
- PGO + LTO: built for 1.0.0 (2026-11-28; docs/ssasr-notes.md, "PGO + LTO for 1.0.0").
- The web installer: published (2026-11-28, https://chanseyisthebest.github.io/ssasr-nx-installer/), its Opus and H.265
  re-encodes on by default (the sounds 852 MB to 499 MB), its shaders compressed (590 MB to 50 MB) and, with "compile"
  on, every shader variant the console met compiled in the browser (docs/ssasr-notes.md, "The installer: every shader
  variant the console met").

The web installer
-----------------
The fork makes this package from the player's own disc, Title Update #2 and DLC in their browser, with the shaders
from the game's files (and the 8 run-time ones in its release NRO). Tested end to end in Node (test/full_node.mjs:
6,737 shaders made, a 4.66 GB zip; test/check_zip.py: every file right) and its release files checked as committed
(test/check_release.py). To try it locally: `python serve.py 8193 .` in that folder, then http://127.0.0.1:8193/ in
Chrome or Edge.
