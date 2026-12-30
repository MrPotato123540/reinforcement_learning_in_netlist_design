# Vivado evaluation of the exported netlists (one sub-folder per circuit, three versions each).
# For every netlist: out-of-context synthesis + place & route for the KV260 (K26) device, then
#   LUT count, logic levels and data-path delay of the slowest input->output path.
# The designs are purely combinational, so a loose max-delay constraint (100 ns) between all inputs
# and outputs makes the router report the real path delay without forcing any timing optimisation.
# Results: vivado_search.csv (+ per-design utilisation/timing reports and routed checkpoints).
#
# Usage (inside the demo_search folder):  vivado -mode batch -source vivado_search.tcl
#                         or, in the Vivado Tcl Shell:  source vivado_search.tcl
set part xck26-sfvc784-2LV-c
set csv [open vivado_search.csv w]
puts $csv "circuit,version,luts,logic_levels,delay_ns"
foreach dir [lsort [glob -type d *]] {
    foreach ver {resyn2 mcts random} {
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

puts "Done: vivado_search.csv"
