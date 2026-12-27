# Run ONLY after connecting the Arty A7-35T. Programs FPGA SRAM and CPU BRAM.
proc stop_if_running {} {
 if {[catch {stop} message] && ![string match "*Already stopped*" $message]} {error $message}
}
if {[catch {
set root [file normalize [file join [file dirname [info script]] ..]]
foreach f {minmax_system.bit minmax_demo.elf} {
 if {![file exists $root/deliverables/$f]} {error "Missing deliverables/$f"}
}
connect -url tcp:127.0.0.1:3121
set devices [targets -target-properties -filter {name =~ "*xc7a35t*"}]
if {[llength $devices]!=1} {targets;error "Expected exactly one xc7a35t FPGA; inspect targets and select the intended kit"}
targets -set -filter {name =~ "*xc7a35t*"}
fpga -file $root/deliverables/minmax_system.bit
after 2000
set cpus [targets -target-properties -filter {name =~ "MicroBlaze #*"}]
if {[llength $cpus]!=1} {targets;error "Expected exactly one MicroBlaze"}
targets -set -filter {name =~ "MicroBlaze #*"}
stop_if_running
rst -processor
after 500
stop_if_running
puts "HARDWARE_IP_ID_READ_BEGIN"
puts [mrd 0x44A00028 1]
puts "HARDWARE_IP_ID_READ_END"
dow $root/deliverables/minmax_demo.elf
con
puts "PROGRAMMED: open UART 115200 8N1 and type help/test"
disconnect
} message options]} {
 puts stderr "PROGRAM_BOARD_ERROR: $message"
 puts stderr [dict get $options -errorinfo]
 catch {disconnect}
 exit 1
}
