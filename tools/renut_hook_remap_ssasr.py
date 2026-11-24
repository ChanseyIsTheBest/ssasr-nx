#!/usr/bin/env python3
"""ssasr-nx (2026-11-25, from ilomilo-nx's tools/renut_hook_remap_ilomilo.py): Renut's Direct3D hooks (the base's:
Beautiful Katamari's addresses, XDK 2.0.5632) moved to Sonic & SEGA All-Stars Racing's (XDK 2.0.9328, Title Update #2).

No Renut port is at XDK 9328, so each hook line is placed by up to three routes (tools/d3d_propagate.py's pairs):
  A  the base's Katamari address -> ssasr (out/renut_map/katamari_to_ssasr.json);
  B  the line's katamari-nx note `N&B sub_X` (N&B's title update 3, XDK 2.0.7978) -> ssasr (nb_to_ssasr.json);
  C  by name: banjo-nx-ult's own hook line for the same D3D function name (its N&B address) -> ssasr;
  D  ilomilo-nx's hook line for the same Katamari address (its `ilomilo-nx: was sub_K` note: ilomilo's address at
     XDK 2.0.20209, whose device is this game's size) -> ssasr (ilomilo_to_ssasr.json).
A line is placed when the routes it has agree (one route alone is placed too, marked "one route"); routes that
disagree leave it unplaced for a look by hand. MANUAL (each with its evidence) wins over all.

For every BANJO_RENUT_HOOK* / BANJO_RENUT_UNHOOKED_* line in app/src/renut_engine/gpu:
  - placed: the macro's sub_<Katamari> becomes sub_<ssasr>; an UNHOOKED_ form stays unhooked unless --rehook names it;
    the line gains `ssasr-nx: was sub_K; <routes>`;
  - not placed: a HOOKED line becomes the UNHOOKED_ form (compiled, registered nowhere) at its old address, noted.
Idempotent: a line with an `ssasr-nx:` note is skipped.

  python -I tools/renut_hook_remap_ssasr.py [--apply] [--rehook NAME,...]
Writes out/renut_map/hook_remap_report.txt.
"""
import argparse
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu')
NB_DIR = 'D:/Banjo kazooie port/banjo-nx-ult'
NB_CODE = (0x821B0000, 0x82D5C4C8)
HOOK = re.compile(r'\b(BANJO_RENUT_(?:UNHOOKED_)?HOOK(?:_RAW)?(?:_SHARED)?)\(\s*sub_([0-9A-Fa-f]{8})\s*(?:,\s*([A-Za-z0-9_<>:, ]+?))?\)')
NOTE = re.compile(r'N&B sub_([0-9A-Fa-f]{8})')
NAME = re.compile(r';\s*//\s*([A-Za-z_][A-Za-z0-9_]*)')

# Placed by hand (keyed by the base's Katamari address): (ssasr address, evidence). Filled as the checks find them.
MANUAL = {
    # 2026-11-25, read by hand (tools/fn_info.py, tools/ppc_dis.py):
    '824DB7B0': ('821376D0', 'D3DVertexBuffer_Unlock: Katamari sub_824DB7B0 instruction for instruction (lwz r11,24(r3);'
                             ' li r5,0; rlwinm r4,r11,0,0,29; b <UnlockResource 82140120>)'),
    '824D4470': ('82175E38', 'SetVertexShaderConstantB: the bool constants at device word 2528 (addi r11,r11,2528), as'
                             ' Katamari sub_824D4470; its twin 82175E98 is the pixel one (2532)'),
    '824D44D0': ('82175E98', 'SetPixelShaderConstantB: device word 2532 (addi r11,r11,2532), as Katamari sub_824D44D0'),
}


def hook_lines(gpu):
    for dirpath, _, files in os.walk(gpu):
        for fn in sorted(files):
            if fn.endswith(('.cpp', '.h', '.inc')):
                yield os.path.join(dirpath, fn)


def nb_by_name():
    """banjo-nx-ult's hook lines outside #if 0 blocks: D3D name -> N&B address (names hooked twice dropped)."""
    by_name, dup = {}, set()
    for path in hook_lines(os.path.join(NB_DIR, 'app', 'src', 'renut_engine', 'gpu')):
        depth = 0
        for line in open(path, encoding='utf-8', errors='replace'):
            s = line.strip()
            if s.startswith('#if'):
                depth = depth + 1 if (depth or s.startswith('#if 0')) else 0
                continue
            if s.startswith('#endif') and depth:
                depth -= 1
                continue
            if depth or s.startswith('//') or s.startswith('#define'):
                continue
            m = HOOK.search(line)
            c = NAME.search(line)
            if not m or not c or 'UNHOOKED' in m.group(1):
                continue
            addr = int(m.group(2), 16)
            if not NB_CODE[0] <= addr < NB_CODE[1]:
                continue
            nm = c.group(1)
            if nm in by_name and by_name[nm] != m.group(2).upper():
                dup.add(nm)
            by_name[nm] = m.group(2).upper()
    for nm in dup:
        by_name.pop(nm, None)
    return by_name


def ilomilo_by_kat():
    """ilomilo-nx's placed hook lines: the base's Katamari address -> ilomilo's."""
    out = {}
    note = re.compile(r'ilomilo-nx: was sub_([0-9A-Fa-f]{8})')
    for path in hook_lines('D:/ilomilo/ilomilo-nx/app/src/renut_engine/gpu'):
        for line in open(path, encoding='utf-8', errors='replace'):
            m = HOOK.search(line)
            n = note.search(line)
            if m and n and not line.lstrip().startswith('//'):
                out[n.group(1).upper()] = m.group(2).upper()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--rehook', default='')
    a = ap.parse_args()
    mp = os.path.join(ROOT, 'out', 'renut_map')
    k2s = json.load(open(os.path.join(mp, 'katamari_to_ssasr.json')))
    n2s = json.load(open(os.path.join(mp, 'nb_to_ssasr.json')))
    by_name = nb_by_name()
    i2s = json.load(open(os.path.join(mp, 'ilomilo_to_ssasr.json')))
    k2i = ilomilo_by_kat()
    rehook = set(x for x in a.rehook.split(',') if x)
    report, counts = [], {}
    for path in hook_lines(GPU):
        text = open(path, encoding='utf-8', errors='replace', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        lines = text.split(nl)
        changed = False
        for i, line in enumerate(lines):
            m = HOOK.search(line)
            if not m or line.lstrip().startswith('#define') or line.lstrip().startswith('//'):
                continue
            macro, kat, fnname = m.group(1), m.group(2).upper(), (m.group(3) or '').strip()
            rel = os.path.relpath(path, ROOT)
            if 'ssasr-nx:' in line:
                counts['already'] = counts.get('already', 0) + 1
                continue
            n = NOTE.search(line)
            nb = n.group(1).upper() if n else None
            c = NAME.search(line)
            d3dname = c.group(1) if c else ''
            routes = {}
            if kat in k2s:
                e = k2s[kat]
                routes['A'] = (e['ssasr'], f"Katamari {e['how']}" + ('' if e['same_shape'] else f", ratio {e['ratio']}"))
            if nb and nb in n2s:
                e = n2s[nb]
                routes['B'] = (e['ssasr'], f"N&B sub_{nb} {e['how']}" + ('' if e['same_shape'] else f", ratio {e['ratio']}"))
            nbn = by_name.get(d3dname)
            if nbn and nbn in n2s and nbn != nb:
                e = n2s[nbn]
                routes['C'] = (e['ssasr'], f"by name N&B sub_{nbn} {e['how']}" + ('' if e['same_shape'] else f", ratio {e['ratio']}"))
            ilo = k2i.get(kat)
            if ilo and ilo in i2s:
                e = i2s[ilo]
                routes['D'] = (e['ssasr'], f"ilomilo sub_{ilo} {e['how']}" + ('' if e['same_shape'] else f", ratio {e['ratio']}"))
            targets = {v[0] for v in routes.values()}
            target, why = None, ''
            if kat in MANUAL:
                target, why = MANUAL[kat]
                why = 'by hand: ' + why
            elif len(targets) == 1:
                target = targets.pop()
                why = ('routes ' + ''.join(sorted(routes)) if len(routes) > 1 else 'one route ' + ''.join(routes)) + \
                      ': ' + '; '.join(v[1] for _, v in sorted(routes.items()))
            elif len(targets) > 1:
                why = 'routes disagree: ' + '; '.join(f'{k} {v[0]} ({v[1]})' for k, v in sorted(routes.items()))
            else:
                why = 'no route' + (f' (N&B sub_{nb} unpaired)' if nb else ' (no N&B note)')
            unhooked = 'UNHOOKED' in macro
            name = fnname.split(',')[0].strip() if fnname else ''
            if target:
                kind = 'placed-unhooked' if unhooked else 'placed'
                if len(routes) == 1 and kat not in MANUAL:
                    kind += '-1route'
                new_macro = macro
                if unhooked and (name in rehook or kat in rehook or d3dname in rehook):
                    new_macro = macro.replace('UNHOOKED_', '')
                    kind = 'rehooked'
                new = line[:m.start()] + new_macro + '(sub_' + target + line[m.start(2) + 8:m.end()] + line[m.end():]
                new = new.rstrip() + f'  // ssasr-nx: was sub_{kat}; {why}'
            else:
                kind = 'absent-unhooked' if unhooked else ('disagree' if 'disagree' in why else 'unplaced')
                new = line
                if not unhooked:
                    new_macro = macro.replace('BANJO_RENUT_', 'BANJO_RENUT_UNHOOKED_')
                    new = line[:m.start()] + new_macro + line[m.start() + len(macro):]
                new = new.rstrip() + f'  // ssasr-nx: not placed ({why})'
            counts[kind] = counts.get(kind, 0) + 1
            report.append(f'{kind:22} {rel}:{i + 1} {d3dname or name or "?"} kat={kat} nb={nb} -> {target or "-"}  {why}')
            if a.apply and new != line:
                lines[i] = new
                changed = True
        if a.apply and changed:
            open(path, 'w', encoding='utf-8', newline='').write(nl.join(lines))
    open(os.path.join(mp, 'hook_remap_report.txt'), 'w').write('\n'.join(report) + '\n')
    print(counts)


if __name__ == '__main__':
    main()
