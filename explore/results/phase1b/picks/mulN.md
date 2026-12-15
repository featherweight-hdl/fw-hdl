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

| design | group | node | objective | meet F3/F2 | pick (F3) | period ps | area um2 | ties | area pick (no targets) | F2 pick if different |
|---|---|---|---|---|---|---|---|---|---|---|
| mulN | WIDTH=8 | sky130hd | period | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | sky130hd | lat2 | 2/2 | ARCH=array,STAGES=0 | 7004 | 2481 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | sky130hd | lat3 | 4/4 | ARCH=array,STAGES=0 | 7004 | 2481 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | sky130hd | lat2_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | sky130hd | lat3_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | sky130hd | period | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | sky130hd | lat2 | 2/2 | ARCH=array,STAGES=0 | 13001 | 8730 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | sky130hd | lat3 | 4/4 | ARCH=array,STAGES=0 | 13001 | 8730 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | sky130hd | lat2_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | sky130hd | lat3_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | asap7 | period | 3/5 | ARCH=array,STAGES=2 | 324 | 64 | - | ARCH=array,STAGES=0 | ARCH=wallace,STAGES=1 |
| mulN | WIDTH=8 | asap7 | lat2 | 2/2 | ARCH=array,STAGES=0 | 685 | 38 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | asap7 | lat3 | 4/4 | ARCH=array,STAGES=0 | 685 | 38 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | asap7 | lat2_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=8 | asap7 | lat3_p | 0/1 | none | | | | ARCH=array,STAGES=0 | ARCH=wallace,STAGES=1 |
| mulN | WIDTH=16 | asap7 | period | 1/1 | ARCH=wallace,STAGES=3 | 282 | 242 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | asap7 | lat2 | 2/2 | ARCH=array,STAGES=0 | 1386 | 119 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | asap7 | lat3 | 3/4 | ARCH=array,STAGES=0 | 1386 | 119 | - | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | asap7 | lat2_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
| mulN | WIDTH=16 | asap7 | lat3_p | 0/0 | none | | | | ARCH=array,STAGES=0 |  |
