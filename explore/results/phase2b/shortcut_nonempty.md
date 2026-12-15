[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/packages/packages.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/yosys/yosys/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/nextpnr/nextpnr/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/openroad-bin/openroad-bin/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/verilator/verilator/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/iverilog/iverilog/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/xezim/xezim/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/python/python/export.envrc

Shortcut check: configs whose area is identical at every period of their group: 574; differing: 2

| algorithm | syntheses, each period alone | with shortcut | saved |
|---|---|---|---|
| random | 975.5 | 454.5 | 53% |
| descent | 649 | 438.5 | 32% |
| descent_h | 694.5 | 446 | 36% |
| local | 486 | 301 | 38% |
| tpe | 515.5 | 341.5 | 34% |
| solver | 586.5 | 343.5 | 41% |
(4 groups; sum over groups of the median over seeds; runs stop at the band, or at the end of the space when nothing fits)
