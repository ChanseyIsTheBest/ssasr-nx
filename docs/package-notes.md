ssasr-nx package notes (Sonic & SEGA All-Stars Racing, Switch) - 2026-11-25
==========================================================================

What this package is
--------------------
The everyday Switch build (app\out\switch: every game shader built in, the 122 machine copies in place, no PGO, no
LTO) with this port's settings compiled in, the prebuilt shader cache (deko3d_shaders.bin, 13,969 variants), its ELF
and the source snapshot. Copy COPY_TO_SD_switch_ssasr-nx\ to sdmc:/switch/ssasr-nx/ and add your own files: the
extracted disc in game_root\ with Title Update #2's default.xexp beside default.xex, the update's Resource\patch1.xpac
in update\Resource\, and the DLC packages (optional) in dlc\. README.txt has the layout.

What was checked, and how
-------------------------
- PC (the same code, Renut on Vulkan): the logos, the title, the front end, a new profile, the race intro and the
  test drive; every self-check 0 differences (the PC verify run: the 122 copies compared over 4.33 M calls, 0
  differences); the picture side by side with the SDK's emulated Xenos GPU and the user's console footage (the shadow
  cascades, the game's gamma ramp, the waterfall glow behind the roofs fixed).
- Ryujinx (this build, the shipped settings, with the shader cache): the logos, the title, the front end, the loading
  screens and the test drive run without a freeze. Many frames there are drawn only in part (a diagonal half, a
  corner, black under the HUD); the PC never shows it, and Ryujinx fails 74 global-memory loads in its translation
  of this game's 55 vertex shaders that fetch vertices through a storage buffer (ilomilo-nx, the same base: none).
  Whether any of it happens on the console is the first thing to look at.
- No timing was compared between emulator runs (the console decides performance).

What to test first on the console (in this order)
--------------------------------------------------
1. Start: the SEGA and Sumo Digital logos, the CRIWARE logo, the title. The first start compiles the shaders the cache
   does not have: expect pauses at the first loads.
2. The front end and a new profile, then the test drive (the game offers it on a new profile): is the picture whole
   (not cut diagonally or black under the HUD)? If it is cut, configs\: copy renut.toml over ssasr.toml with
   `banjo_deko3d_draw_resolves = false` added (Ryujinx drew most frames right that way) and compare.
3. A full race (not tried anywhere yet): the stands' roof shadows, the waterfalls, the HUD, the end of the race.
4. Audio: the engine and the 3D sounds. ssasr_resample_nan_guard catches a NaN frequency ratio the game sets on a
   voice (25 times in a 300 s Ryujinx run, a burst of voices at once); each catch is logged
   ("[ssasr] resampler guard") in logs\rex\ when the log is on.
5. If it freezes: the stall watchdog (banjo_stall_watch_seconds, renut.toml) writes every thread's stack to
   logs\rex\banjo_profiler.log; tools\switch-cpu-profile.py --elf ssasr-nx.elf names them.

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
- PGO + LTO: not built (only on your word).
