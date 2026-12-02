# Sonic & SEGA All-Stars Racing port: notes

This file records the port: what each step found, with its evidence. The project is a copy of the ultimate base's
files (renut_nx_ultimate_base 5e318b38, ports 1-283, `D:\renut-ultimate\base`, read-only; no history), which builds
Beautiful Katamari as checked in. Comments that say "katamari-nx", "ilomilo-nx", "banjo-nx", "sasrt-nx" and so on record
findings from those ports.

The user's request (2026-11-25, 06:21 AEST): port Sonic & SEGA All-Stars Racing (Xbox 360, title 53450815) to the PC and
the Switch with ReXGlue from the ultimate base, the Switch the main goal; work uninterrupted until 06:25 AEST on Thursday
26 November 2026; no console work until the user says so (PC and Ryujinx only).

Credits: Renut's renderer (masterspike52's reNut; its author permits reuse in the user's ports), the ultimate base and
the ports whose fixes it carries (its README, THIRD_PARTY_NOTICES.md and docs/ultimate-fixes.md name them), renut-nx,
sa2-nx, NetherSX2_nx, battd_nx and the bejeweled3-nx / zuma ports; the sister port sasrt-nx (Sonic & All-Stars Racing
Transformed, the same developer's later game) and ilomilo-nx (the same base, the same day: its tools and notes were
the worked example). GPL-3.0 where the sources are. Game data is never committed or distributed.

## Decisions (made without asking, as the request said)

| What | Decision | Why |
|---|---|---|
| Game files | the disc extracted with `tools/extract_iso.py` into `D:\sonic & sega all star racing\game` (17,271 files, 3.9 GB) | the request |
| Title update | `update\default.xexp` (Title Update #2) copied beside `default.xex` in the game folder; `Resource\patch1.xpac` in `update\Resource` | the SDK applies a sibling `<xex>p` when it loads the executable (sdk/src/system/user_module.cpp), for the code generator as for the game, so the generated code is the update's ("XEX patch applied successfully: base version: 0.0.0.1, new version: 0.0.2.1") |
| DLC | the three packages extracted into `D:\sonic & sega all star racing\dlc\{metal_sonic,preorder,unlock}`; the packages themselves are what the base reads in place from `dlc\` (port 265) | the request |
| Port folder | `D:\sonic & sega all star racing\ssasr-nx`, git, local commits only (the user's GitHub noreply address) | the request |
| Build path | the junction `D:\ssasr-nx` (to the port folder): every build is started from it | the folder's name has an "&", which cmd and .bat files read as a command separator; CMake keeps the path it was configured with, so the whole build tree sees no "&" |
| Build path | everything (builds, tools/codegen.ps1, post_codegen) run through the junction `D:\ssasr-nx`; after a change to a codegen input (renut_config.toml, renut_funcs.toml, renut_hooks.toml, overrides.toml) `app/generated/codegen.stamp` is deleted before the build | the generator's dependency file (app/generated/codegen.d) records the four tomls under the real folder's path even in a build from the junction ("&" and spaces escaped), and Ninja did not see a change of renut_config.toml; with the stamp gone the build's codegen step runs (build 5 did: its generated code has the diet, checked by its locals and its missing lr stores) |
| `app/assets` | a junction to the game folder | no second copy on a shared D: drive |
| Internal project name | `renut` (as the base) | the base's CMake, passes and renderer glue name `renut_*` files and targets; the NRO, its title and the SD folder are ssasr-nx |
| SDK host binaries | the base's `sdk/out/win-amd64` (rexglue.exe and the SDK libraries, built from the same sources at 5e318b38), the DXC binaries, `out/glslang` and `out/deko3d_tools` copied from the base's working tree | git leaves them out of a fresh copy (ilomilo-nx's finding) |
| Register diet (codegen) | off for the first code generations (`non_volatile_as_local`, `elide_lr_stores`, `non_argument_as_local`); on from build 5 (09:30) after the audit (20 functions excluded, 130 non-argument keeps, app/renut_config.toml) | each needs this game's own audit first (katamari-nx's and ilomilo-nx's order) |
| PGO profiles | `pgo/` and `pgo-inplace/` emptied | they were Katamari's; a port trains its own |
| Icon | `tools/switch/icon/ssasr_icon.jpg`, plain text made for this port | no game art |
| Build turns | from 09:10 the group's convention: at most two builds and one Ryujinx run on the machine; this port's own Ryujinx runs only while nothing compiles | the brief says to take turns "as they do"; the other two sessions follow the user's rule relayed by the Ridge Racer 6 session ("two builds and one ryujinx session at a time overall is fine"); my question to that session about it got no answer by 09:10, and waiting for single slots cost about an hour |
| Gamma | the game's own gamma ramp on (`banjo_renut_game_gamma`) | the user against console footage: "the gamma is a bit too bright compared to the real console" |
| Machine copies | every sampled function the copier takes (313), except those under 40 instructions and tiny leaves | the user: "all should be machined if possible"; the base measured small copies +188 % slower on the console (callers lose the inline, every call hands the registers over), so those stay generated unless the user wants them anyway |
| Installer codecs | the movies ZXC, everything else LZ4 | the user's rule ("unless zxc gives a sig better result"); measured: ZXC at most 1.5 % smaller anywhere |
| Installer re-encodes | the template's defaults kept (H.265 movies and Opus sounds ticked; both lossy) | the page offers them as options; publishing and the defaults are the user's decision (final report) |
| Emulator tests of installer output | a hard-link copy of the game folder (tools/make_link_root.py) with the stand-ins, the emulator SD's `game_root` junction pointed at it for one run and put back, the folder index made by the installer's own code | the game folder and its junction stay as they are; Ryujinx's full folder scan otherwise takes the whole run |

## The game (2026-11-25)

- Disc: XGD2, 17,271 files. `default.xex` (7,585,792 bytes): original PE name `SSR_Xbox360_f.exe`, title **53450815**,
  media 1BD509B8, version 0.0.0.1, base `0x82000000`, entry `0x82170818`, image `0x1570000` (22.5 MB); AES + basic
  compression. Imports `xam.xex` (148) and `xboxkrnl.exe` (304) at 2.0.9328.0 (minimum 2.0.8955.0).
- XDK **2.0.9328** (D3D9, D3DX9, XGRAPHC, XAPILIB QFE 9, XAUDIO2 / XAPOBA QFE 4, XBOXKRNL, XNET, LIBCPMT, XMCORE,
  XONLINE, XHV2, XMP, XAVATAR, XFFB, X3DAUD, XPARTY): the same XDK build as Mushihimesama Futari, Ketsui and Skate 3
  (renut-nx's docs/xdk-versions.md); between N&B's title update (7978) and ilomilo / Bangai-O (20209). No Renut port is
  at 9328.
- **Title Update #2** (`TU_19KA20L_0000004000000.00000000000G1`, LIVE, content type 0x000B0000, 807 blocks):
  `default.xexp` (497,664 bytes) and `Resource\patch1.xpac` (2,801,664 bytes). Version 0.0.0.1 -> **0.0.2.1**; the
  patched image is the same size as the base's ("0 function table entries written again"). Code
  `0x82120000-0x8265C2F4` (generated REX_CODE_BASE / SIZE).
- **DLC** (LIVE, content type 0x00000002): "S&SASR DLC METAL SONIC PACK" (38,670 blocks: `dlc0.xpac` 158 MB and
  `Private\dlc0.edat` = "dlc0"), "S&SASR Pre-Order Pack" (`Private\preorder.edat` = "test") and "S&SASR Unlock Pack"
  (`Private\dlcunlock.edat` = "test"): the two small ones carry only a 4-byte flag file, so they unlock content on the
  disc.
- Data: `Resource\packfile.xpac` (2.1 GB), `Resource\Audio` (855 MB, 16,019 `.str`), `Resource\Movie` (three USM),
  `Resource\SumoToolResources` (1,050 `.stz`), `Resource\Select`, `.zig` / `.zif` files, `Scripts\*.sbn`,
  `ShaderCache\`, `Resource\Ghosts`, `projected.hlsl` / `shadow.hlsl`.

## Code generation (2026-11-25)

- `tools/codegen.ps1` (the base's `rexglue.exe`): about 32 s, 187 files.
- **First run**: one "target not in any function": `0x82356608` (`addi r3,r3,8; b 0x82355310`, a this-adjusting
  thunk jumped to from the next thunk at 0x82356614), declared in `app/config/renut_funcs.toml`. Second run: clean.
- **Pointer sweep** (`tools/pointer_fixpoint.py`): pass 1, 10,295 gaps, 106 candidates, **89 accepted** (vtable and
  callback-table entries; four "built at" callbacks, none 0x14 after its build: no jump-table bases), 17 rejected;
  pass 2 fixpoint.
- **Gap sweep** (`tools/gap_sweep.py`): 10,270 gaps, 426 candidates, **142 accepted**; fixpoint after one pass.
- **Jump tables** (`tools/switch_check.py --code 82120000:8265C2F4 --gen app/generated`): 781 `bctr` (574 indirect,
  118 absolute, 50 byte, 39 half), 207 switches generated; truncated 0, wrong targets 0, missed 0. Two "no bound in the
  code" (their index registers are bounded on the way in: `sub_822583F0`'s r29 is a 4-bit field, 16 cases;
  `sub_821BB810`'s r9 is `cmplwi r9,14` on its path, 17 cases generated); two with extra cases never taken; three odd
  shapes generated as indirect calls (right).
- **Built pointers** (`tools/built_ptr_scan.py`, port 191): one, `0x82288D28`, a sort comparator built at 0x822A1FD0
  and passed as the compare callback of the sort `sub_82131E38` (base, count, size 4, compare): declared in
  `app/overrides.toml`. Then 0 candidates.
- **setjmp / longjmp** by shape: setjmp `0x823C0C30` (the hook word at `0x834BA5CC` first, `bnectr`, then `mflr`,
  `mfcr`, `stfd f14,0(r3)`: the only one), longjmp `0x823C0910` (`mr r6,r4`, the check of +312, `mr r7,r3`, `lfd
  f14,0(r7)`: the only one). The same shapes as Bangai-O's and ilomilo's.
- 20,714 functions registered (12,205 in `.pdata`).

## Renut's Direct3D hooks at this game's addresses (2026-11-25)

The base's hooks are at Beautiful Katamari's addresses (XDK 2.0.5632). No Renut port is at 9328, so the hooks were placed
by three references paired with this game, each on its own (`tools/d3d_propagate.py`: the render / sampler state
tables by their default columns, unique shapes, aligned calls):

| Reference | Pairs | State tables here |
|---|---|---|
| Katamari (the base's image, 5632) | 1,380 | sampler 0x82660998 |
| N&B title update 3 (banjo-nx-ult, 7978) | 4,992 | sampler 0x82660998 |
| ilomilo (ilomilo-nx, 20209; its hooks moved from the base) | 2,014 | render **0x826604D8**, sampler **0x82660998** |

`tools/renut_hook_remap_ssasr.py` gives each hook line up to four routes: A (Katamari's address), B (the line's N&B
note), C (banjo-nx-ult's hook of the same name), D (ilomilo-nx's hook for the same Katamari address). **279 placed where
the routes agree, 26 on one route** (most of them route D: the device functions the propagation reaches only through
ilomilo, whose Direct3D is closest), **3 by hand** (MANUAL in the tool): D3DVertexBuffer_Unlock `821376D0` (Katamari's
instruction for instruction), SetVertexShaderConstantB / SetPixelShaderConstantB `82175E38` / `82175E98` (device words
2528 / 2532, as Katamari's). Every one-route device hook was also found by hand first (`tools/fn_info.py`, `tools/ppc_dis.py`):

- **Swap** `sub_821230E8`: the only caller of the VdSwap import (`bl 0x826564D4` at 0x8212338C). The game calls it
  itself (`sub_8246CF88`: Swap(device [0x828E8008], the front buffer, a params block on the stack)); **D3DDevice_Present
  is not linked** in this game.
- **Direct3D_CreateDevice** `sub_8217FCC0`: allocates **0x5F00** bytes, 128-aligned (`li r4,128; li r3,24320`), the same
  size as ilomilo's / Bangai-O's XDK 20209 device; its device init `sub_82188EA8` calls XenonGpu_Initialize
  `82182288`, InitializePresentationParameters `821889A0`, InitializeApiState `82188738` and ResetAllState `82122FF0`;
  the CDevice constructor part `sub_82188E38` loads the XDK build qword from `0x82660A90` (0x0002000024704000:
  2.0.9328.0) into +10880 and the creation thread (GetCurrentThreadId `sub_82133058`) into +10888.
- InitializePresentationParameters makes the auto surfaces with CreateTexture `8217EAA0` and CreateSurface `8217EBC0`
  (twice), binds them (SetRenderTarget `82120090`, SetDepthStencilSurface `8213B340`), then calls **SetGammaRamp
  `8217C570` and SetPWLGamma `8217C658`** with `li r4,0` (Flags) before the ramp.
- **Clear** `8213A750` (calls ClearF `8213A4A0`), **Resolve** `82134E60` (962 instructions; the public signature: the game
  calls it with flags, rect, dest, point, level, slice, colour in r4-r10, ClearZ in f1 and stencil / params on the
  stack; no wrapper as ilomilo's had).
- **Predicated tiling**: the game's own wrapper module (0x8246CF88-0x8246D4xx) calls **BeginTiling `8213CF38`** (it
  clears through ClearF) and **EndTiling `82123F70`** (it resolves through Resolve twice), with Katamari's registers
  (Flags r4, Count r5, rects r6, colour r7, ClearZ f1, stencil r9); the base's raw hooks are bound there.
- Locks: UnlockResource `82140120` (VB_Unlock `821376D0` and the texture-level unlock `821210C0` tail into it), LockResource
  `82122640`, LockSurface `82122568` (GetSubresourceLayout `8213A948`, then LockResource), Lock2DSurface `82120DA8`,
  LineTexture_LockRect `8213FCC0` (`li r4,0; li r5,0`, then Lock2DSurface with the arguments shifted by two),
  VertexBuffer_Lock `8213F3A0`.

**Not linked in this game** (no function of their shape, and no caller where Katamari's sat): D3DDevice_Present,
GetDeviceCaps (no `li r5,304` copy in Direct3D's code), AddRef, Acquire / ReleaseThreadOwnership,
DrawIndexedTessellatedVertices, IndexBuffer_Lock, CreateIndexBuffer, ConstantBuffer_Unlock, Surface_UnlockRect (the
`lwz r3,24(r3)` first form is absent: 821210C0 is the texture's own unlock), Surface_LockRect, Lock3DSurface,
Volume_LockBox, GetSurfaceLevel / GetCubeMapSurface / GetVolumeLevel, SetTexture's inline copy; BeginRingManual's shape
(`lwz r3,48(r3); blr`) is at `0x8216D708` with no caller. They stay compiled and unregistered.

`out/renut_map/hook_remap_report.txt` has every line with its routes.

## The device layout (2026-11-25)

`tools/device_offset_votes.py` over the 305 paired hooks (`out/renut_map/device_votes_kat_ssasr.txt`):

| Katamari | This game | Evidence |
|---|---|---|
| 0 .. 10943 | the same | the public part, fences and flags |
| 10944 .. 11811 | +12 | 10996 -> 11008, 11000 -> 11012 (as ilomilo) |
| 11812 (vertex declaration) | +180 | 11812 -> 11992 (as ilomilo) |
| 11813 .. 13183 | +184 | the private render state, index buffer, targets, streams, textures, viewport, scissor, shaders, predication, tiling (as ilomilo) |
| 13184 .. 13351 | +192 | clear colour / Z / stencil 13184 -> 13376, InKickOff 13216 -> 13408 |
| 13352, 13360 | +216, +220 | KickOff / KickOffSegment (5 and 3 votes) |
| 13428 .. 13447 | +224 | VerticesRingEnd 13652 |
| 13480 .. 21511 | **+232** | KickOffSegment's command buffer 13492 -> 13724 (and 13512 / 13516 -> 13744 / 13748, 14904 -> 15136, by hand), 13500 -> 13732 (6 votes), present interval 13572 -> 13804, the auto surfaces 14800-14808 -> 15032-15040, the gamma ramp 14980 -> 15212, SwapCount 16536 -> 16768, 16684 -> 16916, 21508 -> 21740 |
| 21512 .. 21564 | +236 | display mode 21516 -> 21752, 21524 -> 21760 |
| 21590 .. 21639 | +240 | 21592 / 21596 -> 21832 / 21836 (Swap) |
| 21640 .. 22259 | +1920 | 21640 -> 23560, 22244 / 22248 -> 24164 / 24168 |
| 22260 .. 22271 | +1928 | BehaviorFlags 22264 -> 24192 |
| device size 0x5700 | 0x5F00 | Direct3D_CreateDevice `li r3,24320` |

So this game's device is ilomilo's (XDK 20209) up to the ring words, then 4 bytes shorter (no +236 step at the command
buffer) and 8 bytes shorter from the swap bookkeeping on, in a device of the same size. `tools/renut_device_offsets_ssasr.py`
rewrote 168 renderer lines (0 literals outside a zone); kStateTagChunks' range is ilomilo's (0x2EAC + 0x104, by hand),
the delta chain's private unread end 11904 and its 40 read chunks as ilomilo's.

**Guest data** (`tools/d3d_data_addrs.py`: aligned address constants of the paired functions, by Katamari's and by
ilomilo's pairs):

| What | Katamari | This game | Evidence |
|---|---|---|---|
| XDK build qword | 0x82AD93F8 | 0x82660A90 | the CDevice constructor's `ld r11,2704(0x82660000)`; 2.0.9328.0 |
| VdGlobalDevice import slot | 0x82000750 | 0x820005FC | 15 / 15 votes (ilomilo's pairs) |
| full viewport | 0x820FAEB4 | 0x82000D94 | 3 / 3, the same 24 bytes |
| XPhysicalAlloc no-large-pages flag | 0x8315DFE0 | 0x826A6B9C | both references |
| format table | 0x820FA9D0 | 0x82002EC8 | 10 / 10, the same 128 bytes |
| HiZ owner | 0x8315E830 | 0x826A6BC8 | 3 / 3 |
| render / sampler state tables | 0x82AD8E48 / 0x82AD9308 | 0x826604D8 / 0x82660998 | the default columns |
| export switches (NaN vertex, 512 pixels) | none | 0x826A6BC0 / 0x826A6BC4 | ilomilo's pairs, 1 / 1 each |
| D3DCAPS9 | 0x820FC1F8 | none | GetDeviceCaps is not linked; no equal 304 bytes in the image |

The renderer's direct guest calls: GetCurrentThreadId `sub_82133058` (Katamari `sub_824C1C10`, the same three
instructions), XMemFree `sub_82611B28` (the game's own allocator behind XMemFree: CreateVertexBuffer frees with
`lis r4,0x24800000; bl` to it).

## The calling convention (2026-11-25, step 2)

On the generated tree after post_codegen in full:
- `tools/cc_entry_census.py`: 20,490 functions, 364 read a vector register on entry (the non-volatile v64-v127 save /
  restore helpers' shapes, v1-v2 arguments); 5,869 pointer-reached functions, **"reading v0 or v32-v63 on entry (must
  be none): none"**.
- `tools/cc_exit_census.py`: 7,171 indirect call sites, 69 with a register of EXIT_DEAD read after the call, all r0;
  `tools/cc_exit_reads.py`: **all 154 reads are `twi 31,r0,22`**, the unconditional trap the compiler puts after a call
  that does not return (TO = 31 traps whatever r0 holds): value-independent.

So the machine copies' register liveness keeps the base's defaults (`SASRT_REG_LIVENESS_EXIT_ABI` and `_HOOKS_ABI`
on); no `scratch_vectors_read_on_entry.txt`.

## The register diet: on from build 5 (2026-11-25)

The three codegen keys left out (`non_volatile_as_local`, `elide_lr_stores`, `non_argument_as_local`) were audited on
scratch code generations (`out/audit/manifest_gen.toml` / `gen2.toml`: the app's config with absolute paths, out of the
tree, without and with them). `tools/read_before_write.py out/audit/gen2 --noreturn=823C0910`: **55 functions** read a
non-volatile register before writing it on some path (ilomilo had 16):
- the CR save shapes (`mfcr` before any write: cr_as_local's, already on) in eight functions; setjmp (`sub_823C0C30`)
  and the four setjmp callers' `env.* = *` copies; two `xor r30,r30,r30`;
- XDK / library vector code reading v64-v127 that nothing sets (the base's `non_volatile_as_local_keep = ["v64-v127"]`
  covers it) and five functions reading v14-v31;
- **27 ordinary functions reached by `bl`** (0x82260818-0x823CC024: the game's own code) that read r14-r31 / f26-f30
  only on paths where an earlier branch skipped the register's set: e.g. `sub_82269DA8` sets r30 in a search loop
  that a flag test at 0x82269DC4 can skip, then passes r30 to `sub_82267BD0` as r6 on every path. On the console that
  is the caller's r30; with the diet it would be 0. Whether each such value is used (a dead path) needs reading each
  one; share_registers is wrong for them (they are not split pieces: their prologues save and restore, and the tool's
  own note says marking such a function clobbers its callers).
The diet stays off until each of the 27 is read (or a code-generation option keeps their non-volatiles exact).

**Second pass (2026-11-25 08:00): the error raiser.** 25 of the 27 read their register only after `bl 0x8223E478`
(or a call reaching it) with an error code (`li r4,4800` / `4801` / `3542`): sub_8223E478 is the game's varargs error
raiser, which calls sub_8223E2C8 and has no epilogue after it (sub_8223E2C8 ends in longjmp `bl 0x823C0910`).
`read_before_write.py --noreturn=823C0910,8223E2C8,8223E478` (9 no-return functions in the fixpoint) leaves 30 lines:
the CR save shapes, setjmp's own copies, the two `xor r30`, the v64-v127 reads (kept), `sub_823CC024` (two data words
after a function's `blr`, a pointer 0x823CC050 decoded as `lwz r17,-16304(r28)`; never called), and:
- `sub_822E8618` (9,634 instructions, a state machine; r15-r18, r23-r28 read on case paths its compiler knew set);
- four software-pipelined vector loops reading v14-v31 on their first pass (`sub_82575CD0`, `sub_825769B0`,
  `sub_82536598`, `sub_824C3520`).
share_registers is wrong for these (their non-volatile saves would be elided and their callers' registers clobbered),
so the plan is `non_volatile_as_local_exclude` for the five and every direct caller (so the register they read is the
caller's own ctx value, as on the console, wherever the caller set it).

**On (build 5, 09:30):** the three keys in app/renut_config.toml with 20 excluded ranges (the five and their callers)
and 130 `non_argument_as_local_keep` addresses (tools/non_argument_audit.py: functions that read r0 / r11 / r12 or a
non-argument volatile their caller set, xstart among them). Checked in the generated code: r12 and r31 locals, no `ctx.lr`
stores. The first diet run (cg13_census1) reached the test drive with every self-check at 0 differences (r1 mirror
764 M calls, 1.29 M stack forwards).

## Media: what the game has (2026-11-25)

- **Audio**: `Resource\Audio\**\*.str`, 16,019 files, 896 MB: every one a RIFF WAVE with an XMA2 fmt chunk (tag 0x166,
  little-endian XMA2WAVEFORMATEX, one stream, 32 KB blocks), 15,829 mono and 190 stereo (the music), at about 48 kHz:
  each file's stored rate is the encoder's own figure (17:00 census: 519 exactly 48,000, 6,182 within 8 Hz, 9,105 within
  64, 202 within 256, 5 farther; 2 at 44.1 kHz, 4 near 24 kHz; the earlier "+-8" came from a sample). Banks: `.abc` /
  `.xml` (fe, TestLib), `AAELists\*.axml`. The installer's Opus re-encode (16:50): its RIFF reader knew tag 0x0165 and
  the big-endian 'XMA2' chunk only, so every file was kept as XMA; fixed in the fork (lib/riffxma.js reads tag 0x0166;
  game.json "ids" with 16 bits of file for 16,019 files, near_hz 256). The port plays the samples one for one when the
  sound is declared at the Opus rate, so a 48,062 Hz voice declared as 48,000 keeps the game's own rate.
  The check (17:00-17:15): test/xmop_node.mjs on the music, the character voices and the English commentary (3,857
  files: 3,839 as .xmop, 409 MB -> 295 MB; 18 kept: 6 not smaller, 7 with packets too full for the tag, 5 at a rate
  not taken). tools/make_link_root.py made a game folder of hard links with those stand-ins (no copy). The PC build
  has no Opus decoder here (it loads libopus-0.dll at run time, none on this PC: "the game's .xmo sounds are silent"),
  so the check ran on the Switch build in Ryujinx, which links devkitPro's libopus: the emulator SD's game_root junction
  pointed at the test folder for one run, with an index made by the installer's own lib/vfs_index.js (without it the
  first start's full scan through Ryujinx's SD took the whole 240 s run), then both put back. emu_xmop2: 6 sounds
  "from Opus" (the front end's music, a voice, the test drive's music), no "silent" or Opus error. Both runs dumped
  what each XMA context hands the game (audio_dump_xma_s), and tools/xma_dump_compare.py paired run B's dumps with the
  PC's run A (the original XMA) by content: the two music pieces in Opus correlation 0.993 and 0.995, sample-aligned
  (lag 0), 16.5 and 18.3 dB signal to difference at 128 kbit/s; a voice at 32 kbit/s 0.929; the sounds still XMA in
  both 74-82 dB (the PC's and the Switch's XMA decode the same). The PC A/B (xma_a1 / xma_b1) only showed the missing
  DLL.
- **Movies**: `Resource\Movie\{Logos,Gameplay,Credits}.usm` (15, 233, 238 MB), CRI Movie 2.04 / MPV 2.067 (built
  2009-10-05/07; the strings at 0x82098CF9 and 0x8209A349), opened as `game:\Resource\Movie\%s.usm` (0x820E3F88,
  sub_825FE870). The H.265 path needs this game's own Sofdec hooks (sasrt-nx's are for a later CRI release): not done.
- **Archives**: `packfile.xpac` (2.1 GB, 1,105 entries), mostly zlib streams already (the entries' own compression or
  Sumo's zlib-compressed chunk files), so LZ4 / ZXC packing gains little on it.
- **Run-time shaders**: the image carries the D3DX HLSL compiler and HLSL source text (`float3 g_vFaceX : register(vs,
  c0);` ...): some shaders are compiled at run time, so PC runs capture them (Renut's shader_capture) for the build.
- **Occlusion queries**: the game issues D3D occlusion queries (D3DQuery_Issue sub_8217DB08, GetData sub_8217DD90);
  the base's answer (blur_renut_occlusion_queries, on) is wired to GetData.

## First PC runs (2026-11-25)

- **boot1** (07:57): Renut's device made at the game's CreateDevice, the render thread up, five run-time shaders
  captured, then a guest access violation 0.2 s in: the game calls **D3DVertexShader_Bind** itself (`sub_82180A18`,
  the first release's form: shader r3, Flags r4, declaration r5, stream strides r6, pixel shader r7; it reads the
  declaration's highest stream at r5 + 28), which was not hooked, so it read a Renut declaration record (host-order
  words: the count 0xF0CC00A3) and ran off the guest stack (a read of 0x70110000). Bound to the base's
  `D3DVertexShader_Bind_flags_hook` (port 173's, rehatched-nx's). With it 11 more found bodies turned on (BlockOnFence,
  AllocateInlineData, Begin/EndExport, the surface-desc thunks, GetGpuTextureDimensions, XGRegisterPixelShader,
  GetRenderTarget, GetDepthStencilSurface, GetViewport: each reads N&B's argument registers, where Renut wrote them;
  ilomilo-nx turns the same on) and the export switch words (0x826A6BC0 / C4).
- **The translator**: 332 DXC errors in the first build: this game's shaders pass a vector through **POSITION1**
  (286 pixel shaders read iPosition1, 22 vertex shaders write oPosition1; the table had Halo 3's POSITION2 only) and
  24 pixel shaders take **getWeights** of a 3D texture (no `getWeights3D`). Both added (handoff 01); 6,742 of 6,742
  shaders translate.
- **boot2** (08:25, 120 s, no input): the CRIWARE logo, the attract movie (`Gameplay.usm` through the game's own CRI
  decoder) drawn right, 60 fps; every self-check 0 differences. 100 % immediate draws (no recorded command buffers:
  the game links no Begin/Run/EndCommandBuffer). About 118 draws a second skipped for three run-time vertex shaders
  the cache did not have yet (captured: the game compiles some shaders at run time through D3DX).
- **menu1** (08:30, presses): the front end's 3D backdrop drawn right, then at the first A in the menus "Call to
  invalid or unregistered function at guest address 0x3EE66666". Under lldb (tools/lldb_trap.ps1, a breakpoint at
  the dispatcher's trap; the host frames named from the PDB with llvm-symbolizer): `sub_82527DB8`, the native-call
  dispatcher of the game's script VM ("smosbin", `sub_82449EC0`'s interpreter), looked up a native id beyond its
  table (0x826A3ED0: rows by (id >> 8) & 0xFF, columns by id & 0xFF) and read a float as a code pointer. Cause: the
  title update's `Update:\Resource\patch1.xpac` was never opened (the base looks for N&B's `db_index.txt` to accept an
  update folder), so the update's code ran the disc's scripts. With `--update_data_root` the same run passed; the
  folder is now found by its `Resource/patch1.xpac` (handoff 03).
- **menu3** (08:43): the update mounted, past the menu, then "[FATAL] Dispatch thread: deferred completion threw
  'Invalid UTF-8'" right after the DLC enumeration. lldb at `_CxxThrowException`: ContentManager::OpenContent hashing
  the root name of an **overlapped XamContentCreate**: the SDK's deferred run held a `string_view` of the game's
  buffer ("%s%i:" built on its stack), long gone when the dispatch thread ran it. Copied at the call now (handoff 02).
- tools/indirect_calls.py tagged no call site in this tree (the generator's `ctx.lr` store and the r1 local's suffix):
  fixed (handoff 04), takes effect at the next post_codegen.
- **menu5** (09:21, build 4): the CRIWARE logo, the attract movie, the front end, a new profile's first race intro
  (Seaside Hill / Whale Lagoon, Sonic's car) and the test drive (the game's tutorial drive: "Press [button] to exit
  test drive") with its UI, shadows and HUD, 240 s, 60 fps, every self-check 0 differences.

## The gameplay census and the log-decided keys (2026-11-25, steps 1 and 5)

The input script (`16:START`, A every 4 s to 96 s, `100:RT@300`, A every 6 s from 104 s, `LT@1.5` every 25 s from
130 s, random sticks from 110 s) takes a new profile through the front end into the test drive and drives it. The
two runs: **cg13_census1** (09:56, build 5 with the diet, 330 s, `banjo_diag_runtime_census`) and **hang1** (10:03,
the same, 360 s). `tools/ssasr_log_keys.py` reads the 10 s lines.

**CG-13 (BLUR_FPCR_ONE_MODE).** 17 of 26 windows met a denormal: at most 182 of about 70,000-110,000 FPU-mode regions a
second (0.2 %), 0 any-mode cold paths; about 164,000 flush-mode switches a second in the game code (the console's
`msr fpcr`s the one-mode build leaves out). The sites (the switch back to VMX mode that ends each counted region):
63 % `banjo::FormsSelfCheck` (the base's own deliberate ones at start-up); 21 % `sub_8258ACD0`'s `vrefp` (a per-car
update called for each of the 18,544-byte car records by `sub_825D9B08`; the region before it holds an integer to
float conversion and the virtual calls of the previous car, so its denormal operation is not pinned down); 16 %
`sub_82370298`'s `vmaddfp` (a vector mixing loop with `dcbt` prefetches, called through a pointer; its scalar code
builds gains with `fadds` / `fmuls` / `fmadds` of loaded floats: a gain decaying towards zero); the rest one-offs in
VMX code (sub_82456D90, sub_82457A28, sub_825F6B50, sub_82465E18). Verdict: no site found that divides, normalises or
guards against such a value, so the Switch build keeps the base's default (ON). Not exact: `sub_8258ACD0`'s region is
the one to read first if a console run shows a car or camera fault the PC does not.

**The four keys** (porting prompt step 5; gameplay windows only, test drive 60-266 s):
- `sasrt_gpu_skip_inert_draws`: 61-271 inert draws skipped in 13 of 21 gameplay windows: **stays true** (the default).
- `ultimate_renut_replay_inherit_same` and `banjo_renut_tags_check`: their lines never appear. The game records no
  command buffers (100 % immediate draws: "0 replayed from recorded command buffers"), so neither check ever runs;
  the toml sets the prompt's values (false, 256) for the record, at no cost or effect either way.
- `banjo_renut_stream_redeem`: no line in 200 s of driving; **false** once a full race (not only the test drive)
  shows none either.

**A hang (cg13_census1, 266 s).** The game thread's 10 s reports, the input script, the render thread's and the XMA
thread's lines all stopped at 10:00:28; the SDL audio thread and the capture thread went on (silence, "no game image
to capture"). The captures before it show the test drive with a white title card every 30 s (106, 136 ... 257 s; no
file opened at them, so not a load); the stop came 9 s after the sixth. hang1 (the same script, 360 s) drove on
without a hang (and showed the card once, at 106 s: corrected 17:50). The card is the same frame in both renderers
(Vulkan on the PC; deko3d in Ryujinx, emu_race1 at 168 s), so it is the game's own logo wipe (most likely its reset
transition when the blind-driven car leaves the track), not a rendering fault; to compare with console footage. Every PC run from here goes through `tools/hang_dump.ps1` (run_pc's arguments;
a 25 s gap in the 10 s reports attaches lldb and writes every thread's backtrace) until one catches it.

**Caught (hang2 at 85 s and hang3 at 45 s, 10:12 and 10:21, both while the Switch shaders were translating on 12+
cores: the load makes it likely).** One guest thread, F800004C (the game's audio thread: `sub_8236AD28` ->
`sub_8236BDA0` -> `sub_8236BC28` -> `sub_8238F940` -> `sub_8235D550`), runs for good in `sub_82374AA0`, the game's
own s16 -> float linear-interpolating resampler of one voice, in its step `frac += rate - trunc(rate); while (frac >=
1) { frac -= 1; pos++; }`; two of its xmm registers hold 0x7FC00000 (a quiet NaN). `bge` after `fcmpu` is taken for an
unordered compare on the Xenon too, so the generated code is faithful: a NaN rate or position loops there on the
console as well, and the question is where this run's NaN comes from. The main thread waits on a guest critical
section (`sub_82430550` -> `sub_82137478` -> `sub_821263A8`, the audio API's lock, in hang2 from the per-car update
`sub_825D9B08`). Both stops came as the race intro's surround channels started (the audio census: C, RL, RR from 0 to
full in that window). The voice object (`sub_8235D550`'s r3): +40 the resampler's state (+52 the fraction, +56 the
rate, compared with 1.0 for the copy path), +80 the resampler's pointer. Its +56 is written by some 30 functions of the
audio library (0x82354D50-0x8238E278), so the writer is found at run time: `src/ssasr_resample_diag.cpp`
(`ssasr_diag_resample_nan`, off by default) wraps the resampler and logs the first entries with a NaN, infinite or
huge rate or fraction with the object's words. tools/hang_dump.ps1 now also attaches a second time to the threads
running in renut.exe for their registers and the code at the PC.

**Since (11:20-11:30):** hang4 (400 s, the wrapper on) did not hang. rdc_pc1 (under RenderDoc) stopped at 45 s with
the wrapper silent and the audio thread in another DSP routine (`sub_8237BE40`, 1,476 instructions of delay lines,
probably the reverb) at the first attach and waiting at the second: that stop was the render thread inside NVIDIA's
shader compiler (RenderDoc bypasses the driver's cache), not the game. So the resampler is not entered with a NaN; the
NaN of hang2 / hang3 arises inside a call (a NaN sample or step from upstream DSP state), and the cause is still open.

## Twelve shaders uam could not compile, and the do-while structuring (2026-11-25)

The Switch shader step (tools/switch_shaders.ps1) died at 6,198 of 6,745 GLSL conversions when this session's process
crashed, leaving five `uam.exe` (deko3d's compiler, run by tools/deko3d_shaders.py as a check) running for 30+ minutes
at 5-13 GB each: 45 GB of commit memory on the shared PC (found and stopped at 11:12). With a time limit (120 s,
`--uam-timeout`) the rest converted and **12 pixel shaders time out**: exactly the 12 of the game's 6,745 that
XenosRecomp leaves as a `while (true) switch (pc)` state machine (15,700-24,700 GLSL lines each: SPIRV-Cross copies
thousands of phi values per iteration). On the console the runtime compiles with the same uam, so a draw with one of them
would never get its pipeline and could run the Switch out of memory. Each has two backward conditional jumps (do-while
loops the compiler lowered to `cjmp`), which the structurizer rejected. XenosRecomp now structures a do-while closed by a
backward conditional jump (`do { ... } while (jump condition);`, one back edge per head, the loop wholly inside its
region; anything else still falls back): the 12 become 1,000-1,300 GLSL lines and uam compiles each in seconds (19-22 KB
DKSH). No other shader changes (before, every shader with a backward jump fell back, and these 12 were all of them). None
of the 12 is drawn in the test drive's frame (hang4's draw log); where the game uses them is not known yet.

## The shadow cascades (2026-11-25, the user: "lighting and shaders are a bit skewed up on the pc build")

The test drive's frame (hang4's draw log at 150 s): six 64x64 colour resolves, then three 1024x1024 **depth resolves
into one stacked texture** (BACF28C0, slices 0, 1 and 2: the sun's shadow cascades), the 1280x720 scene (R8G8B8A8,
written as colour x g_hdrScale), a 640x384 -> 320x192 -> 160x96 bloom chain, and the composite `ps 2B45758E20AE9E6D`
(three bloom levels, saturation, contrast, brightness, the scene x2, g_toneMapControls), then two full-screen copies and
the HUD. The scene's pixel shaders take a shadow term from the stacked texture (`g_ShadowmapSampler`, 3D fetches).
Renut drew only level 0 slice 0 of a depth resolve ("Depth resolve into BACF28C0 (level 0, slice 1/2) not done"), so the
far cascades held nothing and everything past the near cascade was lit wrongly (the captures: the car's shadow, no
shadows from distant palms or columns). Fixed in render/draw.cpp (`ssasr_renut_depth_slices`, on; off restores the old
behaviour): a resolve into slice N > 0 is drawn into a 2D scratch of the destination's size
(`GetDepthSliceScratchLocked`, render/textures.cpp) and its float image copied into the slice (the words of slices > 0
are not kept; the shadow compare reads the float; deko3d's depth hand-over already excludes stacked destinations).
Not changed: the game's own display gamma ramp (`banjo_renut_game_gamma`, off in the base) would darken the midtones as
the 360's display does; turning it on changes the picture, so it is the user's decision (to be measured on this game).

**Checked against the emulated GPU (12:15, the user: "check emulated render as a reference").** `--banjo_renderer=emulated
--gpu_plugin=xenos --banjo_noncpu_enhancements=false --gpu_backend=vulkan --vulkan_device=1` (katamari-notes' recipe; the
gpu_plugin key is needed too) draws the game through the SDK's emulated Xenos (slow: one capture behind). The race intro
side by side (out/lighting_compare.jpg: before / fixed / fixed with the game's gamma / emulated): before the fix the stands
under the roofs were lit; with all three cascades they are shadowed as on the emulated GPU. Brightness of the same view
(mean RGB, share of pixels at 250+): Renut 122/131/138, 30 %; emulated 128/135/142, 34 %; Renut with the game's ramp
111/120/128, 30 %. So the very bright, saturated look is the game's own; the game's ramp (0 -> 0, 64 -> 193, 128 -> 462,
255 -> 1023 of 1024: about x^1.2) darkens below the emulated GPU's picture, which does not apply it either.

**The game's gamma ramp on (12:25, the user, with console footage of the title screen and the start line: "the gamma is
a bit too bright compared to the real console").** The 360's display applies the ramp the game loads; Renut (and the
emulated GPU) did not. `banjo_renut_game_gamma = true` in this port's settings: app/ssasr_switch_defaults.toml (the
NRO's built-in settings), tools/make_ssasr_tomls.py's SHIPPED (dist renut.toml) and the PC runs' app/out/pc/renut.toml.
The footage's roof shadow across the left half of the track is mid-race, nearer the arch than the test drive's camera at
the line; at the line the emulated GPU's shadow matches Renut's. To check in a real race.

**The freeze guarded (build 8, 12:05).** light1 caught it with the wrapper: XAudio2's sample-rate converter entered with
rate 0x7FC00000; the object's words +0x58..+0x64 = 1.0, 1/1024, 2.0, NaN (current, minimum `XAUDIO2_MIN_FREQ_RATIO`,
maximum, requested frequency ratio): the game set a NaN frequency ratio on a voice (XAudio2 clamps with compares, which
pass a NaN). `ssasr_resample_nan_guard` (on) gives the converter 1.0 for a NaN / infinite / huge rate and 0 for such a
position: light3 and light4 (2 and 1 guard actions, two voices at the same moment) ran through. The NaN's origin in the
game (its pitch or Doppler maths) is still to be found; the RR6 session was asked whether another port saw it.

## The waterfalls' glow through the roofs (2026-11-25, the user: "these two faint vertical stripes shouldn't be there")

Faint vertical glow columns on the underside of the right stands' roof at the start line, none on the emulated GPU
(out/waterfall_zoom.jpg). The frame (fuzzy1's draw log at the line): after the scene, two full-screen draws
(`ps 106A6E087375931D`) read the resolved full-resolution depth (`g_depth_texture`), pick texels for a 2:1 downsample and
write the depth words as colour (`oC0 = r0.zyxw`) into a 640x360 8_8_8_8 target (A3012070) whose EDRAM base and pitch
are those of the 640x384 depth target A3011170 (base 192, pitch 640), with a stencil pass in the same draws. Then the
bloom source pass (`ps FAD91613715E5550`, `6BEEB448901A00F9`: the waterfalls' glow sheets into a 640x384 colour target
cleared with flags F, colour only) tests depth (`>=`, reverse Z) against A3011170, which on the console is that copy.
Renut keeps each view as its own host target, so the depth was empty and the glow passed everywhere; blurred by the
bloom chain it showed as the columns. Three parts:
- `sasrt_renut_depth_restore` (the base's, off by default since it turned Sonic 4's sky white) on for this game
  (app/ssasr_switch_defaults.toml, the dist tomls, the PC runs): a depth target bound over the EDRAM a 32-bit colour
  target wrote since takes its words.
- the console's 8-bit post buffers (`renut_post_process_precision = "Game"`, already in this port's Switch settings;
  the base's PC default "High" made the copy target R16G16B16A16, which the restore does not take);
- render/draw.cpp `SsasrAliasedColorWinsLocked`: the copy's draws also write the depth target's stencil, and the depth's
  write was counted after the colour's, so the depth always looked newer and the restore never ran; a colour target of
  the draw that is one of the depth's restore candidates is made the newer write (only with the restore on).
The A/B (wf_off / wf_fix, the same script): the columns gone, the rest of the frame unchanged (out/waterfall_fix.jpg).
render/surfaces.cpp logs each depth target's restore candidates once (the first 12: EDRAM base, pitch, formats).

## The Switch's first runs and the shader cache (2026-11-25)

- emu1 (12:57, the verify toml): the logos, the title, a new profile, the test drive's loading screen; the log and the
  captures stop at 156 s with Ryujinx's "Wait on syncpoint 1 ... took more than 1000ms". emu2 (14:13, the shipped
  toml, the stall watchdog at 5 s): the same load took 61-269 s with no frame, then the test drive ran. The watchdog's
  dumps (tools/switch-cpu-profile.py with devkitA64's nm on the PATH): one thread in Mesa's GLSL compiler
  (ir_copy_propagation...: uam compiling shader variants on the device, through Ryujinx's ARM emulation), the main
  thread in QueueFrame. Not a deadlock: first-time variant compiles.
- The DKSH cache (tools/deko3d_variant_cache.py --generic --list <SD pipeline_list.bin> --runtime-log <emu2 log> --merge
  <SD deko3d_shaders.bin>): 2,085 pipelines and every shader's generic variant, 13,969 stage variants, about 50 min of 10
  cores (out/dksh1/deko3d_shaders.bin; the package's deko3d_shaders.bin).
- emu2's captures: the title, the loading screen and the test drive drawn; a white transition card with two diagonal
  black lines (the PC draws none: a quad's diagonal seam on deko3d, to look at with RenderDoc in Ryujinx).

## The installer's shaders: the disc, the update, the DLC (2026-11-25, the user: "figure out how to extract the shaders
out of the update and the dlc")

tools/ssasr_shader_records.py classes the build's 6,745 shaders by where their containers are: 56 in default.xex's
image with the update applied; 5,924 in the disc's files (101 records: 93 raw, 8 zlib; 177 MB to read); none only in
the title update (patch1.xpac's containers are all on the disc or in the image); 757 only in the Metal Sonic pack's
dlc0.xpac (13 raw records, 27.5 MB; the pre-order and unlock packs hold only .edat flags); 8 compiled by the game at
run time through D3DX (in no file). Katamari's DLC held no shaders, so its installer had no DLC path; the template
reads LIVE packages already (lib/stfs.js). The fork (D:\sonic & sega all star racing\ssasr-nx-installer, from the
template's 9e4184d): records with "source": "dlc" name a file inside a package (offsets in that file); lib/sources.js
gameContainers opens the packages the player gave and needs those shaders only when a package holds the file;
tools/make_release.py takes this port's records file and its "nro_shaders" (the 8 run-time ones, which
tools/renut_release_shaders.py --keep builds into the release NRO as a raw package). game.json: LZ4 for the archives,
the movies and executables as they are, the .str sounds to Opus (near_hz 8: the files' 47,992-48,008 Hz), Title
Update #2 required, the DLC optional.

16:20-16:35: the release NRO (app/out/switch-release: BANJO_RENUT_RELEASE_SHADERS on, the 8 run-time shaders built
in, no PGO or LTO) and make_release.py's release/ (6,745 shaders: 56 in default.xex, 6,689 in 114 records). The page's
own end-to-end test (test/full_node.mjs, the whole page build in Node on the game, the update and the three DLC
packages) then failed: the page's DXC rejected 5,964 of the 6,737 shaders ("use of undeclared identifier
'iPosition1'"). The page's translator (wasm/renut_hlsl) was the template's XenosRecomp, without this port's two
translator changes (bb672885's POSITION1 interpolator, 6dd5930f's do-while loops). Rebuilt from the port's
XenosRecomp (wasm/src/translator/build_wasm_translator.sh with BANJO_NX=D:/ssasr-nx, the emsdk 6.0.11 already on the
PC): 60 sample shaders all made, 44 the native GLSL byte for byte (the rest differ by the page's DXC version, as the
template says). The build script now writes wasm/renut_hlsl.sources.txt (the sources' SHA-256) and make_release.py
refuses a release whose translator is not the port's (handoff 12). The page's GLSL optimiser lacks the base's
"twinsel" pass, which lists two shaders of another game only: no effect here.

## Partial and black frames in Ryujinx (2026-11-25, 15:00-15:30; under investigation)

With the DKSH cache the Switch build no longer stalls (rdc_emu1: a capture every 15 s through the test drive), but
many frames are drawn only in a diagonal half or a corner, or are black under the HUD; the PC never shows it.
- RenderDoc in Ryujinx (tools/run_ryujinx_rdc.ps1, rdc_emu1 at 140 / 175 / 210 s; tools/rdc_run.ps1 needed its
  script path quoted: the "&" folder's spaces split it): the scene pass is right; the composite and the full-screen
  copies after it lose parts (a black corner, a quarter, scene fragments in random triangles in the 1280x720 BGRA
  scan-out target), every one of them a 3-vertex draw that a geometry shader expands (rect lists) or Renut's own draw
  resolves (banjo_deko3d_draw_resolves).
- Ryujinx logs 74 "Shader translator: Failed to find storage buffer for global memory operation Load" at the first
  shader batch in every run of this port; ilomilo-nx's runs (the same base) have none. A load it cannot place reads 0.
- A/B runs (the same NRO and cache): banjo_deko3d_async_variants = false: no change (not the provisional pipelines);
  banjo_deko3d_draw_resolves = false: most frames right (the race intro, the test drive), one diagonal frame left.
Open: which shaders Ryujinx fails to translate, and whether any of it happens on the console (the emulator's own
translation is in these pictures). The console decides; the PC build is right throughout.
- Which shaders: 55 of this game's vertex shaders read vertex data from memory through a storage buffer
  (`layout(binding = 15) readonly buffer type_ByteAddressBuffer`: the vertex formats the input assembler cannot take)
  and 3 write one (memexport, binding 14). On deko3d a storage buffer is a global-memory access whose address the
  emulator must trace to a buffer; ilomilo-nx has no such shaders (0 warnings), so the 74 failed loads are most likely
  these, reading 0 in Ryujinx. To check on the console (the user's), not decidable here.

## Audio channels, SMAA, the machine copies (2026-11-25, 15:45-16:00)

- Audio (porting prompt step 5): the default (5.1) census: menus FL + FR; gameplay FL, FR, C, RL, RR (LFE never).
  With `audio_speaker_config = 1` (stereo) the same: C, RL and RR stay full (stereo1). The game ignores the speaker
  setting and mixes five channels itself: a stereo mix would need patching per game (blur-nx's tools/stereo_mix.py),
  worth it only if audio is near the top of a console CPU profile. Not done.
- SMAA: `banjo_renut_smaa_after_ps = "2B45758E20AE9E6D"` (the final composite) in the Switch settings, the dist tomls and
  the PC runs: "SMAA ... 971 / 2211 frames" in gameplay windows (0 in the menus, which draw no composite).
- Machine copies: switch_hot_bulk.py --merge of emu2's Ryujinx profile added 122 functions to localized_bulk.txt (43 under
  40 instructions, 10 tiny leaves and 4 hooked left out); post_codegen made them (12 shards; it runs only with the code
  generation, so by hand after a list change). PC verify (verify_copies1, 300 s, the race script): 53 of the 122
  reached and on, 4.33 M calls compared, 0 differences; every self-check 0 differences; no hang. But (seen at 16:40):
  from its first capture (30 s) to its end the verify run showed one screen, the menu background with three lines of
  text drawn as empty boxes, at 120 fps, while the shipped build at the same point of the same script shows the title
  and then drives the test drive (stereo1, right after). So the 0 differences cover start-up and that screen, not
  gameplay; the verify settings (the guard running every hooked call twice, every self-check on) put the game somewhere
  the shipped build never goes. Its cause is open; the copies' gameplay check is the Ryujinx run with them in place
  (emu_rc1: the test drive, no fault) and, in the end, the console.
- The Switch build in Ryujinx (emu_rc1, 300 s, all of today's settings and the 122 copies in place): the resampler guard
  acted 25 times (the PC: 1-2 a run), the rate 0xFFC00000, five to seven voices at the same moment each time: one value
  all the 3D voices share goes NaN (the listener's velocity in the Doppler factor, a zero time step, ...). The guard
  keeps the game running; the origin is still open (the Switch's one flush mode may add to it: CG-13).

## A full race (2026-11-25, 17:12, race1)

tools/ssasr_race_script.txt (the test-drive script, then `200:START` to leave the test drive, A every 4 s through the
menus, `300:RT@400` and A every 8 s; `--input_script_sticks=110`): the licence screen ("go for a test drive again any
time"), the mode menu (Missions / Grand Prix / Single Race: A takes Grand Prix), racer select (Sonic), the Chao Cup's
track list, race 1's intro (Seaside Hill, Whale Lagoon), then the race itself with 8 racers, the HUD (position, lap,
the racer bar) and lap 2 of 3 by 405 s (out/race1_sheet.jpg). The picture is right throughout (the stands' shadows,
the waterfalls behind the roofs, the lap-time pop-up). The script drives blind, so the car finishes last and the race's
end was not reached.

- The log keys over the race windows agree with the test drive's: no stream-redeem line (banjo_renut_stream_redeem
  stays false), up to 727 inert draws skipped a window (sasrt_gpu_skip_inert_draws stays true), SMAA after the
  composite in every gameplay window.
- The resampler guard acted 28 times in this run (the test drive: 1-2 a run): with eight cars the NaN pitch is common,
  so the guard matters in every race. Its hits do not line up with the clock's cut-out gaps (emu_rc1: the bursts fall
  between them), so a zero time step from the clock is not the cause; a car's own velocity term (a respawn's jump, a
  Doppler factor past the speed of sound) is the next thing to read.

## The machine copies: 122 -> 313 (2026-11-25, 17:40; the user: "we only have 122 machine copies? ... all should be
machined if possible")

The 122 came from one Ryujinx profile (emu2: the front end and the test drive). switch_hot_bulk.py --merge now takes
the three profiles of the rc1 build and the 17:15 build (emu_rc1, emu_xmop2: the front end, the test drive; emu_race1:
the front end, the test drive and the SEGA Shop's menus; each with the ELF of the NRO that wrote it, --min-samples 1).
Between them they sampled about 500 game functions: the 122 already copied, and 375 still generated code, of which
**191 are added** (313 copies in all) and 184 stay generated:
- 145 under 40 guest instructions (the base's rule, port 78: in sasrt-nx's console races its copies of functions that
  small cost +188 % against the generated code, because callers can no longer inline them and every call hands the
  registers over; a copy in place has the same two costs) and 27 tiny leaves (12 instructions or fewer, no calls: the
  generator already inlines them into their callers). `--min-instructions 0 --tiny 0` would take them too: the
  user's call, against the base's console measurement;
- 11 that an app or SDK source hooks itself (they are natives already) and 1 the copy tool refuses (a form it cannot
  copy: REX_MM_STORE_U32_C).
The profiles sample where the time is spent (the leaf), so a function that never showed in a sample is not hot enough
to gain from a copy. A console profile of real races (configs/renut_profile.toml) will add the race's own functions:
the emulator run with the race script took a different menu path (the SEGA Shop) and never reached a race.

## Why the guard runs never left the autosave notice (2026-11-25, 18:00-18:20)

verify_copies1 (15:45) and verify_race1 (18:00, the guard alone: banjo_hot_guard_calls=4000, period 1, every call of
every copy compared) both sat from 15-30 s on the autosave notice with its text drawn as empty boxes, at 120-650 fps,
for the whole run; the same build unguarded (race1) and with the bulk copies off (guard_nobulk) starts normally.
tools/guard_bisect.py (short guarded runs, half the copies off by their own keys, the captures compared with the broken
screen) found one copy: **sub_8237BE40**, the game's reverb (1,476 instructions of delay lines on the audio thread, the
hottest function of every profile). Guarded on every call it runs four times and logs every delay-line store: 1,462
calls in 25 s (gb_8a), about a third of real time, so the audio thread falls behind and the game's main loop waits on
it at that screen (its font not yet up: the boxes). Not a fault of the copy: unguarded, and under the default guard
(64 calls, then 1 in 4,096), the game runs (race1). So a gameplay check guards every call of the other 312 copies
(sub_8237BE40=false) and checks the reverb with a lighter guard.

**The gameplay check (verify_race2, 18:13, 450 s, the race script):** the guard on every call of the other 312 copies
(banjo_hot_guard_calls=4000, period 1, banjo_cpu_native_sub_8237BE40=false): through the front end, the test drive,
the menus and the race: 309 of the 313 copies reached, 128,385,139 calls compared, 0 differences (20 differed once and
not when repeated: another thread changing the inputs between the guard's runs), 34.2 M not comparable (they stop at a
call outside the copy; 148 of them with different stores before the stop: counted only, as the base documents). The
reverb's copy: its 1,462 guarded calls in gb_8a, 0 differences, and it runs unguarded in every normal run (race1).
(The 18:20 look at the start line's whale splash: the user confirmed the waterfall is right as fixed at 14:00; the
frame that looked wrong was hang1's, from before the fix.)

## The CRI USM movies as H.265 (2026-11-25, 18:20-19:10; the user: "work on the CRI stuff now", "read the media
compression guide in the ultimate base")

The movies: Resource/Movie/Logos.usm (15.4 MB, 255 pictures), Gameplay.usm (243.9 MB, 2,901: the intro / attract
movie) and Credits.usm (249.6 MB, 8,864): CRI Movie 2.04 / CRI MPV 2.067 (built 2009-10), MPEG-1 1280x720 at 30 fps
with ADX audio, 486 MiB. The base's method (docs/media-compression.md, "CRI Sofdec2 .usm": sasrt-nx's): the installer
writes NAME.usm.hevc (RXSFDH01: the USM byte for byte but each picture's slice data, which becomes one slice header, a
10-byte tag and zeros; plus the H.265 frames), and the port's hook on CRI MPV's slice loop finds the tag, takes the
slices off the stream without decoding them, and writes the H.265 picture (the Switch's NVDEC through nxvideo) into the
coded picture's planes. The game's own player, timing, audio and colour conversion are untouched.

- **This game's MPV**: tools/func_match.py (each function's PowerPC words with branch targets and 16-bit immediates
  masked, ranked by difflib against this game's functions of a similar length) matched sasrt-nx's MPV 2.082 functions:
  the slice loop sub_823EAEC8 (0.912), the slice decoder sub_823EABD8 (0.909), the macroblock decoders' last call
  sub_823E6E60 (0.909), the next start code sub_823E8130 (0.915); reading the loop gave the slice check sub_823E8698
  and the error path sub_823E6308. The decoder's fields past +5000 are 4 bytes later than sasrt's (slice count +5040,
  last / total macroblocks +5208 / +5220, chunk +5292, slice errors +5412, stop +5416, thread pool +5420); +4968 and
  the picture block at +4976 are where sasrt's are.
- **The hook** (app/src/ssasr_usm_movies.cpp): a look at the first slice (GetChunk / UngetChunk on the stream joint)
  before Sofdec runs; a tagged picture is taken slice by slice as Sofdec would consume it and its H.265 picture written
  (keys ssasr_hevc_movies, ssasr_hevc_nvdec, ssasr_hevc_decode_priority, ssasr_hevc_log, ssasr_usm_planes "UVY"); an
  untagged one goes to Sofdec as before, so the disc's files play as they did. This SDK's FFmpeg has no MPEG video
  decoder, so sasrt's host-MPEG-1 mode is left out. A new hook needs post_codegen in full (tools/direct_calls.py makes
  every unhooked call a direct __imp__ call: hook_bypass_check.py named the one bypassed call).
- **The 64-byte prefix**: CRI Movie 2.04 starts every video payload with 64 zero bytes before the MPEG data (all 12,020
  video chunks of the three USMs); sasrt's demuxer (3.11) has none and said "the video does not start with a sequence
  header". tools/hevc_usm_pack.py (sasrt's, copied) and the installer's lib/usmh.js skip it (it stays stored bytes).
- **Made and checked**: Logos.usm.hevc by the PC packer (libx265) 15.4 -> 4.9 MB; by the installer's own code in the
  built-in browser (wasm/mpeg1 + the browser's H.265 encoder, test/usm_browser.html) 15.4 -> 5.2 MB in 3 s, and
  Gameplay.usm 243.9 -> 89.2 MB in 133 s. hevc_usm_pack.py --check on the browser's Logos: 0 bytes differ outside the
  slice data, all 255 tags in place, 69.3 dB mean PSNR against ffmpeg's MPEG-1 decode (50.7 dB the lowest frame).
- **On the Switch build (emu_hevc2, 19:38, Ryujinx, the three stand-ins ZXC-packed as the installer writes them,
  ssasr_hevc_nvdec false: Ryujinx has no H.265 NVDEC):** "the first tagged movie picture (movie id 1, picture 0): its
  slices skipped, its H.265 picture shown"; Logos.usm.hevc and Gameplay.usm.hevc pictures shown from H.265 in order
  (1,500 pictures in the run's 200 s, all but one frame from the read-ahead); FFmpeg 7.1's software decode about 85 ms a
  picture in the emulator (the console's NVDEC: a few ms, the base's figures). The disc's own USMs (no tags) still go to
  Sofdec: emu_movie1 played them as before.
- **ZXC for the movies, LZ4 for the rest** (the user: "zxc compress the movies and l4z compress all other game files
  unless zxc gives a sig better result"): test/codec_compare_node.mjs (the installer's own packers, every file both
  ways): ZXC is nowhere significantly better (at most 1.5 % smaller than LZ4: the movies; packfile.xpac 0.4 %; 4,047.6
  MB to 3,859.6 MB with LZ4, 3,842.5 MB with ZXC), so game.json packs the USMs with ZXC (off the "as is" list) and the
  rest with LZ4. ZXC-packed USMs play on the PC (zxc_pc1: the logos and the whole intro).
- **Sizes now** (decimal GB): the game files the package takes 4.04; after LZ4 3.85; with the movies as H.265 (0.51 to
  0.19) 3.53; with the sounds as Opus too (0.88 to about 0.56: voices 47-49 %, music 81 % of their size, measured on
  the music, the character voices and the English commentary) about 3.21. The whole package with the shader package
  (0.59), the DLC (0.16) and the NRO (0.05): 4.65 with LZ4 only, 4.33 with H.265, about 4.01 with H.265 and Opus.
- **The picture's planes (20:00-20:15).** RenderDoc in Ryujinx (rdc_hevc) showed the first build's movie green with
  striped noise and its luma texture empty: nothing had been written. This version's slice loop runs with sasrt's
  +4976+32 block already zero (ssasr_usm_diag on the PC: +5008-+5020 zero after the loop; the two reference pictures at
  +4976 and +4992, each U, V, Y and the pitch pair 640 / 1280, its planes Y, U, V back to back). The macroblock writers
  take the current picture from +5044 / +5048 / +5052 (U, V, Y) and the pitches from +5056 / +5058, which sub_823EB2B8
  fills before the slices: kDecPlanes / kDecPitches now point there. After Sofdec's own decode of the logos' first
  pictures +5052 holds 30 and +5044 / +5048 128; the H.265 pictures written there give the same (rdc_hevc3), and the
  captured intro frame is the movie in its colours (out/hevc_movie_ryujinx.jpg).
- The PC rebooted at 19:58 in the middle of an emulator run; the emulator SD's game_root junction and folder index had
  already been put back (checked after), and the run was repeated.

**The copies on ARM (emu_guard1, 21:46, Ryujinx):** a guard build of the Switch NRO (the copies hooked with their
logged forms, SASRT_HOT_GUARD_FORMS on, IN_PLACE off; its folder in the session's scratch space on C: to spare D:,
configured through the D:\ssasr-nx junction) with the dense guard (every call for the first 4,000 of each thread,
then 1 in 16) and the reverb's copy off, through the test-drive script: 242 of the 313 copies reached, 1,868,279 calls
compared (the aarch64-compiled copy against the aarch64-compiled original, registers and every byte written), 0
differences (1 differed once and not when repeated); the game kept to its script to the end (362 s). With the PC's
128 M calls through a race this covers both compilers; the 71 copies neither run reached are the race-only and rare
ones (the race in Ryujinx goes another menu path).

## The NaN pitch: what is known (2026-11-25, 22:00; the guard stays)

- The converter (XAPO SRC, vtable 0x820017E8; constructor sub_8213DB48, reset sub_8213DA68) keeps its ratio fields at
  +88 (in use, 1.0 at reset), +92 (minimum 1/1024), +96 (maximum 2.0) and +100 (the requested ratio: the NaN; its
  resampler state is the object + 40, so the requested ratio is state + 60). sub_8213A5C8 clamps +100 to [+92, +96]
  with fcmpu / bge / ble, which a NaN passes on the Xenon too: the NaN is made upstream (the game's pitch or Doppler),
  not by the converter. The 360 never hangs there, so upstream the 360 never makes it: a float result the recompiled
  code gets differently (the first hit of a run comes as the test drive places the car on the track, 88 s in; bursts
  of 3-7 voices at once, so a value several voices share, such as the listener's).
- tools/find_float_const.py (functions loading a given float constant) found the converter's functions;
  the source voice's 28-entry vtable at 0x82049C90 is this-adjusting thunks into a second layer, not followed yet.
- tools/nan_watch.ps1 (lldb, a hardware write watchpoint that stops on a NaN written to a guest float): the voices'
  addresses change from run to run (nanw1: none of race1's), and a watchpoint on a busy word slows the game to a
  crawl. Next: take the address from the run's own first guard line and watch that voice's +60 (the same voices take
  NaN again within seconds), or hook the game's own pitch setter once found.
- **Caught (nanw3, 22:20):** with this run's own NaN voices watched (tools/nan_watch.ps1 -Address guard: the first
  guard lines name them, the watch on state + 60), the NaN write was stopped on the audio thread (F800004C) in
  sub_8235D438 (the converter's SetParameters: f0 = *r4, state+24 = f0 x state+56, state+68 = f0), reached through
  sub_8238EA70 (a forwarder to the converter's vtable slot 3) from sub_8236C938, which applies XAudio2's queued commands:
  a command of type 2 (+8) carries the ratio at +24. So the NaN is in a command the game thread queued through the API
  (SetFrequencyRatio), not made on the audio thread. The 28-entry table at 0x82049C90 is not the source voice's public
  vtable (slot 6 copies three words under a lock, slot 25 is a destructor). Next: find the routine that queues type-2
  commands (it writes +8 = 2 and the float at +24) and hook it to log the game thread's guest back chain when the float
  is NaN; that names the game's pitch code.
- The type-2 command is a generic "set the effect's parameters" record (sub_8236C938's type-2 path: target at +16, size
  at +20, the parameter bytes from +24, passed on as a pointer), so its poster copies bytes rather than storing a float:
  no function in the audio code stores a literal 2 at +8 and a float at +24 of one record (scratch search, 22:50). Next
  time: a dynamic trace on the game thread (a breakpoint on the queue's writer, found from the ring buffer the
  applier reads), or the game's own engine-pitch code from the sound bank names. The guard stays meanwhile.

## The console's GPU breakdown (2026-11-25, 23:10-23:13, rc2 on the console, handheld; the user: "sysftpd my sd card
## and give me a gpu performance breakdown")

The logs were read over sys-ftpd into `out/console_runs/rc2_1/` (not committed) and summed by
`tools/gpu_profile_summary.py` (Renut's per-10 s GPU profile blocks; the blocks at or above `--min-ms` are the race).

- The setup: handheld mode, 1280x720 swapchain and 3D at 1280x720 (1x), dynamic resolution off (its default in both
  modes). GPU 460.8 MHz, memory 1600 MHz, CPU 1020 MHz all through run 4; SoC 35-38 C, so no throttling.
- Only run 4 counts (the user: "just focus on the 1020/460/1600 run"): the CPU at 1020 MHz, the GPU at 460.8 MHz, the
  memory at 1600 MHz. Its Seaside Hill race and podium, 23:11:16-23:12:30.
- GPU-bound in the race: the GPU's time a frame equals the frame time (61-79 ms GPU at 12.9-16.9 fps), while the
  render thread is busy 9-17 ms a frame and the CPU total is about 100 % of 400 %. The front end runs at 52-58 fps with
  the GPU at 9-12 ms.
- Run 4's blocks at or above 50 ms (129 frames, 68.9 ms a frame on average):

  | ms a frame | share | what |
  |---|---|---|
  | 49.9 | 72.5 % | scene and full-screen draws at 1280x720 |
  | 4.7 | 6.8 % | depth resolves (D24FS8 depth to the guest's words) |
  | 3.8 | 5.5 % | draws at 1280x736 (the final composite, PS 2B45758E20AE9E6D, 3.0 ms) |
  | 2.0 | 2.9 % | SMAA (edges 1.4 ms) |
  | 1.8 | 2.6 % | colour resolves |
  | 1.2 | 1.8 % | 640x360 post-processing (PS 106A6E087375931D) |
  | 0.9 | 1.3 % | the 1024x1024 shadow map (depth only, 108.6 draws a frame) |
  | 2.5 | 3.6 % | the rest: 320x192, 640x384, 64x64, 160x96 passes, present and overlays |

- The heaviest pixel shaders in those blocks: PS 1A491BCB40E63231 15.2 ms (14.6 draws a frame), PS B108861FA53B5A06
  5.7 ms (0.7 draws a frame, so about 8 ms a draw when drawn), PS C9626FD645748341 3.2 ms, PS 8236CD80AC47815D 2.0 ms,
  PS 1A894CD2CECDF556 2.0 ms, PS 5D261D3A30EF76A1 1.4 ms.
- PS 1A491BCB40E63231 (2,149 lines of GLSL, 69 fetches) is a lit-surface shader with a 13-tap shadow-map filter: a
  depth-compare fetch at the centre and at twelve offsets (the eight neighbours at 1 texel and the four diagonals at
  0.5). B108861FA53B5A06, 1A894CD2CECDF556 and 1D43FC374B040958 have the same 13 taps on the same slot, and
  8236CD80AC47815D on another slot. Every tap carries the translator's run-time fetch handling, decided from the fetch
  constant: a stacked-3D path (two array fetches and a lerp), the texture-size query, the resolution-scale table (seven
  compares) and the 24-bit float depth decode. The branches are uniform, so the cost is ALU and registers rather than
  divergence. Specialising them per draw is where the most GPU time is.
- Options, none taken (the picture ones are the user's decision): dynamic resolution in handheld
  (`banjo_renut_dynamic_resolution_handheld`, 540-720 lines against 34.5 ms); docked mode (768 MHz GPU); SMAA off
  (2.9 %); specialising the shadow-tap fetch code in the translator (same picture); the depth resolves (6.8 %).

## The GPU goal: 33.3 ms, pixel-identical, stock clocks (2026-11-25 23:28 to 2026-11-26 23:28; the user: "work on
## pixel identical gpu changes no clock changes either to GPU ms down to 33.33ms for a total of 24 hours")

### Why the race cost 69 ms: the generic shader variants (found 23:35-23:50)

- The run-4 race drew most of its pixel shaders with their **generic** variants. The renderer specialises a pipeline
  per draw (the GPU rounds' words: the alpha function 903, the plain fetches and the 1x fold 926, the stacked-3D words
  934-936, the fetch conversion words 950-957); a variant not in `deko3d_shaders.bin` is compiled on the console in
  the background while the draws use the generic one. The console's own line at 23:12:30: "531 stages given the
  generic variant meanwhile", 30 uam compiles in the whole run (`banjo_deko3d_background_compile_share` 10 %: a
  compile of ~0.36 s then a rest of ~3.2 s, about 0.3 a second; half an hour of play for one track's variants).
- The rc2 cache (out/dksh1, made from the 14:xx emulator list: logos, profile, test drive's start) had **6 of the 80**
  race variants of the profile's top 25 pixel shaders; even the emulator's SD cache (21:53) had none of PS
  1A491BCB40E63231's. The base GLSL of all 92 run-time variants the console logged matches out/deko3d_shaders/glsl_opt
  byte for byte (FNV-1a of the text), so a cache made on the PC hits on the console.
- uam's code, generic against the race variant (scratchpad race_vs_generic.py over the cache): PS 1A491BCB40E63231
  3,447 instructions / 49 registers / 44 fetches against 311 / 34 / 18; B108861FA53B5A06 3,536 against 327;
  C9626FD645748341 1,839 / 70 against 315 / 69; 8236CD80AC47815D 3,287 against 305. Time in proportion to
  instructions (optimistic for the fetches and the fill) puts the top 30 shaders' share of the race from 62 % to
  about 10 %, the frame near 33-40 ms. The console decides.
- Three heavy shaders (D0FE438DE4862FFC 7.6 ms, 3DD6E60433C4DB4A 6.3, 073639875A1BFB3A 6.1 in the profile's sum) have
  no race key in the emulator's list: the console's own pipeline list and a `banjo_deko3d_log_misses` run give them.

### Done (same pixels by construction)

1. **out/dksh2/deko3d_shaders_b.bin** (16,643 variants, 0 failed; 2,671 new): tools/deko3d_variant_cache.py --generic
   --round-guess over the emulator's 21:51 pipeline list (6,456 pipelines) and out/dksh1's, the run-time variants of
   the console's logs and of every emulator run, merged over the emulator SD's cache (a superset of rc2's). All 80 race
   variants of the top shaders are in it. Its index beside it (below).
2. **tools/deko3d_cache_index.py**: NAME.idx as the console writes it (its bytes equal the index the runtime wrote for
   the emulator SD's cache), so the first start with a new cache reads the index and does not walk 468 MB of SD card.
3. **`ssasr_gpu_round_urgent`** (render/pipeline.cpp, on): a specialised pipeline a draw asked for whose key has the
   GPU rounds' words compiles its missing variants at once on the prebuild worker, as banjo-nx's fetch-specialised
   (terrain) pipelines do, instead of behind the 10 % share's rests. Not for the list's boot prebuild. The deko3d 10 s
   line counts them. For tracks and racers no list has recorded yet: the draws still take the generic pipeline until
   then, but for seconds, not half an hour. NRO 23:54 (app/out/switch, md5 48a09a13).

The console's own counters over run 4 (its 10 s deko3d lines, cumulative): 534 stages given the generic variant, 335
swapped in after a background cache read, **2** compiled in the background in the whole race (93 s of rests), so
about 200 stages, the race's heaviest shaders among them, drew generic code from the start line to the podium.

### Checked in Ryujinx (emu_gpu1, 2026-11-26 00:00-00:08: the new NRO and out/dksh2's cache, the race script)

- Not a timing (the emulator's speed says nothing): which variants the race's draws got. With
  `banjo_deko3d_log_misses` (out/emu_race_misses.toml), 208 variants missed the cache, none of them a race variant of
  the profile's top 25 pixel shaders but PS 073639875A1BFB3A's (one of the three with no recorded key; the prebuild
  compiled it). The misses are output-trim-only pixel variants (`901 65520`) and vertex shader variants.
- `ssasr_gpu_round_urgent` built 358 pipelines' variants at once (251 compiles, all added to the SD's cache); background
  compiles 3.
- The race renders right (captures at 15 s steps: shadows, track, HUD, lap 2 by 340 s).
- out/dksh3: the same build again with this run's pipeline list, its misses and the emulator SD's cache (with those
  251 compiles) merged.

### rc3 to rc6 (00:17-03:01), removed; now rc7 (05:15):
### `D:\sonic & sega all star racing\builds\2026-11-26_0515_rc7`, the 02:52 NRO md5 6d359e50 with out/dksh10 (48,359 variants)

out/dksh5 (every list and log, every guess: 44,235 variants, 978 MB) was pruned to out/dksh6 (`--prune`, no
alpha-function guesses: what the six emulator races built, the console's and the emulator's logged run-time variants,
every shader's generic variant): 32,938 variants, 607 MB, all 96 race variants of the profile's 25 heaviest pixel
shaders in it. A variant it lacks is compiled at once on the console (ssasr_gpu_round_urgent) and kept on the card.
out/dksh7 (03:01): the same over the snow track's pipelines too (emu_clear1): 33,261 variants, 610 MB.

The 23:54 NRO (md5 48a09a13), out/dksh3's cache (19,336 variants) and its index, the shipped toml. The package
script first put it in D:\builds (run through the D:\ssasr-nx junction, whose parent is D:\); moved, and the script
now resolves the junction. The empty D:\builds it made is left (the shell refuses to remove a folder at the drive's root).

### The console run, when the console answers (the runbook)

The tools: tools/switch_remote.py (MSYS_NO_PATHCONV=1 in Git Bash; local paths as D:/...), tools/console_drive.py,
tools/gpu_profile_summary.py, tools/ab_gpu_sum.py. Announce "ssasr console start" / "done" to the other sessions.
1. `switch_remote.py get pipeline_list.bin` (the console's own keys) and the newest logs: for the next cache.
2. `put` rc7's ssasr-nx.nro, deko3d_shaders.bin and deko3d_shaders.bin.idx (about 750 MB, ~5 min at ~2.5 MB/s) and
   out/console_runs/gpu1/ssasr_clean.toml as ssasr.toml (the shipped settings: the headline number).
3. `shot`: the Home menu; launch only from this game's own tile (the guide's rule), else tell the user. Title id after.
4. Menus by screenshots (the Switch's B confirms: the Xbox layout); a single race at Seaside Hill as in run 4.
5. `console_drive.py OUT 200` (ZR held, one shot at 20 s), then HOME, X, A; fetch the logs after the close.
6. tools/gpu_profile_summary.py on the log (--min-ms 0: all race blocks) against run 4's 68.9 ms; the deko3d line's
   "stages given the generic variant" against run 4's 534.
7. Then the diagnostic run: ssasr_diag.toml (the resolve split, the missed-variant log, A/B 1, 301, 102, 104);
   tools/ab_gpu_sum.py on its log. Put the shipped toml back after.

### Console run gpu1 (2026-11-26 07:52-07:56; rc7's NRO and out/dksh12's cache on the card, the shipped toml)

The game started straight into the Seaside Hill test drive (Sonic alone, no AI cars); driven 60 s with ZR, then by
the user; the user closed it. Handheld, CPU 1020 / GPU 460.8 / RAM 1600 MHz (the user's overlay).
- GPU: the 12 gameplay blocks 23.7-29.9 ms a frame, **26.3 ms on average** (568 frames); 34-41 fps; render thread
  8-16 ms. Run 4's race: 68.9 ms, 13-17 fps.
- uam compiled nothing in the whole run: every variant from the cache (1,067 hits, 467 background reads, 289
  pipelines built at once by ssasr_gpu_round_urgent).
- By group (ms a frame, run 4's race in brackets): scene 1280x720 12.4 (49.9), depth resolves 3.0 (4.7), SMAA 2.2
  (2.0), 1280x736 2.0 (3.8), resolves 1.7 (1.8), 640x360 1.2 (1.2), shadow maps 0.8 (0.9).
- PS 1A491BCB40E63231 0.20 ms a draw (run 4: 1.0), 16 draws a frame (14.6): the same scenery, its own variant.
- Now the heaviest single item: PS C9626FD645748341 (a full-screen 18-fetch pass, the boost blur by its look; 69
  registers), ~4 ms each time it runs (60 % of frames), as in run 4: bound by its fetches and its occupancy.
- Not a race: seven AI cars, their shadows and effects are not in it; the race is the next run.

**The race (gpu1 run 2, 07:59-08:06, renut_006.log)**: launched from the tile by sys-botbase, the menus by screenshots
(the Switch's B confirms; PLUS skips the movie and the title): Single Player, Grand Prix, Sonic, Beginner, the Chao
Cup, race 1 Seaside Hill with 8 racers (as run 4's "seasidehill_easy"); ZR held 200 s (tools/console_drive.py, one shot
at 30 s: lap 1, 8th, the blind drive leaves the track at times), then HOME, X, A.
- **GPU: 25.4 ms a frame** over the race's 18 blocks (740 frames); every 10 s window 19.3-30.9 ms (run 4: 61-79,
  68.9 on average). **The goal (33.3 ms) is met** in every window, at stock clocks, the shipped settings.
- By group: scene 1280x720 11.0, depth resolves 3.0, SMAA 2.3, 1280x736 2.1, resolves 1.6, 640x360 1.2, shadow maps
  0.85 (151.8 caster draws a frame: the cars), present 0.7, 320x192 0.7. PS 1A491BCB40E63231 2.84 ms (14.3 draws).
- uam compiled nothing (1,771 cache hits; 315 pipelines built at once by ssasr_gpu_round_urgent).
- fps 19-45: in some windows the render thread is now the longer side (08:03:28: render thread 32.5 ms, GPU 30.9;
  08:04:08: 21.9 / 30.0). The frame rate's next limit is the render thread (the CPU), not the GPU.

**The race's CPU** (the same run's logs/rex/rex_profile.log, its windows 19-38: the race; tools/switch_cpu_breakdown.py
with app/out/switch/renut.map of that build; out/console_runs/gpu1/cpu_breakdown_race.txt): 36.4 fps, CPU total 215 %
of 400 %, system core 3 idle 46 %.
- Per thread (% of one core): the game's main thread 96.9 (floating on cores 0-2) - **the frame rate's limit in the
  race**, not the GPU (25.4 ms) nor the render thread; the render thread 54.1 (pinned to core 1); the game's audio
  thread 37.8 (floating); the XMA decoder 13.7 (floating); the command recording worker 7.8 (core 3); the audio worker
  1.7 and audio out 1.2 (core 3); the timer queue 1.2.
- The main thread: 39 % recompiled game code, 39 % machine copies, 17 % the renderer's capture on the game side
  (CaptureDelta 4.2 %, the capture queue, render_thread::Push), 2 % code outside the map. Its top functions are flat:
  sub_82468C28 (copy) 4.7 %, sub_8262A918 4.3 %, sub_82469D78 2.6 %, sub_82456A70 (copy) 2.2 %, sub_8244F008 1.4 %.
- The render thread: 89 % Renut (FastDrawLocked 18 %, PushFloatConstants 9 %, FillTextures 7 %, WholeGeometryTry 5 %,
  PagesClean 3 %, FastExportReads 2 %, DrawStateLocked 2 %).
- The audio thread: 62 % the reverb sub_8237BE40 (a machine copy), then the mixer's functions (sub_8236F130 7 %).
- The XMA decoder: libavcodec's WMA Pro decode 36 %, the rest its copies and allocations.

### More items (each its own key, on, with an in-run A/B target for the console)

4. **`ssasr_depth_slice_direct`** (A/B 301; render/draw.cpp): the depth resolves into slices 1 and 2 of the stacked
   shadow texture (this game's cascades 1 and 2, every frame) draw straight into that layer, through a framebuffer
   over a one-layer view of the destination (HostTexture::slice_framebuffers), instead of into a 2D scratch then
   copied into the slice: per cascade one 1024x1024 float image written and one copy less. The same shader on the same
   depth writes the same floats into the layer the copy filled. deko3d only, single-sampled, with the float-only
   pipeline (the words target over the layer's framebuffer is slice 0's own and is write-masked). NRO 00:24 (md5
   435b5c78).
   Ryujinx (emu_slice1, the race with the draw log): "depth resolve into BACF28C0 slice 1 of 4 drawn into the layer",
   slice 2 the same; the mid and far shadows on the whole frames are there and shaped as before (the palm and fence
   shadows on the track at 363 s, the stands' roof at 272 s): a layer the views missed would leave them out.
5. **`ssasr_resolve_cleared_as_clear`** (A/B 302; render/draw.cpp SsasrResolveAsClearLocked): a colour resolve of a
   target nothing has written since its last whole clear (clear_known with the clear's generation and write count:
   draws, clears, SMAA, view syncs and wipes all bump them) is a scissored clear of the destination's rect with the
   same colour, not a copy draw reading the target. This game blanks its scene texture so every race frame (the
   1280x720 target cleared, then resolved in its two EDRAM tiles: one 1280x720 read and write). Same bits: the
   target's texels are what that same clear operation wrote (cmd->clearColor in ClearTargets); only colours whose
   every component is 0 or 1, single-sampled, no exponent scale, and only where the copy itself would run
   (ResolveCopyPossible: the same host format, a 2D destination, the formats a copy gives back exactly). NRO 02:52
   (md5 6d359e50).
   Ryujinx (emu_clear1, 02:52-02:59; the emulator's save now starts the snow track): "colour resolve of A3000270
   (1280x736, untouched since its clear to (0, 0, 0, 0)) made a clear of the destination's 1280x720"; the race renders
   right with its bloom (the blanked texture is the downsample chain's, whose last 8x8 feeds the exposure).
- Looked at and left: the shadow maps as D32F without stencil (sasrt-nx's item 68): draws use the 1024x1024 target's
  stencil here ("[formats] stencil used by a draw"), so not provably the same.

### A slip (01:31)

A PC compile check was started during this port's own emulator run (emu_cup2), against the turn rule ("never build
during my own emulator run"). Stopped within seconds; it had failed at its configure step (vswhere not on the Git
Bash PATH) and compiled nothing. The PC check is done after the run instead.

### The installer (01:30)

Its release NRO rebuilt from app/out/switch-release (the same two runtime items; md5 3e6189f1) and committed with its
manifest hash (ssasr-nx-installer b6e0daa; test/check_release.py: OK). Again at 06:41 with item 302 (release NRO md5 b7970170;
ssasr-nx-installer 78a7356; check OK). Its variants.txt is unchanged (1,852 variants
the page compiles in the browser): the Chao Cup list would make it 17,408 (9,329 without the alpha-function guesses),
five to nine times the page's compile time; the console's urgent compiles fill what it lacks within the first minutes.
The user's decision.

### The other tracks' variants (Ryujinx emu_cup1, 00:34-01:01: the race script held on to 1,500 s)

out/emu_cup_misses.toml (the race toml, RT and A every 8 s to 1,500 s, `banjo_deko3d_log_misses`): the Chao Cup's
race 1 (Seaside Hill), race 2 (the casino track, its audio BHE; renders right at 866 s) and race 3 (SAE). 1,284
variants missed the cache there (the new tracks'); its pipeline list, those misses and the emulator SD's cache (with
this run's own compiles) go into out/dksh4, so the user's console starts those tracks on their own variants too.
emu_cup2 (01:27-02:03, out/emu_cup_long.toml: the same held to 2,150 s): the emulator's save had moved the menus on,
so this run raced three other tracks (their audio FFE, HDE, SME); 1,147 more misses, no draw waited. Into out/dksh5.
The PC build compiles with the GPU items (02:05; they act on deko3d only).
Coverage runs while the console slept (out/emu_cup_long.toml; each run the emulator's save starts further on):
emu_clear1 (the snow track), emu_cup3 (FFM, SAM: 709 misses), emu_cup4 (HDM, JSM, SHH, SMM: 1,818 misses). Each
list and its misses into the next pruned cache: out/dksh7 (33,261), dksh8 (37,389), dksh9 (45,501 variants, 719 MB);
emu_cup5 (HDH, JSH, SAH, SHM: 1,157 misses): out/dksh10 (48,359 variants, 745 MB), in rc7.
emu_cup6 (BHH, CPH, SMH): out/dksh11 (51,215); emu_cup7: out/dksh12 (51,335, 769 MB): +120 only, the script's
reach is covered (its misses are the emulator SD's own cache's, which is the 00:00 one plus its compiles). Stopped.

### The race frame's structure (the console's own [trace] of 23:12:00 in run 4, and emu_slice1's [drawlog])

30 memory-export draws (skinning) into the 1280x736 target; six 64x64 passes (a few draws each) resolved into slices
0-5 of one stacked texture (the racers' icons); the three shadow cascades into the 1024x1024 target (47, 123 and 257
draws), each depth-resolved into slices 0-2 of the stacked shadow texture; the scene at 1280x720 (937 draws, then its
depth resolved for the effects, then 214 more), colour-resolved in the 360's two EDRAM tiles (rows 0-368 and 368-720);
the bloom chain (640x360 / 640x384, 320x192, 160x96); a clear and two-tile resolve that blanks the scene texture
before its reuse; the composite (PS 2B45758E20AE9E6D at 1280x736); a downsample chain of ten single-rectangle draws
(PS CA5502336441F260) each resolved with its own shrinking rect (640x360 ... 8x8, the last into guest memory: the
luminance the CPU reads); the HUD (61 draws); the final resolve. Barriers per race frame (run 4's counters): about
28 full, 48 fragment, 15 primitive; 10 buffer copies; 657 draws. The resolves already copy only their rects: nothing
there to take but the cascades' slice copies (item 4) and the blanking resolve (one 1280x720 copy of a cleared target,
~0.1 ms, left).

## Machine copies of every profiled function, and hand-written natives (2026-11-26, 08:10 on; the user: "please give
## every profiled function a machine copy if it doesn't have one already give every function 0.9ms or over a hand
## writte native", "with the hand natives do not ivve up", then "I don't want to test on console until you finish the
## natives for evertyhign 0.9ms or over try and do them all in one match and then test")

**Machine copies: 313 -> 1,012.** Every function the profiles sampled that the copier takes (699 more; the
emulator profiles and rc7's console race). The PC guard through the race script (verify_race3, 08:32-08:40, 450 s,
the dense guard: every call of the first 4,000 a thread, then every call; the reverb's hook off as before): 928 of
the 1,012 reached, 226,406,796 calls compared with the generated originals, **0 differences** (13 differed once and
not when repeated: another thread changing the inputs between the guard's two runs). The race ran to lap 3.

**The functions at 0.9 ms a frame or more** (rc7's console race, windows 19-38, ms of a game frame on their thread):
the reverb sub_8237BE40 6.45 (audio thread), sub_82468C28 1.24 and sub_8262A918 1.14 (main thread). The others at or
over 0.9 ms are host code, already native C++: Renut's FastDrawLocked 2.70, PushFloatConstants 1.32, CaptureDelta
1.12, FillTextures 0.96 (render thread and the main thread's capture), FFmpeg's wmapro decode_frame 0.97 (the XMA
decoder thread).

**The natives** (app/src/cpu/hot/hand.txt; each its own key, on by default; each falls back to its copy when its
checks fail; the two big ones are made from their copies' text by a script, the guide's method, so everything outside
the change is the copy by construction and post_codegen.py makes them again after every codegen; being the copies' game
code they are generated files in app/generated/hot, never committed: the scripts are):

- **sub_8237BE40, the reverb** (ssasr_hand_reverb; tools/ssasr_reverb_native.py -> app/generated/hot/ssasr_reverb.h).
  A network of 45 delay lines in one 380 KB object (multi-tap delays, allpasses, combs, one-pole filters), stereo in
  (two streams, 8 bytes a sample), six channels out (24 bytes a sample). Its loop is 1,116 instructions a sample; a
  sample's work in the copy: 327 loads of the object's fields (indices, gains, last outputs), 104 loads of the 61
  pointers the compiler spilled to the stack, 143 field stores, 15 stack stores, 92 card marks, around 62 buffer
  loads and 36 buffer stores (the console's samples spread over the copy's 11,000 ARM instructions, the hottest on
  index loads). The native is the copy's function with a second loop in which the 255 fields and 98 stack words that
  no buffer access can reach are locals, loaded once a block and stored once (noted, cards marked); every float
  operation, buffer access and register is the copy's own statement. The script proves from the copy's text that
  every fixed-register address is a fixed offset of the object or the frame (a fixpoint over the loop), that every
  buffer access is base + (index << 2) inside [base, base + mask + 4) with the index masked or a field the loop only
  stores masked (or, for ten two-word state selectors, a field it never stores, checked < 2), and that no field it
  makes local is in a buffer's range. Checked at each block: the 69 index fields within their masks, the three
  streams and the object's span and the frame clear of each other (the physical views compared as physical). Not the
  copy's: another thread changing a gain in the middle of a block (taken at the next block).
- **sub_82468C28, the engine constants** (1.24 ms): its own statements are the per-draw constant writes (a list of
  parameter IDs, each a few loads and stores, the dirty bits) that the copy already keeps in registers; the removable
  cost in its samples is in its sixteen memcpy calls a draw (the 128-byte loop: dcbz of the destination line, each
  vector byte-swapped when loaded and again when stored, a card at every store). So its native is the native of this
  game's memcpy, sub_8216F670 (ssasr_hand_memcpy, in banjo_hand_natives.h), which localize_native.py puts in front of
  each of those sixteen calls inside sub_82468C28's copy (and of memcpy's copy in four other copies and its own hook).
  Not Banjo's memcpy native: this XDK build makes a 176-byte frame (the back chain; for 16 bytes or more the lvsl of
  the source's alignment at (r1 - 80) & ~15) and its byte tail counts down by a word it loads (0x826603E4, 1). The
  native copies the bytes guest order to guest order, writes those two frame words as the original does, marks the
  destination's cards once; it declines overlapping ranges (the original's dcbz and forward copy would differ), a
  range over the frame, a range leaving one view of memory, and a step word other than 1.
- **sub_8262A918, the trail vertex writer** (ssasr_hand_trail; tools/ssasr_trail_native.py ->
  app/generated/hot/ssasr_trail.h). Not a copy before (the bulk merge's profiles had too few samples); now a copy of its
  own (localized.txt) with its native in front. Two 52-byte vertices a trail point into the vertex buffer it locks. The
  loop's 18 stvewx a point store splatted vectors (each picking its lane from the address at run time, a card mark at
  each), the point's tangent vector is loaded six times (a store might alias it), and the rings' fields and three
  stack words are reloaded at every point. The native's loop stores lane 0 of each splat, takes the five reloads from
  the first load, loads the nine words once, and marks each point's 104 bytes' cards once; every register is the
  copy's own statement. Checked at each pass: r20 = 4, r21 = 8, r9 = r11 + 12, r8 = r11 + 24, r11 4-aligned, the
  rings' indices below their sizes, the vertices one stretch clear of the point records, the flags, the ring header
  and the frame's words.

**Checked on the PC (2026-11-26, 09:40-10:20):**
- verify_natives_a (the race script, the dense guard, the reverb's hook off, all 1,010 bulk copies and the natives):
  925 copies reached, 100,990,930 calls compared, one difference: memcpy's own hook, register v1. The original's
  misaligned 128-byte helper (sub_82171AE0, a member of memcpy's copy) leaves v1-v9 holding the last block, the native
  does not, and the guard's skip set for a hand native held only the registers the function itself writes. Fixed in
  tools/localize_native.py (tree_written): a native that makes no guest calls stands in for its whole call tree, so
  every register the tree writes, less exact=, is left out of the compare (memcpy's hook: r4-r10, v0-v9). The trail
  native's loop ran (its first pass: 2 points into 0xBA100000, the GPU's memory).
- The trail writer cannot be compared by the guard: its real calls (an indirect call, __imp__sub_82632FD8) come
  before its loop, and every guarded run stops there (1,288 calls, all "not comparable"). So it checks itself, as
  Katamari's transform chain does: ssasr_hand_trail_verify (or, without it, the first 2,000 passes of a run and then
  one in 256) runs the copy's loop first, keeps its vertex bytes and every variable the loop names, puts both back,
  runs its own loop and compares; a difference logs "[hand] DIFFERENCE trail vertices", keeps the copy's result and
  turns the native loop off for the rest of the run.
- verify_natives_b (the bulk copies off, so the dense guard is on the three natives' hooks alone; the front end): the
  reverb native **25,531 calls compared, 0 differences**, its own loop in every block (object 0xBFBD798C, 256-sample
  blocks; the copy's dense guard managed 1,462 calls in 25 s and held the game at the autosave notice); memcpy's hook
  5 calls, 0 differences.
- The Switch build of the trail native failed once: the copy's indirect call (REX_CALL_INDIRECT_FUNC_AT) keeps its
  site cache in a static in a named section, and in the native (an inline template) GCC put that static in a COMDAT
  group: a section type conflict with the copies' own sites. The native makes that one call a pass with the uncached
  REX_CALL_INDIRECT_FUNC.
- verify_natives_c (the race script again, the dense guard, the reverb's hook off, the memcpy fix, the trail's
  self-check on every pass): 927 copies reached, **201,930,918 calls compared, 0 differences** (14 differed once and
  not when repeated); memcpy's own hook **427,387 calls compared, 0 differences** (and inside sub_82468C28's copy and
  the four others, which the guard compares whole); the trail native **57,344 passes checked against the copy's loop,
  0 differ**, its own loop in every pass (the trails behind the car drawn from its vertices). The script reached lap 3
  at 418 s, as in verify_race3.
- **On ARM** (the Switch guard build, app/out/switch-guard: the copies hooked with their logged forms; Ryujinx):
  emu_guard_natives_a (out/emu_guard.toml: the dense guard, every call of the first 4,000 a thread then 1 in 16, the
  reverb's hook off, the test-drive script, 420 s): 926 copies reached, 7,691,851 calls compared; memcpy's hook 6,773
  compared, 0 differences; the trail native's self-check 0 differ; **three machine copies differed** (not the
  natives): sub_82456D90, sub_825478E0 and sub_8246B7F0, each one byte, 0x7f against 0xff, the top byte of a word
  (a NaN's sign by the pattern: the copies' merged vector forms propagate another operand's NaN on NEON; the PC's
  guard, x86, never showed it; two of the three were among the 313 since rc2). The guide's rule: a copy the guard
  finds different comes out; the three are "# out:" lines in localized_bulk.txt (1,007 bulk copies now, plus the
  three natives' own). emu_guard_natives_b (out/emu_guard_natives_b.toml: the bulk copies off, the three natives'
  hooks guarded on every call, 240 s): **the reverb native 18,746 calls compared, 0 differences**, its own loop in
  every block; memcpy 5 compared, 0 differences.

## Ten more natives on the main thread (2026-11-26, 11:15 on; the user: "can I have 10 more hand natives before testing
## on console again on the main game thread please", "do not do the guard verify until the 10 are done"; PGO + LTO only
## at the end)

The main thread sets the frame rate in every window of rc7's race (about 100 % of a core: 21-44 ms a frame); its slow
windows (22.9-29.9 fps: the start, the crowds) are the per-draw path's: the scene walk (sub_82460468), each object's
draw preparation (sub_82456A70, sub_824568C8, sub_825A7E40), the submit (sub_8261AFA0), the material set-up
(sub_8246AC00) with the shader cache's lookup (sub_82462AB0), the matrix builder (sub_82469D78) and the engine
constants (sub_82468C28). The candidates' samples (tools/switch_hot_pcs.py on rc7's ELF, out/console_runs/gpu1/
natives2): no FPCR switches left (one mode); the rest loads with byte swaps, card checks, stores, dependent chains, and
for the functions still generated in rc7, their registers through the context.

**The ten** (hand.txt; each its own key, on by default):
1. sub_8212EAC0, the engine's tree lookup (std::map find; under the shader cache, sub_82462AB0: 0.29 / 0.62 ms a frame
   on average / in the heavy windows): per node the original makes two or three 7-word compares (less(node, key),
   less(key, node), then less(node, key) again for the child); the native loads the key once and makes one three-way
   compare a node: the same nodes, the same result, the walk only loads. Hand-written (ssasr_hand_tree_find).
2. sub_82456D90, an array of 3x4 transforms inverted (0.30 / 0.38; out of the copies since the ARM guard): its samples
   sit on one transform's dependent chain (cross products, determinant, reciprocal estimate, Newton step) and the
   per-store card checks; the native runs two transforms side by side (their chains overlap; only when the output is
   the input or does not overlap it) with the original's operations, constants kept opaque, and marks the output's
   cards once. Hand-written (ssasr_hand_inverse_array).
3.-10. Made from their copies by tools/ssasr_native_gen.py (app/src/cpu/hot/ssasr_natives.txt; generated headers
   app/generated/hot/ssasr_native_*.h; the rewrites exact by construction): a 16-byte vector loaded and stored back
   unchanged copied as its bytes (the original swaps it twice); a stack word stored and loaded back with nothing in
   between taken from the register (the integers' conversions: std then lfd); and, for the two copies the ARM guard
   took out (a NaN of the other sign), every splat constant through an empty asm (the copies' text differs from the
   originals' only in tools/vec_const_fold.py's known constants: with a constant the compiler can see, GCC may fold, a
   multiply by -1.0 into a negation for one, which flips a NaN's sign; the originals hold them in the context, where it
   cannot). sub_8246B7F0 the derived-matrix cache (0.33 / 0.54; 4 copies, 7 constants opaque; a copy again),
   sub_825478E0 a transform builder (0.23 / 0.42; 10 constants opaque; a copy again), sub_82468C28 the engine constants
   (1.24 / 2.20; 20 vector copies, 2 forwards), sub_824507D8 an animation sampler (0.32; 6 copies, 24 forwards),
   sub_8244F008 an animation sampler (0.38 / 0.85; 6, 4), sub_82469D78 the matrix builder (0.69 / 1.04; generated code
   in rc7, a copy now; 20 copies, 6 forwards), sub_82456A70 an object's draw preparation (0.60 / 0.84; 4 copies, and
   native 3 inside it), sub_8263C5A0 a culling loop (0.25; 3 copies).

Also: the five per-draw functions rc7 still ran as generated code (sub_824605F0, sub_8246AC00, sub_824568C8,
sub_825A7E40, sub_8261AFA0: the first batch's 699 came from the emulator profiles, not the console race) are bulk copies
now (1,006 bulk copies). tools/switch_hot_bulk.py --merge with the console profile added none of them and pruned 256
small copies (its idea-30 rule): the list was put back from the commit and the five added by hand.

**First PC guard of the ten (verify_batch2_a, 11:55-12:09, the race script, the dense guard, the reverb's hook off):**
seven of the ten 0 differences (the tree lookup 44,632 calls compared, the inverse array 2,599, the derived-matrix cache
151,496, the samplers 2,451 and 7,867, the matrix builder 140,849, the culling loop 131,358; memcpy's 201,250 again).
Three differed at once, all from one fault in the generator: it dropped every line of the copy that named
::banjo::hand:: (meant for the function's own native call, which the body never has), and a call of a callee that has
a native IS such a line (if (!...::n_X::Native(...)) { f_X(...); }). So the engine constants' native skipped its
memcpy calls (a stack word 0x00 against 0x70), the object preparation and the transform builder their call of the
derived-matrix cache (a branch the other way; r4 0 against 0x50). Fixed in all three generators (only a call of the
function's own native goes); the reverb's and the trail's headers were unchanged (their callees have no natives).

**The ten checked on the PC (verify_batch2_c, 12:45-12:53, the race script, the dense guard, the reverb's hook off),
0 differences each:** the tree lookup 92,167 calls compared, the inverse array 3,192, the derived-matrix cache 143,090,
the transform builder 39,867, the engine constants 229,161, the samplers 3,674 and 7,215, the matrix builder 220,378,
the object preparation 29,672 (98,314 more stop at its real call, as the original's do), the culling loop 188,277;
memcpy's 316,353. Overall 931 hooks reached, 159.0 M calls compared. Two first-batch copies this run reached for the first
time (a voice line's load in the race) left f6 different from their originals, 3 passes in a row: sub_8212AB18 and
sub_82134940, "# out:" lines now (1,004 bulk copies). (The fixed generator needed hand.txt's calls= again: the engine
constants' line now names memcpy, which the first version's dropped lines had hidden.)

**On ARM (emu_guard_batch2, 13:24-13:31, the Switch guard build in Ryujinx, out/emu_guard.toml):** nine of the ten 0
differences (the tree lookup 4,605 calls compared, the derived-matrix cache 4,976 and the transform builder 4,510 (the
two the ARM guard had taken out: their constants kept opaque, now the original's bits), the engine constants 10,825,
the samplers 674 and 2,795, the matrix builder 10,711, the object preparation 413, the culling loop 4,022; memcpy
4,797). The inverse array differed once, as its copy had: 0xff against 0x7f, the top byte of an output row of a
degenerate transform (determinant 0: the reciprocal estimate inf, the Newton step inf * 0 = NaN). The cause: the
Switch's vnmsubfp (rex_vnmsubfp_fused_: the fused multiply-add, then a negation) negates that NaN too; the original's
compiled code (and the 360) gives it positive. The native now has its own vnmsubfp on ARM that leaves a NaN lane as the
fused operation gives it (every other lane the macro's); the opaque constants alone had not done it.

**NaN signs on ARM: what the guard showed, what changed (13:45-14:25).** The inverse array's own vnmsubfp did not fix
it either: the degenerate transforms' NaNs pass through multiplies whose operands the compiler may take in either order
(commutative), and the NaN a multiply propagates is its first operand's, so two compiles of the same statements can give
a NaN either sign. No source-level form makes that the original's. So:
- the inverse array native computes every output into a buffer first; with no NaN anywhere it stores them (every bit
  then the IEEE result, the original's), with a NaN anywhere it stores nothing and calls the generated original for the
  whole array (what rc8 runs for this function). The guard counts that call as a difference of control flow ("the
  copy reached a call outside itself and the original statements did not"): with banjo_hot_guard_keep=82456D90 the
  hook stays on and the rest are compared (verify_batch2_e: 3,559 calls compared, the logged differences all that
  call, about 162 arrays of degenerate transforms);
- the derived-matrix cache's native (constants opaque) passed one ARM run (4,875 calls) and gave the other sign in the
  next (emu_guard_batch2d, 0x834ab840: 0xff against 0x7f): it writes as it computes, so it cannot take the inverse's way;
  it and the transform builder over it are off again (generated code, as in rc8; "# off:" in ssasr_natives.txt);
- in their place: sub_82508480 (0.16 ms on the main thread; 87 vector loads and 52 stores: 10 vector copies as bytes,
  2 stack reloads forwarded) and sub_825405D8 (0.18 ms, an object update with virtual calls: 4 copies, 2 forwards),
  from their copies by the generator, no math changed.
(Also: a key appended to the end of a toml lands in its last table: out/emu_guard_keep.toml's banjo_hot_guard_keep was
under [input_p2] at first and was not read.)

**The final ten checked (14:35-14:58):** the PC (verify_batch2_f: the race script, the dense guard, the reverb's hook
off, banjo_hot_guard_keep=82456D90) and ARM (emu_guard_batch2e: the Switch guard build in Ryujinx, out/emu_guard_keep.
toml), calls compared with the original, PC / ARM, 0 differences unless said: the tree lookup 48,190 / 4,619, the
inverse array 2,698 / 2,204 (the only logged differences anywhere: its calls of the generated original for arrays with
a NaN), the engine constants 108,436 / 11,415, the samplers 1,947 / 2,058 and 7,418 / 2,629, the matrix builder
104,156 / 11,317, the object preparation 11,879 / 1,071, the culling loop 60,400 / 4,203, sub_825405D8 48,047 / 1,718,
sub_82508480 (it always reaches a real call: its stores up to it compared, the same in every case); memcpy 4,738 on ARM.
Natives on: 13 (the reverb, memcpy, the trail; the ten above). Written and off: the derived-matrix cache and the
transform builder (NaN signs on ARM).

## rc9's race on the console (2026-11-26, 15:10-15:21; the user: "give me a performance breakdown of the race")

The run: rc9 (the 13 natives), handheld, stock clocks (CPU 1020 / GPU 460.8 / memory 1600 MHz, the user put them back
before the run; the overlay showed them), the shipped settings. Single Player, Grand Prix, Sonic, Beginner, the Chao
Cup, Seaside Hill with 8 racers; the track's intro waits for Continue (pressed; rc7's run had it pressed before the
drive), then tools/console_drive.py held the accelerator 200 s (15:16:02-15:19:23), driving blind as before: this run
reached lap 3 of 3, rc7's lap 2, so the two races did not see the same parts of the track (draws a frame: 1,014 here
against 970). Logs in out/console_runs/natives1 (rex_profile.log, renut_008.log, renut_rc9.map, fn_cmp_full.txt).
Windows: rc9's 24-43 of both logs (the drive), rc7's 19-38 (out/console_runs/gpu1, as before).

| the race (20 windows of 10 s)              | rc7 (copies)       | rc9 (13 natives)   |
|--------------------------------------------|--------------------|--------------------|
| game fps (renut: frames over time)         | 34.1 (29.3 ms)     | 33.4 (30.0 ms)     |
| game fps (the profiler: window mean)       | 36.4               | 35.8               |
| windows, fps                               | 19.2-44.9          | 19.3-47.2          |
| 1 % low (window mean / worst window)       | 19.7 / 9.4 fps     | 21.2 / 13.0 fps    |
| 99th percentile frame (window mean)        | 49.5 ms            | 47.1 ms            |
| longest frame                              | 191.5 ms           | 131.9 ms           |
| GPU a frame (frame-weighted; windows)      | 24.1 ms; 19.3-30.9 | 25.0 ms; 20.9-29.6 |
| render thread a frame (frame-weighted)     | 15.0 ms            | 15.9 ms            |
| main thread busy (of a core)               | 96.9 %             | 92.7 %             |
| main thread CPU a frame                    | 26.61 ms           | 25.93 ms           |
|   of it game code                          | 21.24 ms           | 20.53 ms           |
|   of it the renderer's front end           | 3.97 ms            | 4.21 ms            |
| audio mix thread CPU a frame               | 10.38 ms           | 9.01 ms            |
|   of it the reverb sub_8237BE40            | 6.45 ms            | 4.39 ms (native)   |
| render thread CPU a frame (profiler)       | 17.53 ms           | 18.22 ms           |
| XMA decoder CPU a frame                    | 3.76 ms            | 4.48 ms            |
| CPU total (of 400 %)                       | 215 %              | 209 %              |
| game thread's waits for the renderer       | 4.1 %              | 5.5 %              |

What the natives did: the reverb -2.06 ms a frame (-32 %, the audio thread), the trail -0.57 (-50 %); small cuts in
one sampler (0.32 -> 0.24), the culling loop (0.25 -> 0.21) and sub_825405D8 (0.18 -> 0.12); the engine constants
1.24 -> 1.20, the other sampler 0.38 -> 0.40, the matrix builder 0.69 -> 0.80 and the object preparation 0.60 -> 0.67
(no gain seen there, on a different stretch of track); the inverse array's generated original still runs 0.12 ms a
frame (the arrays with a NaN go to it, by design). Per-function numbers past those shift: in rc9 two of the new bulk copies (sub_824568C8,
sub_8246AC00: rc7 ran them as generated code) take in their callees' copies (sub_82637F18, sub_826380C8, sub_824565D8,
the sub_8212E6xx-EBxx tree helpers: gone from the profile), so their own time rose (0.28 -> 0.93, 0.28 -> 0.85) and
the callees' fell; the main thread's game code as a whole: 21.24 -> 20.53 ms a frame (-0.71, -3 %) on a heavier
stretch of track (draws +4.5 %).

Why the frame rate did not move: the main thread is busy 93 % of a core or more in 16 of the 20 windows and the game
thread waits for the renderer 5.5 % of the time: the race is the main thread's. In the four windows under 30 fps
(both runs) the main thread spends 37.9 ms a frame (rc7 37.8), with the render thread at 21-32 ms and the GPU at
25-30 ms behind it: a 30 fps floor needs the main thread's heavy-window frame cut by about 5 ms, and the render
thread's and GPU's close to it too. The natives' 0.7 ms on the main thread and 2 ms on the audio thread (which shares
cores 0-2 with it) are real and measured; they are a few per cent of the main thread's 26-38 ms.

## The non-exact batch (2026-11-26, 16:30 on; the user: "do all 30 in one big batch please try as many non exact things we need as much performance as we can get")

The combined table's 30 rows (the codegen ideas, the non-exact ones and the float ones, audited against the code). Two
switches, both OFF by default (app/CMakeLists.txt): SSASR_RELAXED_FLOATS (float results may differ in their last
bits: the picture can change, so the user's decision) and SSASR_NON_EXACT (results the same in practice). The test
build has both on, with the existing non-exact switches set by name in its folder.

Done:
- Row 1 (register hand-over, loose form): the existing #232 "ABI trust" (BLUR_LOCALIZE_ABI_TRUST=1 at post-codegen):
  658 non-volatile reloads left out after 202 real calls in the copies.
- Row 2 (guest stack traffic): the existing global switches BANJO_GEN_NV_SAVES_ELIDE, BANJO_GEN_BACK_CHAIN_ELIDE,
  BANJO_GEN_LR_MOVES_ELIDE and SASRT_HOT_LR_ELIDE on; and Blur's near-exact #9 (BLUR_NX_R1_ASSUME=1: 20,157 of 20,490
  functions taken as keeping r1, against 8,264 proven; the PC check: 436 M calls, 0 differences).
- Rows 3-5 (tools/ssasr_copy_rewrites.py): ssasr_native_gen.py's exact rewrites in every copy's running form (573
  vector copies as their bytes, 481 stack loads taking the stored value, PowerPC's integer/float conversions through
  the stack among them) and a loose form (51 more stack loads forwarded across stores not through r1, REX_SFWD_LOOSE).
- Row 6 (relaxed natives): the inverse array's native without its NaN test (REX_SSASR_NAN_SIGN_FREE). The two natives
  off for NaN signs stay off (five lists and the key tables for about 0.1 ms).
- Row 7 (relaxed float flags): -ffp-contract=fast -fno-signed-zeros -freciprocal-math on the generated code and the
  copies (SSASR_RELAXED_FLOATS), -fno-trapping-math (BANJO_GENERATED_NO_TRAPPING_MATH).
- Row 13 (near-exact switches): the PC census of the race (out/pc_runs/verify_batch3): #1 signalling NaNs 0, #2 NaNs
  into conversions 0, #17 division cases 0, #5 XER[SO] 0: on (BLUR_NX_ONLY with #19's traps); #41 float compares with
  a NaN 39,206 and #42 vector max/min lanes 19,568 of 203 M: off.
- Row 14 (single ops in float): tools/ssasr_float_loose.py (2,489 sites) and fmadds without the input test
  (REX_SSASR_SINGLE_LOOSE); the census: 28,140 of 129 M single operations had an input that is not a single.
- Rows 16 and 18 (threads): unnamed guest threads named XT@<start address>#<id> (xthread.cpp; the Switch keeps a
  thread name's first 15 characters) and '@' entries in switch_thread_cores / switch_thread_priorities matched anywhere
  in the name; the test toml puts the game's audio thread (start 8236AD28) on core 3 and the main thread at 0x3A. The
  first console race showed neither applied: the tables were parsed once, at the first thread's name, before the
  config file was read (threading_switch.cpp now parses them again when the keys' text changes); the second race had
  both (the main thread at 0x3A, the audio thread on core 3 with mask 0x8).
- Row 20 (indirect calls): 251 sites as guarded direct calls from the PC census (app/indirect_promotions.txt, 81.5 %
  of 109.6 M indirect calls).
- Row 25: 101 more bulk copies from rc9's race (1,103).
- Row 29: the natives without their key test in the in-place build (REX_SSASR_NATIVES_FIXED, exact).
- Row 30: VMX estimates with one Newton step (REX_VMX_ESTIMATE_ONE_STEP).
- Row 10 (the audio thread): the reverb's native compiles with the relaxed flags; its copies came with row 25.

Taken back after the census: row 27 (a denormal single through a float copy pair read as zero): 467,812 in the race,
and those pairs move any 4 bytes (a small integer is a denormal single).

Not done, and why:
- Row 8 (the game's C library on the SDK's): its [rexcrt] table needs each function found by hand; only memcpy is hot,
  and it has a native.
- Row 26 (inline through observing hooks): the hooks under the hot copies are Renut's D3D replacements.
- Rows 9 and 23 (audits): the matrix builder native spills 278 vector registers in 3,853 instructions (fixing it is a
  rewrite of the native); the hot VMX ops are already NEON forms (dot products, conversions).
- Rows 11 (memoisation), 12 (constants straight to the renderer), 15 (double operations in float), 17 (write-once
  globals), 19 (loop versioning), 21 (v64-v127 as locals), 22 (pinned base / ctx), 24 (narrower loop barriers) and 28
  (atomics in copies): each a project of its own (generator or renderer changes, a census tool, or a new proof).

**Checked.** The PC (out/pc_runs/verify_batch3: the race script, the dense guard, the reverb's hook off; relaxed floats
off so the census could count them): 231.9 M calls compared, 1,097 of the 1,103 bulk copies reached, 1 difference
(the inverse array's native calling the original for an array over 128 transforms: its fallback, as designed) and the
same two "stores before the stop" notes on the audio functions as every earlier run; the r1 assumption checked on
436 M calls, 0 differences; the picture as before. Ryujinx ran the race (out/emu_runs/emu_batch3, emu_batch3b); its
black or half-drawn captures are the emulator's with any release NRO (rc7's emu_cup4-7 show the same), not this batch.

**On the console** (stock clocks, handheld 1280x720, the 8-car Seaside Hill race, 200 s from the race's start; the
windows from the race start after the countdown in each log: rc9 26-44, the batch 14-32 and 12-30):

| the race | rc9 | the batch, threads not placed (rc10) | the batch, threads placed (rc10b) |
|---|---|---|---|
| fps (frames over time) | 32.7 (30.5 ms) | 34.6 (28.9 ms) | **34.9 (28.7 ms)** |
| draws a frame | 1,055 | 1,044 | 1,070 |
| GPU a frame | 25.13 ms | 24.33 ms | 24.56 ms |
| render thread a frame | 16.75 ms | 15.79 ms | 16.43 ms |
| 1 % low (window mean) / 99th percentile | 20.5 fps / 48.3 ms | 20.9 / 50.1 | 21.0 / 45.9 |
| main thread CPU a frame | 27.36 ms | 26.13 | **25.90** |
| render thread CPU a frame | 19.03 | 18.38 | 18.53 |
| the audio thread | 8.79 | 7.88 | 7.16 (on core 3) |
| XMA decoder | 4.26 | 3.64 | 3.11 |

The batch: +2.2 fps (+6.7 %), 1.8 ms off the average frame, the main thread 1.46 ms (5.3 %) lighter a frame. The
threads' placement adds little (within the run-to-run spread) and fills core 3 (idle 9-17 % against 40 %: the audio
thread takes most of it; Blur's first four-core run stuttered with a full core 3): its keys are in the test toml only.
The relaxed floats' picture on the console: the menus and the race as before (no difference seen in the screenshots;
not a pixel comparison). rc10b: builds/2026-11-26_1850_rc10b_nonexact (NRO md5 18cfed52..., the test toml beside it).

## Batch 4: the censuses, the ten rows left and the game thread's host code (2026-11-26, 19:15 on; the user: "Work nonstop implement all those censuses please also implement the 10 things you didnt implement in another big batch", "Lets do 12 in this batch now", "Do all 50 in current batch please")

### The censuses

- **The differential float census** (rex/ppc/diet_ops.h RexLooseDiffCensus, slots 41-47; tools/ssasr_float_loose.py's
  census forms, fma_single.h): every single operation whose input is not a single computes the relaxed form beside
  the exact one. The PC race (out/pc_runs/census_batch4): 18,867 of 112 M single operations had such an input; the
  relaxed result was one ulp or less from the exact one in 2,292, the same in the rest, never more than one ulp apart,
  never a NaN or an infinity the exact one does not give. SSASR_RELAXED_FLOATS's single operations change a float's
  last bit in about 0.002 % of operations.
- **The VMX estimates with one Newton step**: the device's own fuzz test (sasrt_test_vmx_fuzz in the console toml,
  "[vmxfuzz]" lines): 16 M lanes each; vrsqrtefp at most 196 ulp from the exact value, vrefp 129 (about 16 bits;
  the Xenon's own estimates are about 12), as expected.
- **The relaxed compiler flags** (CMake SSASR_GUARD_RELAXED_FLAGS: the copies with -ffp-contract=fast
  -fno-signed-zeros -freciprocal-math, the generated originals without, the guard between them): run P2 (out/pc_runs/guard_flags_p2): 72 differences in 67 copies, every one a zero's
  sign (memory 0x80 against 0x00, a v0 lane 0x80000000 against 0): -fno-signed-zeros came out of
  SSASR_RELAXED_FLOATS; -ffp-contract=fast and -freciprocal-math stay. (x86-64-v2
  has no FMA: the fused forms only on ARM.)
- **The stale-read census of the frame elisions** (tools/ssasr_stale_census.py, CMake SSASR_STALE_CENSUS): the elided
  stores write 0xDEADBEEF and every 4- and 8-byte guest load counts reads of it, the exit block's restores excepted
  (their values are dead: marked REX_LOAD_D_U*_R). The first form counted those restores (705 M "reads"); the second (out/pc_runs/h50_verify) still counted
  405 M, and RexStaleHit now notes each reader's return address: the top 40 sites (170 M) are the guard's own
  memory compare (banjo::hot::Check) and exit restores in shapes the marker did not know (the FPR restores, the
  link register's reload before mtlr, restores before a tail branch into the restgpr helpers, the copies' exits
  written as { ...; return; } with an .s64 r1 update): every one dead (the registers are locals). Not yet
  counted: the reads outside the top 40 (the marker extended to those shapes, then a census build again).
- **-fno-trapping-math** (static): 17 generated files write the FPSCR (the rounding mode: 144 changes a race, 72 to
  round-toward-zero); all 17 are in app/generated/fp_env_files.txt and keep -ftrapping-math; no copy writes it.
  To check again with LTO (inlining across files).
- **Audio underruns** (perf counters 24 / 25, "requests without data", in rex_profile.log): rc9 0, rc10 0, rc10b 649
  (the audio thread on core 3 and the main thread at 0x3A; the menus and the race's start). The thread keys stay out
  of the shipped toml.
- **The guard on the final tree** (the promotions, the copies after the hand.txt fix): out/pc_runs/p3p4_batch4 and h50_verify (dense guard, 202-223 M calls
  compared): four differences, all known: three the census's poison word (an elided store the original wrote as
  0xDE..., the copy as the value) and sub_82456D90's documented one.
- **The compare-and-swap census** (Blur's #32, already in the PC build): 3.69 M guest compare-and-swaps in the race,
  62 % on words one thread uses: about 250 a frame, nothing to win with plain operations (row 28's loose form).
- **The redundancy census** (row 11; cpu/banjo_hot_common.h MemoSite, tools/ssasr_memo_census.py, CMake
  SSASR_MEMO_CENSUS): calls whose argument registers repeat one of the copy's last eight sets. The most: sub_823BE7E0
  25 % of ~220 calls a frame (audio), sub_82658368 99 % of ~17, sub_82446C08 19 %, sub_82445F90 38 %, sub_826199F8
  89 % of ~10: cheap functions, few calls, and arguments that are pointers (what they read can differ). No memo
  worth its risk.

### The ten rows

- **Row 15** (double operations in float): only 98 sites have a double operation rounded to single in place next;
  tools/ssasr_float_loose.py writes them as the single operation (REX_F*S_L: exact by default, relaxed with the switch).
- **Row 21** (v64-v127 in host registers): app/renut_config.toml keeps ["v64-v65", "v117", "v119", "v120-v127"]
  instead of the whole range: tools/read_before_write.py on trees generated without any (out/audit/gen3, gen4) found
  nine functions reading those before writing them (none in the race's profile); 3,433 references of v66-v119 in the
  generated code become locals.
- **Row 24** (loop barriers): tools/ssasr_loose_barriers.py writes the barriers of loops that write guest memory as
  REX_LOOP_BARRIER_W (9,307 of about 20,700), nothing with REX_SSASR_LOOSE_BARRIERS (SSASR_NON_EXACT).
  tools/find_self_loops.py on the first Switch ELF: 10 new branches to themselves in recompiled functions (rc10b, every
  barrier kept: 2, the game's own): sub_822CD4E8, sub_82362A88, sub_82364868, sub_82386428, sub_8238BAA8, sub_8238BFA8,
  sub_8238C4C0, sub_8238C798, sub_8238CBB8, sub_823C6008 (GCC proved a loop endless once its barrier was gone: a wait on
  memory another thread writes, a hang on the console). Those ten keep every barrier (the tool's KEEP list); the
  rebuilt ELF: 18 branches to themselves, 2 in recompiled functions: rc10b's exactly.
- **Row 28** (atomics in copies): the exact form is already in the copier (sasrt-nx's SASRT_LOCALIZE_ATOMICS, on); the
  loose form has nothing to win (the census above).
- **Row 11** (memoisation): the census above; nothing built.
- **Row 17** (write-once globals): a value known only at run time cannot be folded by the compiler; read from a host
  copy it costs the same load. Nothing to build.
- **Row 8** (the C library): the SDK's [rexcrt] table maps nothing in any port (banjo-nx lists 38 addresses and keeps
  them out of its codegen); the race's only hot C-library function is memcpy, which has a native.
- **Rows 12, 19, 22** (constants straight to the renderer, loop versioning, pinned base / ctx): not built. Row 12
  needs a new interface between the copies and Renut (the constants go through memcpy into the device's guest memory,
  which CaptureDelta reads); row 19 an alias analysis of guest addresses in the copies; row 22 a new signature for
  every guest function (PPCFunc takes ctx and base; the SDK's tables, the hooks and every host call into game code use
  it), with host callbacks into game code setting the pinned registers.

### The game thread's host code: the two tables of 25 (the user: "Do all 50 in current batch please")

From rc10b's console race (out/console_runs/batch3b, windows 12-28): the game thread 25.90 ms a frame, its game code
20.89, host code about 4.9 (top 400 names): CaptureDelta 0.89, an unnamed 0.60, render_thread::Push 0.39, SetTexture
0.34, malloc 0.28, PrefetchDeltaLines 0.20, QueueDraw 0.16, DeviceAt 0.15, the lock functions 0.17, the setters, the
queue's helpers. ~1,100-1,300 draws a frame; a delta averaged 3.9 chunks and 8.5 constant groups; the render thread
found 72 % of the groups the game wrote the same as those it had pushed.

The switches: gpu/ssasr_host50.h / .cpp: ssasr_renut_host50 (on), ssasr_renut_host50_off (a list of numbers left as
before), ssasr_renut_host50_verify, ssasr_renut_host50_census (the 10 s "[renut] ssasr_renut_host50 census" line),
ssasr_renut_host50_mark_check (64). Each change is exact.

- **#19** (the unnamed 0.60 ms): every sample outside the map resolves (addr2line on the ELF) to newlib's memcpy: the
  delta's constant groups (a copy a run, its size known only at run time), its copy from the scratch into the capture,
  the render thread's apply, the game's memcpy native above 128 bytes, the up-vertex copies.
- **#2, #3, #43, #44, #45** (backend/queued.cpp MarkedDelta): the delta from the marks. The native setters mark each chunk
  they write with a new value (d3d_native.h Touch, the compare-on-set; the drawing device's slot is a sink nobody else
  read), and the game's own inline writes set the field's dirty tag (TagChunks). Only the tagged chunks are compared;
  the marked ones are taken without a compare; a draw with nothing is a header alone. Every 64 deltas the rest are
  compared too, and a change nothing marked turns the path off for the run (logged; ssasr_renut_host50_verify checks
  every delta and counts): the PC race (out/pc_runs/h50_verify): the rebuilt device the same as the whole device
  at every checked draw; 4 misses of chunk +0x4C0 in 22,000 deltas: ClearPending (the Begin*Vertices draws' whole
  captures, a fifth of the PC race's draws) cleared the dirty tags without marking them; it marks them now. The
  two console races: no miss. About 21 chunks compared a delta instead of 40.
  #45 measured worse and is off by default (ssasr_renut_host50_off = "45"): 6.4-9.5 chunks taken without a compare
  a delta against the 3.9 that changed (the game sets a state and sets it back between draws).
  The first form cost more than the old compare on the console (CaptureDelta 1.07 + its prefetch 0.28 ms a frame
  against 0.89 + 0.20): it decided fetch-or-tail and short-or-whole with branches at every chunk, compared each
  before the next one's lines were asked for, and the vector's resize filled its growth with zeros a byte at a
  time. The second (a constant table per touch bit, every line asked for first, branch-free result bits, the
  vector grown only, no separate prefetch pass): 1.08 us a draw against the first's 1.41 and rc10b's 1.01.
- **#5** (row 12, the constants): a dirty group the same as the chain's shadow is left out of the delta (the shadow now
  follows the groups); the render thread's upload never sees it: the dirty groups a delta 8.2 -> 1.3 on the PC; on the console the
  deltas 400-505 bytes against rc10b's 720-920 (groups 2.0-3.6 against 4.8-10.2), the render thread 14.70 ms a
  frame against 16.43.
- **#6**: the delta written into the capture at its size (no scratch and second copy); the groups 64 bytes at a time
  (fixed-size copies, inline), on the render thread's side too.
- **#4**: the prefetch of the lines the delta reads: the marked and tagged chunks' and the dirty groups', not all 40.
- **#1**: a draw is a plain ring item (a function and its argument: render_thread QueuePrefetchedPlain), not a
  std::function built, moved, called through its invoker and destroyed.
- **#7, #42**: DeviceAt and the device's members always inline (DeviceAt was a call at every setter: 0.15 ms).
- **#10, #11**: the hooked per-state setters call the state's function from the table at compile time
  (SetRenderStateFixed / SetSamplerStateFixed), not SetRenderState's test and an indirect call.
- **#13**: the chain's lock one atomic word (ChainMutex), not std::mutex's pthread and libnx layers at every draw.
- **#15**: the two flushes' fast paths inline in QueueDraw (this device's counts).
- **#17**: CaptureStackHeaders with its keys latched: no surface on the stack (the usual draw) captures nothing.
- **#18**: -fno-threadsafe-statics for the game thread's per-draw files (their statics audited: key values, log counts,
  constant-initialised objects).
- **#22**: NoteDrawer's last device a global (a thread_local is a call on the Switch).
- **#23**: the gamma ramp's guest words compared with the last ones before the 3 x 1024 expansion (once a Swap).
- **#28** (reworked: the memcpy sizes are not constants): tools/ssasr_native_reloads.py: 45 calls of the memcpy native in
  the copies (16 a draw in the engine-constants native, 0.98 ms a frame) no longer load back, after the native, the
  registers they stored just before it (only the fallback, which can change them, does).
- **#31**: the waiting Begin*Vertices draws in a short vector, not an unordered_map (a node made and freed a draw).
- **#35**: the per-draw functions [[gnu::hot]], the whole capture [[gnu::cold]].
- **#41**: CMake SSASR_NO_AB: no in-run A/B in a performance build (renut_engine/gpu/ssasr_no_ab.h: its 96 tests fold).
- **#50**: the census line: the setters' time a call and the calls that changed nothing, the draws' and CaptureDelta's
  time, the deltas' marks, compares and groups: the PC race (times are the PC's): SetTexture 42-63 % of calls
  changed nothing, the sampler states 91-97 %, SetStreamSource 1-3 %.
- Already in the code: #9 (the lock-free binding table; its statics' guards went with #18), #20 (blur-nx's small-block
  arena serves the allocations up to 512 bytes), #29 (a push wakes only a sleeping render thread), #37 (the pool's
  captures taken 32 at a time), #47 (the pool's and the ring's write prefetches).
- Not done, and why: #8, #12, #33, #49 (the setters store only a new value already; an early return needs the same
  reads; their census counts the calls that changed nothing); #48 (the game's own inline code reads the fetch words, so
  they must be current at every instruction); #16 (the record lookup cannot be skipped: a record at an address can be
  replaced); #21 (a raw export already, sasrt-nx's C1); #24 (the hooks inlined into the copies is LTO's, at the end);
  #26, #27 (sub_8246AC00 is the game's whole draw routine, 3,157 lines as a copy); #30 (publishing draws in batches
  changes their order against the other threads' items); #34 (the bound shaders' read masks on the game thread cost a
  lookup a draw, what they would save; the render thread pushes only the groups its shaders read); #36 (GNU ld has no
  symbol ordering: PGO's -freorder-functions); #38 (the device list is refreshed every 50 ms already; a frame's cached
  read would change when input is sampled); #39, #40 (0.005-0.01 ms); #46 (the render thread prefetches the capture's
  lines it reads, sasrt-nx C8).

### Batch 4 on the console (Seaside Hill, normal clocks, the 200 s drive; out/console_runs/batch4c, batch4d)

| | rc10b (batch 3) | batch 4 | batch 4b (the second MarkedDelta) |
|---|---|---|---|
| fps, the race's 19 windows from its start | 34.9 (28.7 ms) | **36.2 (27.6 ms)** | 34.6 (28.9 ms) |
| draws a frame | 1,070 | 1,006 | 1,111 |
| render thread | 16.43 ms | 14.70 | 15.97 |
| GPU | 24.56 ms | 23.94 | 24.57 |
| 1 % lows / longest frame | 21.0 fps / 276 ms | 22.8 / 96 | 22.2 / 103 |
| game thread (the profile's windows) | 26.74 ms | 24.69 | 25.33 |
| CaptureDelta and its prefetch, a draw | 1.01 us | 1.41 | 1.08 |

The drives differ (batch 4b's had 10 % more draws a frame than batch 4's), so the whole-frame numbers move with the
drive; a draw's cost is the fair measure for the capture. The race start (all eight cars, ~2,100 draws a frame) is the
game thread's limit: 44 ms a frame, its per-draw work doubled (rc10b: 21.1 fps there too). The boot self-check: 44,582
of 44,582 as expected once it takes REX_SSASR_SINGLE_LOOSE's fmadds form as the expected one (it had reported 200
differences at every start since batch 3's relaxed floats).

## Batch 5: the 190 ideas and the ones found on the way (2026-11-27, from 23:50; the user: "Work on all 190 ideas besides the one i exvluded you have 24 hours try to do thr biggest as posible any ideas you find or come up along the way please add", the console exclusively)

The lists: C1-C100 (codegen and game code; no compiler flags, PGO/LTO or inlining; non-exact with a census), H2-H90
(the game thread's host code; H1 and H30 excluded: work moved to the render thread), N1... found on the way. Each
item's status and reason: out/batch5_plan.md (not committed). The runtime items sit behind ssasr_renut_host50 (H(n) =
100 + n, N(n) = 300 + n; ssasr_renut_host50_off lists any left as before, "45,320,323" by default).

### What the censuses showed (the console's race windows; scratchpad tools named in the plan)

- **Instruction classes** of the game thread's samples (batch4d, 5,096): loads 43.4 %, fp/simd loads 12.2 %, integer
  immediates 11.5 %, stores 10.7 %, fp/simd stores 5.1 %, vector 4.6 %, branches 1.9 %, exclusives/acquires 1.7 %,
  byte swaps 0.7 %, fcvt 0.1 %, barriers about 0. Memory-bound: the micro-codegen ideas (C2-C4, C13, C14, C30) have
  nothing to take.
- **By addressing form and function kind** (5B): copies 31.2 % of the samples, in-place copies 22.9 %, plain generated
  code 7.7 %, host 19.1 %, natives 19.1 %. PPCContext loads and stores 11.5 % (copies 4.8, in-place 4.2, natives 2.5),
  at the biggest functions' entries and exits: what the whole-program liveness keeps after its trims (3,917 return
  write-backs and 1,528 hand-over stores already out: MSVC's link-time code generation reads registers across calls).
- **The flat profile**: no instruction above 1.2 % of the game thread; the top functions' hottest instructions 7-13
  samples. A draw costs the game thread ~13 us in the heavy windows: ~4.4 host, ~8.6 game code.
- **False sharing** (a sweep of the game thread's loads of globals with their cache-line mates): g_waiting with
  g_started/g_accepting; g_notify_idle/g_wake_batch with the render thread's g_chain_seq_counter (then with video.cpp's
  .data); g_chain_tags_apart_slot with the render chain's dirty masks; g_note_last_device with its id/count/number.
  Each now on a line of its own (N6, N7, N9/N10, N17).
- **The push's stall**: 54-59 samples (1.2 %) on the first load after the publish's stlr, whatever that load is (a word
  alone on its line too): the A57 waits for the stores before the release, and dmb ishst + str waits the same (N20, off).
- **The dirty tags** (N13): 61-84 % of the marked deltas carry one; fetch bit 3.31 in 95 % of them, state bits 2.17 and
  2.10 in 57-85 %; any state bit compares the 17 render-state chunks (10.6 compared and 3.7 taken a delta on the console).
  The game's own D3D library sets them (scratchpad tag_writers.py): the leaf setters store a few fields through r3
  (2.17: sub_82125548 stores 0x2EFC alone; 2.10: the blend setters 0x2938, 0x2958-0x2960, 0x2EF8/0x2EFC), but 107 other
  writes OR masks built at run time (sub_82120090 shifts by a register) or set whole words: a per-bit map cannot be shown
  complete (N18, no).
- **System allocations** (H27, a census build): 173-263 a second on the game thread, pooled captures growing (deferred
  vertices 9-12 KB, narrowed devices and whole snapshots 12,888 B, deltas 1-3 KB, UP vertices 5-8 KB). Keeping big
  captures apart (N23) removed none of _malloc_r's 0.16-0.25 ms and its four races ran 0.7 ms a frame slower: off.
- **The GPU** (5E, the blocks at or above 20 ms: 25.0 ms a frame): the 1280x720 scene 10.7, depth resolves 3.0, SMAA 2.3,
  1280x736 draws 2.1, colour resolves 1.6, 640x360 post 1.2, the shadow map 0.8. The lighter race windows (650-850
  draws) are GPU-bound (the game thread waits on Swap's frames-ahead limit up to 20 % of a window); the start (1,400-
  1,900 draws) the game thread's (~38 ms). Depth compression off (lossless): 0.7 ms slower. The depth hand-over is never
  taken: the shadow map resolves into a stacked texture's slice, the scene depth needs its words (5I's diagnostic).

### In code (exact; each with its switch)

H2/H3 (the chain slot's setter tags kept apart), H5 (mark check every 256), H9 (LastBindingOf's answer kept while no
binding changed), H12 (a plain draw written into its ring slot), H19/H20, H26 (128-512 B guest memcpy in 64-byte blocks),
H31/H32 (the delta shadow placed and prefetched), H38, H72, H81 (the deferred map's lock one word), H84 (small-block
batches of 128), H61 (230 setter/getter hooks reach their argument registers alone in the copier), H6, H10, H13, H17;
N4 (g_waiting read only where a draw can wake), N5, N6, N7, N9/N10, N14, N15 (QueueDraw's captures queued without the
narrowed flag's line: 0.50 -> 0.33 ms a frame), N16, N17; censuses N13 and H27. Off by default after measuring: N20, N23.
The thread placement (N1: the game thread alone on core 0) measured neutral (a lighter drive had looked like 6 ms).

### On the console (Seaside Hill, stock clocks, the 200 s drive; the race's 19 windows from its start)

| build | fps | draws a frame | render thread | GPU | frame at 1,200 draws (fit) |
|---|---|---|---|---|---|
| batch 4d | 34.3 | 1,072 | 16.32 | 24.68 | 30.8 |
| 5B | 34.9 | 1,084 | 16.47 | 24.86 | 30.1 |
| 5E | 34.9 | 1,056 | 15.83 | 24.87 | 30.5 |
| 5F / again | 35.0 / 34.5 | 1,032 / 1,034 | 15.08 / 15.56 | 24.64 / 24.55 | 31.1 / 31.3 |
| 5G-5I (N23 on) | 33.4-34.3 | 1,030-1,053 | 15.9-16.2 | 24.6-24.9 | 31.7-32.6 |
| 5J | 34.4 | 1,040 | 16.26 | 24.61 | 31.7 |

Parity with batch 4: the host items together are about 2 % of the host time (4.38 ms per 1,000 draws against 4.46),
below one race's spread. builds/2026-11-27_0235_batch5j (md5 bfc2230b), commits 9d3e9de3 and 535f4e34.

## The loads batch: L1-L125 and the M items found on the way (2026-11-27, from 07:08; the user: "Please work on all 125 try and do a couple big batches your discretion unintrrtupted for 24 hours when waiting on builds or runs to finish come up with nore ideqs and inplement them")

The game thread's samples are 57 % loads and 15.8 % stores (batch4d's instruction census), so the four tables of ideas
(L1-L125) were all about loads. Each item's status and reason: out/loads_plan.md (not committed). Scratchpad tools:
addr_census.py, ctx_fields.py (with ctx_off/, the compiler's own offsetof of PPCContext), m3_named.py.

### What the censuses showed

- **The address census** (M1, `switch_profile_addresses`: the SDK sampler decodes the sampled load or store and works
  out its address from the paused thread's registers; m1_census, 19 windows, 4,034 of the main thread's samples at a
  load or store, 73.5 % of its running samples): the guest's physical heap through the 0xA0000000 view 44.5 %
  (0xBA-0xBD), host heap and PPCContext 15.7 %, the executable's data 13.6 %, the host stack 11.8 %, the game image's
  data 7.5 %, the guest stacks (0x70) 5.0 %, the store cards 1.9 %; the 0xE0000000 view never. 1.26 % cross a line.
- **The TLB** (L26, banjo_tlb_test_s): a scattered access costs +1-4 ns in every guest view but 0xE0000000's (+34 ns:
  it maps the physical memory 0x1000 further on, the 360's own layout, so its 2 MB chunks never line up), and +7 ns in
  the executable's read-only data. The game thread never touches 0xE0000000 (M2: no).
- **PPCContext by field** (M4): 6.4 % of the main thread's samples (batch 5's N19 counted 12.2 %: it took x0 for ctx
  in the whole function, also after a call wrote it), most of it the copies' and natives' return write-backs (v0-v13
  in pairs, r3-r12) and the reloads after their own calls that feed them.
- **Why** (M3): those functions' LiveOut was ALL. The liveness analysis counts a function "taken" when any port source
  names its address, and 208 of the 790 named were named only where nothing can call them: the natives' lists
  (hand.txt, ssasr_natives.txt), the code generator's keep / exclude arrays in renut_config.toml, C++ comments,
  strings and kNative_ enum names. They are 31.7 % of the main thread's samples (the natives of sub_82468C28,
  82469D78, 82456A70, 8262A918; the copies of 824568C8, 8246AC00).

### Batch A (exact; commit c2d8711d)

L123 one-line ring slots (the work closure behind a pointer), L94 an 8,192-slot ring (512 KB, was 2 MB), L122 the
capture record's per-draw fields on its first three lines, L93 the capture cleared at the take on the game thread
instead of at the give-back on the render thread. L101 (the card store as asm, against aliasing) measured no.
Console race loadsA: 33.9 fps at 1,062 draws a frame; 31.4 ms a frame at 1,200 draws (5J 31.7, 5F 31.3): parity.
PC verify race: 0 of 11,173 delta draws differ, the guard's 4 known artefacts.

### Batch B (exact; each with its switch)

- M3, tools/leaf_dead_stores.py's address_taken: the mentions that cannot call no longer make a function "taken" (the
  natives' list entries, the code generator's register arrays in a toml, C++ comments, strings and kNative_ names;
  hand.txt's calls= of the hand-written natives still count, a toml's [functions] table still counts).
  SSASR_LIVE_OUT_NAMES_ALL=1: as before. Fresh code generation: 6,463 functions taken (6,615), return write-backs
  left out 4,153 (3,917), hand-over stores left out 1,568 (1,528); the rest of the ALL comes from callers whose own
  LiveOut is ALL and from the 360 compiler's real cross-call register use.
- M12, tools/localize_native.py's hook scan: the same register arrays no longer count as hooks, so the functions they
  name can be copies (SSASR_COPIES_ARRAYS_AS_HOOKS=1: as before); L103: the six hottest generated functions in no list
  (0.63 ms a frame) to the bulk list.
- M7: the capture record's verify vector untouched with its (latched, off) switch off; M8: the constant groups'
  lines asked for first; L107: six per-draw switches latched without a guarded static.
- L24, ui/switch_code_blocks.cpp: the data and bss (35 MB) swapped onto a copy in line with 2 MB blocks with the text
  and read-only data, copied last before the swap (ssasr_code_blocks_data = false: as before); the TLB test has a
  "data and bss" line.
- The address census gained the busiest L1 sets' lines (M5) and the executable's most sampled lines (M6).

Batch B on the console (b06034c6, three races alternating with three of the baseline; six of the baseline in all):
30.23 ms a frame at 1,200 draws against 30.72 (-0.49 ms, about one standard error); per function over the nine races
the game code -0.20 ms a frame (the natives whose LiveOut M3 freed), the host +0.22 (B's drives had 3 % more draws), the
game thread's total 25.26 against 25.27. A small gain at most.

### Batch C: the user's two structural ideas (censuses M13-M15 first)

- Idea 4, what a call can write (M16, tools/call_reloads.py, SSASR_CALL_RELOADS=0 to leave out): whole-program write
  summaries of every function (its own stack only: 3,303; through its arguments at known offsets only: 1,337; anything:
  15,613, nearly all of them because they store through a pointer they loaded), composed over the call graph; a guest
  reload after a call takes the value its block read or wrote before it when the summary cannot reach the address
  (REX_CALL_FWD_<T>; REX_CALL_FWD_OFF at compile time; checked against the real load in the hooked builds). 103 reloads
  in 44 files; the PC guard build checked 2,343,135 of them: 0 differences. Why so few (--why): the caller's own store
  through another register (4,068 re-reads), a call that may write anything (3,812), a barrier, atomic, indirect or
  kernel call (2,386), a store through a computed address (1,509): telling a write through a loaded pointer from the
  caller's address needs points-to or type information the generated code does not have.
- Guest registers in host registers (M17, tools/localize_native.py, SSASR_MEMBER_REFS): a member of a copy that the
  compiler must inline takes the guest registers its whole call tree mentions by reference, bound to its caller's
  locals, instead of the hand-over through PPCContext (the caller's stores before the call, the member's loads at its
  entry, its write-backs at each return, the caller's reloads after). The compiler had forwarded the loads already (ctx
  is `restrict`) but not the stores: the context outlives the copy, so every inlined member's write-backs stayed, a
  store per register per call. A call of such a member that still goes through the context (a promoted call's
  indirect fallback) hands over and takes back every reference; the caller's dirty set takes what the member can
  change. Not for a member whose tree mentions or changes everything, or over 64 registers. 2,067 members, 3,628 calls
  without a hand-over. Two slips, both caught before the console: the first form's dirty set took a promoted line's
  indirect fallback as storing (the PC guard: 11 copies' registers differed; the poison race: r1), and an empty
  argument list wrote a trailing comma (a test compile).
- M18 (SSASR_MEMBER_REFS_HAND, on with SSASR_MEMBER_REFS): M17 in the headers whose root has a native too, all but
  the natives' own guest calls (hand.txt calls=), which a native makes through ctx (tools/ssasr_native_gen.py now
  refuses a native body with a reference call). 2,082 members, 3,645 calls. Of the member places left: 77 the
  compiler need not inline, 29 a native's guest calls, 7 over 64 registers: inside the copies register passing is
  done; what is left of PPCContext is the real calls' hand-overs.

Checks (PC, the guard build): the guard race 217.8 M copy calls compared with M17 (219.5 M with M18), the 4 known
differences only; the r1 mirror 391.6 M calls, 0 differences; 2.4 M forwarded reloads (M16), 0 differences; the
poison race to lap 2 with only the known sub_82507AE0 r11 artifact (the liveness model of __savevmx_117).

### On the console (Seaside Hill, stock clocks, the 200 s drive; ms a frame at 1,200 draws, draw_fit.py)

| Build | Races | ms a frame | fps (19 windows) |
|---|---|---|---|
| A (the morning's baseline) | 6 | 30.72 | 33.9-36.3 |
| B | 4 (+1 crashed) | 30.33 | 34.7-35.6 |
| C (+ M16) | 5 | 31.02 | 33.9-35.4 |
| D (+ M17, the data and bss on 2 MB blocks) | 5 | 30.08 | 35.1-35.5 |
| D with ssasr_code_blocks_data = false (toml only) | 3 | 30.43 | 34.4-35.2 |

C's +0.7 ms against B is not M16's code: the functions that rose have the same size in both maps and the host (which C
did not change) rose too: variance or placement. D against C: -0.9 ms (the game code -0.70 a frame, the host -0.36 in
the first race's tables), well outside the noise (D's five within 0.3 ms). The A/B splits it: register passing about
-0.6 ms (C 31.02 -> 30.43), the data and bss on 2 MB blocks about -0.35 (30.43 -> 30.08); the data's cost is the
loader's copy that cannot be given back: 34 MB less free heap (the race's lowest 1,168 MB against 1,205). The slowest
10 s window (24 fps) and the 1 % lows (about 22 fps; 13-15 in the worst window: single long frames) have not moved:
0.6-0.9 ms is about 0.4 fps at 41 ms a frame, inside the race-to-race spread.

### What else was measured and left (out/loads_plan.md has each item)

- L2 store forwarding: in all copies and natives 47 scalar loads read bytes written in part or by two stores of the
  same block, none hot: L12 (fixing them) no.
- More copies: the generated code in no list is 1.76 ms a frame in all, its two largest kept out on purpose (the ARM
  guard's NaN sign), the rest 0.05 ms and less. More natives: tools/ssasr_native_gen.py --report finds no vector copy
  and no stack forward in the fifteen hottest copies (the copies have them already: ssasr_copy_rewrites.py).
- L102: the Switch's D-form already adds in 64 bits (base + zext(reg) + disp), so the compiler tells same-base guest
  accesses apart; different bases need points-to.
- The game thread's _malloc_r (0.19 ms a frame): CaptureDelta's vector assigns growing pooled captures, batch 5's
  H27 / N23 (measured worse, off).

### The crash (the AMS crash reports, read only)

loadsB's fifth race stopped 54 s into the drive: "[FATAL] Call to invalid or unregistered function at guest address
0x00000003" from sub_82463438, the job worker (XT@82463648): it takes a job from its queue, marks it running and calls
the job's vtable[1], which read 3: the job object was garbage (freed, reused or overwritten while queued). Once in every
console run so far; none since. Atmosphere's second report four minutes later was the race script's: the close's A
on the HOME menu (X had nothing to close) launched the game again on top of the dead one, which failed its start and
faulted in the log writer. The race script's third form presses A only while a title runs and fetches any new crash
report.

### The race-start crash, found (2026-11-27, the thread batch's PC poison races)

The poison race of lf1 and of lc1 (the submit worker and the setter log on) both crashed at the same moment as
loadsB_r5: the race start, ~70 s into the drive, when the game starts a burst of short-lived threads (XT@82432040) and
opens the crowd loop (AUD_LOOP5.str). lf1: the main thread wrote guest 0x820F9DD4 (read-only data) in sub_824619B0 and
the job thread called guest 0x3; lc1: the job thread called guest 0x3. 1 console race in 77 so far.

The cause is the game's own code (recompiled as written; no native on it). The job objects (vtable 0x820F9DD0: slot
1 runs the job, slot 2 frees it) come from two free lists (heads at 0x828D8654 and 0x828D8658), created after the
critical section 0x828C7238 by sub_82462170:
- sub_824619B0 / sub_82461728 (from sub_82462AB0, under the per-draw sub_8246AC00) pop a free job WITHOUT the lock:
  head = *head, count + 1;
- sub_824628E8 / sub_82462F00 (slot 2) push it back UNDER the lock: job->0 = head, head = job, count - 1.

The PC watch race (lc1: ssasr_diag_watch_hooks=sub_82462AB0, ssasr_diag_watch_cs=828C7238) shows only the main
thread F8000024 taking jobs and only the job thread F8000044 (started at 0x82463648, sub_82463438 its dispatch)
freeing them. A free that lands between the pop's load of the head and its store of the next one links the job just
taken back into the list: the next two pops hand it out twice, it is freed twice, and a freed job's first word (its
vtable) is a list link. A slot read through that is the call to 0x3; a head that comes to point at a vtable is the
write to 0x820F9DD4. On the Xbox 360 the window is the same few instructions; here the threads run truly in
parallel and the timing is ours.

What was ruled out: the critical section owner shortcut (kernel_critsec_pcr_owner: the PC self-check found 0
differences in every report), the tree lookup's hand native (sub_8212EAC0: it only reads, the same node as the
original) and sub_82462AB0's copy (a faithful copy; it calls the original allocator).

The fix (ssasr_pool_lock, on): mid-asm hooks (config/renut_hooks.toml) take the same critical section around both
pops: before the head is loaded (0x824619F8 / 0x82461770), given back on the empty exit (0x82461A08 / 0x82461780,
the head null) or after the new head is stored (0x82461A24 / 0x8246179C). Nothing inside calls anything; the
section is recursive and initialised before either pool exists (a section not initialised is left alone). The
functions: src/title_midasm_hooks.h and src/cpu/title_midasm_hooks.cpp, the kernel's xeRtlEnterCriticalSectionAt /
xeRtlLeaveCriticalSectionAt; the codegen template's pch includes the header.

### The capture pool's churn (2026-11-27, the malloc follow-up; PC census, the console's A/B pending)

The game thread's `_malloc_r` was 0.26 ms a frame with the submit worker (0.20 before). A PC census of every place the
game thread writes a capture's buffer (queued.cpp NoteGrow / GrowReport, with ssasr_renut_host50_census) and of the
pool (captures made, deleted, MB held) showed it is not the worker's: as many growths with it off. The pool sat at its
32 MB byte cap (28.5-30.9 MB in five reports of six) and made and deleted 3,700-4,700 captures a report, each new one
empty and grown again; a rebase took a small capture, or a big one holding vertices, and grew it to the whole device
(12,888 bytes); a vector grows to exactly the size asked, so the next slightly bigger draw grew it again. Each growth on
the console is a malloc walking newlib's bins (the heap at its race peak: 1,244 MB in use of 3,030, 14 MB of it free in
83,568 pieces) and the old buffer's free. Three exact changes (only where buffers live), two of them active:
- (inactive: rebases and whole captures take a big capture whose state already holds a device, Begin*Vertices one
  with room for its vertices, CapturePool::TakeBig(BigNeed). The big captures' list is N23's, and N23 is off by default
  (ssasr_renut_host50_off "45,320,323": batch 5 measured it no better and maybe worse), so this never runs; the
  censuses agree: the rebases grew as often with it as without it, lg2 against lg3);
- a buffer that must grow grows to the size rounded up (GrowWithRoom: 2 KB state, 1 KB UP data, 8 KB deferred vertices);
- the pool's byte cap 96 MB (was 32).
After them (the PC census, the worker on): 0 captures made and 3-27 deleted a report after the first, staged growths
1-11 a report (were up to 19,882), rebases 5-31 (were 193-879), deferred vertices 3-250 (were up to 7,610); the pool
29-85 MB. The PC guard race (li1): 360,792 draws, 0 differ; the poison race clean. loadsI carries them.

### N18 done: tags 2.10 and 2.17 narrowed (2026-11-27, after the thread batch; ssasr_tags_narrow, on in the defaults)

Batch 5 left N18 at "no": any state tag made a delta compare (and, with the submit worker, the game thread copy) all 17
render-state chunks, and the two bits nearly every tagged draw carries could not be shown to stand for fewer, because
the D3D library's two pending processors (sub_8212DAA8, sub_82134E60) set tag bits from run-time masks. The PC census
after T1 (queued.cpp N18Report): 46-76 % of the staged draws carry a state tag, 91-98 % of those tags 2.10 / 2.17 alone,
their compare sets 22.0 chunks, 13.8 with the fixed writers' chunks (scratchpad n18_writers.py: 2.10 the blend setters,
0x2938 0x2958-0x2960 0x2EF8/0x2EFC, the processor's 0x2ABD/0x2ABF; 2.17 the depth control and the private state,
0x2880-0x2988, 0x2A18-0x2ABF, 0x2EFC-0x2F18, 0x3244). Now TagChunks (d3d_native.h) maps those two alone to their sets
(kTag210Chunks, kTag217Chunks; any other state tag still all 17), and mid-asm hooks at the two processors' entry (r3 the
device) mark all 17 (SsasrTagsWide; neither processor had a console sample in a race). The recording devices' tags
check turns it off at a miss; the drawing device's mark check turns the marked compare off. The PC guard race with the
mark check at every draw: 301,295 draws, 0 misses, 0 differ; the poison race clean. The console's sparse check stays.

## Icicle Valley: the white and the coloured wedges (2026-11-28; the user: "icile valley seems a bit overly white can you check emulated ernderer as reference")
PC races of Icicle Valley (Sonic, Single Race, the same input script) with Renut and with the emulated GPU
(`--gpu_plugin=xenos`): the emulated GPU's snow is as white or whiter (race shots with every channel >= 245: 30.6 %,
mean luma 199.6, against Renut's 26.2 % and 184.9; it draws without the game's gamma ramp, Renut with it). The Switch's
shots match the PC Renut's at the same spots (out/icicle_valley_renderers.jpg). Rampart Road, the same snowy world,
is not blown out on the console: the white is Icicle Valley's own ice and snow sections. The gamma ramp is applied
on both (the "game gamma ramp applied" line; app/ssasr_switch_defaults.toml sets banjo_renut_game_gamma twice, true
at the top and the base's false further down, and the applied ramp shows the true one is used).

Big translucent flat-coloured triangles (magenta, orange, green, teal, purple) converging on the screen's centre, for
seconds at a time, on both renderers and on the console (tour_c1: Icicle Valley's intro card and countdown; an Outer
Forest race's end). Not the game's: no item exists at the countdown. Not a CPU enhancement (they came and went with
the defaults: 6 of 9 PC races; the clean races with banjo_cpu_enhancements = false or the banjo_hand_* keys off were
luck), not the trail native (ssasr_hand_trail_verify: 462,848 passes, 0 differ). **Frames ahead 0 clears them:**
`rr6_frames_ahead` 0 (the game waits at its Swap until the render thread has done the frame) gave 5 of 5 clean PC races,
the defaults alternated with them 2 of 2 full of wedges. So the game changes, in the frame after, data a draw of the
frame before reads, before the render thread reads it: sasrt-nx's "big flat red / green triangles over the sky" at the
countdown (its docs/deko3d-renderer.md, 2026-10-21), which made `sasrt_renut_frames_ahead` 0 its console default (and
ran faster there: render thread 16-22 ms against 38-44). The draw: the particle batch vs 96727A5250534911 /
ps C7779FAE029A2457 (41,040 indices, alpha blended; its white speed lines are the streaks the wedges come with), which
on the console costs up to 520 ms of GPU a frame at Thunder Deck's intro (1-13 fps; the tour's c23) and is Whale
Lagoon's intro stall too. The console test (queue_ahead.sh): the two intros and Icicle Valley with frames ahead 0,
then the Seaside Hill A/B, 2 and 2.
banjo_renut_diag_skip_shaders (draw.cpp, PC diagnostic):
leaves out the draws of the shaders listed, for finding which draw paints something.

## Frames ahead 0, the Brightness option, N60/N61 off (2026-11-28)
- `rr6_frames_ahead` 0 is this port's default now (the code's and app/ssasr_switch_defaults.toml; the user: "we will
  make frames ahead 0 by default"): the wedges above. The console's GPU-profile runs and a 2-and-2 A/B against 1
  (queue_ahead.sh) measure what it costs or saves there (sasrt-nx's console gained).
- `ssasr_brightness` (present.cpp; the user: "could we also add an option in the games config in game menu to adjust
  the gamma ... because it's so bright"): -5 to +3, the game menu's Brightness row (twelve languages) and the player's
  ssasr.toml. An exponent of 1 - 0.1 x step on the game's gamma ramp entries (the scan-out's table, made again only when
  the ramp or the step changes; the step in the ramp's version, so it is uploaded as a new ramp is): black and white
  stay, nothing more a pixel. PC: -3 gives [64] 194 -> 118 and [128] 463 -> 365 of 1023, [0] and [255] unchanged.
- N60 and N61 off (ssasr_renut_host50_off "45,320,323,360,361"): loadsK's console A/B at Seaside Hill, on 31.5 / 31.2 /
  31.3 ms a frame at 1,200 draws against off 31.1 / 30.3 / 30.4; the heavy windows 38.9 ms against 37.1 (host code
  7.24 against 6.06).
- The PC checks of the build with them (09:04): the guard race 278,451 draws checked, 0 differ, and the guard's and the
  poison race's usual stack-slot reports only (sub_8216F670, 82359E78, 82456D90, 82468C28; 82507AE0).

## The GPU batch: three exact items (2026-11-28; the user: "please do all three", "i want pixel identical changes")
The console tour's GPU profile (12 GPU-bound courses, 6,303 frames): the same fixed costs on every course besides the
scene's own shaders: depth resolves 3.0 ms a frame, colour resolves 1.5, SMAA 2.3 (left alone: the user's option),
the 640x360 pass ps 106A6E087375931D 1.2, the 1280x736 pass ps 2B45758E20AE9E6D 1.1, the shadow map's depth draws 0.9.
A frame's resolves (iv_drawlog, PC): 6 at 64x64; 3 of the 1024x1024 shadow depth target into slices 0-2 of one
stacked texture; the 1280x720 depth (with its words) and colour; the bloom chain 640x384 / 320x192 / 160x96; and 11 of
the 1280x736 post target into 1280x720 textures, 9 of them in a row into one (ps CA5502336441F260 nine times, each a
full-screen rectangle reading the last resolve). The depth hand-over is never taken (the census's reasons: the scene
depth needs its words, read by 106A6E08's 2:1 downsample for the bloom's depth restore; the shadow slices are a stacked
destination), the colour hand-over never (the post textures are 720 lines, the target 736).
1. **The post chain's ping-pong (ssasr_handover_pingpong, A/B 303; in code, loadsM).** A resolve of a target's first
   rows into a destination as wide is left in the target's image; the destination samples it through a row alias
   (plume::Deko3DRowAlias: a DkImage of the destination's height over the same memory, both heights in 16-GOB tiles of
   the same count: the same layout, the same texels; owned by the source texture, and sampling it marks the source used
   so a write waits). The next draw into the target, when PingPongCoverLocked proves the rect it writes whole (vs
   A2FA447B39FB3C75's rectangle at exactly -1/1 in clip space, opaque blend, full mask, no kill / alpha test / A2C / depth
   or stencil test that can fail / user clip; the viewport's pixels by the top-left rule at 1x, cut to the scissor),
   gives the image to the destination as a whole clear does; the target takes the destination's previous image. What
   the rect leaves (rows 720-735) is copied into it from the given image, unless both images carry the same token for
   outside the rect (HostSurface / DepthImage pp_strip: a whole clear's colour, kept while only proven covers inside the
   rect wrote the image, checked by the writes counter). The fast path sends a draw into a handed colour target the full
   way. Expected: 9-10 1280x720 copies a frame gone (most of the 1.5 ms of colour resolves).
2. **The shadow cascades into their layers (planned, A/B 304).** The 1024x1024 depth target drawn straight into layer k
   of a depth array the stacked texture is sampled from (a framebuffer with a depth layer view, plume supports it), the
   slice resolve then nothing; predicted from the previous frame's resolve order of the target, any other use of the
   target or a miss drawn the old way (the layer copied back). Open: depth compression (decompress the array's layer
   before sampling, or leave the array uncompressed) and the barriers on the array instead of the target's image.
3. **The half-resolution depth directly (planned, A/B 305).** 106A6E08's two draws read the scene depth's words, pick
   texels for a 2:1 downsample and write them as 8_8_8_8 colour into A3012070, which the depth restore turns into the
   640x384 depth A3011170 the bloom tests against. A pass of our own reading the depth image (the hand-over's view) and
   writing A3011170's depth (and stencil) with the same texel choice, and the words resolve left out when nothing else
   reads them. Needs 106A6E08's selection read exactly from its microcode.
- The test tomls: keys appended after the last [section] land in it (TOML) and were ignored: queue_ahead's first GPU
  runs (Thunder Deck twice, Whale Lagoon, Treetops) ran with frames ahead 1 and without the splits. tools-side fix:
  toml_hoist.py moves such a block above the first section (done for loadsK's H_gpu0/1 and H_ahead0, loadsL's H_ahead1
  and H_gpu); the N60/N61 A/B's H_off.toml had its key at the top (valid).

## The coloured triangles' cause: the particle batch's indices past its vertex fetch range (2026-11-28; the user: "yeah frames ahead 0 has costs lets try and fix it without")
- **The draw.** The particle batch (vs 96727A5250534911 / ps C7779FAE029A2457) is an indexed triangle list of a fixed
  41,040 indices (6,840 quads) over one 32-byte stream; its vertex fetch constant covers only the live particles
  (Icicle Valley's countdown: 30,176 bytes, 943 vertices). It comes through the draw hook (QueueDraw), not a recorded
  command buffer (the census: about 3,100 such draws in 10 s on the PC when the effect is on, 0 recorded).
- **The cause.** The 360's vertex fetch returns zeros past the fetch constant's size (as its ATI family does), so the
  quads past the live ones collapse to nothing; Renut converted only the vertices the fetch constant covers, and the
  GPU read the rest from whatever followed them in the upload ring (another draw's data, or memory not yet cleaned).
  What lies there depends on timing, so frames ahead 0 / 1 and RenderDoc (two captures, no triangle at all, even with
  rr6_diag_render_delay_ms 12) changed how often they showed. The emulated GPU shows them too: it reads past the buffer
  in guest memory without the 360's bound.
- **The fix (draw.cpp `ssasr_oob_triangles`, default on).** DrawStateLocked (now a wrapper over DrawStateLockedInner)
  reads an indexed triangle list's last triangle (three indices a draw); when it runs past stream 0's fetch range, the
  list is drawn up to its first triangle that does (the batch's live quads come first). 360-exact for the batch (its
  dead quads draw nothing there either); the rest untouched. Its 10 s line: draws cut, triangles not drawn.
- **Tests.** PC Icicle Valley at frames ahead 1: every race that drew the effect before the fix had the triangles (6
  of 6 looked at side by side); with the fix both races that drew it were clean (iv_oob1b, iv_cut2c: 2,013-3,894 draws
  cut a 10 s, about 13,000 triangles each). The effect is not in every race (about half on the PC, a third of the
  console's Thunder Deck starts). Console (loadsP, frames ahead 1): cut_c23a drew it (up to 986 draws a 10 s, all
  cut), the particle draw's worst block 0.1 ms; before, at frames ahead 1, 2 of 5 starts stalled (568, 401 ms).
- **Frames ahead 1 again** (render_thread.cpp and app/ssasr_switch_defaults.toml). The Seaside Hill race at frames ahead
  1 on the console: 35.0 and 34.8 fps (loadsO_a1_r1/r2), against 26 November's 34.9 (batch3/3b/4c/4d).
- **What was wrong on the way (removed):** the late-read theory (the game rewriting the batch before the render thread
  reads it): a 16 MB inline data ring (0 fetches from it), ssasr_fetch_snapshot (the batch's fetches by address, which
  it has none of; then its stream and indices copied at the draw hook as a Draw*UP draw, and in recorded command
  buffers when they run): every copy was refused (an index past the fetch range: the cause itself), and the fences
  were already ordered after the kick's reads (KickDevice and Swap queue the fills' flush before the fence).

## The post chain: a downsample pyramid, not full-screen passes (2026-11-28)
The corners' log (ssasr_diag_pingpong_cover on the PC): the nine passes of ps CA5502336441F260 into the 1280x736
target A3000270 draw a rectangle from the top-left corner to x = -0.5, -0.75, -0.875 ... -0.9984 (and y the same):
half, a quarter, an eighth ... of the size, each followed by a whole 1280x720 resolve into the same texture; ps
6BD77851EC36F193 draws the top-left quarter. So no draw covers the resolved rect and the hand-over's take never
happens (on the Switch the resolve was drawn later after all): ssasr_handover_pingpong is off by default.
**And the resolves are small already:** the game resolves each pass's own rect (the first, 640x360 into BACF2A04,
then 320x180 ...: a PC run's log of large resolves showed the first level only), so the pyramid copies about a third
of one 1280x720 frame in all, not nine (the "9 of them in a row" above counted resolves, not their sizes). An
incremental resolve (copy only what the target's draws changed since its last resolve into the same texture, the
draws' rects measured on both draw paths) was written, measured and dropped: it had nothing left to take here.
The post target's whole resolves are two a frame (into BACF0084 / BACF00C4) and one into A300E170.

## Split screen on the console (2026-11-28, 15:00-15:12; the user: "test 2 and 4 player multiplayer for visual issues and tell me their performance", then "just test 3 players")
Driven with sys-botbase's four-pad build ("2.6-files-kill-pads": `pad N`; tools/switch_remote.py `--pad N` from
sasrt-nx, and `detachPad` in raw's list to take the extra pads away after). The route: Multiplayer > Split Screen >
N Player; the other players join with Start on their pads (Xbox A = Switch B by position); Race; Icicle Valley.
- **Four players cannot be had in handheld mode:** the console's own Joy-Cons are a controller (the log: "Nintendo
  Switch (handheld) is player 1", the virtual pads players 3, 4, 2 and 5); a 360 game has four, so the fourth pad never
  joins, and the 4 Player screen will not start with three. Docked with the Joy-Cons off, the four pads would be 1-4.
- **2 players** (renut_176.log 15:01:10-15:04:21): 17-28 fps, about 22 on average; GPU 31-48 ms a frame, render
  thread 18-39 ms, 1,300-2,600 draws a frame: GPU-bound. The two views are right (each its HUD, the 1P/2P marks).
- **3 players** (15:10:21-15:12:42): 8.5-15 fps, about 11; the render thread 35-80 ms a frame, the GPU 28-40 ms,
  about 3,500-6,800 draws a frame (a single player's race: about 1,100): the render thread is the limit. Layout:
  1P / 2P on top, 3P bottom left, the bottom right the game's own camera on the race leader. No corruption seen
  (sasrt-nx's split-screen faults, the UI redirect after the first composite and the banded views, do not show).

## Icicle Valley too white: the exposure read zeros (2026-11-28; the user: "Icicle valley is still too white on console vs on 360", with four shots of 360 footage)
The game's auto exposure: its post chain ends in a luminance pyramid whose last step is an 8x8 resolve from target
A3011070 into texture A300E170 (2D, tiled 8_8_8_8, endian 8in32, pitch 32, 4,096 bytes at CPU address FFCA5000). The
CPU reads that memory every frame (it locks the texture once, at its creation, and reads through the pointer after) and
sets the next frame's exposure from it. Renut keeps resolves on the host, so the CPU read zeros, took the scene for
black and opened the exposure all the way: the snow white, the ice caves pale. A diagnostic (ssasr_diag_lum_fill, now
removed) filled that memory with a fixed byte at each resolve into it, on the PC, Icicle Valley, the same race script:

| Fill | White pixels | Mean luma |
|---|---|---|
| none (the zeros) | 53.0 % | 221.2 |
| 128 | 2.3 % | 147.0 |
| 255 | 0.3 % | 123.0 |

(White: every channel >= 245, below the HUD's top bar, 16 shots.) Mid-grey looked as the 360's footage does.

**The fix (draw.cpp, ssasr_resolve_readback_small, on by default):** a resolve into a small 2D 8_8_8_8 texture (at most
16x16, at 1x, not 1x1: the 1x1 float path's own) is copied on the GPU into a readback buffer (256 bytes a row, four
slots a frame) and, when its frame's GPU work is done (CompleteResolveReadbacksLocked, the 1x1 path's place: a frame or
two late, nothing waits), written to the texture's guest memory in the guest's layout: the fetch constant's pitch
(dword 0 bits 22-30, in 32 texels), tiling (bit 31, TiledOffset2D) and endian (dword 1 bits 6-7). The pyramid's targets
are 8_8_8_8 and 16_16 (no 8_8_8_8_GAMMA, the drawlog's new "guest colour format" field), so the bytes are the ones the
360's resolve writes. Cost: one 256-byte copy and 64 texel writes a frame.

- PC (lum_fix, the same script): white 3.2 %, mean luma 180.6; the log's "small resolve readback" lines write to guest
  1FCA6000 (FFCA5000's physical page), the texels 0x5A-0x68 (the game's real values) once in the race.
- Console (lumR, md5 a841beac, handheld; at 720 lines after all: the fixed settings were not applied, see "The fixed
  settings were never applied" below; out/console_runs/lumR_iv4, 16:31): the same lines on
  deko3d, texels 0x57-0x68 through the race; the 30 s shot (the forest straight) has the snow's texture, a blue sky
  and dark trees where q_gpu_c1's same shot was white, as the 360 footage's; the village start and the ice cave
  match it too. 36 fps in the race (render thread 13 ms, GPU 27 ms a frame).
- The console's tour menus are timing-dependent: the first launch of a new NRO is slower and one confirm is lost
  (lumR_iv2 sat in the split-screen racer select; console_tour.sh's MODE_R picks the Select Mode rights).

## Release 1.0.0 settings (2026-11-28; the user: "I want 612p Handheld and 836p docked or whatever is cloesest", "use this as the icon version 1.0.0 author ChanseyIsTheBest")
- The 3D image at 612 lines handheld (1088x612) and 837 docked (1488x837: heights are multiples of 9, so 836 is 837),
  the HUD and the display at 720 in both modes (ssasr_switch_defaults.toml). The in-game menu's docked list gains
  1488x837, and both lists' reset now points at these (the docked one pointed at another game's 972).
- The icon: the game's cover art (tools/switch/icon/ssasr_icon.jpg 256x256 for the NRO, docs/icon.jpg for the README,
  app/icon/app.ico for the PC, the web installer's icon.png). NACP version 1.0.0, author ChanseyIsTheBest.
- No log but the crash logs: the fixed settings already have log_level "off" and no file writer (deko3d.log is not
  opened then; stderr is kept in memory for rex_crash.log). The card's ssasr.toml must be the player file
  (app/ssasr_switch.toml), not a test toml, for the PGO training and the release.

### The fixed settings were never applied (2026-11-25 to 2026-11-28)
The first release build's console run with the player's ssasr.toml still wrote logs/renut_188.log, and its log warned
`banjo_renderer = "native"` and `renut_gpu_backend = "d3d12"` (the code's defaults; the fixed settings say "renut" and
"deko3d"). app/ssasr_switch_defaults.toml set banjo_renut_game_gamma twice (true near the top, 2026-11-25 f0b2c92a; the
base's false further down). TOML refuses a key twice, the runtime loads the fixed settings before its log is up, so
all 219 of them were dropped without a word, and every build since ran on the code's defaults wherever the card's toml
set nothing. The console and Ryujinx runs never showed it: their test tomls (621 lines) set every key themselves.
(The Icicle Valley section above took the applied gamma ramp for proof that the true line won; it came from the test
toml.) Fixed: the base's line removed; app/CMakeLists.txt now parses both tomls at configure time (Python's tomllib)
and stops on an invalid one.

Against the test toml the player's settings now differ only where meant (log, stall watch, profile stacks, the
GPU profile and the three diagnostics off; 612 / 837 lines), and in three keys the test toml never set, so every
console run so far had their code defaults: ssasr_tags_narrow on (N18; PC guard race 301,295 draws, 0 misses; the
console's sparse mark check turns it off at a miss), blur_renut_stack_surface_headers off (the census: 0 stack
surfaces in 529,446 draws) and switch_perf_count_calls off (the 10 s report's call counts). The first PGO training
(4 sessions) ran on the code's defaults, log on: set aside (builds/2026-11-28_pgo_gen/pgo-inplace_wrong_settings, the
card's pgo_wrong_settings/) and trained again on the fixed settings.

### PGO + LTO for 1.0.0 (2026-11-28, 18:02-19:20; the user: "prepare the final build PGO+LTO instrumented then PGO+LTO build final build")
- Build folders app/out/switch-pgo-gen and switch-pgo-use, configured with every project option of app/out/switch
  (scratchpad make_pgo_bats.py read its CMakeCache.txt) plus BANJO_PGO generate / use, BANJO_SWITCH_LTO and
  BANJO_RENUT_RELEASE_SHADERS (the copies in place: pgo-inplace/). The instrumented NRO 79.6 MB, the final 55.1 MB.
- Training: the instrumented NRO with the player's ssasr.toml (no log: no renut_N.log appeared), the test copy of the
  game's shader package beside it, five console races of 180 s (console_tour.sh, its Select Mode screen matched by
  shot: Whale Lagoon, Icicle Valley, Roulette Road, Samba Studios, Curien Mansion), each closed from HOME. Five streams
  merged (tools/pgo_merge.py --all --gen-build): 502 .gcda files in pgo-inplace/.
- ninja does not track the .gcda files: the use folder was built clean (929 compiles; a build without the clean
  recompiled 5 objects and kept the earlier profile). No coverage-mismatch or missing-profile line.
- Three shaders the game makes at run time, captured by PC runs after the Switch translation of 2026-11-25
  (ps_bbb776fbd456b98f, ps_c3a6e4cc1cb6825f, vs_88c9ca73cb72b2c2), are now in the Switch shader table and built into
  the release NRO (11 run-time shaders; tools/make_release.py stopped on them). Translated with switch_shaders.ps1's
  steps on a dump of those three and five controls (the controls' GLSL byte for byte as the full run's); the table
  otherwise unchanged (6,317 entries the same, 3 added).
- Console, Icicle Valley, the final NRO (md5 24b1e040): with the player's toml no log file; with the test toml (log on,
  the fixed settings' 612 lines): 38.2 fps over eight 10 s reports (render thread 9.7 ms, GPU 26.2 ms a frame) where
  lumR (no PGO, 720 lines: the fixed settings were not applied then) had 30.5 (15.1 ms, 33.0 ms). The render thread's
  -36 % is PGO + LTO (the first cycle's NRO at 720 lines measured the same: 15.1 -> 9.6 ms), the GPU's -21 % the 612 lines.

## The installer: every shader variant the console met, and the shaders compressed (2026-11-28, 21:20-23:15; the user: "copy off my pipeline list and other required shaders to make the web installer generate shader variants for everyone like banjo's web installer", "since we raced every track", "also make sure the installer gives the shaders compressed to save space if you can like banjo")
The variant decision of "The installer (01:30)" above, settled: the console's own pipeline_list.bin (16.4 MB, copied
off the card into out/console_1.0.0/, with its DKSH cache's index) is the release's: 76,605 pipelines, 58,040 shader
variants with GLSL for every one (1,852 before). With "compile" on, the page compiles them and each shader as it is
(64,695 variants, a 1.38 GB deko3d_shaders.bin under the NRO's own cache tag uam110-sw8-bnx4; 38 minutes in
test/full_node.mjs on 15 threads, no failure). Its jobs now make a variant's text when it is compiled
(renut-nx-webinstaller's form): all the texts at once ran Node out of its heap 27 s into the compile.

The page's deko3d_glsl.bin was each shader's GLSL in raw zstd frames (590 MB on the card), which this NRO reads from the
card shader by shader. Now each frame is compressed against release/deko3d_glsl.dict (this port's native package's
128 KB dictionary, out/deko3d_glsl.dict, read from app/out/renut_switch_release/sd/deko3d_glsl.bin at byte 32) with the
installer's new wasm/zstd (zstd 1.5.7, level 9: 3 is 73 MB in 2 s, 9 is 52 MB in 16 s, 19 is 45 MB in 3 minutes on
this PC): 50 MB, in the layout tools/deko3d_glsl_compress.py writes, which OpenInstalled holds whole in memory. banjo-nx
does the compression in its NRO at the first start (renut-nx 2026-11-01, CompressInstalledPackage); here the page does
it, so the 1.0.0 NRO is unchanged. Checked: every frame unpacked by zstd's own tool with the package's dictionary at
its table size, 4,376 shaders the native GLSL byte for byte (the rest: the page's DXC version), test/check_zip.py OK;
the release check on the published page (ssasr-nx-installer 1e9beb9). Not yet run on the console: the card keeps the PC
tools' 46 MB package (version 1, the same shaders) until a console check of the installer's.

## The read census and memo natives (2026-11-30; the user: "Thinking beyond optimisations is there any better design we could do to reduce host code on the game thread think big", "Build and work on the read census", "And work on all the new stuff we are missing")

The question: could the material set-up (sub_8246AC00, the per-draw routine under the submit, 3,157 lines as a copy)
be answered from a cache keyed by a few of its inputs instead of running at every draw (the "engine-level" design:
hook the game's material set-up rather than Direct3D)? The census measures it; the memo natives are the machinery a
cache would need. Both are shared code (nothing game-specific outside the site file and the hand.txt line).

### The read census (CMake SSASR_READ_CENSUS, a PC census build)

- app/src/cpu/ssasr_read_census.h / .cpp, tools/ssasr_read_census.py (the pch block, run by post_codegen.py last),
  tools/ssasr_read_census_report.py. For each call of a root (ssasr_read_census_roots, default 8246AC00) in capture
  windows (ssasr_read_census_at seconds, ssasr_read_census_frames frames each): every guest word its tree reads
  before writing it (address, bytes, value), every word it writes (final value), its Renut hook calls (r3-r8, f1), the
  copies it enters, the device words it changed (entry snapshot against the return), its r3-r10 / f1-f8 and r3 out;
  version 2 tags each access with the innermost copy that made it.
- How: the generated code's REX_LOAD_U8..U64 / REX_STORE_U8..U64 (on the PC every D-form, float and any-mode form is
  built on them; a store's value is computed before the census hears of the write), simde_mm_load/store_si128 (and
  loadu/storeu/_ps: guest pointers told from host ones by their place), REX_GUEST_CAS_C, and the inline memcpy/memset
  sent back to the guest functions; one thread_local test outside a recorded call. The root's start and end: the
  copies' REX_SSASR_MEMO_NOTE line (a scope object). The hooks: BANJO_RENUT_RC_HOOK in banjo_renut_select.h.
- Host code reading guest memory is not seen: the run turns every banjo_hand_* / ssasr_hand_* native off (their
  copies run). The report's determinism check finds what is still missed.
- The PC race (scratchpad pc_rc_race.sh: the race script, the guard off, the natives off; windows at 120 s, the test
  drive, and 330-490 s, the Seaside Hill race): out/read_census/rc1, 34,384 calls in 48 frames, no overflow.

### What the census showed (rc1)

| | |
|---|---|
| a call (median / largest) | 286 / 370 input words, 207 / 303 words written, 27 / 202 device words changed, 12 / 25 hook calls |
| inputs | 52 % the game's globals at 0x83xxxxxx, 32 % physical memory (0xA-0xB), 11 % 0x82xxxxxx, 4 % the device |
| outputs | 91 % the device (the shader constants' shadows: +0x480-0x1FFF, +0x2440-0x24CF), 9 % the game's globals |
| hooks a call | SetTexture 3.2, Mag/MinFilter 2.1 each, AlphaTestEnable / AlphaFunc / ZWriteEnable / CullMode 1.0 each, SetPixelShader 0.49, SetVertexShader 0.38, AlphaRef 0.21, MaxAnisotropy 0.19 |
| the same r3-r10 in the previous frame | 96.3 % of the calls (each register alone 98.9-100 %; the float registers hold leftovers) |
| of those: the same hook calls / state / everything | 97.0 % / 93.4 % (the hooks and every device word outside the constants) / 0.0 % |
| between matched calls | a median 52 input words differ (the view and object matrices: 0x834AB8F0-948, 0x832D9190-218, 0x834ABA00-A0C) and 105 output words (the constants) |
| determinism | 32,786 distinct input sets for 34,384 calls; 17 with two outputs, each one device word (+0x246C or +0x18E0) a hook writes from host state |

So: **a cache of the whole call never hits** (the shader constants come from the per-frame matrices, and the camera
moves every frame), but **the state half repeats**: given the same arguments, 93 % of the calls set the same textures,
sampler and render states and shaders as the frame before. The game's own side effects (its current-shader caches
0x828D7F58/5C, 0x834AB8C0-8CC, 0x82682708/0C) are the same in 47 %.

What a state cache would save: on the console the material set-up's own code (0.85 ms a frame), its shader cache
lookup and tree walk (0.29-0.62 ms), and the setters' host work (~0.8 ms) when the replay goes to the renderer as a
state block instead of the setters; not the constants (the engine constants 1.2-2.2 ms, the matrix builder 0.7-1.0,
the derived-matrix cache 0.3-0.5), which change every frame. It needs the routine split by hand into its state and its
constants (version 2 of the census tags who writes each word, for that split).

### Census race 2 (version 2: each access tagged with the copy that made it; out/read_census/rc2, 37,610 calls)

- **Write sets are deterministic:** every one of the 35,440 calls whose r3-r10 repeated wrote exactly the same device
  words as the other calls with those arguments.
- Who writes the device (words a call): the material set-up's own copy 94.6 (the 136-word block +0x780-0x99F in every
  call: the vertex shader constants, from the per-frame matrices; its dirty words +0x0-0x7), the engine constants
  sub_82468C28 69.9 (+0x1780-0x179F in every call; +0x17C0-0x19FF and +0x2440-0x24CF in 44-86 %, by material), the
  memcpy sub_8216F670 13.5, sub_82460D70 4.0 (and 6.2 hook calls a call), sub_82468828 3.0 (+0x2938, every call). The
  hooks' own (host) writes: +0x484-0x4F7, +0x2904-0x294B, +0x31B0-0x31EF, +0x3244-0x324B.
- So the constants are the routine's own work as much as its callees': a state cache cannot just skip the routine and
  run the constant functions again; the 136-word block is computed inline. The hand split would have to separate the
  routine's own constant code from its state code.

### The memo natives (app/src/cpu/ssasr_memo.h / .cpp, ssasr_memo_hook.h, ssasr_memo_sites.cpp)

The machinery a cache of a function's calls needs, shared: a key from registers and memory (ItemList: "r3,
[r3+0x5C]:4, [[r3+8]+0x10]:16, [0x828C7238]:4"); a recorder (the Renut hook calls through an observer in
banjo_renut_select.h, the stores of the function's own copy tree through a Recording store policy that the copy runs
with on a miss, output regions by snapshot, with the words a hook changes while it runs left to the hook's replay;
"always" regions recorded whole); a two-way cache; the replay (the hooks made again with their recorded r3-r8 / f1,
the words written back with their store cards marked, the registers the recorded call changed restored and every
other one left as the entry had it); verify mode (every hit also runs for real; the cached answer is compared with
the memory and registers the real call leaves, byte for byte; the first difference turns the site off); a self-test
at the first call (a host buffer as the guest window). The material set-up's site (ssasr_memo_material, off) sits in
its hand-native slot (hand.txt calls=8246AC00: the native runs its own copy with the Recording policy).

The check runs (PC, the race script, the census's test key: r3-r10, 1,488 bytes of fixed globals, the device's dirty
words):
- v1: two faults found at the first verified hit: the compare used change masks (+0x834: 4 bytes changed at the
  record, 3 at the real call, the same final value) and the replay restored registers the call had not written and
  left the hook calls' argument registers behind. Fixed (the compare by final bytes; only changed registers restored;
  the entry registers saved around the hook replay). The self-test's own fault: its stack pointer put the whole buffer
  inside the call's own frames.
- v2: the self-test passed; 8 verified hits, 7 exact (memory and every register), the 8th caught a word (+0x870) the
  call wrote with the value it already held at the record: the snapshot cannot see such a write, and this block is
  written outside the Recording policy's reach (generated code under the routine, not a copy).
- v3: the every-call ranges (+0x0-0x1F, +0x780-0x99F, +0x1780-0x179F, +0x2938) recorded whole (census race 2: the
  calls write them every time). The first verified hit differed at +0x830: the cached answer's constants were not the
  real call's, so the test key missed an input. Most of the routine's inputs (797,713 of the words read in three
  windows) are in physical memory reached through loaded pointers (no argument register within 0x800 of them): an exact
  key would follow those pointer chains. Not pursued: the routine cannot be cached across frames anyway.

So the check runs show the replay exact where the key is complete (the self-test and the 7 verified hits) and the
verify mode catching both kinds of fault (a write the recording missed, v2; an input the key missed, v3).

What it means: the memo is exact where every store of the function's tree goes through copies (the Recording policy)
or hooks (the replay), or lands in a region the function writes whole in every call. A function whose tree stores
through generated code elsewhere needs those regions named (the census shows them). For the material set-up it is
moot: a cache of the whole call never hits across frames (the constants), so its site stays off and unwired: hand.txt
keeps its line as a comment (with how to wire it), 8246AC00 stays a bulk copy as in 1.0.0, and the hook observer is
behind CMake SSASR_MEMO (OFF). The census (SSASR_READ_CENSUS, OFF) and both are PC tools: nothing changes in the Switch
build but the inert pch block and the empty headers.

## The shader census and batch 1 of the shader-cost goal (2026-11-30; the user: "run the shader census please work independently to implement shader optimisations", "make sure you includ emultiple things to test on console at once please", "i want 8 more shader optimisations before you a/b on cnsole please", then 22:30: "could you work independently on reducing shader costs for 12 hours please try and work in batches of 10 the console is on and available for you")

### What the census measured (PC, uam; the console's 1.0.0 list and cache index)

- Live variants only: a variant counts when its key (FNV-1a 64 of its text from the 1.0.0 tree) is in the console's
  own cache index (tools/deko3d_live_stats.py, deko3d_live_variant.py, deko3d_tgsi_census.py; the variant tool makes
  many more for the installer: generic fallbacks, A/B off halves, guesses). Kinds in the list: 1x (926 bit 31: 26,774
  entries), scaled (612 / 837 lines: 6,279), generic (42,448: what a draw uses while its own variant compiles).
- The 1.0.0 list's race variants of the heaviest pixel shaders are 1x ones (1A491BCB40E63231, 3DD6E60433C4DB4A,
  073639875A1BFB3A have no scaled live variant): recorded in the 720-line runs before the 612 / 837 settings.
- What uam leaves (its final nv50 IR, UAM_IR_DEBUG=1): a specialised pixel variant is one basic block of ~330
  instructions, mostly the game's own arithmetic (mad 70, mul 61, add 47, interpolation 25 a variant); the backend
  already merges repeated per-tap work inside a block (no duplicate expression, no duplicate fetch), so a GLSL-level
  hoist or CSE gains nothing. The translator's own work left: the texel step's size round trip (312), the FLT_MAX clamps
  of rcp / rsq (9.4 instructions a variant; needed: a NaN gives -FLT_MAX there), the stacked layer's clamp, and the
  moves that build each 2D-array fetch's coordinates (two a tap: the heaviest shader's 12 shadow taps, 24 of its 311).
- Vertex shaders were the bigger gap: the 52 memory-fetch vertex shaders (Renut's vfetchBound: inputs the declaration
  places, 223 sites) decode every bound fetch at run time: the fetch slot's word through a computed index (four
  constant-buffer loads and a select chain), its byte order (one of four swaps of every word), the address multiply,
  and for fetches 4-15 the type (a switch over fifteen formats; banjo's fetchspec gives 0-3 constants):
  vs_96727A5250534911's live variant 1,669 instructions.

### Tried and dropped

- Texture sizes as floats from the size buffer (plume writing float copies at entry 64 + e): the integer-to-float
  conversion it removes is also the constant buffer read (MUFU.RCP cannot read c[] directly), so each became a move;
  the heaviest shader went 307 to 314 (CSE broken where some uses changed and others did not). Reverted.
- One address per bound fetch element (((base + a) >> 2) + j for its four words): -1.4 % on those variants, but equal
  to the original only while base + a + 4j does not wrap 2^32 (the mask that makes it exact undoes the gain).
- The 2D-array layer clamp (GLSL clamps array layers itself): the size it clamps to comes from the 3D view's binding
  and the fetch from the stacked view's, equal by how the stacked texture is made but not provable in the shader.
- Vector constant loads for bone rows (four LDC to one): nouveau turns wide constant loads off on Maxwell ("wide loads
  crash"). The memexport window search's length: a size-0 window never matches only while the address does not wrap.
- Already there: depth-only draws skip their pixel shader (banjo_gpu_depth_only); SMAA masks its weight pass to edges;
  the depth resolve shader is one load and a few ALU operations (its 3 ms are bandwidth and transitions).

### Batch 1: ten items (exact, on by default, each its own switch and A/B number)

Code: tools/deko3d_glsl_opt.py passes fetchconv (8-15), scalespec, sizert, porigin, vfetch; render/draw.cpp
(SasrtSpecWordsOf, BoundSpecWords, FetchSpecWords, the kept spec answers); render/pipeline.cpp / pipeline.h (list
version 8: sasrt_words[36], bound_fetch_words[16], fetch_types_hi[12]: a 472-byte key, a version 7 list converted);
tools/deko3d_variant_cache.py (version 8 keys, the new off halves, and for a version 7 list the common words guessed:
1377 = 1 and 1378 = 1). uam instructions, live variants of the console's 1.0.0 list (scaled ones with every scale code
0 known; vertex words guessed: index 64 + 2k, offset k, stride 8, order 2):

| A/B | switch | what | constants | measured |
|---|---|---|---|---|
| 306 | ssasr_gpu_fetch_conversion_hi | fetch constants 8-15's sign / gamma / exponent words | 1308-1347 | with 307: -6.7 % on 494 scaled variants (heaviest shaders -8 to -13 %) |
| 307 | ssasr_gpu_fetch_scale_spec | fetch constants 0-15's resolution scale codes | 1350-1355 | (with 306) |
| 308 | ssasr_gpu_vfetch_index | a bound fetch's fetch index | 1361 + k bits 0-5 | -15.6 % on the 36 memory-fetch vertex variants |
| 309 | ssasr_gpu_vfetch_layout | its offset and stride | 1361 + k bits 6, 8-23 | -3.9 % |
| 310 | ssasr_gpu_vfetch_order | its slot's byte order | 1361 + k bits 7, 24-25 | -5.5 % |
| 311 | ssasr_gpu_vfetch_types_hi | the types of bound fetches 4-15 | 1384-1395 | -18.7 % |
| 312 | ssasr_gpu_size_roundtrip | the texel step's size round trip where the code is known 0 | 1360 = 1 in the off half | -1.0 % on 1,491 1x variants; -0.9 points more on scaled |
| 313 | ssasr_gpu_pixel_origin_spec | the pixel origin known (0, 0) | 1378 | about 1 instruction where read (27 % of 1x variants) |
| 314 | ssasr_gpu_base_index_spec | the host vertex index's offset known 0 | 1377 | -0.3 % on the vertex variants that add it |
| 315 | ssasr_gpu_vfetch_order_select | the byte order's selects folded (dk_selk) | 1361 + k bit 27 | -2.5 points more with 310 |

Together: pixel -1.0 % (1x) and -7.7 % (scaled); vertex -47.0 % on the memory-fetch variants (11,891 to 6,301; the
heaviest 1,669 to 598), the other 249 live vertex variants unchanged (no cost where a pattern is absent).

Notes on exactness:
- 308-311 / 315: each word is the value the shader reads from this draw's constants (the index 64-95, offset and
  stride below 256 dwords, the slot's bits 0-1, the type word); the kept spec answers (SpecInputsSame) recompute the
  words when a line of the shared constants they read was written, and FetchSpecDiffers / MakeKey carry them on every
  fast path. 315 only changes the form of a select whose condition is a constant then (c ? a : b for mix(b, a, c)).
- 312: float(uint(roundEven(float(u) / 1.0))) is float(u) for every u (float(u) is integral; 2^32 saturates to 2^32 -
  1, whose float is 2^32 again); applied only where the uvec goes straight into a float conversion (vec2(uvec2(..).xy),
  vec3(uvec3(uvec2(..), z))) and the size is unsigned.
- 313: x - 0.0 is x for every x; the draw sets 1378 only for an origin of +0.0 (a -0.0 would not be an identity).
- 1360 and 1378 are separate constants so the ~5,000 shaders with a size round trip do not get a new variant whenever
  the origin is 0.

Checks: every one of the 6,748 shaders compiles with the new passes (deko3d_glsl_opt.py --check, the default and
alpha variants); the 423 shaders the passes changed in a sample (all 411 vertex shaders, 409 pixel shaders) compile
with the new constants set (1x, scaled, each item's off half). PC build and the Switch A/B build (app/out/switch-ab:
1.0.0's options with SSASR_NO_AB off, release shaders, no PGO / LTO) link.

The console (2026-11-30 23:25-, the A/B test NRO app/out/switch-ab with the 1.0.0 GLSL package and cache first, so
its version 8 pipeline list records the new words, then the new package): GPU 18-23 ms a frame at 1088x612 handheld,
38-48 fps (the game thread's), Seaside Hill (Grand Prix, the Chao Cup's race 1). Single 10 s A/B windows of items that
were no-ops there (the old GLSL) swung by 1.5-5.6 ms, the track's sections being different in each half: the
measurement run takes the batch as one target (A/B 316, every item of 306-315 off at once) with 2 s halves.

The measurement (2026-12-01 00:46-01:38, out/console_runs/b1_m; the new package with a cache made from the recorded
version 8 list merged into the installer's, out/census2; six races of Seaside Hill, A/B 316 with 2 s halves; the GPU
profile summed by half over the whole of each race, gpu_profile.cpp's "GPU profile by A/B half"):

| race | on (ms a frame) | off | off - on |
|---|---|---|---|
| 0 | 19.055 (771 frames) | 19.739 (750) | +0.684 |
| 1 | 18.709 (773) | 18.903 (765) | +0.194 |
| 2 | 18.580 (796) | 19.203 (776) | +0.623 |
| 3 | 17.678 (826) | 18.180 (818) | +0.502 |
| 4 | 18.467 (807) | 18.886 (779) | +0.419 |
| 5 | 18.423 (791) | 18.594 (780) | +0.172 |
| all | 18.476 (4,764) | 18.906 (4,668) | **+0.430** |

Batch 1 saves 0.43 ms of GPU a frame (2.3 %), lower in all six races: kept (on, as committed). By shader: the 1280x736
full-screen pass 2B45758E20AE9E6D -0.140 ms (its scaled variant 166 -> 102 instructions), the scene's 1A491BCB40E63231
-0.033, A4317B9BB507934E -0.034, the rest small; the memory-fetch vertex shaders' gain is spread over many draws.

### Batch 2: the resolves and the four switches measured here (2026-12-01)

The measurement build's resolve split (sasrt_gpu_diag_resolve_split) and the per-shader profile with the vertex shaders
named (sasrt_gpu_diag_profile_vs), batch 1's race 0 (ms a frame, 1088x612 handheld):

| what | ms |
|---|---|
| the three shadow cascades' depth resolves (1024x1024 into slices 0-2): the draws / the barriers before them | 0.80 / 0.41 |
| the 1280x736 post target's colour resolves (12 a frame) | 0.71 |
| the scene depth's resolve with its words (1280x720) | 0.58 |
| the shadow casters: VS 7D7A2B8B (234 draws a frame, 31-70 instructions), PS 7F47D40E (298), VS 3A167F7B (95) | 0.73 / 0.33 / 0.25 |
| SMAA edges / weights / blend | 1.11 / 0.63 / 0.29 |
| UI depth upscale / UI upscale / present | 0.58 / 0.32 / 0.6-0.9 |

What the shaders' own code still holds (uam's IR of the live variants): the scene's heaviest pixel shader
(1A491BCB40E63231, 3.4 ms a frame over 25 draws) is 316 instructions, 34 GPRs, 13 shadow taps into the cascades'
2D array; ~25 of them per-pixel uniform arithmetic (the texel step from the scaled size: a reciprocal the GPU computes,
which a CPU-side fold would not reproduce bit for bit), the rest the game's own lighting. The shadow casters' vertex
shaders are 31-70 instructions: their ~3 us a draw is the GPU's per-draw cost, not shader work.

Not taken:
- The cascades straight into the layers (A/B 304): the shadow pass's pipelines enable stencil (RB_DEPTHCONTROL
  0x708767 / 0x708766 in the console's list: function ALWAYS, REPLACE on a depth pass, reference 0, masks 0xFF) and only
  the depth is cleared between cascades (clear flags 0x10), so a cascade drawn into a fresh image keeps the same picture
  only while the target's stencil is provably all zero (a stencil clear to 0 seen, every write 0): possible, but with a
  layered depth image aliased per layer (compression across the layer offsets unchecked) it is a session of its own.
- SMAA's edge lumas through gathers: three gathers per 2x2 corner for the colour's channels, more than the five point
  samples.
- A blended full-screen layer (ps 1D0F8E93C2DCF810, 10 draws a frame covering 1280x720, 0.22 ms) takes its alpha from
  the vertex colour: skipping it while that alpha is 0 needs the vertex data read per draw and a proof that the shader
  passes the alpha through; left.

| A/B | switch | what | default |
|---|---|---|---|
| 317 | ssasr_resolve_dirty_rect | a colour resolve copies only the rect its target's draws changed since the same resolve into the same destination | on (with 318: -0.38 ms) |
| 318 | ssasr_scanout_rows_handover | the frame's last resolve (the UI target's first 720 of 736 rows into the front buffer) left in the target's image and scanned out from its first rows; the next frame's UI upscale gives the image to the front buffer | on (with 317: -0.38 ms) |
| 102 | sasrt_gpu_tiled_cache | Maxwell's tiled caching (measured on in the run's toml) | off (no gain) |
| 104 | sasrt_gpu_lazy_depth_resolve | compressed depth decompressed right before a read (measured on) | off (no gain) |
| 151 | vivapinata_shader_noearly | Renut's early alpha test skipped (measured on) | off (+0.08 ms alone) |
| 137 | sasrt_gpu_export_list_topology | memexport point lists drawn as triangle lists (measured on) | off (no gain) |

Diagnostic: ssasr_diag_ui_depth_rect (the union of the rects the draws after the composite test or write the UI depth
in, a frame), for a partial UI depth upscale.

The UI depth diagnostic (batch 2's race 0, 385 frames): 56 draws a frame test or write the UI depth after the composite,
their viewports and scissors covering 97.8 % of it (full-screen viewports), no depth clear after the composite: a
partial fill (A/B 319, ssasr_ui_depth_partial: each draw's rect filled on first use; built and checked on the PC, off)
would fill all of it at the first draw. Left off.

The measurement (2026-12-01 01:55-02:53, out/console_runs/b2_m2; batch 1's package and cache; seven races, race 0 left
out: it compiles the 976 = 0 variants): the six targets in turn with 2 s halves. Two summaries, the windows paired in
time (tools/ab_gpu_sum.py: each target's off half against the on half beside it; ms a frame, on - off, negative =
faster with the item) and the whole run by target (gpu_profile.cpp's per-target lines: a target's off frames against
all the on frames; off - on, positive = faster with the item):

| target | paired (median of ~75 windows) | whole run |
|---|---|---|
| 318 (did nothing: the control) | +0.59 (+0.17) | -0.58 |
| 151 noearly | -0.77 (-0.65) | +1.23 |
| 317 dirty rect | -0.29 (-0.01) | +0.27 |
| 104 lazy depth | -0.25 (+0.02) | -0.58 |
| 102 tiled cache | +0.20 (+0.50) | -0.39 |
| 137 export topology | +0.26 (+0.46) | +0.51 |

The control's own swing (0.6 ms either way) is as large as most items': with six targets each one's off half is a
sixth of the run, at its own places on the track. Only 151 is past it both ways; 102 and 137 read slower or nothing
(left off), 104 nothing (left off). 151 and 317 / 318 measured again alone.

318 did nothing in batch 2: the game has two front buffers (BACF0084 and BACF00C4, one resolved into while the other
is shown), and the hand-over matched only the texture the last present showed. Now any of the last four.

Measured alone (2026-12-01 03:02-03:50; one target, 2 s halves, three races each, the GPU profile by half over each
race; out/console_runs/b3_151, b3_327):

| A/B | races (off - on, ms a frame) | all | paired windows (on - off) |
|---|---|---|---|
| 151 noearly | +0.40, +0.02, -0.19 | +0.08 (2,395 / 2,365 frames) | -0.06 (median +0.15) |
| 327 = 317 + 318 | +0.20, +0.36, +0.59 | **+0.38** (2,363 / 2,333 frames) | -0.37 (median -0.05) |

Kept on: 317 and 318, 0.38 ms of GPU a frame together, lower in all three races; the 1280x736 target's resolve draws
0.647 -> 0.460 ms (the front buffer's 1280x720 copy, 318's, ~0.19 ms; 317's partial copies 0.4 M pixels a race: the post
chain's resolves already copy only the rect drawn). 318's hand-over (the colour hand-over's 10 s line): ~98 resolves left
in the target's image in 10 s, half of them taken by the next frame's UI upscale (no copy), half (the frame's earlier
resolve of the same rows into the other front buffer) drawn later after all, 0 lost. 151, 102, 104, 137 stay off
(docs/off-by-default.md has the numbers).

Also in this batch: the UI depth diagnostic (above) and 319, both off; the 318 row hand-over diagnostic (the first 8
qualifying resolves logged, "row hand-over (diagnostic)").

### The shadow cascades into an array's layers (A/B 304): what the console says (2026-12-01, diagnostic, off)

ssasr_diag_cascade_layers (render/draw.cpp; plume::Deko3DLayerLayoutProbe), one race (out/console_runs/b4_diag):
- The shadow depth target (A3010CF0, 1024x1024 guest, host format 33: D32_FLOAT_S8, 8 bytes a texel) is resolved into
  the stacked texture BACF28C0 (1024x1024x4, host R32_FLOAT) slice 0, 1, 2 in turn every frame: 28,350 resolves, none
  out of turn; only the first 300 with words (the words probe). Each cascade starts with a clear of all its depth
  (28,348 of 28,348 clears), never of its stencil.
- Its draws: 1.75 M of 1.81 M enable stencil, none with a test that can fail (function ALWAYS) and none writing anything
  but 0: the stencil's content never reaches the picture, so a cascade drawn into another image is the same picture.
- The stacked texture was never sampled while a cascade was under way (between the target's clear and its resolve).
- deko3d's layouts (at 1024x1024): a 2D D32_FLOAT_S8 target 8,388,608 bytes, a 4-layer array of it 33,554,432 (both 64
  KB aligned), compressed and not: a layer is a 2D image at layer x 8 MB (aliasable, as Deko3DRowAlias aliases rows).
- Open: the scene's shadow shaders also read layer 3 (1A491BCB40E63231's first fetch: the stacked path at z 0.875 of
  4 layers, floor 3), which no cascade resolve writes; an array in the target's format must hold exactly what that
  slice holds now. And the fall-backs: any other resolve into the texture, its words wanted, the target used another
  way, either one remade.
The design these allow: the stacked texture's host image a D32_FLOAT_S8 array of the target's size; at each whole depth
clear of the target, the target takes (SwapDepthImageLocked) the 2D alias of the layer the next resolve goes to (the
slices come in turn); the resolve is then not drawn, the texture sampled through a depth view of the array. Saves the
three resolve draws (0.80 ms a frame) and, with the decompressions moved to the first sample, most of their barriers
(0.41 ms). Not started here: a session of its own.

### The shadow cascades into an array's layers, built (A/B 304, ssasr_cascade_layers, on; 2026-12-01, the user: "you can do the shadow cascade stuff it's ok if it isn't guranteed bit identicaal")

render/draw.cpp (CascadeLayers: CascadeBeforeClearLocked, CascadeResolveLocked, CascadeLayersSlotLocked and their
fall-backs), plume::Deko3DLayerAlias, render/ui_scale.cpp UiDepthCopyLocked. The stacked destination (the shadow
texture, R32F, 4 slices) gets a D32F_S8 array of its slices with a 2D alias per layer; the shadow target takes the alias
of the next slice at its whole depth clear (SwapDepthImageLocked), its resolve into the slice is not drawn, and the
scene samples the array through a depth view. Layer 3 (never resolved: the scene reads it at z 0.875) is copied once
from the texture's own slice (UiDepthCopyLocked); the rounds are learned (slices in turn, two rounds alike) and anything
else (another resolve into the texture, words wanted, the target used another way, either remade) ends it, the layers
drawn back with ResolveDepth from their aliases. Not bit for bit by construction (the user's go-ahead): the slice holds
the target's depth as drawn, not as resolved through R32F. At 870x870 (another quality setting) deko3d pads each layer
(the array is not 4 x the 2D size): the alias then takes the array's own layer stride, arraySize / layers, when that is
aligned and at least the 2D image's size (the first build said "no alias of layer 0" and relearned for ever there; a
key that failed once is not tried again).

## The Sunshine Tour shader work (2026-12-01; the user: "could we try to improve shader performance in the track sunshine tour please?", "do 1 and 4 pleasae also come up with 3 other exact ones to do with translator overhead and implement them please indepdently")

Sunshine Tour's pixel shaders (the race's console run out/console_runs/sunshine_1, its pipeline list; uam's IR of the
live variants, out/sun): the lighting family (03E35E0C212A212E, 042D7B0D721E758C, 0A1E6E1861869D40, 0D33F00C27F661B6,
3778738DFEC1136B, B4A8DCF5FA1D7A01, BD2C97CA0E053102, FCFB0FBB296964E7: 218-552 instructions, 35-80 GPRs, eight point
lights, a 12-tap shadow through the stacked texture, fog) and the post passes (C9626FD645748341 2.4 ms a frame,
2B45758E20AE9E6D, 106A6E087375931D). What is Renut's translator's and not the game's in their live variants: the
stacked texture's layer arithmetic from its size query, the Xenos clamps' -FLT_MAX made in the shader, the texel steps'
size round trip at a scaled texture's size (12 instructions a fetch constant, a third of them quarter rate: I2F, F2I,
MUFU), the texel step's division (MUFU.RCP), and the game's own uniform-only arithmetic left to every pixel. The rest
(two thirds and more) is the game's lighting; the clamps' two FMNMX at each rcp / rsq are the Xenos' (NaN to -FLT_MAX:
not a no-op for every input).

Five items, each exact, each its own switch, constant and A/B (tools/deko3d_glsl_opt.py, render/draw.cpp
SasrtSpecWordsOf; sasrt_words [34] bits 8-31, [35] bits 1-5 and 16-31, [7] bits 11-26, no change of the list's key):

| A/B | switch | constant | pass | what |
|---|---|---|---|---|
| 330 | ssasr_gpu_stack_layers_spec | 1400 | layers | a stacked texture's layer count (a power of two up to 64, Video::TextureSlotDimsLocked of its slot) as a constant: the layer arithmetic folds (every product and quotient of a power of two exact) |
| 331 | ssasr_gpu_flt_max_neg | 1403 | fltneg | -FLT_MAX read from the shared block (pad_1512[1], every draw), not negated in the shader: a register held across the shader and an instruction |
| 332 | ssasr_gpu_texel_step_size | 1401, 1402, 1404 | scaledsize | a fetch's texel step size at a scaled texture's size made on the CPU (plume::Deko3DTexelStepSize: known only where every reciprocal within 8 ulps of the correctly rounded one gives the same integers) and pushed into the texture size buffer's entry 64 + k |
| 333 | ssasr_gpu_texel_step_rcp | 1401, 1402, 1405 | rcptab | the texel step K / size as K times the GPU's own reciprocal of the size: a table of MUFU.RCP of 1-16384 the console makes at start (rcp_table_cs, backend/video.cpp), pushed into entry 64 + k |
| 334 | ssasr_gpu_preshader | 1406 | preshader | the pixel shader's uniform-only arithmetic that a CPU makes bit for bit (sums, compares, selects, conversions, floors, integer operations; a product only where nothing adds to it; no division, min, max or function) made once a draw (PushPreshaderLocked: the program on the banjo-dk line's pre=, each float operation flushing denormals and giving NaN as 0x7FFFFFFF) into the pixel constant buffer's registers 257-264 |

335: all five at once. ssasr_gpu_sun_verify (off, constant 1407): where an item is on, both its value and the shader's
own are made and the pixel painted magenta if any bit differs: the check on the console.

PC (uam, the live variants with the constants as the host sets them): the lighting family's 1x variants 15-17
instructions fewer (3-5 %), 1-8 GPRs fewer; their scaled variants 48-50 fewer (10-13 %); C9626FD645748341 330 -> 306
(its scaled variant 370 -> 306), 2B45758E20AE9E6D 166 -> 76, 106A6E087375931D 69 -> 37. Each alone on the scaled
lighting variants: layers -7, fltneg -1 (and a GPR), scaledsize -32, rcptab -36 (-3 to -4 GPRs), preshader -4 to -6.

Looked at and not taken: the texture sizes as floats from the size buffer (an I2F becomes a MOV, the same count);
level-zero fetches for single-level textures (no change in the code; exact only without anisotropy); the clamps'
lower half where the operand is never negative (not exact for a NaN operand).

### Measured on the console (2026-12-01)

- A/B 304 (the cascades into the array's layers), Sunshine Tour, one race of 240 s with 2 s halves (out/console_runs/
  b6_304, the A/B NRO with the stride fix): GPU 20.50 ms a frame on, 20.86 off (-0.36 ms): the cascades' resolve draws
  0.72 -> 0.50 ms and their barriers 0.46 -> 0.38 in the halves' profile (each switch of the A/B ends the rounds and
  draws the layers back: 19 times here, so the on half still resolves after each). 1,982 rounds drawn into the array.
  At 870x870 (late in the run) still "no alias of layer 0": the resolves as before there (the same pixels).
- The GPU's reciprocal table (backend/video.cpp, at start): of 1/n for n = 1-16384, 14,233 correctly rounded, the rest
  one ulp away (powers of two all exact): a reciprocal the CPU makes is not the GPU's for 13 % of the sizes, which is why
  pass rcptab takes the GPU's own and pass scaledsize proves its sizes against reciprocals an ulp or more either way.

## The present and the menus' SMAA (2026-12-01; the user: "how much do these two cost UI depth upscale and present cost", "please do this Present", then "Both"; and for 1.0.1: "make SMAA apply to 3d menu elements which it currently doesn")

### What the present costs, and why it cannot be skipped here

The frame reaches the screen as: the UI target A3000270 (1280x736) is resolved into the front buffer (BACF0084 /
BACF00C4 in turn, 1280x720), and the present draws the front buffer into the swapchain image through the game's gamma
ramp (vivapinata_present_lut: present_lut_ps, one fetch of the frame and two of a 256 x 256 table a pixel), then the
overlays. The race's profile (out/console_runs/b7_present, Shibuya): 0.50 ms for that scan-out (0.54 before the
uncompressed swapchain), the overlays and the rest too small to list. The game's ramp is not the identity (entry 64 is
193, entry 128 is 462 of 1023), so the scan-out cannot be dropped by drawing the UI into the display image; the user
chose both: a cheaper exact scan-out for this game, and the direct path for games whose ramp is the identity.

### The swapchain without hardware compression (ssasr_present_uncompressed, on)

plume::Deko3DOptions::swapchainCompression: the swapchain's images made without DkImageFlags_HwCompression. The display
engine reads them plain, so a compressed image is decompressed at every present; the scan-out writes every pixel of a
game frame, which compresses no better. Same pixels; the scan-out 0.54 -> 0.50 ms on the console.

### The scan-out by the compute engine (ssasr_present_compute, off: exact but slower; A/B 337)

backend/present.cpp ComputeScanOutLocked and shaders/host/present_lut_cs.hlsl: where RecordScanOut would draw the frame
through the gamma table (the same plan: PlanScanOut, a frame loaded at one to one filling the output), a compute pass
writes the swapchain image instead: the table's 256 words (red | green << 8 | blue << 16, made with the table texture in
UploadGammaLutLocked) loaded once a group into shared memory, each thread 16 pixels of a 64 x 64 block, one texture
fetch a pixel. The same bytes: the table's 8-bit values stored as k / 255 into the 8-bit image give k back.

- The swapchain images are RGBA8 with DkImageFlags_UsageLoadStore (Deko3DOptions::swapchainLoadStore); deko3d takes a
  render target's format from its image, so the present and overlay pipelines are unchanged.
- Storage images in plume's deko3d back end: Deko3DSetStorageImage writes a load / store descriptor of the image at a
  slot of the bindless table (one slot a swapchain image, written again after each swapchain build) and
  Deko3DBindComputeImage binds that slot as the shader's image binding; tools/deko3d_glsl.py gives storage images image
  bindings 0, 1, ... in (set, binding) order. On the command stage's proxy the bind is a recorded op
  (record::BindComputeImage, kD3BindComputeImage): the first two console runs cast the proxy to plume's list and the
  bind wrote into the recorder (a guest out-of-memory crash, then a command buffer crash, both at the first scan-out).
- Barriers: the frame read after a primitives barrier (deko3d's fragment barrier does not order compute jobs), the
  overlays after another (deko3d's primitives barrier completes compute jobs).
- ssasr_present_compute_check (off): every 10 s the swapchain image read back, the pixel shader's scan-out of the same
  plan drawn into a target of its own and read back, the two compared byte for byte when the slot's frame has run (a
  "[ssasr] compute scan-out check" line).
- On the console (2026-12-01, Shibuya): the check found the same bytes every time (out/console_runs/b10_check, 14 of 14
  checks), but A/B 337 (b10_337, 2 s halves, 767 / 759 frames) put the scan-out's own profile line at 0.558 ms on
  against 0.513 off: 0.045 ms slower. A 1280x720 read and write is near the memory's bandwidth either way (7.4 MB in
  0.5 ms); the table's fetches hit the texture cache and were never what the pixel shader waited for, and the storage
  stores cost more than the raster's. Off by default; the code stays (correct, and plume's storage images are new).

### SMAA in the menus (banjo_renut_smaa_also_after_ps, for 1.0.1)

SMAA runs right after the frame's final composite (banjo_renut_smaa_after_ps = 2B45758E20AE9E6D, the race's), before the
HUD. The menus composite their 3D scene (the racer select's car, the menu backgrounds) with D6F2FBF7B8B8BD8C, the same
shader with other constants (the only other variant of it in the 6,748: a diff of the corpus), so no menu frame had
SMAA ("SMAA ... 0 frames" through the menus of every log). The composite list also decides which frames are gameplay
(render/surfaces.cpp: the internal resolution and the HUD's upscale follow it), so the menu shader is listed apart:
banjo_renut_smaa_also_after_ps (SmaaOnlyCompositePs), whose draws SMAA alone follows (once a frame, before the menu's 2D
art and text, which stay sharp). SSASR sets it in the built-in defaults and every shipped toml.
On the console (out/console_runs/b10_check): "SMAA ... 574 frames" in the first menu window (0 in every earlier log),
the racer select's car visibly smoothed (smaa_menu_car.png there: before above, after below), the menu's text as sharp
as before. In a race nothing changes (the race's composite as before).

### The direct path for identity ramps (not done here)

For a game whose ramp is the identity, the copy could go: the front buffer's resolve written into the acquired
swapchain image (the texture taking that image, as the hand-overs take a target's), the present then only the overlays
(deko3d's dkSwapchainSetCrop would let a 1280x736 swapchain show 720 lines). SSASR's ramp is not the identity, so it
could only be tried here with the ramp forced off; left for a port whose ramp is the identity, or the base.

## The 1.0.1 shader cache: the 25-track rebuild, the PC compile and the docked variants (2026-12-01; the user: "delete the old console shader cache and race on each track once to regenerate it", "build the prediction")

- The rebuild: the old cache and the test runs' pipeline list renamed out of use (then deleted at the user's word, with
  tools/switch_remote.py's new rm: one file of the port's folder at the size given), and one race on each of the 25
  courses (queue_all25.sh: the player's ssasr.toml with the log on, Sonic, 360 s, handheld). The pipeline list then held
  51,862 pipelines, 47,542 stage variants (out/console_1.0.1/pipeline_list_regen.bin, copied off before any test race).
- But the card's cache had only 6,632 variants: the console compiles a miss in the background (about 1.9 s each) and
  draws with the shader's generic variant meanwhile, so 4.5 hours of races compiled a seventh of what they asked for. Every
  console check of the new items until then ran on generic variants: the check races' 3D was black (the check's own
  variants never compiled) and their zero magenta proved nothing.
- The PC compiles the list instead (tools/deko3d_variant_cache.py, 15 threads, from the GLSL of the card's package:
  tools/deko3d_package_extract.py, as the key is the FNV-1a of the exact variant text): 12,373 in 5 minutes for
  Sunshine Tour, the rest of the list with the census's and A/B 335's off halves (scratchpad cache_with_halves.py) after
  it; the new records appended onto the card's deko3d_shaders.bin (switch_remote append).
- Docked: the first internal height of a session takes scale code 4 (render/surfaces.cpp CodeForHeightLocked) in either
  mode, and the texel step words are known at every guest size 1-2048 at both 612 and 837 lines: a console booted docked
  asks for the handheld list's variants. A dock or undock mid-session gives the other height code 6: deko3d_variant_cache.py
  --code-copy 4:6 adds each pipeline with a fetch at code 4 at code 6 too (constants 1350-1355; 20,149 pipelines, 66,552
  variants in all). The installer's make_release.py passes it (--variant-arg). Checked on the console with the test
  builds' ssasr_diag_mode_flip_s (the mode taken as the other one after N seconds; compiled out of the release):
  out/console_runs/flip101_c3, 2,910 pipelines at code 6 after the switch; every one with a handheld twin (1,297) was
  predicted (100 %). The other 1,613 had no twin in any handheld run: the race's AI opponents (other characters'
  shaders) and their draw states, the list's coverage of racers other than Sonic, not the mode's.

### The cascades in layers broke the races' picture: off (2026-12-01 evening; the user: "visuals are very broken", a video in the Album)

Every race since the first build with ssasr_cascade_layers (07:00, b5_304) drew no 3D: the HUD over the last intro card,
its texts smeared ("LET'S RACE!", "2ND LAP"), the item icons repeated: the composite never reached the UI target. The
overnight builds before it (b1-b4, Ocean Ruin) drew whole races; the same course with b6 (prof_c19) did not. With the
switch off on b11 (out/console_runs/nocasc_c3) Sunshine Tour is whole again. So the cascades' A/B (-0.36 ms) measured a
broken frame, and so did the day's Sunshine Tour checks and A/Bs (their black scenes were taken for shader compiles).
ssasr_cascade_layers is off in the code and in the built-in settings; why it breaks the frame is not looked into yet.

## Release 1.0.1 (2026-12-01; the user: "delete the old console shader cache and race on each track once to regenerate it + train new PGO+LTO then we can bump up version by 0.0.1 and release new version publically")

- Version 1.0.1 (NACP, README). In it since 1.0.0: shader-cost batches 1 and 2 (A/B 306-319), the Sunshine Tour shader
  items (330-334, 336; the console's bitwise GPU check passed on Sunshine Tour, out/console_runs/chk2_c3), the
  swapchain without hardware compression, SMAA in the menus (banjo_renut_smaa_also_after_ps = D6F2FBF7B8B8BD8C), the
  installer's docked variants (--code-copy 4:6). Off: the cascades into the array's layers (they broke the picture),
  the compute scan-out (slower).
- PGO: the instrumented NRO (app/out/switch-pgo-gen, the 87 options of app/out/switch) trained on five races of 180 s,
  five racers on five courses (Whale Lagoon, Icicle Valley, Roulette Road, Sunshine Tour, Outer Forest; the player's
  ssasr.toml with ssasr_cascade_layers = false, the instrumented build being older than that default), each closed
  from HOME: five streams merged (tools/pgo_merge.py --all --gen-build) into pgo-inplace/ (504 .gcda; 1.0.0's moved to
  out/pgo-inplace_100). The use folder built clean: no coverage-mismatch or missing-profile line. NRO 55,780,933 bytes,
  md5 35f1ba7a81bf887612de2284de250246.
- Console, Sunshine Tour, the final NRO with the player's settings (log on): the picture whole, 42-55 fps (mostly ~52)
  over six 10 s windows, against ~36 for the A/B build without PGO/LTO in the same race.
- The pipeline list for the installer: out/console_1.0.1/pipeline_list_release.bin (the 25 courses' rebuild races and
  the five training races): 56,911 pipelines, 50,263 variants; with --code-copy 4:6, 70,007 in variants.txt.

## The variant predictor: the whole game's shader variants from a short play (2026-12-02; the user: "the ultimate goal is to have tools that can generate all the variants a game needs based on a small subset of the game i.e. running the game for 10 mins look at this project I guess https://github.com/BlueHeisenberg/SCSKiller", "I want the predictor to compile the shaders offline because the switch's cpu is doo doo", "let's see how any shaders we can predict from only racing ocean view", "try and get to 95% + let's see the size diff between 90% and 95% and 99%")

SCSKiller (read, not copied: GPL-3.0) plans a PC game's pipelines from the shaders the game ships plus a short recording,
and per-stage driver caches need each stage's unit once, not every vertex x pixel pairing. Both ideas fit here: every
shader of the game is known (out/renut_shader_dump, the shader table, the GLSL), and the DKSH cache's unit is the stage
variant (a shader and the defines its stage gets).

What the lists show (the 1.0.1 regen races, out/console_1.0.1/pipeline_list_regen.bin, cut into its races by each
race's "of N listed" count at the drive's start: scratchpad dev/regen_bounds.txt):
- every record comes with a bare twin (the key before the draw's spec words: the flags, 901 and 929); all 2,937 full
  records of the regen list have theirs;
- about 92 % of a course's new stage variants are on pixel shaders no earlier race drew, not new constants on known
  ones: the work is guessing an unseen shader's draws;
- a pixel stage's constants are the shader's texture fetch mask (shader table) and the draw: 926 is the fetch mask in
  every record (every texture plain in this game), 1401 its low 16 bits, the conversion words 0x8000 / 0x80, the scale
  nibbles code 0 except slot 12's 3D word (code 4: a target at the internal resolution) in the races; what varies is
  the render state (903 alpha function: 8 or 7; the depth writes, so 909), the 1x / scaled context (bit 31 of 926),
  and the vertex shader paired (905 / 906);
- the game's packages (Resource/packfile.xpac entries: 121 with shaders, 3,253 shaders in two or more) do not tell which
  shaders are drawn: excluding a "loaded" package's undrawn shaders lost 292 drawn ones for 505 removed.

tools/deko3d_variant_predict.py (the model in its header): each sample record split into the draw's state and its
fetch slots' words; an unseen pixel shader gets the states of its 10 nearest drawn shaders (float constant registers
read, fetch mask), each from the nearest that has it, moved onto its own fetch mask (slots it does not sample emptied,
slots the template lacked filled with the slot's most common words in that context), plus the sample's 8 most common
states at a low score; a vertex shader that writes every input the pixel shader reads and none as zero (906 is in no
record); every vertex shader paired with the pixel input sets it can feed (905), most common first, its words its own or
its nearest drawn vertex shader's; every record with its bare twin. Each line has a score (0-1); tools/
deko3d_variant_cache.py --predicted FILE [--predicted-min-score S] compiles them with the lists' own on the PC (the
console compiles none), and read_list(..., primary_only=True) reads a list without the A/B halves.

Measured with menus + Whale Lagoon (the regen list's first 727 records, about 10 minutes) against everything recorded
(out/console_1.0.1/pipeline_list_release.bin: Sonic on the 25 courses, five other racers on five, the dock switch;
stage variants as the console compiles them, the default configuration's; 15.2 KB a variant on the card):

| whole game covered | predicted stage variants | card |
|---|---|---|
| 12.1 % (the sample alone) | 0 | 0 |
| 90 % | 33,489 | ~497 MB |
| 95 % | 43,563 | ~647 MB |
| 97 % | 46,529 | ~691 MB |
| 98.9 % (every prediction) | 70,633 | ~1.05 GB |

The user's test, one course only: Sonic on Ocean Ruin (carousel 19; "Ocean View" is not a course here), one 360 s race
from boot with the 1.0.1 NRO and the player's ssasr.toml plus renut_pipeline_list = "pipeline_list_or.bin" (the card's
shipped list untouched; the toml put back after, md5 checked), out/console_runs/or_only_c19g (picture whole, no crash
report). Its list: 1,240 records (127 of the regen's 129 new course-19 records are in it: the same configuration; 6 new
to every earlier run). Against everything recorded plus this race (5,685 stage variants):

| whole game covered | predicted stage variants (shipped configuration) | everything the PC compiles (race + predicted) | card |
|---|---|---|---|
| 18.0 % (the race alone) | 0 | 5,973 | ~89 MB |
| 90 % | 28,213 (score >= 0.159) | 33,904 | ~503 MB |
| 95 % | 33,772 (score >= 0.091) | 39,744 | ~590 MB |
| 97 % | 41,408 (score >= 0.055) | 46,913 | ~696 MB |
| 99 % | 66,516 (score >= 0.0063) | 72,246 | ~1.07 GB |
| 99.2 % (every prediction) | 82,989 | | |

("Everything the PC compiles": deko3d_variant_cache.py --dry-run --no-census-halves, the predicted pipelines without the
A/B halves' variants (the shipped configuration's only), the race's list with them.) 1.0.1's installer, from 30 races,
has 70,007 variants. So one race and the predictor give 95 % of the known game in about 57 % of the recorded set's size,
and 99 % at about its size.

Caveats: "the whole game" is what has been recorded (Sonic on every course, five racers on five, the dock switch):
other racers' all-star moves, DLC racers and modes no run played are in neither number. The model's choices (10 neighbours, the
context rule, 8 global states, 24 pairings) were made with the menus + Whale Lagoon sample against the same recorded
set, so the Ocean Ruin numbers are a new sample, not a new truth; the thresholds are read off Ocean Ruin's own curve. Console launches:
another port's tile can be leftmost on HOME now (pgr3-nx, rr6-nx), so scratchpad console_tour_label.sh presses A only
when the selected tile's label matches SSASR's (or_run/label_check.py, the label slid along the row).

### The installer's coverage levels (2026-12-02; the user: "can we put the 95% batch on the installer", "I guess installer we will give option for 95% coverage or 99% coverage", "how big with compression is the 99% one")

The predictions for the installer come from all the recorded races (out/console_1.0.1/pipeline_list_release.bin as the
sample: out/console_1.0.1/predicted_release.txt), cut at the Ocean Ruin curve's 95 % and 99 % scores (0.0908 and
0.0063), on top of the recorded list with its docked copies (--code-copy 4:6). ssasr-nx-installer's make_release.py
--predicted FILE --coverage 95:0.0908 --coverage 99:0.0063 writes variants.txt (the first level) and variants_99.txt
(only what 99 % adds); the page offers the levels under its compile tick (manifest build.coverage, 95 % chosen), and
test/full_node.mjs --coverage=NAME --reference writes each level's reference cache.

| level | variants | SD card (13,645 bytes a variant, the 1.0.1 cache's mean) | download (gzip) |
|---|---|---|---|
| 1.0.1 (recorded only) | 70,007 | ~0.89 GB | 1.07 MB |
| 95 % | 94,170 | ~1.20 GB | 1.47 MB |
| 99 % | 112,552 | ~1.43 GB | +0.27 MB |

Compressed (not done: the NRO's DKSH cache has no compression; zstd is used only for the GLSL package): the 1.0.1
cache's 78,015 DKSH entries, a 128 KB dictionary trained on 4,000, 6,000 others compressed one by one: zstd 3 4.6x
(3.1x without the dictionary), zstd 9 5.5x, zstd 19 6.3x (3.6x without); decompression 460 MB/s on the PC. So 95 %
would be about 205 MB at zstd 19 (280 MB at zstd 3), 99 % about 245 MB (335 MB). It needs the NRO's cache reader to
decompress an entry when a pipeline is built, the page's compile to compress each entry, and a new NRO release.

## 1.0.2: the compressed shader cache and every internal height 360-1080 (2026-12-02; the user: "Add dictionary-compressed shader caches" "Yes, do it", "can you make the shaders predict support resolutions 360p to 1080p?", "so how many resolutions can we predict?")

The cache, version 2 (banjo_renut_deko3d.cpp LoadCache): "BDKC", version 2, the tag, then u32 size and a zstd
dictionary (tools/deko3d_dksh_dict.py: 128 KB trained on 4,000 of the 1.0.1 cache's variants, out/deko3d_shaders_102.dict),
then the records; a record's data a DKSH or one zstd frame against the dictionary (told by its first word), unpacked
when its pipeline is built (ZSTD_decompress_usingDDict under the cache's lock; the stats line counts them). The
console's own records (a run's compiles) stay raw; version 1 caches read as before. tools/deko3d_variant_cache.py
reads both and writes version 2 with --dksh-dict (--dksh-level, 19). The installer's page compresses each variant in
its uam workers (lib/pool.js setPack, uam_worker.js) and writes version 2 (lib/variants.js writeCache): a page-made
cache of 300 variants read back by the PC tool byte for byte, 6.46x, 9.5 ms a variant in wasm at zstd 19.

Console (out/console_runs/t102_h612, the test NRO app/out/switch-ab with the 1.0.1 cache's 78,015 variants converted:
1,015 MB -> 162 MB): loaded as version 2, 1,417 records unpacked in the race, 18 MB in 197 ms in all, none failed; the
picture whole. Its frame rate (about 28-38 in the race) is the test build's (the regen races' non-PGO build ran the same
course at about 25-40).

The heights (render/surfaces.cpp CodeForHeightLocked): 720 lines take code 0 (1x), 1080 lines code 2 (3/2, not an exact
code: no scale nibble), every other height code 4 or 6, whose variants do not depend on the height but for the texel
step words (1401 / 1402): known at every height for the targets' sizes (RenderScale::Size of 1280x720 and its halvings)
but at 480, 640 and 641 lines, and for some odd guest sizes at 38 heights (576 the only multiple of 9). So
tools/deko3d_variant_cache.py --res-copies adds each pipeline as 720 lines draw it (scaled nibbles code 0, and bit 31 of
926 for every draw whose fetches are then all code 0: at 720 lines every target is 1x) and as 1080 lines draw it
(scaled nibbles left out); --res-odd-heights also the scaled fetches' texel step bits cleared. Console, Ocean Ruin with
the predicted installer set (99 %): 612 lines 1,056 of 1,057 stage variants in the set; 720 lines (1280x720) 929 of 929
with --res-copies (132 without; the first form missed 23, draws with only code-0 fetches, fixed); 1080 lines
(1920x1080 in handheld) 975 of 975 (190 without).

--shipped-only: the lists without the A/B halves and configuration alternates the release NRO never asks for (the races
above asked only for variants of that set). The installer's levels with it, --code-copy 4:6, --res-copies and
--res-odd-heights: 95 % 84,295 variants (about 176 MB compressed), 99 % 111,672 (about 233 MB); 1.0.1 had 70,007 (0.89
GB raw).

### Release 1.0.2 (2026-12-02)
- PGO: the instrumented NRO (app/out/switch-pgo-gen with the version 2 reader) trained on five races of 180 s, five
  racers on five courses as 1.0.1 (the player's ssasr.toml, the card's cache the version 2 one: the 1.0.1 variants
  compressed), each closed from HOME, no crash report; five streams merged (tools/pgo_merge.py --all --gen-build) into
  pgo-inplace/ (504 .gcda; 1.0.1's in out/pgo-inplace_101). The use folder built clean (932 compiles): no
  coverage-mismatch or missing-profile line. NRO 55,903,813 bytes, md5 a6a01d9054c54390d9c1c72e1710da9a
  (out/release_1.0.2).
- Console check (out/console_runs/final102_page99c_c3): the final NRO with the installer page's own files from
  test/full_node.mjs at 99 % (deko3d_glsl.bin and the version 2 deko3d_shaders.bin, 105,437 variants, 211 MB), the
  player's settings with the log: Sunshine Tour 58-60 fps over the whole session (1.0.1's final: about 52), 3,075
  records unpacked (50 MB in 247 ms), 29 compiles, no draw waited, no crash. Pitfalls: (1) the page's cache with the
  card's native GLSL package compiled 451 variants (the keys are the FNV of the page's GLSL, whose translator differs
  for 2,202 shaders): the cache and the package go together, as an install writes them; (2) DRIVE_TAP=B with a drive
  longer than the race kept tapping (the game's A) after the finish, through the results into the shop's music page
  (no purchase screen in the last shot; the game saved two seconds after the drive): keep tapped drives shorter than a
  race (the training's 180 s).
- The console's HOME took no sys-botbase press for an hour after the training (its "+ Options" box highlighted; no
  button, detachController or touchCancel cleared it); the user's own press cleared the highlight and a later one the
  input.
