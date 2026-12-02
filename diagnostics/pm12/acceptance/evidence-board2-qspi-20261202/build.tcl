set_param general.maxThreads 4
open_checkpoint /srv/nvme-fast-1/vivado-work/pm12-default-lpm-20261126-a/build/pm12_ipbus_adc.dcp
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 4 [current_design]
set_property BITSTREAM.CONFIG.CONFIGRATE 33 [current_design]
set_property BITSTREAM.CONFIG.SPI_FALL_EDGE YES [current_design]
set_property CONFIG_MODE SPIx4 [current_design]
report_property [current_design] -file design-properties.txt
write_bitstream -force pm12_lpm_qspi33.bit
write_cfgmem -force -format bin -interface SPIx4 -size 8 -loadbit "up 0x0 pm12_lpm_qspi33.bit" -file pm12_lpm_qspi33.bin
exit
