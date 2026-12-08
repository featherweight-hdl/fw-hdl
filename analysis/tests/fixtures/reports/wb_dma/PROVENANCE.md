# wb_dma report fixtures

Produced 2026-12-07 by `analysis/flows/wb_dma/ref_reports.sh` (driven by
`analysis/flows/wb_dma/flow.yaml`), then trimmed with `trim_sta.py`.

## Design and tools

- RTL: freecores wb_dma (`packages/wb_dma/rtl/verilog`, ivpm cache 56126339), top
  `wb_dma_top`, the reference bench's parameters: `rf_addr=11 pri_sel=1 ch_count=4
  ch0..3_conf=15`. Each file wrapped in `` `begin_keywords "1364-2001" `` (port named `int`).
- Yosys 0.71 (b4c586fd3) with `read_slang -D SYNTHESIS --ignore-timing`.
- OpenSTA 3.2.0 (`packages/openroad-bin/bin/sta`).
- Liberty: sky130_fd_sc_hd__tt_025C_1v80.lib.

## Commands

```
export IVPM_PACKAGES=$PWD/packages PATH=$PWD/packages/python/bin:$PATH
cd analysis/flows/wb_dma && dfm run ref-reports       # or: ./ref_reports.sh all <outdir>
python3 -I trim_sta.py <rundir>/ref_sta.txt <rundir>/ref_sta.json <fixtures> \
    --keep core_clock=100 --keep '*=20'
```

- synth: `synth -flatten; dfflibmap; abc -D 10000 -liberty; opt_clean; setundef -zero;
  hilomap -singleton; write_verilog -noattr` (netlist not kept: 1.5 MB).
- sta: SDC `ref.sdc` (10 ns on `clk_i`, I/O delays 2 ns on a virtual clock: S5 tier A
  values), `report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1
  -fields {slew cap input_pins net fanout} -digits 3`, `report_wns`, `report_tns`,
  `report_clock_min_period`; the same report_checks with `-format json`.
- area: `read_slang --keep-hierarchy`, `synth` (no flatten), dfflibmap/abc,
  `stat -liberty` (S5 `area_by_block.sh` recipe, all modules kept).

## Files

| File | What |
|---|---|
| `ref_sta.txt` | 100 worst core_clock paths, 20 each of asynchronous and vclk_core_clock, then wns/tns/min period |
| `ref_sta.json` | the same paths, OpenSTA `-format json` (units: seconds, farads) |
| `ref_regs.txt` | every flop/latch: `instance cell output_pin net`; the net is the RTL register bit (`u0.csr_r[0]`) |
| `ref_flat_stat.txt` | `stat -liberty` of the flat netlist the STA ran on |
| `ref_area.txt` | `stat -liberty` per module instance, hierarchy kept |
| `ref.sdc` | the constraints |
| `orfs_ref/1_report.log`, `orfs_ref/qor.json` | S5's ORFS tier-A run (`/packets/featherweight-ip/fw-wb-dma`, commit 2af7ae3, `rundir/org.fwip.wb_dma.sky130-ref-report`), unmodified |

## Numbers (for checking a re-run)

- Flat: 7608 cells, 84961 um^2; 1780 flops + 204 latches (`lpflow_inputisolatch`, all in
  `u1` = wb_dma_ch_sel: adr0/adr1/am0/am1/pointer/pointer_s/txsz/csr/ndr/valid_sel).
- WNS -10.809 ns, TNS -3411.446 ns, core_clock min period 20.81 ns. Worst path starts at
  `u2.state` (wb_dma_de) through a 139-fanout nor4: no buffering in this flow.
- Hierarchy kept: 142622 um^2 total; ch_sel 43537, each ch_rf ~13.7k, rf 11612, de 8441.
  Larger than flat because constants from the 27 unused channels don't cross module
  boundaries; use for ratios inside a module, not between ch_sel/rf and the rest.
- ORFS (different script, with buffering): 90689 um^2, 8673 cells, 1987 ff, WNS -6.27 ns.
  Totals differ from this flow; the analysis uses ratios and paths.
