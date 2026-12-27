# Reproducible for installed Vivado 2025.2; no hardware connection.
set root [file normalize [file join [file dirname [info script]] ..]]
file mkdir $root/results $root/ip $root/deliverables
if {![string match "2025.2*" [version -short]]} {error "Vivado 2025.2 required"}
create_project -force package_minmax $root/vivado/package -part xc7a35ticsg324-1L
add_files [glob $root/rtl/*.v]
set_property top minmax_ip [current_fileset]
update_compile_order -fileset sources_1
ipx::package_project -root_dir $root/ip/minmax_ip -vendor student.local -library user -taxonomy /UserIP -import_files -set_current true
set core [ipx::current_core]
set_property name minmax_ip $core
set_property display_name {MIN MAX SUM COUNT AXI4-Lite} $core
set_property description {Unsigned 32-bit statistics with atomic snapshot and sticky overflow} $core
set_property version 1.0 $core
ipx::infer_bus_interfaces xilinx.com:interface:aximm_rtl:1.0 $core
ipx::infer_bus_interfaces xilinx.com:signal:clock_rtl:1.0 $core
ipx::infer_bus_interfaces xilinx.com:signal:reset_rtl:1.0 $core
set axi [ipx::get_bus_interfaces s_axi -of_objects $core]
if {[llength $axi]!=1} {error "AXI bus inference failed"}
foreach {key val} {PROTOCOL AXI4LITE DATA_WIDTH 32 ADDR_WIDTH 12 READ_WRITE_MODE READ_WRITE HAS_BURST 0 HAS_LOCK 0 HAS_CACHE 0 HAS_QOS 0 HAS_REGION 0 SUPPORTS_NARROW_BURST 0 NUM_READ_OUTSTANDING 1 NUM_WRITE_OUTSTANDING 1} {
 set param [ipx::add_bus_parameter $key $axi]
 set_property value $val $param
}
ipx::remove_memory_map s_axi $core
set mm [ipx::add_memory_map s_axi $core]
set ab [ipx::add_address_block registers $mm]
set_property -dict {base_address 0 range 4096 width 32 usage register} $ab
set_property slave_memory_map_ref s_axi $axi
set cb [ipx::get_bus_interfaces s_axi_aclk -of_objects $core]
set p [ipx::add_bus_parameter FREQ_HZ $cb]; set_property value 50000000 $p
set p [ipx::add_bus_parameter ASSOCIATED_BUSIF $cb]; set_property value s_axi $p
set p [ipx::add_bus_parameter ASSOCIATED_RESET $cb]; set_property value s_axi_aresetn $p
set rb [ipx::get_bus_interfaces s_axi_aresetn -of_objects $core]
set p [ipx::add_bus_parameter POLARITY $rb]; set_property value ACTIVE_LOW $p
ipx::create_xgui_files $core
ipx::update_checksums $core
ipx::check_integrity $core
ipx::save_core $core
close_project

create_project -force minmax_system $root/vivado/minmax_system -part xc7a35ticsg324-1L
set_property board_part digilentinc.com:arty-a7-35:part0:1.1 [current_project]
set_property target_language Verilog [current_project]
set_property ip_repo_paths $root/ip [current_project]
update_ip_catalog
create_bd_design system
proc ip {name core} {return [create_bd_cell -type ip -vlnv [lindex [get_ipdefs xilinx.com:ip:$core:*] end] $name]}
ip clk_wiz_0 clk_wiz
set_property -dict {CONFIG.PRIM_IN_FREQ 100.000 CONFIG.CLKOUT1_REQUESTED_OUT_FREQ 50.000 CONFIG.USE_RESET false} [get_bd_cells clk_wiz_0]
set p [create_bd_port -dir I -type clk -freq_hz 100000000 clk_100MHz]
connect_bd_net $p [get_bd_pins clk_wiz_0/clk_in1]
ip microblaze_0 microblaze
apply_bd_automation -rule xilinx.com:bd_rule:microblaze -config {local_mem "64KB" ecc "None" cache "None" debug_module "Debug Only" axi_periph "Enabled" axi_intc "0" clk "/clk_wiz_0/clk_out1 (50 MHz)"} [get_bd_cells microblaze_0]
set clkpin {/clk_wiz_0/clk_out1 (50 MHz)}
set rst [get_bd_cells -filter {VLNV =~ "*:proc_sys_reset:*"}]
set p [create_bd_port -dir I -type rst reset_n]
set_property CONFIG.POLARITY ACTIVE_LOW $p
connect_bd_net $p [get_bd_pins $rst/ext_reset_in]
ip axi_uartlite_0 axi_uartlite
set_property -dict {CONFIG.C_BAUDRATE 115200 CONFIG.C_DATA_BITS 8 CONFIG.C_USE_PARITY 0} [get_bd_cells axi_uartlite_0]
create_bd_cell -type ip -vlnv student.local:user:minmax_ip:1.0 minmax_ip_0
foreach cell {axi_uartlite_0 minmax_ip_0} {
 set slave [get_bd_intf_pins -of_objects [get_bd_cells $cell] -filter {MODE == Slave && VLNV =~ "*:aximm_rtl:*"}]
 apply_bd_automation -rule xilinx.com:bd_rule:axi4 -config [list Master {/microblaze_0 (Periph)} Clk_master $clkpin Clk_slave $clkpin Clk_xbar $clkpin] $slave
}
connect_bd_net [create_bd_port -dir I uart_rx] [get_bd_pins axi_uartlite_0/rx]
connect_bd_net [get_bd_pins axi_uartlite_0/tx] [create_bd_port -dir O uart_tx]
assign_bd_address
set seg [get_bd_addr_segs microblaze_0/Data/SEG_minmax_ip_0_registers]
set_property offset 0x44A00000 $seg
set_property range 4K $seg
set seg [get_bd_addr_segs microblaze_0/Data/SEG_axi_uartlite_0_Reg]
set_property offset 0x40600000 $seg
set_property range 64K $seg
validate_bd_design
save_bd_design
write_bd_tcl -force $root/results/system_generated.tcl
set f [open $root/results/address_map.txt w]
foreach s [get_bd_addr_segs -of_objects [get_bd_addr_spaces microblaze_0/Data]] {puts $f "$s [get_property OFFSET $s] [get_property RANGE $s]"}
close $f
set bd [get_files */system.bd]
make_wrapper -files $bd -top
add_files -norecurse $root/vivado/minmax_system/minmax_system.gen/sources_1/bd/system/hdl/system_wrapper.v
add_files -fileset constrs_1 -norecurse $root/constraints/arty_a7_35.xdc
set_property top system_wrapper [current_fileset]
update_compile_order -fileset sources_1
generate_target all $bd
close_project
puts "BD_AND_IP_PASS"
