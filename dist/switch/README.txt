ssasr-nx: Sonic & SEGA All-Stars Racing (Xbox 360, title 53450815, Title Update #2) on the Nintendo Switch
==========================================================================================================

A ReXGlue static recompilation, built from the ultimate base (renut_nx_ultimate_base): its SDK fork, its post-codegen
CPU passes and reNut's Direct3D-level renderer on plume's deko3d back end (no NVK, no PM4 ring). Your own game files
are needed; nothing of the game is in this package except the recompiled code and its compiled shader cache.

Credits: reNut's renderer by masterspike52 (its author permits its reuse in these ports); the ultimate base and the
ports whose fixes it carries; renut-nx, sa2-nx, NetherSX2_nx, battd_nx and the bejeweled3-nx / zuma ports; sasrt-nx
(Sonic & All-Stars Racing Transformed's port, this game's sister: its EDRAM depth restore and GPU items). GPL-3.0 where
the sources are.

SD card layout
--------------
sdmc:/switch/ssasr-nx/ssasr-nx.nro          the program
sdmc:/switch/ssasr-nx/ssasr.toml            settings, the only toml the NRO reads (see "The tomls")
sdmc:/switch/ssasr-nx/deko3d_shaders.bin    the prebuilt shader cache (the device adds to it as it meets new shaders)
sdmc:/switch/ssasr-nx/game_root/            the disc's files: default.xex, Resource/ and the rest (extract your ISO;
                                            the ISO itself is not read), and Title Update #2's default.xexp beside
                                            default.xex (needed: the recompiled code is the update's, and the
                                            game's data must match it)
sdmc:/switch/ssasr-nx/update/Resource/patch1.xpac   the title update's data (the game opens Update:\Resource\patch1.xpac;
                                            the folder is found by that file)
sdmc:/switch/ssasr-nx/dlc/                  the DLC packages (Xbox 360 LIVE files: the Metal Sonic pack, the
                                            pre-order pack, the unlock pack), read in place

The tomls
---------
The settings are compiled into the NRO (app/ssasr_switch_defaults.toml), and it reads one file over them: ssasr.toml.
A toml under any other name does nothing, so to use one of these, copy it over ssasr.toml.

In configs/:
renut.toml        the shipped settings with the logs, profiler and diagnostics on: Renut on deko3d, the Xbox 360's 720
                  lines in both modes, the base's one sample (no MSAA), no dynamic resolution, the game's own gamma
                  ramp (as the 360's display applies it). A package carries it as ssasr.toml.
renut_play.toml   the same with the diagnostics off (for playing).
renut_ab.toml     the same with an in-run A/B list, 30 s halves, target 1 as the do-nothing control. Stand still in one
                  place for 10+ minutes; the log's "[renut A/B]" lines give each target.
the others        options that change the picture (renut_msaa2 / msaa4: the game's own MSAA; renut_1080_docked;
                  renut_dynamic), one key away from renut.toml each, for you to decide on, and test settings
                  (renut_verify.toml, renut_pgo.toml, renut_profile.toml).

Cores
-----
The port runs on the three cores a homebrew launch gets (no forwarder made for this game).

Profiling
---------
The ELF (ssasr-nx.elf) and the source snapshot (source_<commit>.tgz) are the ones this NRO was built from: a console
profile (configs/renut_profile.toml: rex_profile.log with switch_profile_stacks) maps to source lines with them.

Known
-----
- The first start compiles shaders the cache does not have yet: long pauses at the first loads (the device keeps what
  it compiles in deko3d_shaders.bin, so later starts are faster).
- The game's audio can feed XAudio2 a NaN frequency ratio here (not on the 360); ssasr_resample_nan_guard (on) keeps
  the audio thread from looping on it (the game froze without it). Its origin is still being looked for.
- The movies: your own files play through the game's own CRI decoder (MPEG-1 on the CPU). The web installer
  (ssasr-nx-installer) can re-encode them to H.265 (Resource/Movie/NAME.usm.hevc.lz4b, 509 -> 194 MB), which this NRO
  shows on the console's video hardware (ssasr_hevc_movies, on); a picture without the installer's tag still goes to
  the game's decoder, so both kinds of file work.
- The web installer also packs the game's files (LZ4; the movies ZXC) and can re-encode the sounds to Opus
  (NAME.str.xmop); the NRO reads all of these in place of the original files.
