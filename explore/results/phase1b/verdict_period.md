| design | node | group | objective | F | pick per period, tight -> loose (ties) | differs | reranks |
|---|---|---|---|---|---|---|---|
| addN | asap7 | WIDTH=16 | area | F3 | 315: none ; 500: ARCH=ks ; 800: ARCH=sklansky (+2) ; 1250: ARCH=sklansky (+2) ; 2000: ARCH=sklansky (+2) | yes | yes |
| addN | asap7 | WIDTH=16 | area | F2 | 315: none ; 500: ARCH=ks ; 800: ARCH=sklansky (+2) ; 1250: ARCH=sklansky (+2) ; 2000: ARCH=sklansky (+2) | yes | yes |
| addN | asap7 | WIDTH=24 | area | F3 | 500: none ; 800: ARCH=sklansky ; 1250: ARCH=bk (+1) ; 2000: ARCH=bk (+1) | yes | yes |
| addN | asap7 | WIDTH=24 | area | F2 | 500: none ; 800: ARCH=sklansky ; 1250: ARCH=bk (+1) ; 2000: ARCH=bk (+1) | yes | yes |
| addN | asap7 | WIDTH=32 | area | F3 | 500: none ; 800: ARCH=ks ; 1250: ARCH=bk ; 2000: ARCH=bk | yes | yes |
| addN | asap7 | WIDTH=32 | area | F2 | 500: none ; 800: ARCH=ks ; 1250: ARCH=bk ; 2000: ARCH=bk | yes | yes |
| addN | asap7 | WIDTH=48 | area | F3 | 500: none ; 800: ARCH=ks ; 1250: ARCH=ks ; 2000: ARCH=ripple (+1) | yes | yes |
| addN | asap7 | WIDTH=48 | area | F2 | 500: none ; 800: ARCH=ks ; 1250: ARCH=ks ; 2000: ARCH=ripple (+1) | yes | yes |
| addN | asap7 | WIDTH=64 | area | F3 | 500: none ; 800: ARCH=ks ; 1250: ARCH=ks ; 2000: ARCH=sklansky | yes | yes |
| addN | asap7 | WIDTH=64 | area | F2 | 500: ARCH=ks ; 800: ARCH=ks ; 1250: ARCH=ks ; 2000: ARCH=sklansky | yes | yes |
| addN | sky130hd | WIDTH=16 | area | F3 | 4000: none ; 6300: ARCH=ks ; 10000: ARCH=sklansky (+2) ; 16000: ARCH=sklansky (+2) ; 25000: ARCH=sklansky (+2) | yes | yes |
| addN | sky130hd | WIDTH=16 | area | F2 | 4000: none ; 6300: ARCH=ks ; 10000: ARCH=sklansky (+2) ; 16000: ARCH=sklansky (+2) ; 25000: ARCH=sklansky (+2) | yes | yes |
| addN | sky130hd | WIDTH=24 | area | F3 | 6300: ARCH=ks ; 10000: ARCH=sklansky ; 16000: ARCH=ripple ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=24 | area | F2 | 6300: ARCH=ks ; 10000: ARCH=bk ; 16000: ARCH=ripple ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=32 | area | F3 | 6300: ARCH=ks ; 10000: ARCH=sklansky ; 16000: ARCH=ripple ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=32 | area | F2 | 6300: ARCH=ks ; 10000: ARCH=sklansky ; 16000: ARCH=ripple ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=48 | area | F3 | 6300: ARCH=ks ; 10000: ARCH=ks ; 16000: ARCH=sklansky ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=48 | area | F2 | 6300: ARCH=ks ; 10000: ARCH=ks ; 16000: ARCH=sklansky ; 25000: ARCH=ripple | yes | yes |
| addN | sky130hd | WIDTH=64 | area | F3 | 4000: none ; 6300: ARCH=ks ; 10000: ARCH=ks ; 16000: ARCH=ks ; 25000: ARCH=bk | yes | yes |
| addN | sky130hd | WIDTH=64 | area | F2 | 4000: none ; 6300: ARCH=ks ; 10000: ARCH=ks ; 16000: ARCH=ks ; 25000: ARCH=ripple | yes | yes |
| axififo | asap7 | DEPTH=16 | area | F3 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=16 | area | F2 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=16 | no AW/AR wait | F3 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=16 | no AW/AR wait | F2 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=4 | area | F3 | 200: none ; 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=4 | area | F2 | 200: READ_DELAY=0,WRITE_DELAY=0 ; 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=4 | no AW/AR wait | F3 | 200: none ; 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=4 | no AW/AR wait | F2 | 200: READ_DELAY=0,WRITE_DELAY=0 ; 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=64 | area | F3 | 315: none ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=64 | area | F2 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 (+1) ; 800: READ_DELAY=0,WRITE_DELAY=0 (+2) | no | no |
| axififo | asap7 | DEPTH=64 | no AW/AR wait | F3 | 315: none ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | asap7 | DEPTH=64 | no AW/AR wait | F2 | 315: READ_DELAY=0,WRITE_DELAY=0 ; 500: READ_DELAY=0,WRITE_DELAY=0 ; 800: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=16 | area | F3 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=16 | area | F2 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=16 | no AW/AR wait | F3 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=16 | no AW/AR wait | F2 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=4 | area | F3 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=4 | area | F2 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=4 | no AW/AR wait | F3 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=4 | no AW/AR wait | F2 | 5000: none ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=64 | area | F3 | 4000: READ_DELAY=0,WRITE_DELAY=0 ; 5000: READ_DELAY=0,WRITE_DELAY=0 ; 6300: READ_DELAY=0,WRITE_DELAY=0 (+1) ; 8000: READ_DELAY=0,WRITE_DELAY=0 (+1) | no | no |
| axififo | sky130hd | DEPTH=64 | area | F2 | 4000: READ_DELAY=0,WRITE_DELAY=0 (+1) ; 5000: READ_DELAY=0,WRITE_DELAY=0 (+1) ; 6300: READ_DELAY=0,WRITE_DELAY=0 (+1) ; 8000: READ_DELAY=0,WRITE_DELAY=0 (+1) | no | no |
| axififo | sky130hd | DEPTH=64 | no AW/AR wait | F3 | 4000: READ_DELAY=0,WRITE_DELAY=0 ; 5000: READ_DELAY=0,WRITE_DELAY=0 ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axififo | sky130hd | DEPTH=64 | no AW/AR wait | F2 | 4000: READ_DELAY=0,WRITE_DELAY=0 ; 5000: READ_DELAY=0,WRITE_DELAY=0 ; 6300: READ_DELAY=0,WRITE_DELAY=0 ; 8000: READ_DELAY=0,WRITE_DELAY=0 | no | no |
| axireg | asap7 | - | area | F3 | 100: none ; 115: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 130: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 150: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 175: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | no | no |
| axireg | asap7 | - | area | F2 | 100: none ; 115: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 130: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 150: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 175: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | no | no |
| axireg | asap7 | - | tp>=1 | F3 | 100: none ; 115: none ; 130: none ; 150: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 175: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | no | no |
| axireg | asap7 | - | tp>=1 | F2 | 100: none ; 115: none ; 130: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 150: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 175: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | no | no |
| axireg | sky130hd | - | area | F3 | 1000: none ; 1600: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 2500: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 4000: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | no | no |
| axireg | sky130hd | - | area | F2 | 1000: none ; 1600: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 2500: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 ; 4000: ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | no | no |
| axireg | sky130hd | - | tp>=1 | F3 | 1000: none ; 1600: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 2500: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 4000: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | no | no |
| axireg | sky130hd | - | tp>=1 | F2 | 1000: none ; 1600: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 2500: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 ; 4000: ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | no | no |
| crcN | asap7 | - | area | F3 | 125: none ; 160: DW=1 ; 200: DW=1 ; 315: DW=1 ; 500: DW=1 ; 630: DW=1 ; 800: DW=1 | no | no |
| crcN | asap7 | - | area | F2 | 125: none ; 160: DW=1 ; 200: DW=1 ; 315: DW=1 ; 500: DW=1 ; 630: DW=1 ; 800: DW=1 | no | no |
| crcN | asap7 | - | bw>=10b/ns | F3 | 125: none ; 160: none ; 200: none ; 315: DW=8 ; 500: DW=8 ; 630: DW=8 ; 800: DW=8 | no | no |
| crcN | asap7 | - | bw>=10b/ns | F2 | 125: none ; 160: none ; 200: none ; 315: DW=8 ; 500: DW=8 ; 630: DW=8 ; 800: DW=8 | no | no |
| crcN | asap7 | - | bw>=50b/ns | F3 | 125: none ; 160: none ; 200: none ; 315: none ; 500: DW=32 ; 630: DW=32 ; 800: DW=64 | yes | no |
| crcN | asap7 | - | bw>=50b/ns | F2 | 125: none ; 160: none ; 200: none ; 315: none ; 500: DW=32 ; 630: DW=32 ; 800: DW=64 | yes | no |
| crcN | sky130hd | - | area | F3 | 1600: DW=1 ; 2000: DW=1 ; 2500: DW=1 ; 3200: DW=1 ; 4000: DW=1 ; 5000: DW=1 ; 6300: DW=1 | no | no |
| crcN | sky130hd | - | area | F2 | 1600: DW=1 ; 2000: DW=1 ; 2500: DW=1 ; 3200: DW=1 ; 4000: DW=1 ; 5000: DW=1 ; 6300: DW=1 | no | no |
| crcN | sky130hd | - | bw>=2b/ns | F3 | 1600: none ; 2000: DW=8 ; 2500: DW=8 ; 3200: DW=8 ; 4000: DW=8 ; 5000: DW=32 ; 6300: DW=32 | yes | yes |
| crcN | sky130hd | - | bw>=2b/ns | F2 | 1600: none ; 2000: DW=8 ; 2500: DW=8 ; 3200: DW=8 ; 4000: DW=8 ; 5000: DW=32 ; 6300: DW=32 | yes | yes |
| crcN | sky130hd | - | bw>=8b/ns | F3 | 1600: none ; 2000: none ; 2500: none ; 3200: none ; 4000: DW=32 ; 5000: none ; 6300: none | no | no |
| crcN | sky130hd | - | bw>=8b/ns | F2 | 1600: none ; 2000: none ; 2500: none ; 3200: none ; 4000: DW=32 ; 5000: none ; 6300: DW=64 | yes | no |
| mulN | asap7 | WIDTH=12 | area | F3 | 200: none ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=2 ; 800: ARCH=wallace,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=12 | area | F2 | 200: none ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=1 (+1) ; 800: ARCH=wallace,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=12 | lat<=2.5ns | F3 | 200: none ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=2 ; 800: ARCH=wallace,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=12 | lat<=2.5ns | F2 | 200: none ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=1 (+1) ; 800: ARCH=wallace,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=16 | area | F3 | 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=3 ; 800: ARCH=wallace,STAGES=1 ; 1250: ARCH=wallace,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=16 | area | F2 | 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=3 ; 800: ARCH=wallace,STAGES=1 ; 1250: ARCH=wallace,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=16 | lat<=2.5ns | F3 | 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=3 ; 800: ARCH=wallace,STAGES=1 ; 1250: ARCH=wallace,STAGES=0 | yes | no |
| mulN | asap7 | WIDTH=16 | lat<=2.5ns | F2 | 315: ARCH=wallace,STAGES=3 ; 500: ARCH=wallace,STAGES=3 ; 800: ARCH=wallace,STAGES=1 ; 1250: ARCH=wallace,STAGES=0 | yes | no |
| mulN | asap7 | WIDTH=8 | area | F3 | 200: ARCH=wallace,STAGES=3 ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=array,STAGES=1 ; 800: ARCH=array,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=8 | area | F2 | 200: ARCH=wallace,STAGES=3 ; 315: ARCH=array,STAGES=2 ; 500: ARCH=array,STAGES=1 ; 800: ARCH=array,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=8 | lat<=2.5ns | F3 | 200: ARCH=wallace,STAGES=3 ; 315: ARCH=wallace,STAGES=3 ; 500: ARCH=array,STAGES=1 ; 800: ARCH=array,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | asap7 | WIDTH=8 | lat<=2.5ns | F2 | 200: ARCH=wallace,STAGES=3 ; 315: ARCH=array,STAGES=2 ; 500: ARCH=array,STAGES=1 ; 800: ARCH=array,STAGES=0 ; 1250: ARCH=array,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=12 | area | F3 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=3 ; 6300: ARCH=wallace,STAGES=0 ; 10000: ARCH=array,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=12 | area | F2 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=3 ; 6300: ARCH=wallace,STAGES=0 ; 10000: ARCH=array,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=12 | lat<=16ns | F3 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: none ; 6300: ARCH=wallace,STAGES=0 ; 10000: none | yes | no |
| mulN | sky130hd | WIDTH=12 | lat<=16ns | F2 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: none ; 6300: ARCH=wallace,STAGES=0 ; 10000: none | yes | no |
| mulN | sky130hd | WIDTH=16 | area | F3 | 2500: none ; 4000: ARCH=wallace,STAGES=3 ; 6300: ARCH=wallace,STAGES=1 ; 10000: ARCH=wallace,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=16 | area | F2 | 2500: none ; 4000: ARCH=wallace,STAGES=3 ; 6300: ARCH=wallace,STAGES=1 ; 10000: ARCH=wallace,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=16 | lat<=16ns | F3 | 2500: none ; 4000: none ; 6300: none ; 10000: none | no | no |
| mulN | sky130hd | WIDTH=16 | lat<=16ns | F2 | 2500: none ; 4000: none ; 6300: none ; 10000: none | no | no |
| mulN | sky130hd | WIDTH=8 | area | F3 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=2 ; 6300: ARCH=wallace,STAGES=0 ; 10000: ARCH=array,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=8 | area | F2 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=2 ; 6300: ARCH=wallace,STAGES=0 ; 10000: ARCH=array,STAGES=0 | yes | yes |
| mulN | sky130hd | WIDTH=8 | lat<=16ns | F3 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=2 ; 6300: ARCH=wallace,STAGES=0 ; 10000: none | yes | no |
| mulN | sky130hd | WIDTH=8 | lat<=16ns | F2 | 1600: none ; 2500: ARCH=wallace,STAGES=3 ; 4000: ARCH=array,STAGES=2 ; 6300: ARCH=wallace,STAGES=0 ; 10000: none | yes | no |

Groups (of n) whose pick differs across periods / whose earlier pick, still feasible, is beaten

| design | node | objective | F | n | differs | reranks |
|---|---|---|---|---|---|---|
| addN | asap7 | area | F2 | 5 | 5 | 5 |
| addN | asap7 | area | F3 | 5 | 5 | 5 |
| addN | sky130hd | area | F2 | 5 | 5 | 5 |
| addN | sky130hd | area | F3 | 5 | 5 | 5 |
| axififo | asap7 | area | F2 | 3 | 0 | 0 |
| axififo | asap7 | area | F3 | 3 | 0 | 0 |
| axififo | asap7 | no AW/AR wait | F2 | 3 | 0 | 0 |
| axififo | asap7 | no AW/AR wait | F3 | 3 | 0 | 0 |
| axififo | sky130hd | area | F2 | 3 | 0 | 0 |
| axififo | sky130hd | area | F3 | 3 | 0 | 0 |
| axififo | sky130hd | no AW/AR wait | F2 | 3 | 0 | 0 |
| axififo | sky130hd | no AW/AR wait | F3 | 3 | 0 | 0 |
| axireg | asap7 | area | F2 | 1 | 0 | 0 |
| axireg | asap7 | area | F3 | 1 | 0 | 0 |
| axireg | asap7 | tp>=1 | F2 | 1 | 0 | 0 |
| axireg | asap7 | tp>=1 | F3 | 1 | 0 | 0 |
| axireg | sky130hd | area | F2 | 1 | 0 | 0 |
| axireg | sky130hd | area | F3 | 1 | 0 | 0 |
| axireg | sky130hd | tp>=1 | F2 | 1 | 0 | 0 |
| axireg | sky130hd | tp>=1 | F3 | 1 | 0 | 0 |
| crcN | asap7 | area | F2 | 1 | 0 | 0 |
| crcN | asap7 | area | F3 | 1 | 0 | 0 |
| crcN | asap7 | bw>=10b/ns | F2 | 1 | 0 | 0 |
| crcN | asap7 | bw>=10b/ns | F3 | 1 | 0 | 0 |
| crcN | asap7 | bw>=50b/ns | F2 | 1 | 1 | 0 |
| crcN | asap7 | bw>=50b/ns | F3 | 1 | 1 | 0 |
| crcN | sky130hd | area | F2 | 1 | 0 | 0 |
| crcN | sky130hd | area | F3 | 1 | 0 | 0 |
| crcN | sky130hd | bw>=2b/ns | F2 | 1 | 1 | 1 |
| crcN | sky130hd | bw>=2b/ns | F3 | 1 | 1 | 1 |
| crcN | sky130hd | bw>=8b/ns | F2 | 1 | 1 | 0 |
| crcN | sky130hd | bw>=8b/ns | F3 | 1 | 0 | 0 |
| mulN | asap7 | area | F2 | 3 | 3 | 3 |
| mulN | asap7 | area | F3 | 3 | 3 | 3 |
| mulN | asap7 | lat<=2.5ns | F2 | 3 | 3 | 2 |
| mulN | asap7 | lat<=2.5ns | F3 | 3 | 3 | 2 |
| mulN | sky130hd | area | F2 | 3 | 3 | 3 |
| mulN | sky130hd | area | F3 | 3 | 3 | 3 |
| mulN | sky130hd | lat<=16ns | F2 | 3 | 2 | 0 |
| mulN | sky130hd | lat<=16ns | F3 | 3 | 2 | 0 |
