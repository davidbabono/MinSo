PHDRS
{
	text PT_LOAD ;
	data PT_LOAD ;
}

SECTIONS
{
	ENTRY(__cosrt_upcall_entry)

	. = 0;

	.note.gnu.build-id  : { *(.note.gnu.build-id) } :text
	.gnu.hash           : { *(.gnu.hash) }          :text
	.hash               : { *(.hash) }              :text
	.dynsym             : { *(.dynsym) }            :text
	.dynstr             : { *(.dynstr) }            :text
	.gnu.version        : { *(.gnu.version) }       :text
	.gnu.version_d      : { *(.gnu.version_d) }     :text
	.gnu.version_r      : { *(.gnu.version_r) }     :text
	.rela.dyn           : { *(.rela.dyn) *(.rela.plt) } :text

	/* start the text/read-only sections */
	.text : ALIGN(4096) {
	    KEEP(*(.text.crt_rcv_create_in));
	    KEEP(*(.text.crt_thd_create_in));
	    KEEP(*(.text.crt_vm_vmcs_create));
	    KEEP(*(.text.crt_ulk_init));
	    KEEP(*(.text.crt_comp_exec_sched_init));
	    KEEP(*(.text.crt_compinit_done));
	    KEEP(*(.text.crt_comp_vm_create));
	    KEEP(*(.text.crt_thd_alias_in));
	    KEEP(*(.text.crt_comp_exec_thd_init));
	    KEEP(*(.text.crt_asnd_create));
	    KEEP(*(.text.crt_booter_create));
	    KEEP(*(.text.crt_page_aliasn_aligned_in));
	    KEEP(*(.text.crt_vm_lapic_create));
	    KEEP(*(.text.crt_comp_id_new));
	    KEEP(*(.text.crt_comp_create_with));
	    KEEP(*(.text.crt_comp_shared_kernel_page_alloc_at));
	    KEEP(*(.text.crt_compinit_exit));
	    KEEP(*(.text.crt_compinit_execute));
	    KEEP(*(.text.crt_vm_lapic_access_create));
	    KEEP(*(.text.crt_vm_msr_bitmap_create));
	    KEEP(*(.text.crt_vm_shared_region_create));
	    KEEP(*(.text.crt_vm_vmcb_create));
	    KEEP(*(.text.crt_asnd_alias_in));
	    KEEP(*(.text.crt_comp_shared_kernel_page_alloc));
	    KEEP(*(.text.crt_rcv_alias_in));
	    KEEP(*(.text.crt_page_allocn));
	    KEEP(*(.text.crt_comp_exec));
	    KEEP(*(.text.crt_ulk_map_in));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.crt_rcv_create_in));
	    KEEP(*(.rodata.crt_thd_create_in));
	    KEEP(*(.rodata.crt_vm_vmcs_create));
	    KEEP(*(.rodata.crt_ulk_init));
	    KEEP(*(.rodata.crt_comp_exec_sched_init));
	    KEEP(*(.rodata.crt_compinit_done));
	    KEEP(*(.rodata.crt_comp_vm_create));
	    KEEP(*(.rodata.crt_thd_alias_in));
	    KEEP(*(.rodata.crt_comp_exec_thd_init));
	    KEEP(*(.rodata.crt_asnd_create));
	    KEEP(*(.rodata.crt_booter_create));
	    KEEP(*(.rodata.crt_page_aliasn_aligned_in));
	    KEEP(*(.rodata.crt_vm_lapic_create));
	    KEEP(*(.rodata.crt_comp_id_new));
	    KEEP(*(.rodata.crt_comp_create_with));
	    KEEP(*(.rodata.crt_comp_shared_kernel_page_alloc_at));
	    KEEP(*(.rodata.crt_compinit_exit));
	    KEEP(*(.rodata.crt_compinit_execute));
	    KEEP(*(.rodata.crt_vm_lapic_access_create));
	    KEEP(*(.rodata.crt_vm_msr_bitmap_create));
	    KEEP(*(.rodata.crt_vm_shared_region_create));
	    KEEP(*(.rodata.crt_vm_vmcb_create));
	    KEEP(*(.rodata.crt_asnd_alias_in));
	    KEEP(*(.rodata.crt_comp_shared_kernel_page_alloc));
	    KEEP(*(.rodata.crt_rcv_alias_in));
	    KEEP(*(.rodata.crt_page_allocn));
	    KEEP(*(.rodata.crt_comp_exec));
	    KEEP(*(.rodata.crt_ulk_map_in));
	    *(.rodata*)
	}
	.eh_frame_hdr : { KEEP(*(.eh_frame_hdr)) } :text

	. = ALIGN(4096);
	/* start the data sections */
	.ctors : {

		__CTOR_LIST__ = .;
		QUAD((__CTOR_END__ - __CTOR_LIST__) / 8 - 2)
		*(.ctors)
		QUAD(0)
		__CTOR_END__ = .;
	} :data
	.dtors : {

		__DTOR_LIST__ = .;
		QUAD((__DTOR_END__ - __DTOR_LIST__) / 8 - 2)
		*(.dtors)
		QUAD(0)
		__DTOR_END__ = .;
	}
	.init_array : {

		__init_array_start = .;
		__INIT_ARRAY_LIST__ = .;
		QUAD((__INIT_ARRAY_END__ - __INIT_ARRAY_LIST__) / 8 - 2)
		KEEP (*(SORT(.init_array.*)))
		KEEP (*(.init_array))
		QUAD(0)
		__INIT_ARRAY_END__ = .;
		__init_array_end = .;
	}
	.fini_array : {

		__fini_array_start = .;
		__FINI_ARRAY_LIST__ = .;
		QUAD((__FINI_ARRAY_END__ - __FINI_ARRAY_LIST__) / 8 - 2)
		KEEP (*(.fini_array))
		KEEP (*(SORT(.fini_array.*)))
		QUAD(0)
		__FINI_ARRAY_END__ = .;
		__fini_array_end = .;
	}
	.crecov : {

		__CRECOV_LIST__ = .;
		QUAD((__CRECOV_END__ - __CRECOV_LIST__) / 8 - 2)
		*(.crecov)
		QUAD(0)
		__CRECOV_END__ = .;

	}
	.data : {
	  KEEP(*(.data.crt_rcv_create_in));
	  KEEP(*(.data.crt_thd_create_in));
	  KEEP(*(.data.crt_vm_vmcs_create));
	  KEEP(*(.data.crt_ulk_init));
	  KEEP(*(.data.crt_comp_exec_sched_init));
	  KEEP(*(.data.crt_compinit_done));
	  KEEP(*(.data.crt_comp_vm_create));
	  KEEP(*(.data.crt_thd_alias_in));
	  KEEP(*(.data.crt_comp_exec_thd_init));
	  KEEP(*(.data.crt_asnd_create));
	  KEEP(*(.data.crt_booter_create));
	  KEEP(*(.data.crt_page_aliasn_aligned_in));
	  KEEP(*(.data.crt_vm_lapic_create));
	  KEEP(*(.data.crt_comp_id_new));
	  KEEP(*(.data.crt_comp_create_with));
	  KEEP(*(.data.crt_comp_shared_kernel_page_alloc_at));
	  KEEP(*(.data.crt_compinit_exit));
	  KEEP(*(.data.crt_compinit_execute));
	  KEEP(*(.data.crt_vm_lapic_access_create));
	  KEEP(*(.data.crt_vm_msr_bitmap_create));
	  KEEP(*(.data.crt_vm_shared_region_create));
	  KEEP(*(.data.crt_vm_vmcb_create));
	  KEEP(*(.data.crt_asnd_alias_in));
	  KEEP(*(.data.crt_comp_shared_kernel_page_alloc));
	  KEEP(*(.data.crt_rcv_alias_in));
	  KEEP(*(.data.crt_page_allocn));
	  KEEP(*(.data.crt_comp_exec));
	  KEEP(*(.data.crt_ulk_map_in));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.crt_rcv_create_in));
	    KEEP(*(.bss.crt_thd_create_in));
	    KEEP(*(.bss.crt_vm_vmcs_create));
	    KEEP(*(.bss.crt_ulk_init));
	    KEEP(*(.bss.crt_comp_exec_sched_init));
	    KEEP(*(.bss.crt_compinit_done));
	    KEEP(*(.bss.crt_comp_vm_create));
	    KEEP(*(.bss.crt_thd_alias_in));
	    KEEP(*(.bss.crt_comp_exec_thd_init));
	    KEEP(*(.bss.crt_asnd_create));
	    KEEP(*(.bss.crt_booter_create));
	    KEEP(*(.bss.crt_page_aliasn_aligned_in));
	    KEEP(*(.bss.crt_vm_lapic_create));
	    KEEP(*(.bss.crt_comp_id_new));
	    KEEP(*(.bss.crt_comp_create_with));
	    KEEP(*(.bss.crt_comp_shared_kernel_page_alloc_at));
	    KEEP(*(.bss.crt_compinit_exit));
	    KEEP(*(.bss.crt_compinit_execute));
	    KEEP(*(.bss.crt_vm_lapic_access_create));
	    KEEP(*(.bss.crt_vm_msr_bitmap_create));
	    KEEP(*(.bss.crt_vm_shared_region_create));
	    KEEP(*(.bss.crt_vm_vmcb_create));
	    KEEP(*(.bss.crt_asnd_alias_in));
	    KEEP(*(.bss.crt_comp_shared_kernel_page_alloc));
	    KEEP(*(.bss.crt_rcv_alias_in));
	    KEEP(*(.bss.crt_page_allocn));
	    KEEP(*(.bss.crt_comp_exec));
	    KEEP(*(.bss.crt_ulk_map_in));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
