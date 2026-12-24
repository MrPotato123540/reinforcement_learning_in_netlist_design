# Vivado evaluation of the exported netlists (one sub-folder per circuit, two versions each).
# For every netlist: out-of-context synthesis + place & route for the KV260 (K26) device, then
#   LUT count, logic levels and data-path delay of the slowest input->output path.
# The designs are purely combinational, so a loose max-delay constraint (100 ns) between all inputs
# and outputs makes the router report the real path delay without forcing any timing optimisation.
# Results: vivado_results.csv (+ per-design utilisation/timing reports and routed checkpoints).
#
# Usage (inside the demo_all folder):  vivado -mode batch -source vivado_eval.tcl
#                         or, in the Vivado Tcl Shell:  source vivado_eval.tcl
set part xck26-sfvc784-2LV-c
set csv [open vivado_results.csv w]
puts $csv "circuit,version,luts,logic_levels,delay_ns"
foreach dir [lsort [glob -type d *]] {
    foreach ver {resyn2 agent} {
        set top ${dir}_${ver}
        set vfile [file join $dir $top.v]
        if {![file exists $vfile]} { continue }
        create_project -in_memory -part $part
        read_verilog $vfile
        synth_design -top $top -part $part -mode out_of_context
        set_max_delay 100.0 -datapath_only -from [all_inputs] -to [all_outputs]
        opt_design
        place_design
        route_design
        set luts  [llength [get_cells -hierarchical -filter {REF_NAME =~ LUT*}]]
        set path  [get_timing_paths -max_paths 1 -nworst 1 -setup]
        set lvl   [get_property LOGIC_LEVELS $path]
        set delay [get_property DATAPATH_DELAY $path]
        report_utilization -file [file join $dir ${top}_util.txt]
        report_timing -max_paths 1 -file [file join $dir ${top}_timing.txt]
        write_checkpoint -force [file join $dir ${top}_routed.dcp]
        puts $csv "$dir,$ver,$luts,$lvl,$delay"
        flush $csv
        close_project
    }
}
close $csv

# summary table
set rows {}
set f [open vivado_results.csv r]
gets $f
while {[gets $f line] >= 0} { lappend rows [split $line ,] }
close $f
puts "\n================================ Vivado sonuclari ================================"
puts [format "%-30s %8s %8s %8s %10s %10s" devre LUT_r2 LUT_ajan fark% gecikme_r2 gecikme_aj]
foreach r $rows {
    lassign $r c v l lv d
    set res($c,$v) [list $l $d]
}
foreach c [lsort [glob -type d *]] {
    if {![info exists res($c,resyn2)] || ![info exists res($c,agent)]} { continue }
    lassign $res($c,resyn2) l1 d1
    lassign $res($c,agent)  l2 d2
    set pct [expr {$l1 > 0 ? 100.0 * ($l1 - $l2) / $l1 : 0}]
    puts [format "%-30s %8d %8d %8.1f %10.3f %10.3f" $c $l1 $l2 $pct $d1 $d2]
}
puts "=================================================================================="
puts "Ayrintilar: vivado_results.csv, <devre>/<devre>_<surum>_util.txt / _timing.txt / _routed.dcp"
