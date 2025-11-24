#!/usr/bin/env python3
from elftools.elf.elffile import ELFFile
import sys, os

R_X86_64_64        = 1
R_X86_64_COPY      = 5
R_X86_64_GLOB_DAT  = 6
R_X86_64_JUMP_SLOT = 7
R_X86_64_RELATIVE  = 8
R_X86_64_IRELATIVE = 37
TLS_TYPES = {16, 17, 18, 36}  # DTPMOD64, DTPOFF64, TPOFF64, TLSDESC

class Obj:
    def __init__(self, path, obj_id):
        self.path = path; self.id = obj_id
        self.f = open(path, 'rb')        # keep it open
        self.elf = ELFFile(self.f)
        self.soname = self._get_soname()
        self.dynsym, self.strtab = self._get_dynsym()
        self.sym_by_name = self._build_sym_index()   # name -> (idx, sym)
        self.rela = self._get_rela()                 # [(secname, [relocs])]
        # outputs
        self.addr_relocs = []  # (rtype, r_off, prov_id, sym_val, add, weak, is_func)
        self.copy_relocs = []  # (r_off, prov_id, sym_val, size)

    def __del__(self):
        self.f.close()
        
    def _get_soname(self):
        d = self.elf.get_section_by_name('.dynamic')
        if not d: return os.path.basename(self.path)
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


def is_defined(sym):
    shndx = sym['st_shndx']
    # pyelftools may return 'SHN_UNDEF' or 0 for undefined
    return not (shndx == 'SHN_UNDEF' or (isinstance(shndx, int) and shndx == 0))
  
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


def passA_build_copy_map(objs):
    """Discover all R_COPY and return name->(exe_id, dst_offset, size). Also fill copy_relocs[]."""
    copy_map = {}
    for caller in objs:
        is_exe_like = (caller.soname == os.path.basename(caller.path))  # crude: no DT_SONAME => exe/PIE
        for secname, rels in caller.rela:
            for r in rels:
                rtype = r['r_info_type']
                if rtype != R_X86_64_COPY: continue
                if not is_exe_like:
                    raise SystemExit(f"R_COPY found in non-exe {caller.path} (section {secname})")
                sym = caller.dynsym.get_symbol(r['r_info_sym'])
                name = sym.name
                prov, defsym = resolve_provider(objs, name, caller)
                if not prov or not defsym:
                    raise SystemExit(f"R_COPY: no provider for {name} referenced by {caller.path}")
                if defsym['st_info']['type'] != 'STT_OBJECT':
                    raise SystemExit(f"R_COPY: non-object {name} from {prov.soname}")
                if defsym['st_other']['visibility'] == 'STV_PROTECTED':
                    raise SystemExit(f"R_COPY on STV_PROTECTED data {name} not supported")
                size = int(defsym['st_size'] or 0)
                if size <= 0:
                    raise SystemExit(f"R_COPY: unknown/zero size for {name}")
                dst_off = r['r_offset']              # where exe stores the copy
                src_val = defsym['st_value']         # offset within provider DSO
                caller.copy_relocs.append((dst_off, prov.id, src_val, size))
                copy_map[name] = (caller.id, dst_off, size)  # used by pass B
    return copy_map

def passB_collect_addr_writes(objs, copy_map):
    global_order = list(objs)
    for caller in objs:
        for secname, rels in caller.rela:
            for r in rels:
                rtype = r['r_info_type']
                off   = r['r_offset']
                add   = r['r_addend']

                # Handle RELATIVE: *(base + off) = base + addend
                if rtype == R_X86_64_RELATIVE:
                    caller.addr_relocs.append(
                        (rtype, off, caller.id, 0, add, 0, 0)
                    )
                    continue

                # R_COPY handled in pass A
                if rtype == R_X86_64_COPY:
                    continue

                # Skip TLS and IRELATIVE for now
                if rtype in TLS_TYPES or rtype == R_X86_64_IRELATIVE:
                    continue

                if rtype not in (R_X86_64_GLOB_DAT, R_X86_64_JUMP_SLOT, R_X86_64_64):
                    raise SystemExit(f"Unsupported reloc {rtype} in {caller.path} ({secname})")

                sym  = caller.dynsym.get_symbol(r['r_info_sym'])
                name = sym.name
                stype = sym['st_info']['type']
                weak  = (sym['st_info']['bind'] == 'STB_WEAK')

                # If this symbol was COPY-relocated by some exe in this load group,
                # force everyone (including DSOs) to point at the exe's copy.
                if (name in copy_map) and (stype != 'STT_FUNC'):
                    exe_id, dst_off, _ = copy_map[name]
                    caller.addr_relocs.append((rtype, off, exe_id, dst_off, add, 1 if weak else 0, 0))
                    continue

                # Otherwise normal provider resolution
                prov, defsym = resolve_provider(global_order, name)
                if not prov or not defsym:
                    if weak:
                        caller.addr_relocs.append((rtype, off, -1, 0, add, 1, stype == 'STT_FUNC'))
                        continue
                    raise SystemExit(f"Undefined strong symbol {name} for {caller.path} ({rtype})")

                st_value = defsym['st_value']
                caller.addr_relocs.append((rtype, off, prov.id, st_value, add, 1 if weak else 0, stype == 'STT_FUNC'))

def _dt_needed(o):
    d = o.elf.get_section_by_name('.dynamic')
    if not d: return []
    out = []
    for tag in d.iter_tags():
        if tag.entry.d_tag == 'DT_NEEDED':
            out.append(tag.needed)
    return out

def _uniq_preserve(seq):
    seen = set(); out = []
    for x in seq:
        if x not in seen:
            seen.add(x); out.append(x)
    return out

def _c_ident(s):
    t = ''.join(ch if (ch.isalnum() or ch == '_') else '_' for ch in s)
    if not t or t[0].isdigit():
        t = 'n_' + t
    return t

def collect_component_needs(objs):
    """
    Returns:
      comp_libs: [(Obj, [needed_sonames_dedup_preserving_order]), ...]
      all_libs:  [all unique sonames across components, in first-seen order]
    """
    comp_libs = []
    all_libs_accum = []
    for o in objs:
        needs = _uniq_preserve(_dt_needed(o))   # per-component dedup, keep order
        comp_libs.append((o, needs))
        all_libs_accum.extend(needs)
    all_libs = _uniq_preserve(all_libs_accum)   # global dedup, keep first-seen order
    return comp_libs, all_libs


def emit_relocation_c(objs):
    # precompute per-object slice metadata while emitting flats
    per_obj_addr_start = [0] * len(objs)
    per_obj_addr_count = [0] * len(objs)
    per_obj_copy_start = [0] * len(objs)
    per_obj_copy_count = [0] * len(objs)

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
    # --- Simple global RO template registry for DSOs ---
    print("typedef struct {")
    print("  const char    *name;")
    print("  unsigned char *ro_mem;   // llbooter-provided RO bytes")
    print("} SOMem;")
    print("")
    print(f"static SOMem g_so_ro_mem[{len(all_libs)}] = {{")
    for i, soname in enumerate(all_libs):
        print(f'  [{i}] = {{ .name = "{soname}", .ro_mem = NULL }},')
    print("};")
    print(f"static const uint32_t g_num_somem = {len(all_libs)};")
    print("")
    print("int set_so_ro_mem(const char *name, void *mem)")
    print("{")
    print("  for (uint32_t i = 0; i < g_num_somem; i++) {")
    print("    if (strcmp(g_so_ro_mem[i].name, name) == 0) {")
    print("      g_so_ro_mem[i].ro_mem = (unsigned char*)mem;")
    print('      printc("[somem] set_ro_mem(\'%s\') = %p (idx=%u)\\n", name, mem, i);')
    print("      return 0;")
    print("    }")
    print("  }")
    print('  printc("[somem] set_ro_mem failed: unknown so \'%s\'\\n", name);')
    print("  return -1;")
    print("}")
    print("")
    print("unsigned char *get_so_ro_mem(const char *name)")
    print("{")
    print("  for (uint32_t i = 0; i < g_num_somem; i++)")
    print("    if (strcmp(g_so_ro_mem[i].name, name) == 0) return g_so_ro_mem[i].ro_mem;")
    print("  return NULL;")
    print("}")
    print("")

    # --- Per-component DT_NEEDED lists ---
    print("typedef struct {")
    print("  const char *comp;")
    print("  const char *const *libs;")
    print("  uint32_t nlibs;")
    print("} CompNeeds;")
    print("")
    for o, needs in comp_libs:
        arrname = f"needs_{_c_ident(o.soname)}_{o.id}"
        items = ", ".join(f'\"{n}\"' for n in needs) if needs else ""
        print(f"static const char *{arrname}[] = {{ {items} }};")
    print("")
    print(f"static const CompNeeds g_comp_libs[{len(comp_libs)}] = {{")
    for o, needs in comp_libs:
        arrname = f"needs_{_c_ident(o.soname)}_{o.id}"
        print(f'  {{ .comp = "{o.soname}", .libs = {arrname}, .nlibs = {len(needs)} }},')
    print("};")
    print(f"static const uint32_t g_num_comp_libs = {len(comp_libs)};")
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
    print("  unsigned long base_addr;   /* child VA base (for values) */")
    print("  unsigned char *host_base;  /* llbooter backing pointer for writes */")
    print("} ObjInfo;")
    print("")
    print("typedef struct {")
    print("  const AddrReloc* addr;")
    print("  uint32_t         addr_count;")
    print("  const CopyReloc* copy;")
    print("  uint32_t         copy_count;")
    print("} RelocPlan;")
    print("")
    # object index -> name
    print(f"static ObjInfo g_objects[{len(objs)}] = {{")
    for o in objs:
        print(f'  [{o.id}] = {{ .name = "{o.soname}", .base_addr = 0, .host_base = NULL }},')
    print("};")
    print("")
    # emit flat addr_relocs[] and remember per-object slices
    total_addr = sum(len(o.addr_relocs) for o in objs)
    print(f"static const AddrReloc addr_relocs[{total_addr}] = {{")
    cursor = 0
    for o in objs:
        per_obj_addr_start[o.id] = cursor
        for (rtype, off, prov_id, sym_val, add, weak, is_func) in o.addr_relocs:
            flags = (1 if weak else 0) | ((1 if is_func else 0) << 1)
            print(f"  {{ .obj_id={o.id}, .type={rtype}, .r_offset=0x{off:x}, "
                  f".provider_id={prov_id}, .sym_value=0x{sym_val:x}, .addend={add}, .flags={flags} }},")
            cursor += 1
        per_obj_addr_count[o.id] = cursor - per_obj_addr_start[o.id]
    print("};")
    print("")
    # emit flat copy_relocs[] and remember per-object slices
    total_copy = sum(len(o.copy_relocs) for o in objs)
    print(f"static const CopyReloc copy_relocs[{total_copy}] = {{")
    cursor = 0
    for o in objs:
        per_obj_copy_start[o.id] = cursor
        for (off, prov_id, sym_val, size) in o.copy_relocs:
            print(f"  {{ .obj_id={o.id}, .r_offset=0x{off:x}, .provider_id={prov_id}, "
                  f".sym_value=0x{sym_val:x}, .size={size} }},")
            cursor += 1
        per_obj_copy_count[o.id] = cursor - per_obj_copy_start[o.id]
    print("};")
    print("")
    # emit per-object plan table (two-level view)
    print(f"static const RelocPlan g_reloc_plan[{len(objs)}] = {{")
    for o in objs:
        ai = per_obj_addr_start[o.id]
        ac = per_obj_addr_count[o.id]
        ci = per_obj_copy_start[o.id]
        cc = per_obj_copy_count[o.id]
        addr_ptr = f"&addr_relocs[{ai}]" if ac > 0 else "NULL"
        copy_ptr = f"&copy_relocs[{ci}]" if cc > 0 else "NULL"
        print(f"  [{o.id}] = {{ .addr = {addr_ptr}, .addr_count = {ac}, "
              f".copy = {copy_ptr}, .copy_count = {cc} }},")
    print("};")
    print("")
    print(f"static const uint32_t g_num_objects = {len(objs)};")
    print(f"static const uint32_t g_num_addr_relocs = {total_addr};")
    print(f"static const uint32_t g_num_copy_relocs = {total_copy};")
    print("")
    # --- setters ---
    print("int set_base_addr(const char *name, unsigned long base_addr) {")
    print("  for (uint32_t i = 0; i < g_num_objects; i++) {")
    print("    if (strcmp(g_objects[i].name, name) == 0) {")
    print("      g_objects[i].base_addr = base_addr;")
    print("      printc(\"[reloc] set_base_addr('%s') = 0x%lx (idx=%u)\\n\",")
    print("             g_objects[i].name, (unsigned long)g_objects[i].base_addr, i);")
    print("      return 0;")
    print("    }")
    print("  }")
    print("  printc(\"[reloc] set_base_addr('%s') FAILED\\n\", name);")
    print("  return -1;")
    print("}")
    print("")
    print("int set_host_base(const char *name, void *host_base) {")
    print("  for (uint32_t i = 0; i < g_num_objects; i++) {")
    print("    if (strcmp(g_objects[i].name, name) == 0) {")
    print("      g_objects[i].host_base = (unsigned char*)host_base;")
    print("      printc(\"[reloc] set_host_base('%s') = %p (idx=%u)\\n\",")
    print("             g_objects[i].name, g_objects[i].host_base, i);")
    print("      return 0;")
    print("    }")
    print("  }")
    print("  printc(\"[reloc] set_host_base('%s') FAILED\\n\", name);")
    print("  return -1;")
    print("}")
    print("")
    # --- patcher (host writes only) ---
    print("int patch_got_entry(const char *name)")
    print("{")
    print("  uint32_t idx = UINT32_MAX;")
    print("  for (uint32_t i = 0; i < g_num_objects; i++) {")
    print("    if (strcmp(g_objects[i].name, name) == 0) { idx = i; break; }")
    print("  }")
    print("  if (idx == UINT32_MAX) {")
    print("    printc(\"[reloc] patch('%s'): object not found\\n\", name);")
    print("    return 1;")
    print("  }")
    print("  if (g_objects[idx].base_addr == 0) {")
    print("    printc(\"[reloc] patch('%s'): base not set (idx=%u)\\n\", name, idx);")
    print("    return 1;")
    print("  }")
    print("  if (!g_objects[idx].host_base) {")
    print("    printc(\"[reloc] patch('%s'): host_base not set (idx=%u)\\n\", name, idx);")
    print("    return 1;")
    print("  }")
    print("")
    print("  const RelocPlan *plan = &g_reloc_plan[idx];")
    print("  printc(\"[reloc] patch '%s' (idx=%u) base=0x%lx host=%p: copy=%u addr=%u\\n\",")
    print("         g_objects[idx].name, idx, (unsigned long)g_objects[idx].base_addr,")
    print("         g_objects[idx].host_base, plan->copy_count, plan->addr_count);")
    print("")
    print("  /* COPY (data) relocations: write through host buffers */")
    print("  for (uint32_t k = 0; k < plan->copy_count; k++) {")
    print("    const CopyReloc *cr = &plan->copy[k];")
    print("    if (cr->obj_id != idx) {")
    print("      printc(\"[reloc] COPY mismatch: cr->obj_id=%u idx=%u\\n\", cr->obj_id, idx);")
    print("      return 4;")
    print("    }")
    print("    if (cr->provider_id < 0) {")
    print("      printc(\"[reloc] COPY provider < 0 (idx=%u)\\n\", idx);")
    print("      return 2;")
    print("    }")
    print("    uint32_t pid = (uint32_t)cr->provider_id;")
    print("    if (pid >= g_num_objects ||")
    print("        g_objects[pid].base_addr == 0 ||")
    print("        !g_objects[idx].host_base || !g_objects[pid].host_base) {")
    print("      printc(\"[reloc] COPY provider invalid: pid=%u host(dst)=%p host(src)=%p\\n\",")
    print("             pid, g_objects[idx].host_base, g_objects[pid].host_base);")
    print("      return 1;")
    print("    }")
    print("    void *dst = (void *)(g_objects[idx].host_base + cr->r_offset);")
    print("    const void *src = (const void *)(g_objects[pid].host_base + cr->sym_value);")
    print("    printc(\"[reloc] COPY dst(host)=%p <= src(host)=%p (size=%u)\\n\", dst, src, cr->size);")
    print("    memcpy(dst, src, cr->size);")
    print("  }")
    print("")
    print("  /* Address relocations: compute VALUE in child VA space, write to host buffer */")
    print("  for (uint32_t k = 0; k < plan->addr_count; k++) {")
    print("    const AddrReloc *ar = &plan->addr[k];")
    print("    if (ar->obj_id != idx) {")
    print("      printc(\"[reloc] ADDR mismatch: ar->obj_id=%u idx=%u\\n\", ar->obj_id, idx);")
    print("      return 5;")
    print("    }")
    print("    uint64_t *slot = (uint64_t *)(g_objects[idx].host_base + ar->r_offset);")
    print("    uint64_t  val  = 0;")
    print("    switch (ar->type) {")
    print("    case R_X86_64_RELATIVE:")
    print("      /* write child VA into host buffer */")
    print("      val = g_objects[idx].base_addr + (uint64_t)ar->addend;")
    print("      printc(\"[reloc] RELATIVE slot(host)=%p <= 0x%lx (child_base=0x%lx add=%ld)\\n\",")
    print("             slot, (unsigned long)val, (unsigned long)g_objects[idx].base_addr, (long)ar->addend);")
    print("      break;")
    print("")
    print("    case R_X86_64_GLOB_DAT:")
    print("    case R_X86_64_JUMP_SLOT:")
    print("    case R_X86_64_64: {")
    print("      if ((int32_t)ar->provider_id >= 0) {")
    print("        uint32_t pid = (uint32_t)ar->provider_id;")
    print("        if (pid >= g_num_objects || g_objects[pid].base_addr == 0) {")
    print("          printc(\"[reloc] ADDR provider invalid: pid=%u base=0x%lx\\n\",")
    print("                 pid, (pid<g_num_objects)?(unsigned long)g_objects[pid].base_addr:0UL);")
    print("          return 3;")
    print("        }")
    print("        /* VALUE is a child VA: provider_base + S + A */")
    print("        val = g_objects[pid].base_addr + ar->sym_value + (uint64_t)ar->addend;")
    print("        printc(\"[reloc] ADDR slot(host)=%p <= 0x%lx (pid=%u sym=0x%lx add=%ld)\\n\",")
    print("               slot, (unsigned long)val, pid, (unsigned long)ar->sym_value, (long)ar->addend);")
    print("      } else {")
    print("        if (ar->type == R_X86_64_64) val = (uint64_t)ar->addend;")
    print("        printc(\"[reloc] ADDR weak/undef slot(host)=%p <= 0x%lx (type=%u add=%ld)\\n\",")
    print("               slot, (unsigned long)val, ar->type, (long)ar->addend);")
    print("      }")
    print("      break;")
    print("    }")
    print("")
    print("    default:")
    print("      printc(\"[reloc] ADDR unsupported type %u at slot(host)=%p\\n\", ar->type, slot);")
    print("      return 6;")
    print("    }")
    print("")
    print("    *slot = val;")
    print("  }")
    print("")
    print("  return 0;")
    print("}")



LIB_ROOT = "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/src/components/lib"

def find_so_providers(root):
    so_paths = []
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith(".so") or ".so." in fn:  # handles libfoo.so and libfoo.so.1.2.3
                so_paths.append(os.path.realpath(os.path.join(dirpath, fn)))
    # de-dup while preserving order
    seen, out = set(), []
    for p in so_paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out

def main():
    if len(sys.argv) < 2:
        print("Usage: gen_initargs.py <in-load-order: app,so1,so2,...> > symbol_reloc.c", file=sys.stderr)
        sys.exit(1)
    objs = [Obj(p, i) for i,p in enumerate(sys.argv[1:])]

    #so_provider_array = find_so_providers(/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/src/components/lib)
    # so_provider_array = [
    #     "/home/gwu-sys-lab/Desktop/01Research/09composite_curr/composite/src/components/lib/protdom/libprotdom.so"
    # ]

    # base_id = len(objs)
    # for i, p in enumerate(so_provider_array):
    #     objs.append(Obj(p, base_id + i))

    copy_map = passA_build_copy_map(objs)      # discover R_COPY & where exe stores copies
    passB_collect_addr_writes(objs, copy_map)  # retarget DSOs to exe’s copy if needed
    emit_relocation_c(objs)

if __name__ == "__main__":
    main()
