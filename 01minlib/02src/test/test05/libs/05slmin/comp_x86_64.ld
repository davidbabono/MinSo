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
	    KEEP(*(.text.slm_sched_fprr_yield));
	    KEEP(*(.text.slm_sched_fprr_init));
	    KEEP(*(.text.slm_sched_fprr_schedule));
	    KEEP(*(.text.slm_sched_fprr_thd_init));
	    KEEP(*(.text.slm_init));
	    KEEP(*(.text.slm_ipi_event_dequeue));
	    KEEP(*(.text.slm_timer_quantum_add));
	    KEEP(*(.text.slm_cs_enter_contention));
	    KEEP(*(.text.slm_sched_fprr_block));
	    KEEP(*(.text.slm_sched_fprr_wakeup));
	    KEEP(*(.text.slm_sched_fprr_thd_update));
	    KEEP(*(.text.slm_timer_quantum_cancel));
	    KEEP(*(.text.slm_ipi_percore_get));
	    KEEP(*(.text.slm_thd_block));
	    KEEP(*(.text.slm_sched_fprr_thd_deinit));
	    KEEP(*(.text.slm_timer_quantum_thd_init));
	    KEEP(*(.text.slm_cs_exit_contention));
	    KEEP(*(.text.slm_sched_loop_nonblock));
	    KEEP(*(.text.slm_thd_special));
	    KEEP(*(.text.slm_ipi_event_empty));
	    KEEP(*(.text.slm_thd_deinit));
	    KEEP(*(.text.slm_sched_fprr_execution));
	    KEEP(*(.text.__slm_global));
	    KEEP(*(.text.slm_timer_quantum_init));
	    KEEP(*(.text.slm_idle));
	    KEEP(*(.text.slm_get_cycs_per_usec));
	    KEEP(*(.text.slm_timer_quantum_expire));
	    KEEP(*(.text.slm_thd_wakeup));
	    KEEP(*(.text.slm_thd_init));
	    KEEP(*(.text.slm_timer_quantum_thd_deinit));
	    *(.text*)
	} :text
	.rodata : {
	    KEEP(*(.rodata.slm_sched_fprr_yield));
	    KEEP(*(.rodata.slm_sched_fprr_init));
	    KEEP(*(.rodata.slm_sched_fprr_schedule));
	    KEEP(*(.rodata.slm_sched_fprr_thd_init));
	    KEEP(*(.rodata.slm_init));
	    KEEP(*(.rodata.slm_ipi_event_dequeue));
	    KEEP(*(.rodata.slm_timer_quantum_add));
	    KEEP(*(.rodata.slm_cs_enter_contention));
	    KEEP(*(.rodata.slm_sched_fprr_block));
	    KEEP(*(.rodata.slm_sched_fprr_wakeup));
	    KEEP(*(.rodata.slm_sched_fprr_thd_update));
	    KEEP(*(.rodata.slm_timer_quantum_cancel));
	    KEEP(*(.rodata.slm_ipi_percore_get));
	    KEEP(*(.rodata.slm_thd_block));
	    KEEP(*(.rodata.slm_sched_fprr_thd_deinit));
	    KEEP(*(.rodata.slm_timer_quantum_thd_init));
	    KEEP(*(.rodata.slm_cs_exit_contention));
	    KEEP(*(.rodata.slm_sched_loop_nonblock));
	    KEEP(*(.rodata.slm_thd_special));
	    KEEP(*(.rodata.slm_ipi_event_empty));
	    KEEP(*(.rodata.slm_thd_deinit));
	    KEEP(*(.rodata.slm_sched_fprr_execution));
	    KEEP(*(.rodata.__slm_global));
	    KEEP(*(.rodata.slm_timer_quantum_init));
	    KEEP(*(.rodata.slm_idle));
	    KEEP(*(.rodata.slm_get_cycs_per_usec));
	    KEEP(*(.rodata.slm_timer_quantum_expire));
	    KEEP(*(.rodata.slm_thd_wakeup));
	    KEEP(*(.rodata.slm_thd_init));
	    KEEP(*(.rodata.slm_timer_quantum_thd_deinit));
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
	  KEEP(*(.data.slm_sched_fprr_yield));
	  KEEP(*(.data.slm_sched_fprr_init));
	  KEEP(*(.data.slm_sched_fprr_schedule));
	  KEEP(*(.data.slm_sched_fprr_thd_init));
	  KEEP(*(.data.slm_init));
	  KEEP(*(.data.slm_ipi_event_dequeue));
	  KEEP(*(.data.slm_timer_quantum_add));
	  KEEP(*(.data.slm_cs_enter_contention));
	  KEEP(*(.data.slm_sched_fprr_block));
	  KEEP(*(.data.slm_sched_fprr_wakeup));
	  KEEP(*(.data.slm_sched_fprr_thd_update));
	  KEEP(*(.data.slm_timer_quantum_cancel));
	  KEEP(*(.data.slm_ipi_percore_get));
	  KEEP(*(.data.slm_thd_block));
	  KEEP(*(.data.slm_sched_fprr_thd_deinit));
	  KEEP(*(.data.slm_timer_quantum_thd_init));
	  KEEP(*(.data.slm_cs_exit_contention));
	  KEEP(*(.data.slm_sched_loop_nonblock));
	  KEEP(*(.data.slm_thd_special));
	  KEEP(*(.data.slm_ipi_event_empty));
	  KEEP(*(.data.slm_thd_deinit));
	  KEEP(*(.data.slm_sched_fprr_execution));
	  KEEP(*(.data.__slm_global));
	  KEEP(*(.data.slm_timer_quantum_init));
	  KEEP(*(.data.slm_idle));
	  KEEP(*(.data.slm_get_cycs_per_usec));
	  KEEP(*(.data.slm_timer_quantum_expire));
	  KEEP(*(.data.slm_thd_wakeup));
	  KEEP(*(.data.slm_thd_init));
	  KEEP(*(.data.slm_timer_quantum_thd_deinit));
	      *(.data*);
	      *(.ucap*);
	      *(.initonce*);
	      *(.initfile*);
	}
	.bss : {
	    KEEP(*(.bss.slm_sched_fprr_yield));
	    KEEP(*(.bss.slm_sched_fprr_init));
	    KEEP(*(.bss.slm_sched_fprr_schedule));
	    KEEP(*(.bss.slm_sched_fprr_thd_init));
	    KEEP(*(.bss.slm_init));
	    KEEP(*(.bss.slm_ipi_event_dequeue));
	    KEEP(*(.bss.slm_timer_quantum_add));
	    KEEP(*(.bss.slm_cs_enter_contention));
	    KEEP(*(.bss.slm_sched_fprr_block));
	    KEEP(*(.bss.slm_sched_fprr_wakeup));
	    KEEP(*(.bss.slm_sched_fprr_thd_update));
	    KEEP(*(.bss.slm_timer_quantum_cancel));
	    KEEP(*(.bss.slm_ipi_percore_get));
	    KEEP(*(.bss.slm_thd_block));
	    KEEP(*(.bss.slm_sched_fprr_thd_deinit));
	    KEEP(*(.bss.slm_timer_quantum_thd_init));
	    KEEP(*(.bss.slm_cs_exit_contention));
	    KEEP(*(.bss.slm_sched_loop_nonblock));
	    KEEP(*(.bss.slm_thd_special));
	    KEEP(*(.bss.slm_ipi_event_empty));
	    KEEP(*(.bss.slm_thd_deinit));
	    KEEP(*(.bss.slm_sched_fprr_execution));
	    KEEP(*(.bss.__slm_global));
	    KEEP(*(.bss.slm_timer_quantum_init));
	    KEEP(*(.bss.slm_idle));
	    KEEP(*(.bss.slm_get_cycs_per_usec));
	    KEEP(*(.bss.slm_timer_quantum_expire));
	    KEEP(*(.bss.slm_thd_wakeup));
	    KEEP(*(.bss.slm_thd_init));
	    KEEP(*(.bss.slm_timer_quantum_thd_deinit));
	    *(.bss*)
	}

	__crt_static_heap_ptr = .;
}
