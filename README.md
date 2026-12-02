<p align=center><img src="docs/icon.jpg" width=256 alt=""></p>

<h1 align=center>ssasr-nx</h1>

<p align=center>Sonic & SEGA All-Stars Racing (Xbox 360) on the Nintendo Switch, as homebrew.<br>
Version 1.0.2 by ChanseyIsTheBest.</p>

## Install

Use the web installer with your own copy of the game and Title Update #2 (the DLC packs are optional):
**https://chanseyisthebest.github.io/ssasr-nx-installer/**

It makes the whole `switch/ssasr-nx/` folder for your SD card, in your browser: nothing is uploaded. The NRO alone is on
the [releases page](https://github.com/ChanseyIsTheBest/ssasr-nx/releases), for updating an installed copy.

## Features

- Single player and split screen, with Title Update #2 and the DLC packs.
- A native Switch renderer: the 3D image at 1088x612 handheld and 1488x837 docked. Resolution, frame cap, MSAA, SMAA,
  brightness and the button layout are in the game menu (hold A+B+X+Y+L+R).
- Built with PGO and LTO; logging off except crash reports.
- The game's 4.04 GB of files take about 3.2 GB on the SD card (compressed, the movies as H.265, the sounds as Opus).

## Building

This repository holds no game files and no code made from the game: the build makes everything from your own copy.
See [docs/building.md](docs/building.md); every finding of this port is in [docs/ssasr-notes.md](docs/ssasr-notes.md).

## Credits

- **ChanseyIsTheBest**: this port and the base it is built on,
  [renut_nx_ultimate_base](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base), and the ports whose fixes and
  tools it carries ([docs/ultimate-fixes.md](docs/ultimate-fixes.md)): [renut-nx](https://github.com/ChanseyIsTheBest/renut-nx),
  [sa2-nx](https://github.com/ChanseyIsTheBest/sa2-nx), NetherSX2_nx, battd_nx, the bejeweled3-nx / zuma ports,
  sasrt-nx and ilomilo-nx.
- **reNut and [masterspike52](https://github.com/masterspike52/reNut)**: Renut's Direct3D-level renderer (reused with
  its author's permission).
- **[Tom Clay](https://github.com/rexglue/rexglue-sdk)**: the ReXGlue SDK, built on the work of the
  **[Xenia](https://xenia.jp)** team.
- **[StevensND](https://github.com/StevensND/nfsmw-nx)**, **[nebadasSwifty](https://github.com/nebadasSwifty/masseffect-nx)**,
  **[hedge-dev](https://github.com/hedge-dev/XenosRecomp)**, **[plume](https://github.com/renderbag/plume)**,
  **[deko3d](https://github.com/devkitPro/deko3d)** and **[uam](https://github.com/devkitPro/uam)** by fincs,
  **[devkitPro](https://devkitpro.org)**, **[switchbrew](https://github.com/switchbrew/libnx)**,
  **[KhronosGroup](https://github.com/KhronosGroup/SPIRV-Cross)**, and the other libraries in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Legal

No affiliation with SEGA, Sumo Digital, Microsoft or Nintendo. Sonic & SEGA All-Stars Racing is a trademark of SEGA.
You must provide your own legally obtained copy of the game. Running homebrew requires custom firmware, which violates
Nintendo's terms of service and can get a console banned.

The source code is under the GPL-3.0 License ([LICENSE](LICENSE)), like the ports it builds on; the SDK keeps its
BSD-3-Clause license ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
