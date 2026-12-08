#!/bin/bash
# verilog-axi reference reports for fw-hdl-analysis (docs/analysis/verilog-axi.md).
# Same recipe as ../wb_dma/ref_reports.sh (flat sky130hd tt, abc -D, no buffering).
#   AXI_RTL=<verilog-axi>/rtl [GPARAMS="-G N=V ..."] ref_reports.sh <top> <outdir> [period_ns]
set -e
TOP=$1; OUT=$(mkdir -p "$2" && cd "$2" && pwd); PER=${3:-10.0}
P=${IVPM_PACKAGES:?}; YOSYS=$P/yosys/bin/yosys; STA=$P/openroad-bin/bin/sta
LIB=$P/openroad-pdk-sky130/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
RTL=${AXI_RTL:?}
FILES=$(ls $RTL/*.v | tr "\n" " ")
"$YOSYS" -q -l "$OUT/synth.log" -p "read_slang -D SYNTHESIS --ignore-timing --top $TOP ${GPARAMS:-} -I$RTL $FILES; hierarchy -top $TOP; \
  synth -flatten -top $TOP; dfflibmap -liberty $LIB; abc -D ${PER%.*}000 -liberty $LIB; \
  opt_clean; setundef -zero; hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; \
  write_verilog -noattr $OUT/$TOP.v; tee -o $OUT/ref_flat_stat.txt stat -liberty $LIB"
cat > "$OUT/ref.sdc" <<S
set clk_period $PER
create_clock -name core_clock -period \$clk_period [get_ports clk]
create_clock -name vclk_core_clock -period \$clk_period
set_input_delay [expr {\$clk_period * 0.2}] -clock vclk_core_clock [all_inputs -no_clocks]
set_output_delay [expr {\$clk_period * 0.2}] -clock vclk_core_clock [all_outputs]
S
cat > "$OUT/sta.tcl" <<S
read_liberty $LIB
read_verilog $OUT/$TOP.v
link_design $TOP
read_sdc $OUT/ref.sdc
report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1 -fields {slew cap input_pins net fanout} -digits 3 > $OUT/ref_sta.txt
report_wns -digits 3 >> $OUT/ref_sta.txt
report_tns -digits 3 >> $OUT/ref_sta.txt
report_clock_min_period >> $OUT/ref_sta.txt
set fp [open $OUT/ref_regs.txt w]
foreach c [all_registers -cells] {
  foreach p [get_pins -of_objects \$c -filter "direction==output"] {
    set n [get_nets -of_objects \$p]
    if {\$n ne ""} { puts \$fp "[get_full_name \$c] [get_property \$c ref_name] [get_full_name \$p] [get_full_name \$n]" }
  }
}
close \$fp
exit
S
"$STA" -no_init -no_splash -exit "$OUT/sta.tcl" > "$OUT/sta.log" 2>&1
"$YOSYS" -q -l "$OUT/area.log" -p "read_slang -D SYNTHESIS --ignore-timing --top $TOP ${GPARAMS:-} -I$RTL $FILES; hierarchy -top $TOP; \
  synth -top $TOP; dfflibmap -liberty $LIB; abc -liberty $LIB; opt_clean; tee -o $OUT/ref_area.txt stat -liberty $LIB"
