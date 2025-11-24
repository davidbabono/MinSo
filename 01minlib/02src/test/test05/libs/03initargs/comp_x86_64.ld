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
	    KEEP(*(.text.args_iter_next));
	    KEEP(*(.text.args_iter));
	    KEEP(*(.text.args_key));
	    KEEP(*(.text.args_get));
	    KEEP(*(.text.args_get_from));
	    KEEP(*(.text.args_len));
	    KEEP(*(.text.args_value));
	    KEEP(*(.text.args_get_entry));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.args_iter_next));
	    KEEP(*(.rodata.args_iter));
	    KEEP(*(.rodata.args_key));
	    KEEP(*(.rodata.args_get));
	    KEEP(*(.rodata.args_get_from));
	    KEEP(*(.rodata.args_len));
	    KEEP(*(.rodata.args_value));
	    KEEP(*(.rodata.args_get_entry));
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
	  KEEP(*(.data.args_iter_next));
	  KEEP(*(.data.args_iter));
	  KEEP(*(.data.args_key));
	  KEEP(*(.data.args_get));
	  KEEP(*(.data.args_get_from));
	  KEEP(*(.data.args_len));
	  KEEP(*(.data.args_value));
	  KEEP(*(.data.args_get_entry));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.args_iter_next));
	    KEEP(*(.bss.args_iter));
	    KEEP(*(.bss.args_key));
	    KEEP(*(.bss.args_get));
	    KEEP(*(.bss.args_get_from));
	    KEEP(*(.bss.args_len));
	    KEEP(*(.bss.args_value));
	    KEEP(*(.bss.args_get_entry));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
