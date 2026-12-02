lassign $argv cable server directory bit
set_param general.maxThreads 4
open_hw_manager
connect_hw_server -url $server
set target [get_hw_targets -quiet *$cable]
if {[llength $target]!=1} {error "Wrong cable"}
current_hw_target $target
open_hw_target
set devices [get_hw_devices -quiet xc7k160t*]
if {[llength $devices]!=1} {error "Wrong FPGA"}
set dev [lindex $devices 0]
current_hw_device $dev
refresh_hw_device -update_hw_probes false $dev
if {[string toupper [get_property REGISTER.EFUSE.FUSE_DNA $dev]] ne "2A17A1B40221242B"} {error "Wrong DNA"}
puts "FLASH_STAGE PARTS [get_cfgmem_parts -quiet *s25fl064l*]"
set part [lindex [get_cfgmem_parts -quiet s25fl064l-spi-x1_x2_x4] 0]
if {$part eq ""} {error "No flash part"}
create_hw_cfgmem -hw_device $dev $part
set mem [get_property PROGRAM.HW_CFGMEM $dev]
set_property PROGRAM.FILES [list [file join $directory pm12_lpm_qspi33.bin]] $mem
foreach p {PROGRAM.ERASE PROGRAM.CFG_PROGRAM PROGRAM.VERIFY} {set_property $p 1 $mem}
set_property PROGRAM.BLANK_CHECK 0 $mem
report_property $mem -file [file join $directory cfgmem-properties.txt]
create_hw_bitstream -hw_device $dev [get_property PROGRAM.HW_CFGMEM_BITFILE $dev]
puts "FLASH_STAGE READ_HELPER_SRAM_ONLY"
program_hw_devices $dev
puts "FLASH_STAGE PROGRAM_QSPI33"
program_hw_cfgmem -hw_cfgmem $mem
puts "FLASH_STAGE INDEPENDENT_FULL_READBACK"
readback_hw_cfgmem -all -force -format bin -file [file join $directory flash-after.bin] $mem
puts "QSPI_PROGRAM_VERIFY_COMPLETE"
close_hw_target
disconnect_hw_server
close_hw_manager
exit
