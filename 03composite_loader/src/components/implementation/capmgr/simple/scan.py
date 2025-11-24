#!/usr/bin/env python3
import argparse
import re
import subprocess
from collections import defaultdict

HDR_SEC = re.compile(r'^\s*\[\s*(\d+)\]\s+(\S+)')
HDR_SYM = re.compile(r'^\s*(\d+):\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*(.*)')
HDR_RELOC_SEC = re.compile(r"^Relocation section\s+'(\.rela?\.([^\']+))'")
RELOC_LINE = re.compile(r'^\s*([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+(\S+)\s+([0-9a-fA-F]+)\s+(.*)$')

DANGEROUS = ("R_X86_64_64", "R_X86_64_32", "R_X86_64_PC32")

def run(cmd):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)

def build_section_map(obj):
    txt = run(["readelf", "-SW", obj])
    secname = {}
    for line in txt.splitlines():
        m = HDR_SEC.match(line)
        if m:
            idx, name = m.groups()
            secname[int(idx)] = name
    return secname

def build_symbol_maps(obj):
    """
    Returns:
      sym_ndx_to_secidx: {sym_index -> section_index or string like 'ABS'/'UND'}
      sym_ndx_to_name:   {sym_index -> symbol_name}
    """
    txt = run(["readelf", "-sW", obj])
    sym_to_sec = {}
    sym_to_name = {}
    for line in txt.splitlines():
        m = HDR_SYM.match(line)
        if not m:
            continue
        num, value, size, stype, bind, vis, ndx, name = m.groups()
        num_i = int(num)
        # ndx can be a number, or ABS/UND/COM/...
        try:
            ndx_i = int(ndx)
        except ValueError:
            ndx_i = ndx  # keep string for non-numeric
        sym_to_sec[num_i] = ndx_i
        sym_to_name[num_i] = name
    return sym_to_sec, sym_to_name

def scan_text_relocs(obj, secname, sym_to_sec, sym_to_name):
    txt = run(["readelf", "-rW", obj])

    in_text_relocs = False
    current_reloc_section = None
    hits = []
    counts_by_type = defaultdict(int)

    for line in txt.splitlines():
        msec = HDR_RELOC_SEC.match(line)
        if msec:
            current_reloc_section_full, shortname = msec.groups()
            # Only consider relocations *in .text* (either .rela.text or .rel.text)
            in_text_relocs = shortname.strip() == "text"
            current_reloc_section = current_reloc_section_full
            continue

        if not in_text_relocs:
            continue

        mrel = RELOC_LINE.match(line)
        if not mrel:
            continue

        off_hex, info_hex, rtype, sval_hex, tail = mrel.groups()

        # Filter for the "dangerous" types
        if rtype not in DANGEROUS:
            continue

        # Symbol index is the upper 32 bits of Info
        info_val = int(info_hex, 16)
        symidx = (info_val >> 32) & 0xffffffff

        # Map symbol index -> section index -> section name
        ndx = sym_to_sec.get(symidx, None)
        sec = None
        if isinstance(ndx, int):
            sec = secname.get(ndx, f"<sec#{ndx}>")
        else:
            sec = ndx  # e.g., ABS/UND

        # Only flag if target symbol lives in .data or .bss
        if sec in (".data", ".bss"):
            symname = sym_to_name.get(symidx, "<noname>")
            off = int(off_hex, 16)
            hits.append({
                "offset": off,
                "type": rtype,
                "symidx": symidx,
                "symname": symname,
                "symsec": sec,
                "relsec": current_reloc_section,
                "line": line.strip(),
            })
            counts_by_type[rtype] += 1

    return hits, counts_by_type

def main():
    ap = argparse.ArgumentParser(description="Find .text relocations that target .data/.bss in an object")
    ap.add_argument("object", help="Path to .o or partially-linked .o (e.g., capmgr.simple.linked_libs_ifs.o)")
    args = ap.parse_args()

    try:
        secname = build_section_map(args.object)
        sym_to_sec, sym_to_name = build_symbol_maps(args.object)
        hits, counts = scan_text_relocs(args.object, secname, sym_to_sec, sym_to_name)

    except subprocess.CalledProcessError as e:
        print(e.output)
        raise SystemExit(1)

    if not hits:
        print("No suspicious relocations found: no R_X86_64_{64,32,PC32} in .rela/.rel.text targeting .data/.bss.")
        return

    print("Suspicious relocations in .text that target .data/.bss:\n")
    for h in hits:
        print(f"  offset=0x{h['offset']:x}  type={h['type']:<14}  target_sec={h['symsec']:<5}  "
              f"symbol={h['symname']} (idx={h['symidx']})  [{h['relsec']}]")
    print("\nSummary by type:")
    for t, c in sorted(counts.items()):
        print(f"  {t:<14} : {c}")
    print(f"\nTotal suspicious: {len(hits)}")

if __name__ == "__main__":
    main()

