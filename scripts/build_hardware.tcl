set root [file normalize [file join [file dirname [info script]] ..]]
open_project $root/vivado/minmax_system/minmax_system.xpr
if {[get_property NEEDS_REFRESH [get_runs synth_1]]} {reset_run synth_1}
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {
 launch_runs synth_1 -jobs 4
 wait_on_run synth_1
}
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis failed"}
open_run synth_1
report_utilization -file $root/results/utilization_synth.rpt
close_design
if {[get_property NEEDS_REFRESH [get_runs impl_1]]} {reset_run impl_1}
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
 launch_runs impl_1 -to_step route_design -jobs 4
 wait_on_run impl_1
}
open_run impl_1
report_drc -file $root/results/drc.rpt
report_utilization -file $root/results/utilization.rpt
report_utilization -hierarchical -file $root/results/utilization_hierarchical.rpt
report_timing_summary -report_unconstrained -file $root/results/timing.rpt
report_methodology -file $root/results/methodology.rpt
report_cdc -details -file $root/results/cdc.rpt
check_timing -verbose -file $root/results/check_timing.rpt
set setup [get_property SLACK [get_timing_paths -max_paths 1]]
set hold [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
if {$setup < 0 || $hold < 0} {error "Timing failure: setup=$setup hold=$hold"}
if {[llength [get_drc_violations -quiet -filter {SEVERITY == Error}]]} {error "DRC errors"}
write_mem_info -force $root/deliverables/minmax_system.mmi
if {![string match "*write_bitstream Complete*" [get_property STATUS [get_runs impl_1]]]} {
 close_design
 launch_runs impl_1 -to_step write_bitstream -jobs 4
 wait_on_run impl_1
 if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Bitstream failed"}
 open_run impl_1
}
write_hw_platform -fixed -include_bit -force -file $root/deliverables/minmax_system.xsa
file copy -force $root/vivado/minmax_system/minmax_system.runs/impl_1/system_wrapper.bit $root/deliverables/minmax_system.bit
write_checkpoint -force $root/results/minmax_routed.dcp
puts "HARDWARE_PASS setup=$setup hold=$hold"
close_project
