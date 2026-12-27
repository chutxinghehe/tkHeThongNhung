# SRAM programming only. The application is already initialized into BRAM.
if {[catch {
 set root [file normalize [file join [file dirname [info script]] ..]]
 if {![file exists $root/deliverables/minmax_demo.bit]} {error "Missing merged bitstream"}
 connect -url tcp:127.0.0.1:3121
 set devices [targets -target-properties -filter {name =~ "*xc7a35t*"}]
 if {[llength $devices]!=1} {error "Expected exactly one xc7a35t"}
 targets -set -filter {name =~ "*xc7a35t*"}
 fpga -file $root/deliverables/minmax_demo.bit
 after 1000
 puts "PROGRAMMED: merged minmax_demo.bit; CPU boots from initialized BRAM"
 disconnect
} message options]} {
 puts stderr "PROGRAM_MERGED_ERROR: $message"
 puts stderr [dict get $options -errorinfo]
 catch {disconnect}
 exit 1
}
