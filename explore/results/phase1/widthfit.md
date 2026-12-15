| design | pdk | metric | n | band % | prior med/max err % | in band | pow med/max err % | in band |
|---|---|---|---|---|---|---|---|---|
| addN | asap7 | area | 8 | 1.0 | 2.1 / 3.5 | 3 | 2.2 / 5.2 | 2 |
| addN | asap7 | period | 8 | 4.5 | 8.0 / 23.3 | 0 | 5.2 / 25.2 | 3 |
| addN | sky130hd | area | 8 | 1.0 | 2.1 / 4.9 | 3 | 1.1 / 7.3 | 4 |
| addN | sky130hd | period | 8 | 12.2 | 6.4 / 24.5 | 7 | 5.9 / 15.0 | 7 |
| mulN | asap7 | area | 8 | 1.0 | 2.1 / 7.1 | 2 | 2.9 / 4.7 | 1 |
| mulN | asap7 | period | 8 | 1.0 | 11.9 / 17.4 | 0 | 10.1 / 17.5 | 0 |
| mulN | sky130hd | area | 8 | 1.0 | 3.0 / 6.9 | 3 | 2.6 / 6.1 | 0 |
| mulN | sky130hd | period | 8 | 2.0 | 17.9 / 25.2 | 1 | 18.5 / 26.2 | 0 |

| design | pdk | WIDTH | metric | measured best (ties) | prior pick | pow pick |
|---|---|---|---|---|---|---|
| addN | asap7 | 24 | area | ARCH=bk / ARCH=ripple | ARCH=bk | ARCH=bk |
| addN | asap7 | 24 | period | ARCH=ks | ARCH=ks | ARCH=ks |
| addN | asap7 | 48 | area | ARCH=bk / ARCH=ripple | ARCH=bk | ARCH=bk |
| addN | asap7 | 48 | period | ARCH=ks | ARCH=ks | ARCH=ks |
| addN | sky130hd | 24 | area | ARCH=ripple | ARCH=ripple | ARCH=ripple |
| addN | sky130hd | 24 | period | ARCH=ks | ARCH=ks | ARCH=ks |
| addN | sky130hd | 48 | area | ARCH=ripple | ARCH=ripple | ARCH=ripple |
| addN | sky130hd | 48 | period | ARCH=ks | ARCH=ks | ARCH=ks |
| mulN | asap7 | 12 | area | ARCH=array,STAGES=0 | ARCH=array,STAGES=0 | ARCH=array,STAGES=0 |
| mulN | asap7 | 12 | period | ARCH=wallace,STAGES=3 | ARCH=wallace,STAGES=3 | ARCH=wallace,STAGES=3 |
| mulN | sky130hd | 12 | area | ARCH=array,STAGES=0 | ARCH=array,STAGES=0 | ARCH=array,STAGES=0 |
| mulN | sky130hd | 12 | period | ARCH=wallace,STAGES=3 | ARCH=wallace,STAGES=3 | ARCH=wallace,STAGES=3 |

| design | pdk | family | WIDTH | metric | measured | prior (model) err % | pow err % |
|---|---|---|---|---|---|---|---|
| addN | asap7 | ARCH=bk | 24 | area | 35 | +0.3 (W) | +1.0 |
| addN | asap7 | ARCH=bk | 48 | area | 70 | -0.4 (W) | -0.6 |
| addN | asap7 | ARCH=ks | 24 | area | 43 | +3.0 (WlogW) | +4.7 |
| addN | asap7 | ARCH=ks | 48 | area | 99 | -3.5 (WlogW) | -2.6 |
| addN | asap7 | ARCH=ripple | 24 | area | 35 | +1.4 (W) | +1.7 |
| addN | asap7 | ARCH=ripple | 48 | area | 70 | -0.0 (W) | +0.1 |
| addN | asap7 | ARCH=sklansky | 24 | area | 36 | +3.0 (WlogW) | +3.5 |
| addN | asap7 | ARCH=sklansky | 48 | area | 73 | +2.8 (WlogW) | +5.2 |
| addN | asap7 | ARCH=bk | 24 | period | 833 | +15.4 (log2W) | +5.1 |
| addN | asap7 | ARCH=bk | 48 | period | 1585 | +6.8 (log2W) | +0.5 |
| addN | asap7 | ARCH=ks | 24 | period | 600 | -23.3 (log2W) | -25.2 |
| addN | asap7 | ARCH=ks | 48 | period | 574 | -8.8 (log2W) | -9.3 |
| addN | asap7 | ARCH=ripple | 24 | period | 944 | -5.3 (W) | -5.2 |
| addN | asap7 | ARCH=ripple | 48 | period | 1814 | -7.2 (W) | -6.3 |
| addN | asap7 | ARCH=sklansky | 24 | period | 746 | +9.5 (log2W) | +2.6 |
| addN | asap7 | ARCH=sklansky | 48 | period | 1282 | +6.2 (log2W) | -0.3 |
| addN | sky130hd | ARCH=bk | 24 | area | 2022 | +0.3 (W) | -0.1 |
| addN | sky130hd | ARCH=bk | 48 | area | 4034 | +3.7 (W) | +3.3 |
| addN | sky130hd | ARCH=ks | 24 | area | 2753 | +3.2 (WlogW) | +3.4 |
| addN | sky130hd | ARCH=ks | 48 | area | 6274 | -3.0 (WlogW) | -1.6 |
| addN | sky130hd | ARCH=ripple | 24 | area | 1962 | -0.0 (W) | +0.2 |
| addN | sky130hd | ARCH=ripple | 48 | area | 3884 | -0.0 (W) | +0.1 |
| addN | sky130hd | ARCH=sklansky | 24 | area | 2192 | +1.2 (WlogW) | -0.7 |
| addN | sky130hd | ARCH=sklansky | 48 | area | 4487 | +4.9 (WlogW) | +7.3 |
| addN | sky130hd | ARCH=bk | 24 | period | 9039 | +24.5 (log2W) | +15.0 |
| addN | sky130hd | ARCH=bk | 48 | period | 17048 | +11.2 (log2W) | +5.8 |
| addN | sky130hd | ARCH=ks | 24 | period | 5569 | -10.1 (log2W) | -10.2 |
| addN | sky130hd | ARCH=ks | 48 | period | 5111 | -5.5 (log2W) | -5.8 |
| addN | sky130hd | ARCH=ripple | 24 | period | 10525 | -4.1 (W) | -5.3 |
| addN | sky130hd | ARCH=ripple | 48 | period | 20588 | -7.3 (W) | -6.0 |
| addN | sky130hd | ARCH=sklansky | 24 | period | 8489 | +1.3 (log2W) | -4.0 |
| addN | sky130hd | ARCH=sklansky | 48 | period | 14143 | -2.8 (log2W) | -7.8 |
| mulN | asap7 | ARCH=array,STAGES=0 | 12 | area | 72 | -7.1 (W^2) | -4.7 |
| mulN | asap7 | ARCH=array,STAGES=1 | 12 | area | 97 | -0.3 (W^2) | +1.9 |
| mulN | asap7 | ARCH=array,STAGES=2 | 12 | area | 122 | +1.6 (W^2) | +3.0 |
| mulN | asap7 | ARCH=array,STAGES=3 | 12 | area | 147 | +2.0 (W^2) | +4.4 |
| mulN | asap7 | ARCH=wallace,STAGES=0 | 12 | area | 81 | -5.5 (W^2) | -3.9 |
| mulN | asap7 | ARCH=wallace,STAGES=1 | 12 | area | 97 | -2.2 (W^2) | +0.6 |
| mulN | asap7 | ARCH=wallace,STAGES=2 | 12 | area | 119 | -0.3 (W^2) | +2.8 |
| mulN | asap7 | ARCH=wallace,STAGES=3 | 12 | area | 154 | -5.8 (W^2) | -2.2 |
| mulN | asap7 | ARCH=array,STAGES=0 | 12 | period | 884 | +13.9 (W) | +13.8 |
| mulN | asap7 | ARCH=array,STAGES=1 | 12 | period | 498 | +13.5 (W) | +14.4 |
| mulN | asap7 | ARCH=array,STAGES=2 | 12 | period | 396 | +17.4 (W) | +17.5 |
| mulN | asap7 | ARCH=array,STAGES=3 | 12 | period | 363 | +10.3 (W) | +11.8 |
| mulN | asap7 | ARCH=wallace,STAGES=0 | 12 | period | 682 | +5.8 (log2W) | +3.7 |
| mulN | asap7 | ARCH=wallace,STAGES=1 | 12 | period | 496 | +7.3 (log2W) | +4.8 |
| mulN | asap7 | ARCH=wallace,STAGES=2 | 12 | period | 452 | +13.4 (log2W) | +8.4 |
| mulN | asap7 | ARCH=wallace,STAGES=3 | 12 | period | 239 | +7.5 (log2W) | +5.2 |
| mulN | sky130hd | ARCH=array,STAGES=0 | 12 | area | 5244 | -6.9 (W^2) | -6.1 |
| mulN | sky130hd | ARCH=array,STAGES=1 | 12 | area | 6203 | +0.2 (W^2) | +1.6 |
| mulN | sky130hd | ARCH=array,STAGES=2 | 12 | area | 7649 | +1.9 (W^2) | +2.8 |
| mulN | sky130hd | ARCH=array,STAGES=3 | 12 | area | 9072 | +0.6 (W^2) | +2.3 |
| mulN | sky130hd | ARCH=wallace,STAGES=0 | 12 | area | 5644 | -5.2 (W^2) | -5.0 |
| mulN | sky130hd | ARCH=wallace,STAGES=1 | 12 | area | 6476 | -4.1 (W^2) | -2.8 |
| mulN | sky130hd | ARCH=wallace,STAGES=2 | 12 | area | 7616 | +0.1 (W^2) | +2.4 |
| mulN | sky130hd | ARCH=wallace,STAGES=3 | 12 | area | 9620 | -4.3 (W^2) | -1.2 |
| mulN | sky130hd | ARCH=array,STAGES=0 | 12 | period | 7906 | +25.2 (W) | +26.2 |
| mulN | sky130hd | ARCH=array,STAGES=1 | 12 | period | 5527 | +1.9 (W) | +3.4 |
| mulN | sky130hd | ARCH=array,STAGES=2 | 12 | period | 4050 | +20.6 (W) | +22.1 |
| mulN | sky130hd | ARCH=array,STAGES=3 | 12 | period | 3635 | +17.9 (W) | +19.4 |
| mulN | sky130hd | ARCH=wallace,STAGES=0 | 12 | period | 5927 | +14.9 (log2W) | +14.0 |
| mulN | sky130hd | ARCH=wallace,STAGES=1 | 12 | period | 4635 | +18.0 (log2W) | +17.6 |
| mulN | sky130hd | ARCH=wallace,STAGES=2 | 12 | period | 4398 | +9.0 (log2W) | +7.3 |
| mulN | sky130hd | ARCH=wallace,STAGES=3 | 12 | period | 1838 | +24.6 (log2W) | +21.6 |
