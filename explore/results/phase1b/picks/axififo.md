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
| axififo | - | sky130hd | area | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - |  |
| axififo | - | sky130hd | balanced | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - | DEPTH=4,WRITE_DELAY=1,READ_DELAY=0 |
| axififo | - | sky130hd | freq | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - | DEPTH=64,WRITE_DELAY=0,READ_DELAY=0 |
| axififo | - | asap7 | area | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |
| axififo | - | asap7 | balanced | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |
| axififo | - | asap7 | freq | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - |  |

| design | group | node | objective | meet F3/F2 | pick (F3) | period ps | area um2 | ties | area pick (no targets) | F2 pick if different |
|---|---|---|---|---|---|---|---|---|---|---|
| axififo | - | sky130hd | period | 0/0 | none | | | | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
| axififo | - | sky130hd | nowait | 2/3 | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 1855 | 17827 | - | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
| axififo | - | sky130hd | nowait_p | 0/0 | none | | | | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
| axififo | - | asap7 | period | 1/6 | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
| axififo | - | asap7 | nowait | 1/3 | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
| axififo | - | asap7 | nowait_p | 1/3 | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 | 206 | 343 | - | DEPTH=4,WRITE_DELAY=0,READ_DELAY=0 |  |
