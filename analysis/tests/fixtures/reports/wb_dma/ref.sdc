# S5 tier A values: 10 ns on clk_i, I/O delays 20% of the period on a virtual clock.
set clk_period 10.0
create_clock -name core_clock -period $clk_period [get_ports clk_i]
create_clock -name vclk_core_clock -period $clk_period
set_input_delay [expr {$clk_period * 0.2}] -clock vclk_core_clock [all_inputs -no_clocks]
set_output_delay [expr {$clk_period * 0.2}] -clock vclk_core_clock [all_outputs]
