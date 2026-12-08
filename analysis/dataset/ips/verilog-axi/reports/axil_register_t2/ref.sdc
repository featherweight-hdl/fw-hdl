set clk_period 10.0
create_clock -name core_clock -period $clk_period [get_ports clk]
create_clock -name vclk_core_clock -period $clk_period
set_input_delay [expr {$clk_period * 0.2}] -clock vclk_core_clock [all_inputs -no_clocks]
set_output_delay [expr {$clk_period * 0.2}] -clock vclk_core_clock [all_outputs]
