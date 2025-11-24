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
	    KEEP(*(.text.atoi));
	    KEEP(*(.text.snprintf));
	    KEEP(*(.text.musl_register_syscall));
	    KEEP(*(.text.musl_init_libc_public));
	    KEEP(*(.text.strlen));
	    KEEP(*(.text.atol));
	    KEEP(*(.text.strcmp));
	    KEEP(*(.text.vsnprintf));
	    KEEP(*(.text.memset));
	    KEEP(*(.text.memcpy));
	    KEEP(*(.text.__errno_location));
	    KEEP(*(.text.inet_addr));
	    KEEP(*(.text.strnlen));
	    KEEP(*(.text.strncmp));
	    KEEP(*(.text.strchr));
	    KEEP(*(.text.memcmp));
	    KEEP(*(.text.sqrt));
	    KEEP(*(.text.malloc));
	    KEEP(*(.text.calloc));
	    KEEP(*(.text.cos));
	    KEEP(*(.text.sin));
	    KEEP(*(.text.realloc));
	    KEEP(*(.text.floorf));
	    KEEP(*(.text.free));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.atoi));
	    KEEP(*(.rodata.snprintf));
	    KEEP(*(.rodata.musl_register_syscall));
	    KEEP(*(.rodata.musl_init_libc_public));
	    KEEP(*(.rodata.strlen));
	    KEEP(*(.rodata.atol));
	    KEEP(*(.rodata.strcmp));
	    KEEP(*(.rodata.vsnprintf));
	    KEEP(*(.rodata.memset));
	    KEEP(*(.rodata.memcpy));
	    KEEP(*(.rodata.__errno_location));
	    KEEP(*(.rodata.inet_addr));
	    KEEP(*(.rodata.strnlen));
	    KEEP(*(.rodata.strncmp));
	    KEEP(*(.rodata.strchr));
	    KEEP(*(.rodata.memcmp));
	    KEEP(*(.rodata.sqrt));
	    KEEP(*(.rodata.malloc));
	    KEEP(*(.rodata.calloc));
	    KEEP(*(.rodata.cos));
	    KEEP(*(.rodata.sin));
	    KEEP(*(.rodata.realloc));
	    KEEP(*(.rodata.floorf));
	    KEEP(*(.rodata.free));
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
	  KEEP(*(.data.atoi));
	  KEEP(*(.data.snprintf));
	  KEEP(*(.data.musl_register_syscall));
	  KEEP(*(.data.musl_init_libc_public));
	  KEEP(*(.data.strlen));
	  KEEP(*(.data.atol));
	  KEEP(*(.data.strcmp));
	  KEEP(*(.data.vsnprintf));
	  KEEP(*(.data.memset));
	  KEEP(*(.data.memcpy));
	  KEEP(*(.data.__errno_location));
	  KEEP(*(.data.inet_addr));
	  KEEP(*(.data.strnlen));
	  KEEP(*(.data.strncmp));
	  KEEP(*(.data.strchr));
	  KEEP(*(.data.memcmp));
	  KEEP(*(.data.sqrt));
	  KEEP(*(.data.malloc));
	  KEEP(*(.data.calloc));
	  KEEP(*(.data.cos));
	  KEEP(*(.data.sin));
	  KEEP(*(.data.realloc));
	  KEEP(*(.data.floorf));
	  KEEP(*(.data.free));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.atoi));
	    KEEP(*(.bss.snprintf));
	    KEEP(*(.bss.musl_register_syscall));
	    KEEP(*(.bss.musl_init_libc_public));
	    KEEP(*(.bss.strlen));
	    KEEP(*(.bss.atol));
	    KEEP(*(.bss.strcmp));
	    KEEP(*(.bss.vsnprintf));
	    KEEP(*(.bss.memset));
	    KEEP(*(.bss.memcpy));
	    KEEP(*(.bss.__errno_location));
	    KEEP(*(.bss.inet_addr));
	    KEEP(*(.bss.strnlen));
	    KEEP(*(.bss.strncmp));
	    KEEP(*(.bss.strchr));
	    KEEP(*(.bss.memcmp));
	    KEEP(*(.bss.sqrt));
	    KEEP(*(.bss.malloc));
	    KEEP(*(.bss.calloc));
	    KEEP(*(.bss.cos));
	    KEEP(*(.bss.sin));
	    KEEP(*(.bss.realloc));
	    KEEP(*(.bss.floorf));
	    KEEP(*(.bss.free));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
