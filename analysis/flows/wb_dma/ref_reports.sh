#!/bin/bash
# wb_dma reference reports for fw-hdl-analysis (plan section 6 steps 2-4).
# Not ORFS: a plain yosys + OpenSTA flow so cell names stay predictable.
#   ref_reports.sh <stage> <outdir>
#   stage: synth  -> <outdir>/wb_dma_top.v (flat netlist, sky130hd tt), synth.log
#          sta    -> <outdir>/ref_sta.txt (+ ref_sta.json if -format json works), sta.log
#          area   -> <outdir>/ref_area.txt (hierarchy kept, stat -liberty), area.log
#          all    -> all three
# Needs: IVPM_PACKAGES (yosys, openroad-bin, openroad-pdk-sky130, wb_dma).
# Parameters: the reference bench's (rf_addr 4'hb, pri_sel 1, 4 channels, conf 4'hf).
set -e
STAGE=$1
OUT=$(mkdir -p "$2" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
P=${IVPM_PACKAGES:?IVPM_PACKAGES not set}
YOSYS=$P/yosys/bin/yosys
STA=$P/openroad-bin/bin/sta
LIB=$P/openroad-pdk-sky130/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
RTL=$P/wb_dma/rtl/verilog
TOP=wb_dma_top
PARAMS="-G rf_addr=11 -G pri_sel=1 -G ch_count=4 -G ch0_conf=15 -G ch1_conf=15 -G ch2_conf=15 -G ch3_conf=15"

# Keyword shim: wb_dma_ch_rf.v / wb_dma_rf.v have a port named `int` (SV keyword).
read_cmd() {
    local files="" f
    mkdir -p "$OUT/shim"
    for f in "$RTL"/wb_dma_*.v; do
        [ "$(basename "$f")" = wb_dma_defines.v ] && continue
        printf '`begin_keywords "1364-2001"\n`include "%s"\n`end_keywords\n' "$f" \
            > "$OUT/shim/$(basename "$f")"
        files="$files $OUT/shim/$(basename "$f")"
    done
    echo "read_slang $1 -D SYNTHESIS --ignore-timing --top $TOP $PARAMS -I$RTL$files"
}

synth() {
    "$YOSYS" -q -l "$OUT/synth.log" -p "$(read_cmd); hierarchy -top $TOP; \
      synth -flatten -top $TOP; dfflibmap -liberty $LIB; abc -D 10000 -liberty $LIB; \
      opt_clean; setundef -zero; hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; \
      write_verilog -noattr $OUT/$TOP.v; tee -o $OUT/ref_flat_stat.txt stat -liberty $LIB"
}

sta() {
    cat > "$OUT/ref.sdc" <<EOF
# S5 tier A values: 10 ns on clk_i, I/O delays 20% of the period on a virtual clock.
set clk_period 10.0
create_clock -name core_clock -period \$clk_period [get_ports clk_i]
create_clock -name vclk_core_clock -period \$clk_period
set_input_delay [expr {\$clk_period * 0.2}] -clock vclk_core_clock [all_inputs -no_clocks]
set_output_delay [expr {\$clk_period * 0.2}] -clock vclk_core_clock [all_outputs]
EOF
    cat > "$OUT/sta.tcl" <<EOF
read_liberty $LIB
read_verilog $OUT/$TOP.v
link_design $TOP
read_sdc $OUT/ref.sdc
report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1 \
  -fields {slew cap input_pins net fanout} -digits 3 > $OUT/ref_sta.txt
report_wns -digits 3 >> $OUT/ref_sta.txt
report_tns -digits 3 >> $OUT/ref_sta.txt
report_clock_min_period >> $OUT/ref_sta.txt
# Register map for attribution: flop/latch instance -> its output net (the RTL register bit).
set fp [open $OUT/ref_regs.txt w]
foreach c [all_registers -cells] {
  foreach p [get_pins -of_objects \$c -filter "direction==output"] {
    set n [get_nets -of_objects \$p]
    if {\$n ne ""} { puts \$fp "[get_full_name \$c] [get_property \$c ref_name] [get_full_name \$p] [get_full_name \$n]" }
  }
}
close \$fp
if {[catch {report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1 \
  -format json > $OUT/ref_sta.json} err]} { puts "json: \$err" }
exit
EOF
    "$STA" -no_init -no_splash -exit "$OUT/sta.tcl" > "$OUT/sta.log" 2>&1
}

area() {
    "$YOSYS" -q -l "$OUT/area.log" -p "$(read_cmd --keep-hierarchy); hierarchy -top $TOP; \
      synth -top $TOP; dfflibmap -liberty $LIB; abc -liberty $LIB; opt_clean; \
      tee -o $OUT/ref_area.txt stat -liberty $LIB"
}

case $STAGE in
    synth) synth ;;
    sta) sta ;;
    area) area ;;
    all) synth; sta; area ;;
    *) echo "usage: $0 synth|sta|area|all <outdir>" >&2; exit 2 ;;
esac
