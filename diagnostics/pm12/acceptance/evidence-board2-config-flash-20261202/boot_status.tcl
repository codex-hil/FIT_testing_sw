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
report_property $dev -file [file join $directory fpga-properties.txt]
foreach prop [list_property $dev] {
 if {[string match REGISTER.* $prop]} {puts "CONFIG_REGISTER $prop [get_property $prop $dev]"}
}
close_hw_target
disconnect_hw_server
close_hw_manager
exit
