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
write_cfgmem -force -format bin -interface SPIx1 -size 8 -loadbit "up 0x0 $bit" -file [file join $directory boot-image.bin]
set_property PROGRAM.FILES [list [file join $directory boot-image.bin]] $mem
foreach p {PROGRAM.ERASE PROGRAM.BLANK_CHECK PROGRAM.CFG_PROGRAM PROGRAM.VERIFY PROGRAM.CHECKSUM} {
 if {[lsearch -exact [list_property $mem] $p]>=0} {set_property $p 0 $mem}
}
report_property $mem -file [file join $directory cfgmem-properties.txt]
create_hw_bitstream -hw_device $dev [get_property PROGRAM.HW_CFGMEM_BITFILE $dev]
puts "FLASH_STAGE READ_HELPER_SRAM_ONLY"
program_hw_devices $dev
puts "FLASH_STAGE BACKUP1"
readback_hw_cfgmem -all -force -format bin -file [file join $directory flash-backup1.bin] $mem
puts "FLASH_STAGE BACKUP2"
readback_hw_cfgmem -all -force -format bin -file [file join $directory flash-backup2.bin] $mem
puts "FLASH_BACKUP_COMPLETE"
close_hw_target
disconnect_hw_server
close_hw_manager
exit
