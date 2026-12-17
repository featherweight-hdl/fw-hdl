# 11.0 Noise floor of the axi_dma F2 score (sky130hd)

Scripts: `seeds_axi.sh [out]` (arch/axi_dma/hand/sta.sh on fixed RTL in `rtl11/<design>`, targets 3.0..5.0 ns
step 0.1 plus a repeat at 4.0; ~3 s per run), `seeds_sum.py <out> seeds_axi.json` (table below). Rows in
`seeds_axi.json` (design, target, rep, period, area).

Finding 1: the score flow has **no placement and no seed** (yosys synth + abc -D <target>, OpenROAD
repair_design/repair_timing on the netlist). It is deterministic: the 4.0 repeat is identical for all four.
The only cheap perturbation is the target (abc -D and the repair goal).

| design | @4.0 period/area | 3.8-4.2: period med [min,max] | area med [min,max] | best period (target) | 3.0-5.0 area [min,max] |
|---|---|---|---|---|---|
| g10s | 4.74/28582 (same) | 4.74 [4.74,4.75] | 28582 [28542,28606] | 4.73 (3.0) | [28255,28740] |
| fmax_sk | 3.75/23978 (same) | 3.75 [3.75,4.04] | 23978 [23978,23978] | 2.99 (3.0) | [23978,24069] |
| g10abc | 6.64/27817 (same) | 6.64 [6.64,6.64] | 27817 [27812,27863] | 6.63 (3.0) | [27770,28087] |
| glib4 | 5.60/36544 (same) | 5.60 [5.60,5.60] | 36544 [36471,36613] | 5.60 (4.0) | [36132,36843] |

Finding 2 (correction to batches 9-10): **fmax_sk's period at the 4.0 target is 3.75 ns, not 5.34.** 5.34 in
fw-verilog-axi logs/t1/README.md is fmax_sk's T70 (throughput: period x cycles at +pv/+pr 70), not period_min.
So g10s (4.74) is **+26 % slower** than fmax_sk at 4.0 (+58 % vs fmax_sk's best 2.99), and +19 % area. A2gr's
4.00 is period (its T70 is 4.80). The batch-10 claim "faster than fmax_sk" does not survive.

Claims that survive: g10s vs glib4 -15 % period / -22 % area (deterministic, no overlap). bypass c (g10abc
6.64 vs g10s-path) is a real logic change, not noise: g10abc is flat at 6.63-6.64 over every target.

Keep rule: measured spread at a fixed RTL is <= 0.2 % period and <= 0.6 % area, so refine_axi.py now calls
refine_options(noise=0.01) (was the 0.03 default; area_noise 0.005 kept). The library default is unchanged
(the rung flow has placement and ~10 % tail noise, 9.1a).
