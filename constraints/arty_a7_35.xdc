# Digilent Arty-A7-35-Master.xdc and Arty reference schematic.
set_property -dict {PACKAGE_PIN E3 IOSTANDARD LVCMOS33} [get_ports clk_100MHz]
# Clocking Wizard supplies the 100 MHz input create_clock (avoid duplication).
set_property -dict {PACKAGE_PIN C2 IOSTANDARD LVCMOS33} [get_ports reset_n]
set_property -dict {PACKAGE_PIN A9 IOSTANDARD LVCMOS33} [get_ports uart_rx]
set_property -dict {PACKAGE_PIN D10 IOSTANDARD LVCMOS33} [get_ports uart_tx]
# UART and external reset are asynchronous to the FPGA clock. The input
# synchronizers are supplied by UARTLite/proc_sys_reset. No synchronous I/O
# timing relationship exists to clk_100MHz. TX terminates in USB UART receiver.
set_false_path -from [get_ports {uart_rx reset_n}]
set_false_path -to [get_ports uart_tx]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
