# Clock LED diagnosis, 2026-12-02

Correction to conversational interpretation: schematic MCU sheet5 maps VD12 CLK IN to PA5 and VD13 CLK ERR to PA6. PA4 is temperature sensor CS. LEDs are active low. The earlier interpretation of PA5 as VD13 was incorrect.

CDCE raw readback0x20009D38 includes the4bit address; data=0x020009D3. TI CDCE62005 RevG table48: data bit6 PLLLOCKPIN=1; bits27:25=001 PRIMARY. These source indicators describe the selected synthesizer reference, not a clock-quality measurement. The firmware pll_status_interrupt.c drives PA5 low for PRIMARY, toggles it for SECONDARY and drives it high for AUXILIARY.

VD13 PA6 is also driven by the original timer TDC startup error branches, FPGA status error handling and hardware fault interrupt; it is not an exclusive current CDCE lock indication. MCU status0x2157 bit7 was set (0x99) while physical lock and DONE were high. All three live THS788 register0x82 reads returned0x0001. Historical exact failing operation was not recorded, so no individual TDC failure or present clock instability is established.

CA was issued only after checking GPIOR0&3==0, which selects the non-power-restart alarm-clear path. It returned No alarm,error flags cleared. All30subsequent GPIO samples retained PGOOD, PA6 high(LED off), and PA5 low(CLK IN on). Final RS: FPGA ready, PRIMARY PLL LOCKED, Clock system OK, Last reset from PLL lock, GBT link OFF. MCU-FPGA32patterns PASS. This proves alarm clearing without power interruption and no recurrence in this bounded observation; it is not long-term clock/jitter or data-link qualification. Last-reset text records history separately from the cleared error flag.

Source: https://www.ti.com/lit/ds/symlink/cdce62005.pdf , table48,page69. Firmware sources: recovered_exact/src/{pll_status_interrupt.c,timer_overflow_interrupt.c,fpga_status_interrupt.c,power_portb_interrupt.c,alarm_state_clear.c,system_status_display.c} in FIT_PM_FW_uPC.
