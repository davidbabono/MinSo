# elf_utils_helper.py

from elftools.elf.elffile import ELFFile
from elftools.elf.constants import SHN_INDICES
from elftools.elf.gnuversions import GNUVerNeedSection,GNUVerDefSection
from elftools.elf.sections import StringTableSection
from elftools.elf.relocation import RelocationSection
from elftools.common.exceptions import ELFError

import os
import tempfile
import subprocess
import shutil

def _get_symbol_section(elf):
    e_type = elf.header["e_type"]

    # ET_EXEC (2): executable
    # ET_DYN  (3): shared library or PIE executable
    if e_type == 'ET_EXEC':
        return elf.get_section_by_name(".dynsym")
    elif e_type == 'ET_DYN':
        # Prefer .symtab if available (for internal + global symbols)
        symtab = elf.get_section_by_name(".symtab")
        if symtab and symtab.num_symbols() > 0:
            return symtab
        return elf.get_section_by_name(".dynsym")

    # Fallback: return .symtab if present
    symtab = elf.get_section_by_name(".symtab")
    if symtab and symtab.num_symbols() > 0:
        return symtab

    return elf.get_section_by_name(".dynsym")

def extract_undefined_symbols_version(file_path):
    """
    Returns a mapping from undefined symbol names to their version strings (if any).
    Works only for dynamically linked ELF files with .dynsym, .gnu.version, and .gnu.version_r
    """
    versions = {}
    with open(file_path, "rb") as f:
        elf = ELFFile(f)
        dynsym = elf.get_section_by_name(".dynsym")
        versym = elf.get_section_by_name(".gnu.version")
        verneed_sec = elf.get_section_by_name(".gnu.version_r")

        if not dynsym or not versym or not verneed_sec:
            return versions  # Required sections not found

        # Get the string table section used by dynsym
        strtab_index = dynsym['sh_link']
        strtab_section = elf.get_section(strtab_index)
        if not strtab_section:
            return versions

        # Read version indices
        ver_idx_data = versym.data()
        ver_indices = [
            int.from_bytes(ver_idx_data[i:i+2], byteorder='little' if elf.little_endian else 'big')
            for i in range(0, len(ver_idx_data), 2)
        ]

        verneed = GNUVerNeedSection(
            verneed_sec.header,
            verneed_sec.name,
            elf,
            strtab_section
        )

        # Build version index → version name mapping
        veridx_to_name = {}
        for verneed_entry, aux_iter in verneed.iter_versions():
            for aux in aux_iter:
                veridx_to_name[aux['vna_other']] = aux.name

        # Match undefined symbols with version index
        for i, sym in enumerate(dynsym.iter_symbols()):
            if (
                sym.name
                and sym['st_shndx'] == 'SHN_UNDEF'
                and sym['st_info']['bind'] in ('STB_GLOBAL', 'STB_WEAK')
            ):                
                veridx = ver_indices[i]
                versions[sym.name] = veridx_to_name.get(veridx)

    return versions

def extract_defined_symbols_version(elf):
    """
    Returns a dict: {symbol_name: version_name or None}
    - Gets symbol names from .symtab
    - Gets version info from .dynsym + .gnu.version + .gnu.version_d
    """
    defined = {}

    # --- Step 1: collect all defined symbol names from .symtab ---
    symtab = elf.get_section_by_name(".symtab")
    if not symtab or symtab.num_symbols() == 0:
        return defined  # fallback if stripped

    for sym in symtab.iter_symbols():
        if (
            sym.name
            and sym['st_shndx'] != 'SHN_UNDEF'
        ):
            defined[sym.name] = None  # placeholder, will update with version if found

    # --- Step 2: get version info from .dynsym + .gnu.version + .gnu.version_d ---
    dynsym = elf.get_section_by_name(".dynsym")
    versym = elf.get_section_by_name(".gnu.version")
    verdef_sec = elf.get_section_by_name(".gnu.version_d")

    if not dynsym or not versym or not verdef_sec:
        return defined  # no versioning available

    try:
        ver_idx_data = versym.data()
        ver_indices = [
            int.from_bytes(ver_idx_data[i:i+2], byteorder='little' if elf.little_endian else 'big')
            for i in range(0, len(ver_idx_data), 2)
        ]

        verdef = GNUVerDefSection(
            verdef_sec.header,
            verdef_sec.name,
            elf,
            elf.get_section(verdef_sec['sh_link'])  # string table
        )

        veridx_to_name = {}
        for verdef_entry, aux_iter in verdef.iter_versions():
            for aux in aux_iter:
                veridx_to_name[verdef_entry['vd_ndx']] = aux.name

        # Now go over .dynsym and map name → version
        for i, sym in enumerate(dynsym.iter_symbols()):
            if (
                sym.name
                and sym['st_shndx'] != 'SHN_UNDEF'
                and sym['st_info']['bind'] in ('STB_GLOBAL', 'STB_WEAK')
                and i < len(ver_indices)
            ):
                veridx = ver_indices[i]
                version = veridx_to_name.get(veridx)
                if sym.name in defined:
                    defined[sym.name] = version

    except Exception as e:
        print(f"[Warning] Failed to resolve defined symbol versions: {e}")

    return defined

def _extract_undefined_symbols_from_elf(elf):
    undefined = set()
    symtab = _get_symbol_section(elf)
    if symtab is None:
        return undefined

    for sym in symtab.iter_symbols():
        if (
            sym.name
            and sym['st_shndx'] == 'SHN_UNDEF'
            and sym['st_info']['bind'] in ('STB_GLOBAL', 'STB_WEAK')
        ):
            # print(f"Undefined symbol found: {sym.name}")
            undefined.add(sym.name)
    return undefined


def _extract_defined_symbols_from_elf(elf):
    defined = set()
    symtab = _get_symbol_section(elf)
    if symtab is None:
        return defined

    for sym in symtab.iter_symbols():
        if (
            sym.name
            and sym['st_shndx'] != 'SHN_UNDEF'
            and sym['st_info']['bind'] in ('STB_GLOBAL', 'STB_WEAK')
        ):
            # print(f"Defined symbol found: {sym.name}")
            defined.add(sym.name)
    return defined

def _collect_undefs_no_version(elf):
    out = {}
    symtab = elf.get_section_by_name('.dynsym') or elf.get_section_by_name('.symtab')
    if symtab:
        for s in symtab.iter_symbols():
            if s.name and s['st_shndx'] == 'SHN_UNDEF' and s['st_info']['bind'] in ('STB_GLOBAL','STB_WEAK'):
                out[s.name] = None
    for sec in elf.iter_sections():
        if isinstance(sec, RelocationSection):
            for rel in sec.iter_relocations():
                idx = rel['r_info_sym']
                if idx:
                    sym = symtab.get_symbol(idx)
                    if sym.name and sym['st_shndx'] == 'SHN_UNDEF':
                        out.setdefault(sym.name, None)
    return out

def get_symbols(file_path):
    with open(file_path, "rb") as f:
        elf = ELFFile(f)

        undefined = extract_undefined_symbols_version(file_path)
        if not undefined:
            undefined = _collect_undefs_no_version(elf)

        defined = _extract_defined_symbols_version(elf)
        if not defined:
            defined = _extract_defined_symbols_from_elf(elf)
            defined = {sym: None for sym in defined}


        return {
            "undefined": undefined, 
            "defined": defined        
        }

def get_symbols_from_archive(archive_path):
    """
    Extracts all .o files from an archive (.a), analyzes each with get_symbols(),
    and returns a combined result.
    """
    all_defined = {}
    all_undefined = {}

    if not os.path.isfile(archive_path):
        raise FileNotFoundError(f"Archive not found: {archive_path}")

    temp_dir = tempfile.mkdtemp(prefix="extract_ar_")
    try:
        # Extract all .o files
        subprocess.run(["ar", "x", archive_path], cwd=temp_dir, check=True)

        for filename in os.listdir(temp_dir):
            obj_path = os.path.join(temp_dir, filename)
            if not is_relocatable(obj_path):
                continue
            try:
                symbols = get_symbols(obj_path)
            except Exception as e:
                print(f"[WARN] Failed to read symbols from {filename}: {e}")
                continue
        
            # Merge undefined
            for sym, ver in symbols["undefined"].items():
                if sym not in all_undefined:
                    all_undefined[sym] = ver

            # Merge defined
            for sym, ver in symbols["defined"].items():
                if sym not in all_defined:
                    all_defined[sym] = ver

    finally:
        shutil.rmtree(temp_dir)

    return {
        "undefined": all_undefined,
        "defined": all_defined
    }

def is_relocatable(file_path):
    try:
        with open(file_path, "rb") as f:
            magic = f.read(4)
            if magic != b'\x7fELF':
                print(f"[WARNING] Not an ELF file (invalid magic): {file_path}")
                return False
            f.seek(0)
            elf = ELFFile(f)
            return elf.header['e_type'] == 'ET_REL'
    except ELFError as e:
        print(f"[ERROR] Failed to parse ELF in file: {file_path} — {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error in file: {file_path} — {e}")
        return False

def has_function_or_data_sections(file_path):
    with open(file_path, "rb") as f:
        elf = ELFFile(f)
        for section in elf.iter_sections():
            name = section.name
            if (
                name.startswith(".text.") or
                name.startswith(".data.") or
                name.startswith(".rodata.") or
                name.startswith(".bss.")
            ):
                return True
        return False


if __name__ == "__main__":
    import sys

    def _run_test(file_path):
        print(f"Testing ELF analysis on: {file_path}")

        # 1. Check relocatable
        try:
            print("  [*] is_relocatable:", is_relocatable(file_path))
        except Exception as e:
            print("  [!] is_relocatable error:", e)

        # 2. Check for section-splitting
        try:
            print("  [*] has_function_or_data_sections:", has_function_or_data_sections(file_path))
        except Exception as e:
            print("  [!] has_function_or_data_sections error:", e)

        # 3. Extract symbols
        try:
            symbols = get_symbols(file_path)
            print(f"  [*] defined symbols ({len(symbols['defined'])}):", sorted(list(symbols['defined']))[:5], "...")
            print(f"  [*] undefined symbols ({len(symbols['undefined'])}):", sorted(list(symbols['undefined']))[:5], "...")
        except Exception as e:
            print("  [!] get_symbols error:", e)
        
       # 4. Test undefined symbol versions
        try:
            versions = _extract_undefined_symbols_version(file_path)
            print(f"  [*] undefined symbol versions ({len(versions)}):")
            for sym, ver in list(versions.items())[:5]:
                print(f"      {sym}: {ver}")
        except Exception as e:
            print("  [!] _extract_undefined_symbols_version error:", e)

        # 5. Test defined symbol versions
        try:
            with open(file_path, "rb") as f:
                elf = ELFFile(f)
                def_versions = _extract_defined_symbols_version(elf)
                print(f"  [*] defined symbol versions ({len(def_versions)}):")
                for sym, ver in list(def_versions.items())[:5]:
                    print(f"      {sym}: {ver}")
        except Exception as e:
            print("  [!] _extract_defined_symbols_version error:", e)

    # Require path to a .o file
    if len(sys.argv) != 2:
        print("Usage: python elf_utils_helper.py path/to/test.o")
        sys.exit(1)

    test_file = sys.argv[1]
    if not os.path.isfile(test_file):
        print(f"File does not exist: {test_file}")
        sys.exit(1)

    _run_test(test_file)
