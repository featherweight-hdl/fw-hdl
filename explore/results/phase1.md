# Phase 1 results: parameterized options, evaluated exhaustively

Plan: `exploration.md` §7 "Phase 1". Rules from `phase0.md` §0.8: perturbed
replicates always; F2 k=3, F3 k=5 medians, `--max-evals 10`; a difference
counts only above the design's own band.

## 1.7 Sweeps: adder, multiplier, CRC on sky130hd @1500 ps and asap7 @400 ps

Driver: `python -m zuspec.synth.explore.sweep` (zuspec-synth 218983f), batch
`explore/results/sweep/run17.sh`; raw rows in `explore/results/sweep/<d>_<pdk>_<ps>.{json,log}`.
Period columns are the achieved minimum period (target only sets the
constraint). Front = Pareto on (period / bits_per_cycle, area) inside each
functional group (WIDTH), with the noise band: a point within the band of a
dominating point stays on the front. Cell spread in parentheses.

### crcN (CRC-32, datapath DW bits/cycle)

| PDK | DW | F2 ps | F2 ps/bit | F2 area | F3 ps | F3 ps/bit | F3 area |
|---|---|---|---|---|---|---|---|
| sky130hd | 1 | 1325 | 1325 | 2273 | 1393 | 1393 | 2415 |
| sky130hd | 8 | 1976 | 247 | 2987 | 1915 | 239 | 3227 |
| sky130hd | 32 | 3683 | 115 | 5465 | 3726 | 116 | 6142 |
| sky130hd | 64 | 6152 | 96 | 10117 | 6505 | 102 | 11022 |
| asap7 | 1 | 141 | 141 | 37 | 141 | 141 | 41.4 |
| asap7 | 8 | 220 | 27.5 | 49 | 224 | 28.0 | 55.1 |
| asap7 | 32 | 402 | 12.6 | 92 | 402 | 12.6 | 101.7 |
| asap7 | 64 | 671 | 10.5 | 154 | 699 | 10.9 | 167.8 |

Bands: F3 time 3.2 % (sky130), 3.0 % (asap7). All four points are on the
front on both nodes: a monotone throughput/area trade, same order on both.
Best: low area DW=1; throughput per area DW=8 (sky130: 6.4x the throughput of
DW=1 for 1.34x area); highest throughput DW=64 (only 17-20 % over DW=32 for
~1.8x area).

### addN (ARCH ripple/sklansky/ks/bk, WIDTH 16/32/64; one result row per config)

sky130hd @1500 (tool time 1295 s; F3 band time 14.5 %, area 1 %):

| WIDTH | ARCH | F2 ps | F2 area | F3 ps (spread) | F3 area |
|---|---|---|---|---|---|
| 16 | ripple | 6580 | 1321 | 6888 (16 %) | 1509 |
| 16 | sklansky | 6580 | 1321 | 7459 (15 %) | 1509 |
| 16 | bk | 7672 | 1321 | 7438 (14 %) | 1509 |
| 16 | ks | 4876 | 1789 | 4993 (5 %) | 1992 |
| 32 | ripple | 13879 | 2602 | 14596 (15 %) | 2970 |
| 32 | sklansky | 8768 | 3251 | 9206 (8 %) | 3634 |
| 32 | bk | 12610 | 2729 | 13148 (15 %) | 3097 |
| 32 | ks | 5405 | 4021 | 5808 (5 %) | 4397 |
| 64 | ripple | 24807 | 5165 | 26281 (18 %) | 5893 |
| 64 | sklansky | 16859 | 6456 | 16859 (9 %) | 7218 |
| 64 | bk | 23065 | 5628 | 24385 (15 %) | 6356 |
| 64 | ks | 4524 | 8417 | 4914 (5 %) | 9146 |

asap7 @400 (tool time 2202 s; F3 band time 6.6 %, area 1 %):

| WIDTH | ARCH | F2 ps | F2 area | F3 ps (spread) | F3 area |
|---|---|---|---|---|---|
| 16 | ripple | 609 | 24 | 640 (4 %) | 29.8 |
| 16 | sklansky | 609 | 24 | 664 (7 %) | 29.8 |
| 16 | bk | 634 | 24 | 655 (8 %) | 29.8 |
| 16 | ks | 369 | 29 | 383 (2 %) | 35.6 |
| 32 | ripple | 1191 | 47 | - (off F2 front) | - |
| 32 | sklansky | 822 | 52 | 792 (4 %) | 63.2 |
| 32 | bk | 1064 | 46 | 1118 (15 %) | 56.8 |
| 32 | ks | 594 | 61 | 611 (6 %) | 72.7 |
| 64 | ripple | 2197 | 93 | 2311 (9 %) | 113.3 |
| 64 | sklansky | 1698 | 102 | 1580 (7 %) | 122.4 |
| 64 | bk | 2098 | 93 | 2072 (10 %) | 113.7 |
| 64 | ks | 496 | 133 | 529 (3 %) | 153.6 |

Best per WIDTH group (both nodes agree):
- high frequency: **ks** at every width, by far more than the band (16: 1.4-1.7x;
  64: 3-5x faster than the next).
- low area: 16 bit, any of ripple/sklansky/bk (identical, see below); 32 bit
  ripple on sky130 (bk +5 %), bk on asap7 (ripple +2 %, 1 um2, near the
  F2 area resolution): a possible node flip, small; 64 bit ripple on sky130
  (bk +9 %), ripple = bk on asap7.
- balanced: sklansky at 32 and 64 bit (1.5x faster than ripple/bk for ~1.1-1.25x area).

The "front" column of the raw tables marks nearly every point: with only four
points per group and 8-18 % time spreads, a point is rarely beaten by more
than the band. ripple/bk time spreads (15-18 % on sky130) are the largest
seen so far: long serial chains are the most placement-sensitive.

Oddities (open):
- **16-bit ripple, sklansky and bk give identical netlists** (same area and
  cell count to the unit, on both PDKs; F2 periods equal for ripple/sklansky).
  The RTL is structurally different (checked: `addN_core` with `src()` per
  ARCH; copies addN__vc70669ab ripple, addN__v91e2150e sklansky,
  addN__v4549ebf4 bk). **Explained (step 22):** the structure survives our
  own synthesis but not the ORFS script. Plain yosys `synth -noabc` gives
  48 / 99 / 81 gates (ripple / sklansky / bk); the F1 rung (generic, `abc -g
  AND`) 292 / 315 / 308 cells. The ORFS sky130hd synth netlists
  (`rungs.synth/results/1_2_yosys.v`) are byte-identical apart from the
  module name: 50 `dfxtp_1` + 16 `fa_1`, a ripple chain of full-adder
  cells. Cause: ORFS `synth.tcl` runs a generic ABC pass (log 4.6) that
  re-derives the 16-bit sum function, then `extract_fa` (guarded only by
  `ADDER_MAP_FILE` being set) finds 16 full adders and maps them to the
  library FA cell. The hand-written prefix network is erased, so at 16 bit
  the ARCH option is not an option under this flow. Not checked: why 32/64
  bit escape this (presumably ABC does not collapse the larger function to
  a recognisable FA chain), and the asap7 netlists (equal areas suggest the
  same). Consequence for phase 1: an RTL architecture choice is only
  measurable if the flow keeps it; a run with `ADDER_MAP_FILE` unset or a
  kept hierarchy would show the real 16-bit differences.
- **ks64 is faster than ks32** on both nodes (sky130 F2 4524 vs 5405; asap7
  496 vs 594), with ks32 spread 0 %. Not explained; check the critical path
  of ks32 (maybe a different ABC mapping / buffering decision).

### mulN (ARCH array/wallace, STAGES 0-3, WIDTH 8/16)

STAGES changes latency (`latency_cycles` = STAGES + 2 in variant.json), so
configurations with different STAGES are not drop-in replacements; the
comparison below is at equal throughput (one product per cycle).

sky130hd @1500 (tool time 528 s; F2 band time 2.0 %, area 1.0 %; F3 band time 2.8 %, area 1.0 %):

| WIDTH | ARCH | STAGES | F2 ps | F2 area | F3 ps (spread) | F3 area |
|---|---|---|---|---|---|---|
| 8 | array | 0 | 7120 | 2261 | 7004 (5 %) | 2481 |
| 8 | array | 1 | 4798 | 2955 | 4908 (1 %) | 3037 |
| 8 | array | 2 | 3785 | 3606 | 3891 (2 %) | 3706 |
| 8 | array | 3 | 3785 | 4417 | 3910 (2 %) | 4526 |
| 8 | wallace | 0 | 5834 | 2397 | 6052 (4 %) | 2514 |
| 8 | wallace | 1 | 4971 | 2958 | 5118 (8 %) | 3037 |
| 8 | wallace | 2 | 3808 | 3819 | 3952 (2 %) | 3879 |
| 8 | wallace | 3 | 1712 | 4866 | 1844 (3 %) | 4986 |
| 16 | array | 0 | 12684 | 8548 | 13001 (3 %) | 8730 |
| 16 | array | 1 | 6468 | 10787 | 6872 (17 %) | 10865 |
| 16 | array | 2 | 5982 | 13664 | - | - |
| 16 | array | 3 | 4785 | 15719 | - | - |
| 16 | wallace | 0 | 7503 | 9488 | 8020 (1 %) | 9856 |
| 16 | wallace | 1 | 5819 | 10763 | 6286 (5 %) | 10822 |
| 16 | wallace | 2 | 5494 | 12949 | 6118 (6 %) | 13055 |
| 16 | wallace | 3 | 2700 | 15283 | 2717 (3 %) | 15629 |

Best per WIDTH group, sky130hd:
- high frequency: **wallace STAGES=3** (8: 1844 ps, 2.1x faster than the next;
  16: 2717 ps, 1.8x faster than array STAGES=3), area within ~10 % of the
  array STAGES=3 point.
- low area: **array STAGES=0** (8: F2 2261 vs wallace 2397, 6 %, above the
  1 % band; at F3 only 1 %; 16: 8730 vs 9856, 13 %).
- balanced: wallace STAGES=0 at 16 bit (1.7x faster than array0 for +13 %
  area); at 8 bit wallace0 (1.2x faster, +1-6 % area) or array STAGES=1.
- Oddities: array 8-bit STAGES=2 and 3 reach the same period (3785 ps):
  the third stage register buys nothing (stage boundaries in the array
  RTL likely leave the same longest segment; not checked). wallace
  STAGES 1-2 gain little over 0 at 16 bit; only STAGES=3 cuts the tree
  where it matters. array16 STAGES=1 has a 17 % F3 spread.

asap7 @400 (tool time 400 s; F2 band time 1.0 %, area 1.0 %; F3 band time 2.3 %, area 1.0 %):

| WIDTH | ARCH | STAGES | F2 ps | F2 area | F3 ps (spread) | F3 area |
|---|---|---|---|---|---|---|
| 8 | array | 0 | 669 | 34.0 | 685 (1 %) | 38.1 |
| 8 | array | 1 | 408 | 48.0 | 426 (1 %) | 51.6 |
| 8 | array | 2 | 312 | 59.0 | 324 (2 %) | 63.5 |
| 8 | array | 3 | 312 | 75.0 | 324 (1 %) | 79.7 |
| 8 | wallace | 0 | 555 | 37.0 | 568 (6 %) | 40.7 |
| 8 | wallace | 1 | 399 | 49.0 | 414 (3 %) | 52.6 |
| 8 | wallace | 2 | 340 | 62.0 | - | - |
| 8 | wallace | 3 | 196 | 80.0 | 199 (4 %) | 85.2 |
| 16 | array | 0 | 1344 | 113.0 | 1386 (1 %) | 119.2 |
| 16 | array | 1 | 722 | 165.0 | - | - |
| 16 | array | 2 | 618 | 215.0 | 641 (3 %) | 222.2 |
| 16 | array | 3 | 489 | 255.0 | - | - |
| 16 | wallace | 0 | 840 | 132.0 | 871 (1 %) | 139.7 |
| 16 | wallace | 1 | 627 | 159.0 | 663 (3 %) | 163.6 |
| 16 | wallace | 2 | 635 | 198.0 | - | - |
| 16 | wallace | 3 | 300 | 236.0 | 282 (5 %) | 242.5 |

Best per WIDTH group, asap7:
- high frequency: **wallace STAGES=3** (8: 199 ps, 1.6x faster than array
  STAGES=2/3; 16: F2 300 ps, 1.6x faster than array STAGES=3 at 489).
- low area: **array STAGES=0** (8: F2 34.0 vs wallace0 37.0, 9 %; F3 7 %;
  16: 113 vs 132, 14 %; F3 17 %).
- balanced: wallace STAGES=0 at 16 bit (1.6x faster than array0 for +17 %
  area); at 8 bit wallace0 (1.2x faster, +7 %) or array STAGES=1.
- Oddities: array 8-bit STAGES=2 and 3 again equal (312 ps), as on sky130.
  wallace STAGES=2 is off the front at both widths (16: no faster than
  STAGES=1 for +25 % area). At 16 bit wallace1 beats array1 in both time
  and area. wallace16 STAGES=3 F3 (282) is below its F2 (300).

**Node agreement:** the best choice per target is the same on both nodes
(high frequency wallace3, low area array0, balanced wallace0 at 16 bit).
Ratios move a little (sky130 HF lead 1.8-2.1x, asap7 1.6x; array0 area lead
6-13 % on sky130, 9-17 % on asap7), all well above the bands; no flip.

## 1.8 Sweeps: verilog-axi FIFO and register slice

Needed a perturb fix first (zuspec-synth ea44ee1): the verilog-axi files
carry `` `resetall``/`` `timescale``/`` `default_nettype`` (now passed through)
and instantiate modules from other files (references now renamed with the
suffix). Driver: `explore/results/sweep/run18.sh`.

### axififo (DEPTH 4/16/64, WRITE_DELAY, READ_DELAY 0/1), sky130hd @1500 ps

12/12 points, tool time 2578 s. Medians of k=3 (F2) / k=5 (F3), (spread).
Bands: F2 time 7.9 % area 1.0 %; F3 time 11.1 % area 1.5 %.

| DEPTH | WR_DLY | RD_DLY | F2 period ps | F2 area um2 | front | F3 period ps | F3 area um2 | F3 front |
|---|---|---|---|---|---|---|---|---|
| 4 | 0 | 0 | 5839 (41 %) | 17579 | yes | 1855 (7 %) | 17827 | yes |
| 4 | 1 | 0 | 5222 (38 %) | 19200 | yes | 2847 (5 %) | 20043 | |
| 4 | 0 | 1 | 8324 (5 %) | 19683 | | - | - | |
| 4 | 1 | 1 | 6716 (10 %) | 21406 | | - | - | |
| 16 | 0 | 0 | 5819 (4 %) | 52712 | | - | - | |
| 16 | 1 | 0 | 6086 (5 %) | 55707 | | - | - | |
| 16 | 0 | 1 | 6040 (5 %) | 56100 | | - | - | |
| 16 | 1 | 1 | 6319 (23 %) | 57400 | | - | - | |
| 64 | 0 | 0 | 3640 (7 %) | 192953 | yes | 3286 (15 %) | 201367 | |
| 64 | 1 | 0 | 3904 (6 %) | 194784 | near | 3199 (17 %) | 204347 | |
| 64 | 0 | 1 | 6368 (17 %) | 195325 | | - | - | |
| 64 | 1 | 1 | 7243 (9 %) | 196851 | | - | - | |

- F2 timing is not trustworthy here: F2 says DEPTH=4 is the *slowest*
  (5.2-8.3 ns, spreads up to 41 %), F3 says DEPTH=4/no-delay is the *fastest*
  (1.86 ns, 1.8x faster than DEPTH=64). Guess (unchecked): the unplaced
  synth netlist has unbuffered high-fanout nets (wide AXI data, pointer
  decode) whose slews dominate until placement's repair_design buffers them.
  So for these blocks only F3 period ranks; F2 area still ranks (spread <= 2 %).
- Area scales with DEPTH (4 -> 16 -> 64: 1 : 3.0 : 11); the delay registers
  add 4-10 % each.
- Best (sky130, F3): low area and high frequency both **DEPTH=4, no delay
  registers**. The FIFO depth is a functional choice (buffering), so the
  useful answer is per DEPTH: adding WRITE/READ_DELAY never helped the period
  at F2 within band, and at DEPTH=4 WRITE_DELAY=1 is 1.5x slower at F3.

### axififo, asap7 @400 ps

12/12 points, tool time 151 s (incremental; most F2 runs cached from step 23).
Bands: F2 time 3.9 % area 1.0 %; F3 time 6.3 % area 1.2 %.

| DEPTH | WR_DLY | RD_DLY | F2 period ps | F2 area um2 | front | F3 period ps | F3 area um2 | F3 front |
|---|---|---|---|---|---|---|---|---|
| 4 | 0 | 0 | 201 (0.5 %) | 335 | yes | 206 (6.3 %) | 343 | yes |
| 4 | 1 | 0 | 329 (5.8 %) | 361 | | - | - | |
| 4 | 0 | 1 | 799 (3.0 %) | 369 | | - | - | |
| 4 | 1 | 1 | 769 (15.6 %) | 402 | | - | - | |
| 16 | 0 | 0 | 254 (1.6 %) | 1015 | | - | - | |
| 16 | 1 | 0 | 327 (2.4 %) | 1049 | | - | - | |
| 16 | 0 | 1 | 701 (4.0 %) | 1073 | | - | - | |
| 16 | 1 | 1 | 675 (8.9 %) | 1095 | | - | - | |
| 64 | 0 | 0 | 299 (9.7 %) | 3752 | | - | - | |
| 64 | 1 | 0 | 349 (3.7 %) | 3788 | | - | - | |
| 64 | 0 | 1 | 736 (2.2 %) | 3788 | | - | - | |
| 64 | 1 | 1 | 735 (6.1 %) | 3839 | | - | - | |

- On asap7 F2 and F3 agree (201 vs 206 ps for the one front point, F2
  spreads <= 16 %): the F2/F3 inversion seen on sky130 does not appear here.
  DEPTH=4 with no delay registers dominates every other point at F2, so it is
  the only front point and the only one taken to F3.
- **Node agreement:** both nodes pick DEPTH=4, no delay registers, for low
  area and high frequency (sky130 by F3, asap7 by F2 and F3). The answer does
  not change with node.
- Delay registers make the FIFO *slower* at F2 on both nodes; READ_DELAY=1
  costs most (asap7 2.4-4x, sky130 up to 1.4x). Guess (unchecked): the
  delay stage is a skid/output register whose ready path stays combinational
  through it, lengthening an in-to-out path; the boundary timing below
  should show which group sets the period.

### axireg (verilog-axi register slice; ADDR/DATA/B_REG_TYPE 0/1/2), both nodes

`REG_TYPE`: 0 bypass (wires), 1 simple register (inserts bubble cycles:
half throughput), 2 skid buffer (full throughput). ADDR ties AW+AR, DATA
ties W+R. 26/26 legal points per node: the all-bypass config (all 0) is
excluded by a `legal` rule in `designs/axireg/space.json` because it is a
wire (F3 area 0) and dominated the front. axireg runs at **util 8 %**
(sweep `--util 8`): its 382 pins do not fit around a 40 % core (PPL-0024).

F2 area offset (sky130): F2 reports ~1400 um2 even for the wire config and
1613 for B=1-only, where F3 reports 0 and 319. Guess (unchecked): port-to-port
buffers yosys inserts that floorplanning removes. F2 area for axireg on
sky130 is shifted by ~1300-1400 um2; ranking is unaffected. On asap7 the
offset is small (B=1-only: F2 18, F3 9.5 um2).

sky130hd @1500 ps (tool time cached; bands F2 time 1.0 % area 1.0 %, F3 time 1.7 %):

| ADDR | DATA | B | F2 period ps | F2 area um2 | front | F3 period ps | F3 area um2 |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 1 | 1038 (2 %) | 1613 | yes | 950 (2 %) | 319 |
| 0 | 0 | 2 | 1228 | 1972 | | - | - |
| 0 | 1 | 0 | 1646 | 3258 | | - | - |
| 0 | 1 | 1 | 1625 | 3442 | | - | - |
| 0 | 1 | 2 | 1685 | 3794 | | - | - |
| 0 | 2 | 0/1/2 | 2856-3632 (to 31 %) | 6665-7183 | | - | - |
| 1 | 0/1 | 0/1/2 | 1864-1951 | 3754-6113 | | - | - |
| 1 | 2 | 0/1/2 | 2789-2856 | 8986-9508 | | - | - |
| 2 | 0/1 | 0/1/2 | 3381-3417 | 8110-10445 | | - | - |
| 2 | 2 | 0/1/2 | 2916-4459 (to 17 %) | 13342-13758 | | - | - |

asap7 @400 ps (tool time 1308 s; bands F2 time 3.2 % area 1.0 %, F3 time 8.8 %):

| ADDR | DATA | B | F2 period ps | F2 area um2 | front | F3 period ps | F3 area um2 |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 1 | 115 (4 %) | 18 | yes | 102 (4 %) | 9.5 |
| 0 | 0 | 2 | 146 | 25 | | - | - |
| 0 | 1 | 0 | 115 (6 %) | 54 | yes | 127 (3 %) | 66 |
| 0 | 1 | 1 | 116 (16 %) | 58 | near | 118 (7 %) | 72 |
| 0 | 1 | 2 | 147 | 64 | | - | - |
| 0 | 2 | 0/1/2 | 147-153 | 128-138 | | - | - |
| 1 | 0 | 0 | 112 (5 %) | 65 | yes | 123 (14 %) | 83 |
| 1 | 0 | 1 | 115 (8 %) | 69 | near | 129 (13 %) | 89 |
| 1 | 1 | 0 | 115 (17 %) | 105 | near | 129 (11 %) | 143 |
| 1 | 1 | 1 | 116 | 110 | | - | - |
| 1 | 0 | 2 | 141 (9 %) | 74 | | - | - |
| 1 | 1 | 2 | 127 | 114 | | - | - |
| 1 | 2 | 0/1/2 | 150-154 | 175-187 | | - | - |
| 2 | any | any | 153-156 | 159-275 | | - | - |

(Full per-config rows: `explore/results/sweep/axireg_<pdk>_<ps>.log`.)

- **Skid buffers (2) cost time and area on both nodes**: every channel group
  set to 2 is ~1.3x slower at F2 (asap7 ~150 vs ~115 ps; sky130 ADDR=2
  ~3400 vs ~1900 ps) and the largest area. Simple registers (1) are cheaper
  but halve throughput, so REG_TYPE is a functional/throughput choice, not
  a pure implementation one; the front mostly ranks "fewer registers".
- Best (both nodes, F3): low area and high frequency are both **B=1 only**
  (only the write-response channel registered): 950 ps / 319 um2 sky130,
  102 ps / 9.5 um2 asap7. Among configs that register the data path
  (the useful ones), asap7 F3 puts DATA=1 (118-127 ps) and ADDR=1 (123-129 ps)
  within band of each other (F3 band 8.8 %, spreads to 14 %).
- **Node agreement:** same winner on both nodes; sky130 F2 front has only
  that point, asap7 F2 front adds DATA=1-only and ADDR=1-only, with
  three more "near" (one more register group set to 1). The F2 vs F3 ordering among asap7's front points is within
  their spreads, so no ranking change above noise.

### Boundary timing (F3 front points, placed design)

`zuspec.synth.explore.boundary` (zuspec-synth 8273979) reruns F3 on each
sweep point that has an F3 entry (unperturbed config, at its F3 median
period, the sweep's util) and reports the worst slack per path group from
OpenROAD on the placed design. Output: `explore/results/sweep/boundary18.{log,json}`.
"min ps" = period - slack for that group.

| design / node | config | F3 period ps | in2reg slack / min | reg2reg slack / min | reg2out slack / min | in2out slack | limiting |
|---|---|---|---|---|---|---|---|
| axififo sky130 | DEPTH=4 | 1855 | 248 / 1544 | 74 / 1781 | 519 / 1206 | 1109 | reg2reg |
| axififo sky130 | DEPTH=4 WR_DLY=1 | 2847 | 805 / 1840 | -18 / 2865 | 1082 / 1494 | 1708 | reg2reg |
| axififo sky130 | DEPTH=64 | 3286 | 306 / 2904 | 136 / 3150 | 1077 / 1939 | 1971 | reg2reg |
| axififo sky130 | DEPTH=64 WR_DLY=1 | 3199 | 204 / 2943 | 154 / 3045 | 1183 / 1721 | 1919 | reg2reg |
| axififo asap7 | DEPTH=4 | 206 | 19 / 182 | 3 / 203 | 26 / 174 | 123 | reg2reg |
| axireg sky130 | B=1 | 950 | 22 / 923 | 2 / 948 | 230 / 663 | 569 | reg2reg |
| axireg asap7 | B=1 | 102 | 25 / 70 | 0 / 102 | 12 / 87 | 61 | reg2reg |
| axireg asap7 | DATA=1 B=1 | 118 | 36 / 73 | 1 / 117 | 1 / 117 | 71 | reg2reg |
| axireg asap7 | ADDR=1 | 123 | 31 / 84 | 3 / 120 | 3 / 120 | 74 | reg2out |
| axireg asap7 | DATA=1 | 127 | 42 / 75 | -0 / 127 | 0 / 126 | 76 | reg2reg |
| axireg asap7 | ADDR=1 DATA=1 | 129 | 33 / 88 | 6 / 123 | 5 / 122 | 77 | reg2reg |
| axireg asap7 | ADDR=1 B=1 | 129 | 37 / 82 | 2 / 127 | 6 / 122 | 77 | reg2reg |

- **reg2reg sets the period everywhere** (one asap7 axireg point ties
  reg2out within 1 ps). The asap7 DEPTH=4 FIFO confirms the earlier manual
  check (reg2reg -1 ps at 209; here +3 at 206). in2out (combinational
  ready/valid passthrough) always has the most slack, so it is never the
  limit. (The tool's in2out "min period" column reads ~0 and is left out:
  it does not mean anything for a path with no register; unchecked why.)
- In the axireg register slices reg2out is within a few ps of reg2reg on
  asap7: the registered outputs drive the ports through little logic, so
  the slice is limited by its own flop-to-flop/flop-to-port paths, not by
  the AXI handshake.
- **sky130 axififo F2-vs-F3 inversion:** the boundary groups do not explain
  it: at F3 the DEPTH=4 FIFO's in2out and reg2out paths have 0.5-1.1 ns of
  slack, so the 5.2-8.3 ns F2 periods are not boundary paths that F3 also
  sees. The guess stays: F2's unplaced netlist has unbuffered high-fanout
  nets that placement's repair_design fixes; DEPTH=64 has more logic depth
  but buffered fanout. Checking it needs F2's critical path (not done).
- WRITE_DELAY=1 at DEPTH=4 (sky130) moves the limit to a longer reg2reg
  path (2865 ps), not to a boundary: the delay register adds logic between
  flops rather than shortening a port path.

## 1.9 Pareto fronts and best configuration per target

Tool: zuspec-synth `explore/fronts.py` (7f895c6):
`direnv exec . python -m zuspec.synth.explore.fronts --out explore/results/phase1
--json explore/results/phase1/picks.json explore/results/sweep/<d>_<pdk>_<ps>.json ..`.
Plots (no matplotlib in the venv, so hand-written SVG):
`explore/results/phase1/<d>[_<group>]_<pdk>.svg`, area vs time per functional
group; F3 medians filled with replicate min..max bars, F2-only points hollow,
strict F3 front in red.

Rules. Time = period / bits_per_cycle (crcN: per bit; mulN: per output bit,
2*WIDTH, so within a WIDTH group it ranks like period). Picks are on F3
medians among the points that have F3 (F3 was run on every point within the
F2 band of the front, so every candidate has it). Targets: low area = min
area; high frequency = min time; balanced = min area x time. A tie is any
other config within the design's own F3 band of the best score (area band,
time band, or both combined). "F2 pick" is shown where F2 alone would pick
differently.

| design | group | node | target | best (F3) | time ps | area um2 | ties within band | F2 pick if different |
|---|---|---|---|---|---|---|---|---|
| addN | WIDTH=16 | sky130hd | area | ARCH=ripple | 6888 | 1509 | ARCH=sklansky; ARCH=bk |  |
| addN | WIDTH=16 | sky130hd | balanced | ARCH=ks | 4993 | 1992 | ARCH=ripple; ARCH=bk; ARCH=sklansky | ARCH=ripple |
| addN | WIDTH=16 | sky130hd | freq | ARCH=ks | 4993 | 1992 | - |  |
| addN | WIDTH=32 | sky130hd | area | ARCH=ripple | 14596 | 2970 | - |  |
| addN | WIDTH=32 | sky130hd | balanced | ARCH=ks | 5808 | 4397 | - |  |
| addN | WIDTH=32 | sky130hd | freq | ARCH=ks | 5808 | 4397 | - |  |
| addN | WIDTH=64 | sky130hd | area | ARCH=ripple | 26281 | 5893 | - |  |
| addN | WIDTH=64 | sky130hd | balanced | ARCH=ks | 4914 | 9146 | - |  |
| addN | WIDTH=64 | sky130hd | freq | ARCH=ks | 4914 | 9146 | - |  |
| addN | WIDTH=16 | asap7 | area | ARCH=ripple | 640 | 30 | ARCH=sklansky; ARCH=bk |  |
| addN | WIDTH=16 | asap7 | balanced | ARCH=ks | 383 | 36 | - |  |
| addN | WIDTH=16 | asap7 | freq | ARCH=ks | 383 | 36 | - |  |
| addN | WIDTH=32 | asap7 | area | ARCH=bk | 1118 | 57 | - |  |
| addN | WIDTH=32 | asap7 | balanced | ARCH=ks | 611 | 73 | - |  |
| addN | WIDTH=32 | asap7 | freq | ARCH=ks | 611 | 73 | - |  |
| addN | WIDTH=64 | asap7 | area | ARCH=ripple | 2311 | 113 | ARCH=bk | ARCH=bk |
| addN | WIDTH=64 | asap7 | balanced | ARCH=ks | 529 | 154 | - |  |
| addN | WIDTH=64 | asap7 | freq | ARCH=ks | 529 | 154 | - |  |
| mulN | WIDTH=8 | sky130hd | area | ARCH=array,STAGES=0 | 438 | 2481 | - |  |
| mulN | WIDTH=8 | sky130hd | balanced | ARCH=wallace,STAGES=3 | 115 | 4986 | - |  |
| mulN | WIDTH=8 | sky130hd | freq | ARCH=wallace,STAGES=3 | 115 | 4986 | - |  |
| mulN | WIDTH=16 | sky130hd | area | ARCH=array,STAGES=0 | 406 | 8730 | - |  |
| mulN | WIDTH=16 | sky130hd | balanced | ARCH=wallace,STAGES=3 | 85 | 15629 | - |  |
| mulN | WIDTH=16 | sky130hd | freq | ARCH=wallace,STAGES=3 | 85 | 15629 | - |  |
| mulN | WIDTH=8 | asap7 | area | ARCH=array,STAGES=0 | 43 | 38 | - |  |
| mulN | WIDTH=8 | asap7 | balanced | ARCH=wallace,STAGES=3 | 12 | 85 | - |  |
| mulN | WIDTH=8 | asap7 | freq | ARCH=wallace,STAGES=3 | 12 | 85 | - |  |
| mulN | WIDTH=16 | asap7 | area | ARCH=array,STAGES=0 | 43 | 119 | - |  |
| mulN | WIDTH=16 | asap7 | balanced | ARCH=wallace,STAGES=3 | 9 | 242 | - |  |
| mulN | WIDTH=16 | asap7 | freq | ARCH=wallace,STAGES=3 | 9 | 242 | - |  |
| crcN | - | sky130hd | area | DW=1 | 1393 | 2415 | - |  |
| crcN | - | sky130hd | balanced | DW=32 | 116 | 6142 | - |  |
| crcN | - | sky130hd | freq | DW=64 | 102 | 11022 | - |  |
| crcN | - | asap7 | area | DW=1 | 141 | 41 | - |  |
| crcN | - | asap7 | balanced | DW=32 | 13 | 102 | - |  |
| crcN | - | asap7 | freq | DW=64 | 11 | 168 | - |  |
| axififo | - | sky130hd | area | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - |  |
| axififo | - | sky130hd | balanced | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - | DEPTH=4,WRITE_DELAY=1,READ_DELAY=0 |
| axififo | - | sky130hd | freq | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - | DEPTH=64,WRITE_DELAY=0,READ_DELAY=0 |
| axififo | - | asap7 | area | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |
| axififo | - | asap7 | balanced | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |
| axififo | - | asap7 | freq | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |
| axireg | - | sky130hd | area | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | sky130hd | balanced | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | sky130hd | freq | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | asap7 | area | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - |  |
| axireg | - | asap7 | balanced | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - |  |
| axireg | - | asap7 | freq | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - | ADDR_REG_TYPE=1,DATA_REG_TYPE=0,B_REG_TYPE=0 |

Reading:
- addN: ks for high frequency and balanced at every width on both nodes;
  low area ripple, except asap7 32-bit (bk) and asap7 64-bit (ripple tied
  with bk, F2 picks bk). At 16 bit ripple/sklansky/bk tie for low area on
  both nodes, and on sky130 (band 14.5 %) all four tie for balanced.
  Balanced by area x time is ks, not the sklansky named by eye in 1.7:
  ks's speed lead outweighs its area. asap7 32-bit ripple was off the F2
  front (bk smaller and faster at F2), so it had no F3 to compete with.
- mulN: array STAGES=0 for low area, wallace STAGES=3 for high frequency,
  on both nodes and widths, no ties. Balanced by area x time is wallace3
  (the 1.7 text named wallace0 by eye; the product metric favours the
  deepest pipeline because time per bit falls faster than area rises).
  Latency (2+STAGES cycles) is not in the score.
- crcN: DW=1 / DW=32 / DW=64 for low area / balanced / high frequency on
  both nodes; no ties.
- axififo: DEPTH=4 with no delay registers wins all three targets on both
  nodes at F3; F2 disagrees on sky130 (F2 period does not rank these blocks,
  see 1.8). DEPTH is a functional choice in practice (buffering), so this
  says only that the smallest buffer is also the fastest.
- axireg: B_REG_TYPE=1 alone (others bypassed) wins all targets on both
  nodes. On sky130 only that one point reached F3 (it dominates the rest at
  F2 by more than the band), so ties there are not measurable. The score
  ignores throughput: REG_TYPE=1 inserts bubble cycles (half rate), so a
  full-rate design would pick from the type 0/2 points instead; registering more channels buys nothing
  at F3 here because the limit is reg2reg inside (1.8 boundary timing).
- Node agreement: the pick per target is the same on sky130hd and asap7 for
  mulN, crcN, axififo and axireg, and for addN high-frequency/balanced. The
  only node difference is addN low area at 32/64 bit (ripple on sky130, bk
  on asap7 at 32; tie at 64), which is the item for the 1.11 verdict.

## 1.10 Width scaling, fitted and checked on held-out widths

Tool: zuspec-synth `explore/widthfit.py` (e27b76a). Full tables:
`explore/results/phase1/widthfit.md` (and `.json`).

- Functional width only: addN `WIDTH` (trained on 16/32/64, held out 24 and
  48) and mulN `WIDTH` (trained on 8/16, held out 12). crcN `DW` is an
  implementation choice and is not fitted. mulN 24 was dropped: one sky130
  synthesis of a 24-bit multiplier ran >10 min, and the set (~70 runs) would
  have broken the ~1 h stop rule. So mulN is interpolation from two points
  (both models fit them exactly; no residual check).
- Held-out sweeps: F2 only, k=3 perturbed replicates
  (`explore/results/sweep/run110.sh`, `<d>_<pdk>_<ps>_w<w>.json`), ~13 min
  tool time; all 24 new configurations pass their testbenches.
- Per family (configuration minus WIDTH), on F2 medians, two models:
  `prior` y = a f(W) + b with f from the structure (ripple: area, period ~ W;
  Sklansky/KS: area ~ W log2 W, period ~ log2 W; BK: area ~ W, period ~ log2 W;
  multiplier: area ~ W^2, period ~ W (array) or log2 W (Wallace)), and `pow`
  y = c W^k with no structure.

| design | pdk | metric | band % | prior median / max abs err % | pow median / max |
|---|---|---|---|---|---|
| addN | sky130hd | area | 1.0 | 2.1 / 4.9 | 1.1 / 7.3 |
| addN | sky130hd | period | 12.2 | 6.4 / 24.5 | 5.9 / 15.0 |
| addN | asap7 | area | 1.0 | 2.1 / 3.5 | 2.2 / 5.2 |
| addN | asap7 | period | 4.5 | 8.0 / 23.3 | 5.2 / 25.2 |
| mulN | sky130hd | area | 1.0 | 3.0 / 6.9 | 2.6 / 6.1 |
| mulN | sky130hd | period | 2.0 | 17.9 / 25.2 | 18.5 / 26.2 |
| mulN | asap7 | area | 1.0 | 2.1 / 7.1 | 2.9 / 4.7 |
| mulN | asap7 | period | 1.0 | 11.9 / 17.4 | 10.1 / 17.5 |

(8 held-out points per row: 4 adders x 2 widths, or 8 multipliers x 1 width.)

Reading:

- Area extrapolates to a few percent (median 1-3 %, worst 7 %), outside the
  1 % area band but small next to the differences between architectures.
- Period does not: median 6-18 %, worst 25 %, mostly outside the band. The
  multiplier at 12 bit is 10-25 % faster than the line from 8 to 16 bit on
  both nodes, for every family (all errors positive). The structural prior
  is no better than a bare power law.
- Using the RTL's level count, `ceil(log2 W)`, for prefix-adder period was
  tried after seeing the data and was worse (median 12-21 %, worst 60 %: BK at
  24 bit is predicted as slow as 32 bit, but synthesis makes it faster), so
  the synthesized depth does not follow the RTL's prefix structure; the
  first prior (log2 W) is kept.
- The picks still come out right: at every held-out width, node and metric
  (12 cases), the family with the lowest predicted area or period is the
  measured best or within its band (area: ripple on sky130, bk/ripple tie on
  asap7; period: ks; multiplier: array/0 stages for area, wallace/3 stages for
  period). The gaps between architectures are larger than the fit error.
- So: for choosing an architecture at an unseen width, a fit from three
  widths is enough here; for predicting a timing number, it is not
  (expect +-25 %), and a held-out width should be run.

## 1.11 Verdict

Question (exploration.md §7, phase 1 exit): on at least half of the designs,
does the best variant differ between targets or nodes by more than the noise
band? Computed from `explore/results/phase1/picks.json` by
`explore/results/phase1/verdict.py` (`python3 explore/results/phase1/verdict.py`).
"Changes with target" = the best config for one target is neither best nor
in the tie set (within the design's own F3 band) for another target.
"Changes with node" = same group and target, and neither node's best is
best/tied on the other node.

| Design | Picks (low area / balanced / high freq), both nodes | Target changes pick | Node changes pick |
|---|---|---|---|
| addN | ripple (bk asap7 32b; ripple~bk asap7 64b) / ks / ks | yes, every width and node (area vs freq; sky130 16b balanced is a 4-way tie) | 32 bit low area only (ripple vs bk; asap7 ripple off the F2 front) |
| mulN | array STAGES=0 / wallace STAGES=3 / wallace STAGES=3 | yes, both widths and nodes, no ties | no |
| crcN | DW=1 / DW=32 / DW=64 | yes, both nodes, no ties | no |
| axififo | DEPTH=4, no delay regs (all targets) | no | no |
| axireg | B_REG_TYPE=1 only (all targets) | no | no |

**Exit met: 3 of 5 designs** (addN, mulN, crcN) change their best
configuration with target by more than the noise band. The change with
**node** is almost absent: one cell (addN 32-bit low area) out of 24 (8 groups x 3 targets)
target x group comparisons.

Caveats:
- The target changes are the textbook ones (ripple vs prefix, array vs
  pipelined Wallace, narrow vs wide CRC). The sweeps confirm them with
  margins over noise; they do not find anything a designer would not guess.
- The balanced score (area x time) ignores latency (mulN 2+STAGES cycles)
  and throughput (axireg REG_TYPE=1 inserts bubbles, half rate). With
  throughput in the objective, axireg would pick among type 0/2 points and
  could change with target; that is not measured here.
- axireg sky130: only one point reached F3 (it dominated the rest at F2 by
  more than the band), so ties are not measurable there.
- axififo DEPTH is functional in practice (buffering); its "pick" only says
  the smallest buffer is also fastest.
- One clock target per node (sky130hd 1500 ps, asap7 400 ps); "target" here
  is the objective, not a sweep of clock periods.
- Width fits (1.10) are from 3 widths (addN) and 2 (mulN, sky130/asap7);
  picks at held-out widths agreed with the fitted picks in all 12 cases.

What this means for phase 2 (search against ground truth): the exhaustive
answers exist and are above noise for addN, mulN, crcN, so they are usable
ground truth; but the spaces are small (4-27 points) and the picks are
node-invariant, so a search can only show its worth on larger spaces or
with the "meet target, then minimise" objective including latency and
throughput. The axi blocks need a throughput term before they say anything.
