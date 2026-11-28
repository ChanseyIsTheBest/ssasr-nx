<p align=center><img src="docs/icon.jpg" width=256 alt=""></p>

<h1 align=center>ssasr-nx</h1>

<p align=center>Sonic & SEGA All-Stars Racing (Xbox 360, title 53450815, with Title Update #2 and its DLC) on the PC and the
Nintendo Switch, recompiled with ReXGlue and drawn by Renut's Direct3D-level renderer on deko3d.</p>

> [!NOTE]
> Version 1.0.0 (2026-11-28), by ChanseyIsTheBest. The Switch package is made from your own copy of the game, title
> update and DLC by the web installer, [ssasr-nx-installer](https://chanseyisthebest.github.io/ssasr-nx-installer/)
> ([its repository](https://github.com/ChanseyIsTheBest/ssasr-nx-installer)). A port started on 2026-11-25 from
> [renut_nx_ultimate_base](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) (5e318b38, ports 1-283).
> [docs/ssasr-notes.md](docs/ssasr-notes.md) has every finding with its evidence, [docs/progress-log.md](docs/progress-log.md)
> what was done when. This repository holds no game files and no code generated from a game: you need your own copy of
> the game, and everything made from it (`app/generated/`, the shaders) is made on your own computer.

## Building

As the base: [docs/building.md](docs/building.md). This port's own steps:

- Extract the disc with `tools/extract_iso.py`, the title update and the DLC packages with `tools/stfs_extract.py`; copy
  the update's `default.xexp` beside `default.xex` (the generator and the game apply it) and keep the update's
  `Resource\patch1.xpac` in a folder `update` next to the game folder (mounted as `update:`).
- `app/assets` points at the game folder. Build from a path without an "&" (this port's folder is reached through the
  junction `D:\ssasr-nx`): cmd reads an unquoted "&" as a command separator.
- The shaders: `tools/renut_shader_dump.py` (the 57 in `default.xex`) and `tools/ssasr_file_shaders.py` (the 6,681 in
  the `.xpac` archives and the frontend shader caches) into `out/renut_shader_dump`.
- `tools/ssasr_build_pc.bat` (the PC build with Renut), `tools/run_pc.ps1`, `tools/run_ryujinx.ps1` (this port's own
  Ryujinx data folder), `tools/make_ssasr_tomls.py` (the package's tomls, `dist/switch/ssasr-nx`).

## Credits

- **ChanseyIsTheBest** — the ports, the ultimate base and this port.
- **reNut and [masterspike52](https://github.com/masterspike52/reNut)** — Renut's Direct3D-level renderer (reused with its
  author's permission).
- **[renut_nx_ultimate_base](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base)** and the ports whose fixes it
  carries (its README, [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [docs/ultimate-fixes.md](docs/ultimate-fixes.md)
  name them), [renut-nx](https://github.com/ChanseyIsTheBest/renut-nx), [sa2-nx](https://github.com/ChanseyIsTheBest/sa2-nx),
  NetherSX2_nx, battd_nx and the bejeweled3-nx / zuma ports; sasrt-nx (Sonic & All-Stars Racing Transformed, the same
  developer's later game) and ilomilo-nx, whose tools this port took.
- **[Tom Clay](https://github.com/rexglue/rexglue-sdk)** — the ReXGlue SDK, built on the work of the
  **[Xenia](https://xenia.jp)** team.
- **[StevensND](https://github.com/StevensND/nfsmw-nx)**, **[nebadasSwifty](https://github.com/nebadasSwifty/masseffect-nx)**,
  **[hedge-dev](https://github.com/hedge-dev/XenosRecomp)**, **[plume](https://github.com/renderbag/plume)**,
  **[deko3d](https://github.com/devkitPro/deko3d)** and **[uam](https://github.com/devkitPro/uam)** by fincs,
  **[devkitPro](https://devkitpro.org)** and **[switchbrew](https://github.com/switchbrew/libnx)**,
  **[KhronosGroup](https://github.com/KhronosGroup/SPIRV-Cross)**, and the other libraries in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Legal

No affiliation with SEGA, Sumo Digital, Microsoft or Nintendo. Sonic & SEGA All-Stars Racing is a trademark of SEGA.
Users must provide their own legally obtained copy of the game. Running homebrew requires custom firmware, which
violates Nintendo's ToS and can get a console banned — your call.

Source code is provided under the GPL-3.0 License (see [LICENSE](LICENSE)), like the ports it builds on. The SDK keeps its
BSD-3-Clause license (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
