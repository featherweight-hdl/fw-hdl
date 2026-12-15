# Explorer harness SDC: the clock period comes from the flow's
# clock_period_ps (exported as ABC_CLOCK_PERIOD_IN_PS by liborfs build_env).
current_design add32_ripple
set clk_period 1.1  ;# ns; only used without ABC_CLOCK_PERIOD_IN_PS
if {[info exists ::env(ABC_CLOCK_PERIOD_IN_PS)] && $::env(ABC_CLOCK_PERIOD_IN_PS) ne ""} {
  # Convert ps to the library's time unit (ns for sky130, ps for asap7).
  set clk_period [expr {$::env(ABC_CLOCK_PERIOD_IN_PS) / 1000.0}]
  if {[info commands ::sta::unit_scale] ne ""} {
    set clk_period [expr {$::env(ABC_CLOCK_PERIOD_IN_PS) * 1e-12 / [::sta::unit_scale time]}]
  }
}
set clk_io_pct 0.2
set clk_port [get_ports clk]
create_clock -name core_clock -period $clk_period $clk_port
create_clock -name vclk_core_clock -period $clk_period
set non_clock_inputs [all_inputs -no_clocks]
set_input_delay [expr $clk_period * $clk_io_pct] -clock vclk_core_clock $non_clock_inputs
set_output_delay [expr $clk_period * $clk_io_pct] -clock vclk_core_clock [all_outputs]
