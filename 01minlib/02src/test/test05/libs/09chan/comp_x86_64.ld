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
	    KEEP(*(.text.chan_mem_sz));
	    KEEP(*(.text.chan_teardown));
	    KEEP(*(.text.chan_init));
	    KEEP(*(.text.chan_snd_init_with));
	    KEEP(*(.text.chan_snd_teardown));
	    KEEP(*(.text.chan_rcv_init_with));
	    KEEP(*(.text.chan_rcv_teardown));
	    KEEP(*(.text.__chan_meta_evt_update));
	    KEEP(*(.text.chan_rcv_init));
	    KEEP(*(.text.chan_snd_init));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.chan_mem_sz));
	    KEEP(*(.rodata.chan_teardown));
	    KEEP(*(.rodata.chan_init));
	    KEEP(*(.rodata.chan_snd_init_with));
	    KEEP(*(.rodata.chan_snd_teardown));
	    KEEP(*(.rodata.chan_rcv_init_with));
	    KEEP(*(.rodata.chan_rcv_teardown));
	    KEEP(*(.rodata.__chan_meta_evt_update));
	    KEEP(*(.rodata.chan_rcv_init));
	    KEEP(*(.rodata.chan_snd_init));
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
	  KEEP(*(.data.chan_mem_sz));
	  KEEP(*(.data.chan_teardown));
	  KEEP(*(.data.chan_init));
	  KEEP(*(.data.chan_snd_init_with));
	  KEEP(*(.data.chan_snd_teardown));
	  KEEP(*(.data.chan_rcv_init_with));
	  KEEP(*(.data.chan_rcv_teardown));
	  KEEP(*(.data.__chan_meta_evt_update));
	  KEEP(*(.data.chan_rcv_init));
	  KEEP(*(.data.chan_snd_init));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.chan_mem_sz));
	    KEEP(*(.bss.chan_teardown));
	    KEEP(*(.bss.chan_init));
	    KEEP(*(.bss.chan_snd_init_with));
	    KEEP(*(.bss.chan_snd_teardown));
	    KEEP(*(.bss.chan_rcv_init_with));
	    KEEP(*(.bss.chan_rcv_teardown));
	    KEEP(*(.bss.__chan_meta_evt_update));
	    KEEP(*(.bss.chan_rcv_init));
	    KEEP(*(.bss.chan_snd_init));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
