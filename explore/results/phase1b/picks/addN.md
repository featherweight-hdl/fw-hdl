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

| design | group | node | objective | meet F3/F2 | pick (F3) | period ps | area um2 | ties | area pick (no targets) | F2 pick if different |
|---|---|---|---|---|---|---|---|---|---|---|
| addN | WIDTH=16 | sky130hd | period | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=16 | sky130hd | lat2ns | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=32 | sky130hd | period | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=32 | sky130hd | lat2ns | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=64 | sky130hd | period | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=64 | sky130hd | lat2ns | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=16 | asap7 | period | 1/1 | ARCH=ks | 383 | 36 | - | ARCH=ripple |  |
| addN | WIDTH=16 | asap7 | lat2ns | 4/4 | ARCH=ripple | 640 | 30 | ARCH=sklansky; ARCH=bk | ARCH=ripple |  |
| addN | WIDTH=32 | asap7 | period | 0/0 | none | | | | ARCH=bk |  |
| addN | WIDTH=32 | asap7 | lat2ns | 2/2 | ARCH=sklansky | 792 | 63 | - | ARCH=bk |  |
| addN | WIDTH=64 | asap7 | period | 0/0 | none | | | | ARCH=ripple |  |
| addN | WIDTH=64 | asap7 | lat2ns | 1/1 | ARCH=ks | 529 | 154 | - | ARCH=ripple |  |
