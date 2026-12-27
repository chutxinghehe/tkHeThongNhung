# Read-only JTAG inventory. No programming or memory writes.
connect -url tcp:127.0.0.1:3121
puts "JTAG_TARGET_INVENTORY_BEGIN"
targets
puts [targets -target-properties]
puts "JTAG_TARGET_INVENTORY_END"
disconnect
