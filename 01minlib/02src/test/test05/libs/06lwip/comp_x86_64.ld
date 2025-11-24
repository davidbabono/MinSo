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
	    KEEP(*(.text.lwip_htons));
	    KEEP(*(.text.udp_recv));
	    KEEP(*(.text.netif_set_default));
	    KEEP(*(.text.tcp_err));
	    KEEP(*(.text.udp_new));
	    KEEP(*(.text.tcp_accept));
	    KEEP(*(.text.tcp_write));
	    KEEP(*(.text.lwip_init));
	    KEEP(*(.text.pbuf_free));
	    KEEP(*(.text.pbuf_alloc));
	    KEEP(*(.text.udp_bind));
	    KEEP(*(.text.etharp_output));
	    KEEP(*(.text.tcp_arg));
	    KEEP(*(.text.netif_add));
	    KEEP(*(.text.netif_set_link_up));
	    KEEP(*(.text.tcp_bind));
	    KEEP(*(.text.tcp_new));
	    KEEP(*(.text.udp_sendto_if));
	    KEEP(*(.text.tcp_recv));
	    KEEP(*(.text.ethernet_input));
	    KEEP(*(.text.netif_set_up));
	    KEEP(*(.text.tcp_listen_with_backlog));
	    KEEP(*(.text.tcp_sent));
	    KEEP(*(.text.tcp_recved));
	    KEEP(*(.text.etharp_add_static_entry));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.lwip_htons));
	    KEEP(*(.rodata.udp_recv));
	    KEEP(*(.rodata.netif_set_default));
	    KEEP(*(.rodata.tcp_err));
	    KEEP(*(.rodata.udp_new));
	    KEEP(*(.rodata.tcp_accept));
	    KEEP(*(.rodata.tcp_write));
	    KEEP(*(.rodata.lwip_init));
	    KEEP(*(.rodata.pbuf_free));
	    KEEP(*(.rodata.pbuf_alloc));
	    KEEP(*(.rodata.udp_bind));
	    KEEP(*(.rodata.etharp_output));
	    KEEP(*(.rodata.tcp_arg));
	    KEEP(*(.rodata.netif_add));
	    KEEP(*(.rodata.netif_set_link_up));
	    KEEP(*(.rodata.tcp_bind));
	    KEEP(*(.rodata.tcp_new));
	    KEEP(*(.rodata.udp_sendto_if));
	    KEEP(*(.rodata.tcp_recv));
	    KEEP(*(.rodata.ethernet_input));
	    KEEP(*(.rodata.netif_set_up));
	    KEEP(*(.rodata.tcp_listen_with_backlog));
	    KEEP(*(.rodata.tcp_sent));
	    KEEP(*(.rodata.tcp_recved));
	    KEEP(*(.rodata.etharp_add_static_entry));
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
	  KEEP(*(.data.lwip_htons));
	  KEEP(*(.data.udp_recv));
	  KEEP(*(.data.netif_set_default));
	  KEEP(*(.data.tcp_err));
	  KEEP(*(.data.udp_new));
	  KEEP(*(.data.tcp_accept));
	  KEEP(*(.data.tcp_write));
	  KEEP(*(.data.lwip_init));
	  KEEP(*(.data.pbuf_free));
	  KEEP(*(.data.pbuf_alloc));
	  KEEP(*(.data.udp_bind));
	  KEEP(*(.data.etharp_output));
	  KEEP(*(.data.tcp_arg));
	  KEEP(*(.data.netif_add));
	  KEEP(*(.data.netif_set_link_up));
	  KEEP(*(.data.tcp_bind));
	  KEEP(*(.data.tcp_new));
	  KEEP(*(.data.udp_sendto_if));
	  KEEP(*(.data.tcp_recv));
	  KEEP(*(.data.ethernet_input));
	  KEEP(*(.data.netif_set_up));
	  KEEP(*(.data.tcp_listen_with_backlog));
	  KEEP(*(.data.tcp_sent));
	  KEEP(*(.data.tcp_recved));
	  KEEP(*(.data.etharp_add_static_entry));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.lwip_htons));
	    KEEP(*(.bss.udp_recv));
	    KEEP(*(.bss.netif_set_default));
	    KEEP(*(.bss.tcp_err));
	    KEEP(*(.bss.udp_new));
	    KEEP(*(.bss.tcp_accept));
	    KEEP(*(.bss.tcp_write));
	    KEEP(*(.bss.lwip_init));
	    KEEP(*(.bss.pbuf_free));
	    KEEP(*(.bss.pbuf_alloc));
	    KEEP(*(.bss.udp_bind));
	    KEEP(*(.bss.etharp_output));
	    KEEP(*(.bss.tcp_arg));
	    KEEP(*(.bss.netif_add));
	    KEEP(*(.bss.netif_set_link_up));
	    KEEP(*(.bss.tcp_bind));
	    KEEP(*(.bss.tcp_new));
	    KEEP(*(.bss.udp_sendto_if));
	    KEEP(*(.bss.tcp_recv));
	    KEEP(*(.bss.ethernet_input));
	    KEEP(*(.bss.netif_set_up));
	    KEEP(*(.bss.tcp_listen_with_backlog));
	    KEEP(*(.bss.tcp_sent));
	    KEEP(*(.bss.tcp_recved));
	    KEEP(*(.bss.etharp_add_static_entry));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
