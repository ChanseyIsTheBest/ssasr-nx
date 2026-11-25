# ssasr-nx (2026-11-25; from katamari-nx's): the Switch package for the user's console (the request's step 8):
#   builds/<date>_<time>_<name>/
#     COPY_TO_SD_switch_ssasr-nx/      ssasr-nx.nro; ssasr.toml (dist's renut.toml: the shipped settings with the logs;
#                                      the only toml the NRO reads); configs/ (renut.toml, renut_play.toml, renut_ab.toml
#                                      and the other configs: copy one over ssasr.toml to use it); deko3d_shaders.bin
#                                      (the prebuilt DKSH cache); game_root/ (your extracted disc, with Title Update #2's
#                                      default.xexp beside default.xex); update/ (the update's Resource/patch1.xpac);
#                                      dlc/ (the DLC packages)
#     ssasr-nx.elf                     the unstripped ELF of this NRO (console CPU profiles map to it)
#     source_<commit>.tgz              the source snapshot (git archive of the commit: no game data, no generated code)
#     README.txt, PACKAGE_NOTES.txt
# Nothing of the game's data goes in by default (the NRO holds the recompiled code; the DKSH cache is compiled shader
# code). -GameRoot / -Update / -Dlc copy the user's own extracted files in, for their own SD card: never into git,
# never uploaded.
#   powershell -File tools/package_switch.ps1 -Name rc1 [-Build app\out\switch] [-Notes <file>] [-Cache <dksh cache>]
#       [-GameRoot "D:\sonic & sega all star racing\game"] [-Update "D:\sonic & sega all star racing\update"]
#       [-Dlc "D:\sonic & sega all star racing\Sonic___SEGA_Allstars_Racing"]
param([string]$Name = "package", [string]$Build = "app\out\switch", [string]$Notes = "", [string]$GameRoot = "",
      [string]$Update = "", [string]$Dlc = "", [string]$Cache = "out\dksh1\deko3d_shaders.bin")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
# ssasr-nx (2026-11-26): run through the D:\ssasr-nx junction, the package went to D:\builds (the junction's parent):
# the junction's target is the port's real folder, whose parent holds builds\.
$rootItem = Get-Item -LiteralPath $root
if ($rootItem.LinkType -eq "Junction" -or $rootItem.LinkType -eq "SymbolicLink") { $root = @($rootItem.Target)[0] }
$free = (Get-PSDrive D).Free / 1GB
if ($free -lt 2) { throw ("D: has {0:N1} GB free: not packaging (the request: stop and say so)" -f $free) }
$b = Join-Path $root $Build
$nro = Join-Path $b "renut.nro"
$elf = Join-Path $b "renut"
if (-not (Test-Path $nro)) { throw "no NRO at $nro" }
$stamp = Get-Date -Format "yyyy-MM-dd_HHmm"
$out = Join-Path (Split-Path -Parent $root) "builds\${stamp}_$Name"
$sd = Join-Path $out "COPY_TO_SD_switch_ssasr-nx"
New-Item -ItemType Directory -Force $sd, (Join-Path $sd "configs"), (Join-Path $sd "game_root"), (Join-Path $sd "update"),
    (Join-Path $sd "dlc") | Out-Null
Copy-Item $nro (Join-Path $sd "ssasr-nx.nro")
$dist = Join-Path $root "dist\switch\ssasr-nx"
# The one toml the NRO reads (src/renut_app.h): ssasr.toml with the built-in settings (KATAMARI_BUILTIN_CONFIG, the
# base's option name), renut.toml without them.
$builtin = Select-String -Path (Join-Path $b "CMakeCache.txt") -Pattern "^KATAMARI_BUILTIN_CONFIG:BOOL=ON" -Quiet
Copy-Item (Join-Path $dist "renut.toml") (Join-Path $sd $(if ($builtin) { "ssasr.toml" } else { "renut.toml" }))
Copy-Item (Join-Path $dist "renut.toml"), (Join-Path $dist "renut_play.toml"), (Join-Path $dist "renut_ab.toml") (Join-Path $sd "configs")
Copy-Item (Join-Path $dist "configs\*.toml") (Join-Path $sd "configs")
$cachePath = Join-Path $root $Cache
if (Test-Path $cachePath) {
    Copy-Item $cachePath (Join-Path $sd "deko3d_shaders.bin")
    # ssasr-nx (2026-11-26): the cache's index beside it (tools/deko3d_cache_index.py, as the console writes it), so the
    # first start reads the index instead of walking the whole cache on the SD card; made here when the cache has none.
    $idx = "$cachePath.idx"
    if (-not (Test-Path $idx) -or (Get-Item $idx).LastWriteTime -lt (Get-Item $cachePath).LastWriteTime) {
        & python (Join-Path $root "tools\deko3d_cache_index.py") $cachePath
        if ($LASTEXITCODE -ne 0) { throw "deko3d_cache_index.py failed for $cachePath" }
    }
    Copy-Item $idx (Join-Path $sd "deko3d_shaders.bin.idx")
} else { Write-Warning "no DKSH cache at $cachePath" }
function Copy-UserFiles([string]$From, [string]$To, [string]$Placeholder, [string]$Text) {
    if ($From) {
        $need = ((Get-ChildItem $From -Recurse -File | Measure-Object -Sum Length).Sum + 1GB) / 1GB
        if ((Get-PSDrive D).Free / 1GB -lt $need) { throw ("D: has too little space for {0} ({1:N1} GB needed)" -f $From, $need) }
        & robocopy $From $To /E /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "robocopy of $From failed ($LASTEXITCODE)" }
    } else {
        Set-Content -Path (Join-Path $To $Placeholder) -Encoding ascii -Value $Text
    }
}
Copy-UserFiles $GameRoot (Join-Path $sd "game_root") "PUT_YOUR_GAME_FILES_HERE.txt" `
    "Extract your own Sonic & SEGA All-Stars Racing disc here (default.xex, Resource/ and the rest), and put Title Update #2's default.xexp beside default.xex (README.txt)."
Copy-UserFiles $Update (Join-Path $sd "update") "PUT_THE_UPDATE_HERE.txt" `
    "Title Update #2's data: Resource/patch1.xpac goes here (update/Resource/patch1.xpac). Its default.xexp goes beside default.xex in game_root (README.txt)."
Copy-UserFiles $Dlc (Join-Path $sd "dlc") "PUT_THE_DLC_PACKAGES_HERE.txt" `
    "Optional: the game's DLC packages (Xbox 360 LIVE files: the Metal Sonic pack, the pre-order pack, the unlock pack) here."
if (Test-Path $elf) { Copy-Item $elf (Join-Path $out "ssasr-nx.elf") }
Copy-Item (Join-Path $root "dist\switch\README.txt") $out
if ($Notes) { Copy-Item $Notes (Join-Path $out "PACKAGE_NOTES.txt") }
Push-Location $root
try {
    $sha = (& git rev-parse --short=12 HEAD).Trim()
    & git archive --format=tar.gz -o (Join-Path $out "source_$sha.tgz") HEAD
} finally { Pop-Location }
$md5 = (Get-FileHash -Algorithm MD5 (Join-Path $sd "ssasr-nx.nro")).Hash.ToLower()
Write-Output "package: $out"
Write-Output ("NRO {0:N1} MB, md5 {1}; commit {2}" -f ((Get-Item (Join-Path $sd "ssasr-nx.nro")).Length / 1MB), $md5, $sha)
Get-ChildItem -Recurse $out | Where-Object { -not $_.PSIsContainer } | Select-Object FullName, Length | Format-Table -AutoSize
