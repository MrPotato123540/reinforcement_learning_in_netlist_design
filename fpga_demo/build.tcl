# SPDX-License-Identifier: MIT
# Builds the KV260 demo bitstream: Zynq UltraScale+ PS + lsrl_axi (resyn2 and agent netlists side by
# side) on M_AXI_HPM0_FPD at 0xA000_0000, pl_clk0 = 100 MHz.
# Usage (Vivado 2024.1 Tcl Shell, folder path must be ASCII-only, e.g. C:/work/fpga_demo):
#     cd C:/work/fpga_demo
#     source build.tcl
# Output: out/lsrl_demo.bit.bin (for fpgautil), out/lsrl_demo.bit, out/*.txt reports
set here [file dirname [file normalize [info script]]]
set part xck26-sfvc784-2LV-c
set out  [file join $here out]
file mkdir $out

create_project lsrl_demo [file join $here build] -part $part -force
set bp [lindex [get_board_parts -quiet -latest_file_version {*kv260_som*}] 0]
if {$bp ne ""} {
    set_property board_part $bp [current_project]
    puts "INFO: board part $bp"
} else {
    puts "WARNING: KV260 board files not found - the PS is configured from defaults"
}
add_files [glob [file join $here rtl *.v]]
update_compile_order -fileset sources_1

# ---------------------------------------------------------------- block design
create_bd_design lsrl
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e zynq_ultra_ps_e_0]
if {$bp ne ""} {
    apply_bd_automation -rule xilinx.com:bd_rule:zynq_ultra_ps_e -config {apply_board_preset "1"} $ps
}
set_property -dict [list \
    CONFIG.PSU__USE__M_AXI_GP0 {1} CONFIG.PSU__USE__M_AXI_GP1 {0} CONFIG.PSU__USE__M_AXI_GP2 {0} \
    CONFIG.PSU__MAXIGP0__DATA_WIDTH {128} \
    CONFIG.PSU__FPGA_PL0_ENABLE {1} CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ {100}] $ps
create_bd_cell -type module -reference lsrl_axi lsrl_axi_0
apply_bd_automation -rule xilinx.com:bd_rule:axi4 -config { \
    Clk_master {Auto} Clk_slave {Auto} Clk_xbar {Auto} \
    Master {/zynq_ultra_ps_e_0/M_AXI_HPM0_FPD} Slave {/lsrl_axi_0/s_axi} \
    ddr_seg {Auto} intc_ip {New AXI SmartConnect} master_apm {0}} [get_bd_intf_pins lsrl_axi_0/s_axi]
assign_bd_address
foreach seg [get_bd_addr_segs -of_objects [get_bd_addr_spaces zynq_ultra_ps_e_0/Data]] {
    set_property range 4K $seg
    set_property offset 0xA0000000 $seg
}
validate_bd_design
save_bd_design
set bd_file [get_files lsrl.bd]
set wrapper [make_wrapper -files $bd_file -top]
add_files -norecurse $wrapper
set_property top lsrl_wrapper [current_fileset]
update_compile_order -fileset sources_1

# ---------------------------------------------------------------- implementation
set_property STEPS.WRITE_BITSTREAM.ARGS.BIN_FILE true [get_runs impl_1]
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
    error "Implementation failed - see [file join $here build lsrl_demo.runs impl_1 runme.log]"
}
set impl_dir [get_property DIRECTORY [get_runs impl_1]]
file copy -force [file join $impl_dir lsrl_wrapper.bit] [file join $out lsrl_demo.bit]

# bitstream for the ZynqMP FPGA manager (fpgautil): bootgen -process_bitstream bin
set bif [file join $out lsrl_demo.bif]
set f [open $bif w]; puts $f "all:\n{\n  [file join $out lsrl_demo.bit]\n}"; close $f
if {[catch {exec bootgen -arch zynqmp -process_bitstream bin -image $bif -w} msg]} {
    puts "WARNING: bootgen failed ($msg) - using the .bin from write_bitstream instead"
    file copy -force [file join $impl_dir lsrl_wrapper.bin] [file join $out lsrl_demo.bit.bin]
}

# ---------------------------------------------------------------- reports
open_run impl_1
report_utilization -hierarchical -file [file join $out utilization_hierarchical.txt]
report_timing_summary -file [file join $out timing_summary.txt]
set lut_r [llength [get_cells -hierarchical -filter {NAME =~ */u_resyn2/* && REF_NAME =~ LUT*}]]
set lut_a [llength [get_cells -hierarchical -filter {NAME =~ */u_agent/* && REF_NAME =~ LUT*}]]
set wns   [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
set fo [open [file join $out summary.txt] w]
foreach line [list \
    "u_resyn2 (resyn2)       : $lut_r LUT" \
    "u_agent  (DDQL recetesi): $lut_a LUT" \
    "En kotu zamanlama payi (WNS, 100 MHz): $wns ns" \
    "Bitstream: [file join $out lsrl_demo.bit.bin]"] { puts $line; puts $fo $line }
close $fo
puts "\nKarta kopyalanacak dosyalar: out/lsrl_demo.bit.bin, overlay/lsrl_demo.dtbo, sw/lsrl_test"
