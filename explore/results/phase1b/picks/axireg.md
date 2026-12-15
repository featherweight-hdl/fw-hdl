[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/packages/packages.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/yosys/yosys/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/nextpnr/nextpnr/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/openroad-bin/openroad-bin/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/verilator/verilator/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/iverilog/iverilog/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/xezim/xezim/export.envrc
[mdirenv: loading /packets/featherweight-hdl/fw-hdl-gpform/packages/python/python/export.envrc
| design | group | node | target | best (F3) | time ps | area um2 | ties within band | F2 pick if different |
|---|---|---|---|---|---|---|---|---|
| axireg | - | sky130hd | area | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | sky130hd | balanced | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | sky130hd | freq | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - |  |
| axireg | - | asap7 | area | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - |  |
| axireg | - | asap7 | balanced | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - |  |
| axireg | - | asap7 | freq | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - | ADDR_REG_TYPE=1,DATA_REG_TYPE=0,B_REG_TYPE=0 |

| design | group | node | objective | meet F3/F2 | pick (F3) | period ps | area um2 | ties | area pick (no targets) | F2 pick if different |
|---|---|---|---|---|---|---|---|---|---|---|
| axireg | - | sky130hd | period | 1/2 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 |  |
| axireg | - | sky130hd | tp1 | 0/7 | none | | | | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=2 (no F3) |
| axireg | - | sky130hd | dtp1 | 1/17 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 950 | 319 | - | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 |  |
| axireg | - | sky130hd | tp1_p | 0/1 | none | | | | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=2 (no F3) |
| axireg | - | asap7 | period | 6/26 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 |  |
| axireg | - | asap7 | tp1 | 0/7 | none | | | | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=2 (no F3) |
| axireg | - | asap7 | dtp1 | 3/17 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | 102 | 10 | - | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 |  |
| axireg | - | asap7 | tp1_p | 0/7 | none | | | | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=1 | ADDR_REG_TYPE=0,DATA_REG_TYPE=0,B_REG_TYPE=2 (no F3) |
