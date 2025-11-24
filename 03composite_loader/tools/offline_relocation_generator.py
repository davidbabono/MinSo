#!/usr/bin/env python3
# gen_initargs.py
#
# CLI (called from Rust):
#   gen_initargs.py <component1> <component2> ...
#
#
# Output C API (single global functions for all components):
#   int set_base_addr(const char *name, unsigned long base_addr);
#   int set_host_base(const char *name, void *host_base);
#   int patch(const char *name);         // patch first match
#   int patch_all(const char *name);     // patch all matches
#
from elftools.elf.elffile import ELFFile
from elftools.elf.constants import P_FLAGS
import sys, os
from collections import deque

# ------------------ CONFIG ------------------
LIB_ROOT = "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/src/components/lib" 

# ------------------ Reloc types ------------------
R_X86_64_64        = 1
R_X86_64_COPY      = 5
R_X86_64_GLOB_DAT  = 6
R_X86_64_JUMP_SLOT = 7
R_X86_64_RELATIVE  = 8
R_X86_64_IRELATIVE = 37
TLS_TYPES = {16, 17, 18, 36}  # DTPMOD64, DTPOFF64, TPOFF64, TLSDESC

def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)

# ------------------ ELF object wrapper ------------------
class Obj:
    def __init__(self, path, obj_id):
        self.path = os.path.realpath(path)
        self.id   = obj_id
        self.f    = open(self.path, 'rb')  # keep open
        self.elf  = ELFFile(self.f)
        self.soname = self._get_soname()
        self.dynsym, self.strtab = self._get_dynsym()
        self.sym_by_name = self._build_sym_index()   # name -> (idx, sym)
        self.rela = self._get_rela()                 # [(secname, [relocs])]
        # outputs (per-object)
        self.addr_relocs = []  # (rtype, r_off, prov_id, sym_val, add, weak, is_func)
        self.copy_relocs = []  # (r_off, prov_id, sym_val, size)
        self.ro_start, self.ro_end, self.rw_start, self.rw_end = self._get_ro_rw_windows()

    def _get_ro_rw_windows(self):
        ro_min, ro_max = None, None
        rw_min, rw_max = None, None
        for ph in self.elf.iter_segments():
            if ph['p_type'] != 'PT_LOAD':
                continue
            vstart = int(ph['p_vaddr'])
            vend   = vstart + int(ph['p_memsz'] or 0)
            writable = (ph['p_flags'] & P_FLAGS.PF_W) != 0
            if writable:
                rw_min = vstart if rw_min is None else min(rw_min, vstart)
                rw_max = vend   if rw_max is None else max(rw_max, vend)
            else:
                ro_min = vstart if ro_min is None else min(ro_min, vstart)
                ro_max = vend   if ro_max is None else max(ro_max, vend)
        # Fall back to 0..0 if missing (some odd objects)
        return (ro_min or 0, ro_max or 0, rw_min or 0, rw_max or 0)

    def __del__(self):
        try: self.f.close()
        except Exception: pass

    def _get_soname(self):
        d = self.elf.get_section_by_name('.dynamic')
        if not d:
            # exe/PIE typically has no SONAME; fall back to basename
            return os.path.basename(self.path)
        for tag in d.iter_tags():
            if tag.entry.d_tag == 'DT_SONAME':
                return tag.soname
        return os.path.basename(self.path)

    def _get_dynsym(self):
        dynsym = self.elf.get_section_by_name('.dynsym')
        if not dynsym: return None, None
        strtab = self.elf.get_section(dynsym['sh_link'])
        return dynsym, strtab

    def _build_sym_index(self):
        m = {}
        if not self.dynsym: return m
        for i, s in enumerate(self.dynsym.iter_symbols()):
            if s.name: m[s.name] = (i, s)
        return m

    def _get_rela(self):
        out = []
        for sec in self.elf.iter_sections():
            if sec.header['sh_type'] == 'SHT_RELA':
                out.append((sec.name, list(sec.iter_relocations())))
        return out

# ------------------ helpers ------------------
def is_defined(sym):
    shndx = sym['st_shndx']
    return not (shndx == 'SHN_UNDEF' or (isinstance(shndx, int) and shndx == 0))

def is_shared_dso(obj):
    try:
        return obj.elf.header['e_type'] == 'ET_DYN'
    except Exception:
        return False

def resolve_provider(global_order, symname, skip_obj=None):
    for o in global_order:
        if skip_obj is not None and o is skip_obj:
            continue
        t = o.sym_by_name.get(symname)
        if not t:
            continue
        _, s = t
        if s['st_other']['visibility'] == 'STV_HIDDEN':
            continue
        if not is_defined(s):
            continue
        return o, s
    return None, None

def _dt_needed(o):
    d = o.elf.get_section_by_name('.dynamic')
    if not d: return []
    out = []
    for tag in d.iter_tags():
        if tag.entry.d_tag == 'DT_NEEDED':
            out.append(tag.needed)
    return out

def _c_ident(s):
    t = ''.join(ch if (ch.isalnum() or ch == '_') else '_' for ch in s)
    if not t or t[0].isdigit():
        t = 'n_' + t
    return t

def soname_from_path(path):
    try:
        with open(path, 'rb') as f:
            elf = ELFFile(f)
            d = elf.get_section_by_name('.dynamic')
            if d:
                for tag in d.iter_tags():
                    if tag.entry.d_tag == 'DT_SONAME':
                        return tag.soname
    except Exception:
        pass
    return os.path.basename(path)

def scan_libroot_soname_map(libroot):
    """Recursively scan libroot and build {SONAME -> realpath} (first hit wins)."""
    if not os.path.isdir(libroot):
        die(f"LIB_ROOT '{libroot}' is not a directory")
    mapping = {}
    for dirpath, _, filenames in os.walk(libroot):
        for fn in filenames:
            if fn.endswith(".so") or ".so." in fn:
                p = os.path.realpath(os.path.join(dirpath, fn))
                s = soname_from_path(p)
                if s not in mapping:
                    mapping[s] = p
    return mapping

# ------------------ passes ------------------
def passA_build_copy_map(objs):
    """Discover all R_COPY within this local group.
       Returns: {name -> (exe_id, dst_offset, size)} and fills per-object copy_relocs.
    """
    copy_map = {}
    global_order = list(objs)
    for caller in objs:
        is_exe_like = (caller.soname == os.path.basename(caller.path))  # heuristic
        for secname, rels in caller.rela:
            for r in rels:
                if r['r_info_type'] != R_X86_64_COPY:
                    continue
                if not is_exe_like:
                    die(f"R_COPY found in non-exe {caller.path} (section {secname})")
                if not caller.dynsym:
                    die(f"{caller.path} has R_COPY but no .dynsym")
                sym  = caller.dynsym.get_symbol(r['r_info_sym'])
                name = sym.name
                prov, defsym = resolve_provider(global_order, name, skip_obj=caller)
                if not prov or not defsym:
                    die(f"R_COPY: no provider for {name} referenced by {caller.path}")
                if defsym['st_info']['type'] != 'STT_OBJECT':
                    die(f"R_COPY: non-object {name} from {prov.soname}")
                if defsym['st_other']['visibility'] == 'STV_PROTECTED':
                    die(f"R_COPY on STV_PROTECTED data {name} not supported")
                size = int(defsym['st_size'] or 0)
                if size <= 0:
                    die(f"R_COPY: unknown/zero size for {name}")
                dst_off = r['r_offset']      # where exe stores the copy
                src_val = defsym['st_value'] # offset within provider DSO
                caller.copy_relocs.append((dst_off, prov.id, src_val, size))
                copy_map[name] = (caller.id, dst_off, size)
    return copy_map

def passB_collect_addr_writes(objs, copy_map):
    """Populate per-object addr_relocs for address-like relocations."""
    global_order = list(objs)
    for caller in objs:
        for secname, rels in caller.rela:
            for r in rels:
                rtype = r['r_info_type']
                off   = r['r_offset']
                add   = r['r_addend']

                if rtype == R_X86_64_RELATIVE:
                    caller.addr_relocs.append((rtype, off, caller.id, 0, add, 0, 0))
                    continue

                if rtype == R_X86_64_COPY:
                    continue

                if rtype in TLS_TYPES or rtype == R_X86_64_IRELATIVE:
                    continue

                if rtype not in (R_X86_64_GLOB_DAT, R_X86_64_JUMP_SLOT, R_X86_64_64):
                    die(f"Unsupported reloc {rtype} in {caller.path} ({secname})")

                if not caller.dynsym:
                    die(f"{caller.path} has dynamic reloc but no .dynsym")
                sym   = caller.dynsym.get_symbol(r['r_info_sym'])
                name  = sym.name
                stype = sym['st_info']['type']
                weak  = (sym['st_info']['bind'] == 'STB_WEAK')

                # If symbol was COPY-relocated by the exe in this component’s group,
                # force all users to point at the exe’s copy (objects only).
                if (name in copy_map) and (stype != 'STT_FUNC'):
                    exe_id, dst_off, _ = copy_map[name]
                    caller.addr_relocs.append((rtype, off, exe_id, dst_off, add, 1 if weak else 0, 0))
                    continue

                prov, defsym = resolve_provider(global_order, name)
                if not prov or not defsym:
                    if weak:
                        caller.addr_relocs.append((rtype, off, -1, 0, add, 1, stype == 'STT_FUNC'))
                        continue
                    die(f"Undefined strong symbol {name} for {caller.path} ({rtype})")

                st_value = defsym['st_value']
                caller.addr_relocs.append((rtype, off, prov.id, st_value, add, 1 if weak else 0, stype == 'STT_FUNC'))

# ------------------ component build ------------------
def build_component_group(component_path, soname_map):
    """Construct Obj list for a component: [component, its DT_NEEDED libs (recursive)] with local IDs."""
    comp_obj = Obj(component_path, 0)
    # BFS over DT_NEEDED SONAMEs
    seen = set()
    order_sonames = []
    q = deque(_dt_needed(comp_obj))
    while q:
        son = q.popleft()
        if son in seen: continue
        seen.add(son)
        order_sonames.append(son)
        prov = soname_map.get(son)
        if prov:
            lib_obj_tmp = Obj(prov, -1)  # temp to read its needs
            for nxt in _dt_needed(lib_obj_tmp):
                if nxt not in seen:
                    q.append(nxt)
            del lib_obj_tmp

    # Open component + each library with stable local IDs
    objs = [comp_obj]
    idx = 1
    for son in order_sonames:
        p = soname_map.get(son)
        if not p:
            die(f"Component '{component_path}': provider for '{son}' not found under LIB_ROOT")
        objs.append(Obj(p, idx))
        idx += 1
    return objs

def process_component(component_path, soname_map):
    """Run passes for a component; return (comp_tag, comp_print_name, objs)."""
    objs = build_component_group(component_path, soname_map)
    copy_map = passA_build_copy_map(objs)
    passB_collect_addr_writes(objs, copy_map)
    comp_print_name = objs[0].soname
    comp_tag = _c_ident(os.path.basename(component_path))
    return comp_tag, comp_print_name, objs

# ------------------ C emission ------------------
def emit_prelude(num_components):
    print("// auto-generated by gen_initargs.py")
    print("#include <stdint.h>")
    print("#include <stddef.h>")
    print("#include <string.h>")
    print("#include <llprint.h>")
    print("")
    print("#define R_X86_64_64        1")
    print("#define R_X86_64_COPY      5")
    print("#define R_X86_64_GLOB_DAT  6")
    print("#define R_X86_64_JUMP_SLOT 7")
    print("#define R_X86_64_RELATIVE  8")
    print("")
    print("typedef struct {")
    print("  uint32_t obj_id;")
    print("  uint32_t type;")
    print("  uint64_t r_offset;")
    print("  int32_t  provider_id;")
    print("  uint64_t sym_value;")
    print("  int64_t  addend;")
    print("  uint32_t flags;   // bit0=WEAK, bit1=IS_FUNC")
    print("} AddrReloc;")
    print("")
    print("typedef struct {")
    print("  uint32_t obj_id;")
    print("  uint64_t r_offset;")
    print("  int32_t  provider_id;")
    print("  uint64_t sym_value;")
    print("  uint32_t size;")
    print("} CopyReloc;")
    print("")
    print("typedef struct {")
    print("  const char*   name;")
    print("  unsigned long base_addr;   /* child VA base */")
    print("  unsigned char *host_base;  /* host pointer for writes */")
    print("  unsigned char *host_ro_base;  /* host pointer for writes */")
    print("  unsigned char *host_rw_base;  /* host pointer for writes */")
    print(" uint64_t ro_vstart, ro_vend; /* [ro_vstart, ro_vend) in child VA */") 
    print(" uint64_t rw_vstart, rw_vend; /* [rw_vstart, rw_vend) in child VA */")
    print("} ObjInfo;")
    print("")
    print("typedef struct {")
    print("  const AddrReloc* addr;")
    print("  uint32_t         addr_count;")
    print("  const CopyReloc* copy;")
    print("  uint32_t         copy_count;")
    print("} RelocPlan;")
    print("")
    print("static inline int va_in_ro(const ObjInfo *o, uint64_t off)")
    print("{ return (off >= o->ro_vstart) && (off < o->ro_vend); }")
    print("")
    print("static inline int va_in_rw(const ObjInfo *o, uint64_t off)")
    print("{ return (off >= o->rw_vstart) && (off < o->rw_vend); }")
    print("")
    print("static inline unsigned char *va_to_host(const ObjInfo *o, uint64_t off)")
    print("{")
    print("  /* If the whole image is contiguously mapped starting at VA=0, this is fine: */")
    print("  if (o->host_base) return o->host_base + off;")
    print("  /* Otherwise translate by segment: host_<seg>_base + (off - <seg>_vstart). */")
    print("  if (va_in_ro(o, off)) {")
    print("    if (!o->host_ro_base) return NULL;")
    print("    return o->host_ro_base + (off - o->ro_vstart);")
    print("  }")
    print("  if (va_in_rw(o, off)) {")
    print("    if (!o->host_rw_base) return NULL;")
    print("    return o->host_rw_base + (off - o->rw_vstart);")
    print("  }")
    print("  return NULL;")
    print("}")
    print("")
    print("/* Patch the object named `obj_name` within a specific bundle */")
    print("static int patch_with(const char *obj_name, ObjInfo *objs, uint32_t nobj, const RelocPlan *plans)")
    print("{")
    print("  uint32_t idx = (uint32_t)-1;")
    print("  for (uint32_t i = 0; i < nobj; i++) if (strcmp(objs[i].name, obj_name) == 0) { idx = i; break; }")
    print("  if (idx == (uint32_t)-1) { printc(\"[reloc] patch('%s'): object not found\\n\", obj_name); return 1; }")
    print("  if (objs[idx].base_addr == 0) { printc(\"[reloc] patch('%s'): base not set (idx=%u)\\n\", obj_name, idx); return 1; }")
    print("  const RelocPlan *plan = &plans[idx];")
    print("  printc(\"[reloc] patch '%s' (idx=%u) base=0x%lx host=%p ro=%p rw=%p: copy=%u addr=%u\\n\",")
    print("         obj_name, idx, (unsigned long)objs[idx].base_addr, objs[idx].host_base, objs[idx].host_ro_base, objs[idx].host_rw_base, plan->copy_count, plan->addr_count);")
    print("  /* COPY */")
    print("  for (uint32_t k = 0; k < plan->copy_count; k++) {")
    print("    const CopyReloc *cr = &plan->copy[k];")
    print("    if (cr->obj_id != idx) { printc(\"[reloc] COPY mismatch: cr->obj_id=%u idx=%u\\n\", cr->obj_id, idx); return 4; }")
    print("    if (cr->provider_id < 0) { printc(\"[reloc] COPY provider < 0 (idx=%u)\\n\", idx); return 2; }")
    print("    uint32_t pid = (uint32_t)cr->provider_id;")
    print("    if (pid >= nobj) { printc(\"[reloc] COPY provider invalid pid=%u\\n\", pid); return 1; }")
    print("    unsigned char *dst = va_to_host(&objs[idx], cr->r_offset);")
    print("    if (!dst) { printc(\"[reloc] COPY dst VA %#lx not in '%s' RO/RW\\n\", (unsigned long)cr->r_offset, objs[idx].name); return 9; }")
    print("    if (va_in_ro(&objs[idx], cr->r_offset) && !objs[idx].host_base) {")
    print("      printc(\"[reloc] COPY would write RO at off=%#lx in '%s'\\n\", (unsigned long)cr->r_offset, objs[idx].name);")
    print("      return 9;")
    print("    }")
    print("    unsigned char *src = va_to_host(&objs[pid], cr->sym_value);")
    print("    if (!src) { printc(\"[reloc] COPY src VA %#lx not in provider '%s' RO/RW\\n\", (unsigned long)cr->sym_value, objs[pid].name); return 10; }")
    print("    printc(\"[reloc] COPY dst=%p <= src=%p (size=%u)\\n\", dst, src, cr->size);")
    print("    memcpy(dst, src, cr->size);")
    print("  }")
    print("  /* ADDR */")
    print("  for (uint32_t k = 0; k < plan->addr_count; k++) {")
    print("    const AddrReloc *ar = &plan->addr[k];")
    print("    if (ar->obj_id != idx) { printc(\"[reloc] ADDR mismatch: ar->obj_id=%u idx=%u\\n\", ar->obj_id, idx); return 5; }")
    print("    unsigned char *slot_p = va_to_host(&objs[idx], ar->r_offset);")
    print("    if (!slot_p) { printc(\"[reloc] ADDR slot VA %#lx not in '%s' RO/RW\\n\", (unsigned long)ar->r_offset, objs[idx].name); return 7; }")
    print("    if (va_in_ro(&objs[idx], ar->r_offset) && !objs[idx].host_base) {")
    print("      printc(\"[reloc] ADDR would write RO at off=%#lx in '%s'\\n\", (unsigned long)ar->r_offset, objs[idx].name);")
    print("      return 8;")
    print("    }")
    print("    uint64_t *slot = (uint64_t *)slot_p;")
    print("    uint64_t val = 0;")
    print("    switch (ar->type) {")
    print("      case R_X86_64_RELATIVE:")
    print("        val = objs[idx].base_addr + (uint64_t)ar->addend;")
    print("        printc(\"[reloc] RELATIVE slot=%p <= 0x%lx (child_base=0x%lx add=%ld)\\n\",")
    print("               slot, (unsigned long)val, (unsigned long)objs[idx].base_addr, (long)ar->addend);")
    print("        break;")
    print("      case R_X86_64_GLOB_DAT:")
    print("      case R_X86_64_JUMP_SLOT:")
    print("      case R_X86_64_64: {")
    print("        if ((int32_t)ar->provider_id >= 0) {")
    print("          uint32_t pid = (uint32_t)ar->provider_id;")
    print("          if (pid >= nobj || objs[pid].base_addr == 0) {")
    print("            printc(\"[reloc] ADDR provider invalid: pid=%u base=0x%lx\\n\",")
    print("                   pid, (pid<nobj)?(unsigned long)objs[pid].base_addr:0UL);")
    print("            return 3;")
    print("          }")
    print("          val = objs[pid].base_addr + ar->sym_value + (uint64_t)ar->addend;")
    print("          printc(\"[reloc] ADDR slot=%p <= 0x%lx (pid=%u sym=0x%lx add=%ld)\\n\",")
    print("                 slot, (unsigned long)val, pid, (unsigned long)ar->sym_value, (long)ar->addend);")
    print("        } else {")
    print("          if (ar->type == R_X86_64_64) val = (uint64_t)ar->addend;")
    print("          printc(\"[reloc] ADDR weak/undef slot=%p <= 0x%lx (type=%u add=%ld)\\n\",")
    print("                 slot, (unsigned long)val, ar->type, (long)ar->addend);")
    print("        }")
    print("        break;")
    print("      }")
    print("      default:")
    print("        printc(\"[reloc] ADDR unsupported type %u at slot=%p\\n\", ar->type, slot);")
    print("        return 6;")
    print("    }")
    print("    *slot = val;")
    print("  }")
    print("  return 0;")
    print("}")
    print(f"\n/* Number of components: {num_components} */\n")

def emit_component(tag, print_name, objs):
    # Precompute per-object slice metadata while emitting flats
    per_obj_addr_start = [0] * len(objs)
    per_obj_addr_count = [0] * len(objs)
    per_obj_copy_start = [0] * len(objs)
    per_obj_copy_count = [0] * len(objs)

    print(f"/* ===== Component: {print_name} ({tag}) ===== */")
    # Objects
    print(f"static ObjInfo g_objects_{tag}[{len(objs)}] = {{")
    for o in objs:
        print(
            f'  [{o.id}] = {{ .name = "{o.soname}", .base_addr = 0, '
            f'.host_ro_base = NULL, .host_rw_base = NULL, '
            f'.ro_vstart = 0x{o.ro_start:x}, .ro_vend = 0x{o.ro_end:x}, '
            f'.rw_vstart = 0x{o.rw_start:x}, .rw_vend = 0x{o.rw_end:x} }},'
        )
    print("};")
    print(f"static const uint32_t g_num_objects_{tag} = {len(objs)};\n")

    # addr_relocs
    total_addr = sum(len(o.addr_relocs) for o in objs)
    size_addr = total_addr if total_addr > 0 else 1
    print(f"static const AddrReloc addr_relocs_{tag}[{size_addr}] = {{")
    cursor = 0
    if total_addr == 0:
        print("  {0},")
    else:
        for o in objs:
            per_obj_addr_start[o.id] = cursor
            for (rtype, off, prov_id, sym_val, add, weak, is_func) in o.addr_relocs:
                flags = (1 if weak else 0) | ((1 if is_func else 0) << 1)
                print(f"  {{ .obj_id={o.id}, .type={rtype}, .r_offset=0x{off:x}, "
                      f".provider_id={prov_id}, .sym_value=0x{sym_val:x}, .addend={add}, .flags={flags} }},")
                cursor += 1
            per_obj_addr_count[o.id] = cursor - per_obj_addr_start[o.id]
    print("};\n")

    # copy_relocs
    total_copy = sum(len(o.copy_relocs) for o in objs)
    size_copy = total_copy if total_copy > 0 else 1
    print(f"static const CopyReloc copy_relocs_{tag}[{size_copy}] = {{")
    cursor = 0
    if total_copy == 0:
        print("  {0},")
    else:
        for o in objs:
            per_obj_copy_start[o.id] = cursor
            for (off, prov_id, sym_val, size) in o.copy_relocs:
                print(f"  {{ .obj_id={o.id}, .r_offset=0x{off:x}, .provider_id={prov_id}, "
                      f".sym_value=0x{sym_val:x}, .size={size} }},")
                cursor += 1
            per_obj_copy_count[o.id] = cursor - per_obj_copy_start[o.id]
    print("};\n")

    # per-object plan table
    print(f"static const RelocPlan g_reloc_plan_{tag}[{len(objs)}] = {{")
    for o in objs:
        ai = per_obj_addr_start[o.id]
        ac = per_obj_addr_count[o.id]
        ci = per_obj_copy_start[o.id]
        cc = per_obj_copy_count[o.id]
        addr_ptr = f"&addr_relocs_{tag}[{ai}]" if ac > 0 else "NULL"
        copy_ptr = f"&copy_relocs_{tag}[{ci}]" if cc > 0 else "NULL"
        print(f"  [{o.id}] = {{ .addr = {addr_ptr}, .addr_count = {ac}, .copy = {copy_ptr}, .copy_count = {cc} }},")
    print("};\n")

    print(f"/* ===== end component {print_name} ===== */\n")

def emit_global_registry(bundles):
    # bundles: [(tag, print_name, objs), ...]
    print("/* ---- Global bundle registry (single API across all components) ---- */")
    print("typedef struct {")
    print("  const char *tag;")
    print("  ObjInfo *objs;")
    print("  const RelocPlan *plans;")
    print("  uint32_t nobj;")
    print("} Bundle;")
    print("")
    print(f"Bundle g_bundles[{len(bundles)}] = {{")
    for tag, print_name, objs in bundles:
        print(f' {{ .tag = "{print_name}", .objs = g_objects_{tag}, .plans = g_reloc_plan_{tag}, .nobj = g_num_objects_{tag} }},')
    print("};")
    print(f"const uint32_t g_num_bundles = {len(bundles)};\n")


    # --- helpers: locate bundle and object within bundle ---
    print("/* Find a bundle by component (root) name. */")
    print("static int find_bundle(const char *component, uint32_t *b_idx_out)")
    print("{")
    print("  for (uint32_t b = 0; b < g_num_bundles; b++) {")
    print("    if (strcmp(g_bundles[b].tag, component) == 0) {")
    print("      if (b_idx_out) *b_idx_out = b;")
    print("      return 0;")
    print("    }")
    print("  }")
    print("  return -1;")
    print("}\n")

    print("/* Find object inside bundle by SONAME/basename; if so_name==NULL, pick index 0 (component root). */")
    print("static int find_object_in_bundle_nullable(uint32_t b, const char *so_name, uint32_t *o_idx_out)")
    print("{")
    print("  if (so_name == NULL) {")
    print("    if (o_idx_out) *o_idx_out = 0;")
    print("    return 0;")
    print("  }")
    print("  for (uint32_t i = 0; i < g_bundles[b].nobj; i++) {")
    print("    if (strcmp(g_bundles[b].objs[i].name, so_name) == 0) {")
    print("      if (o_idx_out) *o_idx_out = i;")
    print("      return 0;")
    print("    }")
    print("  }")
    print("  return -1;")
    print("}\n")

    # --- component-scoped setters with nullable so_name ---
    print("int set_base_addr(const char *component, const char *so_name, unsigned long base_addr)")
    print("{")
    print("  uint32_t b, i;")
    print("  if (find_bundle(component, &b) != 0) {")
    print('    printc("[reloc] set_base_addr: unknown component \'%s\'\\n", component);')
    print("    return -1;")
    print("  }")
    print("  if (find_object_in_bundle_nullable(b, so_name, &i) != 0) {")
    print('    printc("[reloc][%s] set_base_addr: unknown object \'%s\'\\n", g_bundles[b].tag, so_name ? so_name : "(root)");')
    print("    return -1;")
    print("  }")
    print("  g_bundles[b].objs[i].base_addr = base_addr;")
    print('  printc("[reloc][%s] set_base_addr(\'%s\') = 0x%lx (idx=%u)\\n",')
    print("         g_bundles[b].tag, so_name ? so_name : g_bundles[b].objs[0].name, (unsigned long)base_addr, i);")
    print("  return 0;")
    print("}\n")

    print("int set_host_base_addr(const char *component, const char *so_name, void *host_base)")
    print("{")
    print("  uint32_t b, i;")
    print("  if (find_bundle(component, &b) != 0) {")
    print('    printc("[reloc] set_host_base_addr: unknown component \'%s\'\\n", component);')
    print("    return -1;")
    print("  }")
    print("  if (find_object_in_bundle_nullable(b, so_name, &i) != 0) {")
    print('    printc("[reloc][%s] set_host_base_addr: unknown object \'%s\'\\n", g_bundles[b].tag, so_name ? so_name : "(root)");')
    print("    return -1;")
    print("  }")
    print("  g_bundles[b].objs[i].host_base = (unsigned char*)host_base;")
    print('  printc("[reloc][%s] set_host_base_addr(\'%s\') = %p (idx=%u)\\n",')
    print("         g_bundles[b].tag, so_name ? so_name : g_bundles[b].objs[0].name, host_base, i);")
    print("  return 0;")
    print("}\n")

    print("int set_host_ro_base_addr(const char *component, const char *so_name , void *host_ro_base)")
    print("{")
    print("  uint32_t b, i;")
    print("  if (find_bundle(component, &b) != 0) {")
    print('    printc("[reloc] set_host_ro_base_addr: unknown component \'%s\'\\n", component);')
    print("    return -1;")
    print("  }")
    print("  if (find_object_in_bundle_nullable(b, so_name, &i) != 0) {")
    print('    printc("[reloc][%s] set_host_ro_base_addr: unknown object \'%s\'\\n", g_bundles[b].tag, so_name ? so_name : "(root)");')
    print("    return -1;")
    print("  }")
    print("  g_bundles[b].objs[i].host_ro_base = (unsigned char*)host_ro_base;")
    print('  printc("[reloc][%s] set_host_ro_base_addr(\'%s\') = %p (idx=%u)\\n",')
    print("         g_bundles[b].tag, so_name ? so_name : g_bundles[b].objs[0].name, host_ro_base, i);")
    print("  return 0;")
    print("}\n")

    print("int set_host_rw_base_addr(const char *component, const char *so_name , void *host_rw_base)")
    print("{")
    print("  uint32_t b, i;")
    print("  if (find_bundle(component, &b) != 0) {")
    print('    printc("[reloc] set_host_rw_base_addr: unknown component \'%s\'\\n", component);')
    print("    return -1;")
    print("  }")
    print("  if (find_object_in_bundle_nullable(b, so_name, &i) != 0) {")
    print('    printc("[reloc][%s] set_host_rw_base_addr: unknown object \'%s\'\\n", g_bundles[b].tag, so_name ? so_name : "(root)");')
    print("    return -1;")
    print("  }")
    print("  g_bundles[b].objs[i].host_rw_base = (unsigned char*)host_rw_base;")
    print('  printc("[reloc][%s] set_host_rw_base_addr(\'%s\') = %p (idx=%u)\\n",')
    print("         g_bundles[b].tag, so_name ? so_name : g_bundles[b].objs[0].name, host_rw_base, i);")
    print("  return 0;")
    print("}\n")

    # --- patch the entire component: libs first (1..n-1), then component root (0) ---
    print("int patch_component(const char *component)")
    print("{")
    print("  uint32_t b;")
    print("  if (find_bundle(component, &b) != 0) {")
    print('    printc("[reloc] patch_component: unknown component \'%s\'\\n", component);')
    print("    return -1;")
    print("  }")
    print("  int rc = 0;")
    print("  /* Patch DSOs (indices 1..n-1) first */")
    print("  for (uint32_t i = 0; i < g_bundles[b].nobj; i++) {")
    print("    const char *name = g_bundles[b].objs[i].name;")
    print("    int r = patch_with(name, g_bundles[b].objs, g_bundles[b].nobj, g_bundles[b].plans);")
    print("    if (r) rc = r;")
    print("  }")
    print("  return rc;")
    print("}\n")

def emit_so_ro_registry(all_lib_sonames):
    print("/* ---- Global shared-library RO registry ---- */")
    print("typedef struct {")
    print("  const char    *name;     // SONAME")
    print("  char *ro_mem;   // loader-provided pointer to RO segment")
    print("} SOMem;")
    print("")
    n = len(all_lib_sonames)
    print(f"SOMem g_so_ro_mem[{n}] = {{")
    for i, name in enumerate(all_lib_sonames):
        print(f'  [{i}] = {{ .name = "{name}", .ro_mem = NULL }},')
    print("};")
    print(f"const uint32_t g_num_somem = {n};\n")
    print("int set_so_ro_mem(const char *name, void *mem)")
    print("{")
    print("  for (uint32_t i = 0; i < g_num_somem; i++) {")
    print("    if (strcmp(g_so_ro_mem[i].name, name) == 0) {")
    print("      g_so_ro_mem[i].ro_mem = (char*)mem;")
    print('      printc("[somem] set_ro_mem(\'%s\') = %p (idx=%u)\\n", name, mem, i);')
    print("      return 0;")
    print("    }")
    print("  }")
    print('  printc("[somem] set_ro_mem failed: unknown so \'%s\'\\n", name);')
    print("  return -1;")
    print("}\n")
    print("char *get_so_ro_mem(const char *name)")
    print("{")
    print("  for (uint32_t i = 0; i < g_num_somem; i++)")
    print("    if (strcmp(g_so_ro_mem[i].name, name) == 0) return g_so_ro_mem[i].ro_mem;")
    print("  return NULL;")
    print("}\n")

def parse_cli(argv):
    if len(argv) < 2:
        die("Usage: gen_initargs.py <component1> <component2> ... > symbol_reloc.c")
    components = argv[1:]
    return components

def main():
    components = parse_cli(sys.argv)
    soname_map = scan_libroot_soname_map(LIB_ROOT)

    bundles = []  # [(tag, print_name, objs)]

    all_lib_sonames = []
    seen_libs = set()
    
    for comp in components:
        if not os.path.isfile(comp):
            die(f"component '{comp}' not found")
        tag, print_name, objs = process_component(comp, soname_map)
        bundles.append((tag, print_name, objs))

        for o in objs[1:]:
            if is_shared_dso(o) and o.soname not in seen_libs:
                seen_libs.add(o.soname)
                all_lib_sonames.append(o.soname)

    emit_prelude(len(bundles))
    emit_so_ro_registry(all_lib_sonames)
    for tag, print_name, objs in bundles:
        emit_component(tag, print_name, objs)
    emit_global_registry(bundles)

if __name__ == "__main__":
    main()
