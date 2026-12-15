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
| crcN | - | sky130hd | area | DW=1 | 1393 | 2415 | - |  |
| crcN | - | sky130hd | balanced | DW=32 | 116 | 6142 | - |  |
| crcN | - | sky130hd | freq | DW=64 | 102 | 11022 | - |  |
| crcN | - | asap7 | area | DW=1 | 141 | 41 | - |  |
| crcN | - | asap7 | balanced | DW=32 | 13 | 102 | - |  |
| crcN | - | asap7 | freq | DW=64 | 11 | 168 | - |  |

| design | group | node | objective | meet F3/F2 | pick (F3) | period ps | area um2 | ties | area pick (no targets) | F2 pick if different |
|---|---|---|---|---|---|---|---|---|---|---|
| crcN | - | sky130hd | period | 1/1 | DW=1 | 1393 | 2415 | - | DW=1 |  |
| crcN | - | sky130hd | t300 | 3/3 | DW=8 | 1915 | 3227 | - | DW=1 |  |
| crcN | - | sky130hd | t120 | 2/2 | DW=32 | 3726 | 6142 | - | DW=1 |  |
| crcN | - | sky130hd | t30 | 0/0 | none | | | | DW=1 |  |
| crcN | - | sky130hd | t10 | 0/0 | none | | | | DW=1 |  |
| crcN | - | asap7 | period | 2/2 | DW=1 | 141 | 41 | - | DW=1 |  |
| crcN | - | asap7 | t300 | 4/4 | DW=1 | 141 | 41 | - | DW=1 |  |
| crcN | - | asap7 | t120 | 3/3 | DW=8 | 224 | 55 | - | DW=1 |  |
| crcN | - | asap7 | t30 | 3/3 | DW=8 | 224 | 55 | - | DW=1 |  |
| crcN | - | asap7 | t10 | 0/0 | none | | | | DW=1 |  |
