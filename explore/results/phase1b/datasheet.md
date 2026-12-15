### Datasheet (F2 area um^2 at each target period; '-' = not met, '.' = skipped by the prior)

**addN / asap7** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | WIDTH | 315 ps | 500 ps | 800 ps | 1250 ps | 2000 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| ARCH=bk | 16 | . | . | 24 | 24 | 24 | 800 |
| ARCH=bk | 24 | . | . | - | 35 | 35 | 1250 |
| ARCH=bk | 32 | . | . | . | 46 | 46 | 1250 |
| ARCH=bk | 48 | . | . | . | . | 70 | 2000 |
| ARCH=bk | 64 | . | . | . | . | - | none |
| ARCH=ks | 16 | - | 29 | 29 | 29 | 29 | 500 |
| ARCH=ks | 24 | . | - | 43 | 43 | 43 | 800 |
| ARCH=ks | 32 | . | - | 61 | 61 | 61 | 800 |
| ARCH=ks | 48 | . | - | 99 | 99 | 99 | 800 |
| ARCH=ks | 64 | . | 133 | 133 | 133 | 133 | 500 |
| ARCH=ripple | 16 | . | - | 24 | 24 | 24 | 800 |
| ARCH=ripple | 24 | . | . | - | 35 | 35 | 1250 |
| ARCH=ripple | 32 | . | . | . | 47 | 47 | 1250 |
| ARCH=ripple | 48 | . | . | . | . | 70 | 2000 |
| ARCH=ripple | 64 | . | . | . | . | - | none |
| ARCH=sklansky | 16 | . | - | 24 | 24 | 24 | 800 |
| ARCH=sklansky | 24 | . | . | 36 | 36 | 36 | 800 |
| ARCH=sklansky | 32 | . | . | - | 52 | 52 | 1250 |
| ARCH=sklansky | 48 | . | . | . | - | 73 | 2000 |
| ARCH=sklansky | 64 | . | . | . | . | 102 | 2000 |

**addN / sky130hd** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | WIDTH | 4000 ps | 6300 ps | 10000 ps | 16000 ps | 25000 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| ARCH=bk | 16 | . | - | 1321 | 1321 | 1321 | 10000 |
| ARCH=bk | 24 | . | . | 2022 | 2022 | 2022 | 10000 |
| ARCH=bk | 32 | . | . | . | 2729 | 2729 | 16000 |
| ARCH=bk | 48 | . | . | . | - | 4034 | 25000 |
| ARCH=bk | 64 | . | . | . | . | 5628 | 25000 |
| ARCH=ks | 16 | - | 1789 | 1789 | 1789 | 1789 | 6300 |
| ARCH=ks | 24 | . | 2753 | 2753 | 2753 | 2753 | 6300 |
| ARCH=ks | 32 | . | 4021 | 4021 | 4021 | 4021 | 6300 |
| ARCH=ks | 48 | . | 6274 | 6274 | 6274 | 6274 | 6300 |
| ARCH=ks | 64 | - | 8417 | 8417 | 8417 | 8417 | 6300 |
| ARCH=ripple | 16 | . | - | 1321 | 1321 | 1321 | 10000 |
| ARCH=ripple | 24 | . | . | - | 1962 | 1962 | 16000 |
| ARCH=ripple | 32 | . | . | . | 2602 | 2602 | 16000 |
| ARCH=ripple | 48 | . | . | . | . | 3884 | 25000 |
| ARCH=ripple | 64 | . | . | . | . | 5165 | 25000 |
| ARCH=sklansky | 16 | . | - | 1321 | 1321 | 1321 | 10000 |
| ARCH=sklansky | 24 | . | . | 2192 | 2192 | 2192 | 10000 |
| ARCH=sklansky | 32 | . | . | 3251 | 3251 | 3251 | 10000 |
| ARCH=sklansky | 48 | . | . | . | 4487 | 4487 | 16000 |
| ARCH=sklansky | 64 | . | . | . | - | 6456 | 25000 |

**axififo / asap7** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | DEPTH | 200 ps | 315 ps | 500 ps | 800 ps | Pmin met |
|---|---|---|---|---|---|---|
| READ_DELAY=0,WRITE_DELAY=0 | 4 | 335 | 335 | 335 | 335 | 200 |
| READ_DELAY=0,WRITE_DELAY=0 | 16 | . | 1015 | 1015 | 1015 | 315 |
| READ_DELAY=0,WRITE_DELAY=0 | 64 | . | 3752 | 3752 | 3752 | 315 |
| READ_DELAY=0,WRITE_DELAY=1 | 4 | . | - | 361 | 361 | 500 |
| READ_DELAY=0,WRITE_DELAY=1 | 16 | . | - | 1049 | 1049 | 500 |
| READ_DELAY=0,WRITE_DELAY=1 | 64 | . | - | 3788 | 3788 | 500 |
| READ_DELAY=1,WRITE_DELAY=0 | 4 | . | . | . | 369 | 800 |
| READ_DELAY=1,WRITE_DELAY=0 | 16 | . | . | . | 1073 | 800 |
| READ_DELAY=1,WRITE_DELAY=0 | 64 | . | . | . | 3788 | 800 |
| READ_DELAY=1,WRITE_DELAY=1 | 4 | . | . | . | 402 | 800 |
| READ_DELAY=1,WRITE_DELAY=1 | 16 | . | . | . | 1095 | 800 |
| READ_DELAY=1,WRITE_DELAY=1 | 64 | . | . | . | 3839 | 800 |

**axififo / sky130hd** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | DEPTH | 2500 ps | 4000 ps | 5000 ps | 6300 ps | 8000 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| READ_DELAY=0,WRITE_DELAY=0 | 4 | . | . | - | 17579 | 17579 | 6300 |
| READ_DELAY=0,WRITE_DELAY=0 | 16 | . | . | - | 52712 | 52712 | 6300 |
| READ_DELAY=0,WRITE_DELAY=0 | 64 | . | 192953 | 192953 | 192953 | 192953 | 4000 |
| READ_DELAY=0,WRITE_DELAY=1 | 4 | . | . | - | 19200 | 19200 | 6300 |
| READ_DELAY=0,WRITE_DELAY=1 | 16 | . | . | - | 55707 | 55707 | 6300 |
| READ_DELAY=0,WRITE_DELAY=1 | 64 | . | 194784 | 194784 | 194784 | 194784 | 4000 |
| READ_DELAY=1,WRITE_DELAY=0 | 4 | . | . | . | . | 19683 | 8000 |
| READ_DELAY=1,WRITE_DELAY=0 | 16 | . | . | - | 56100 | 56100 | 6300 |
| READ_DELAY=1,WRITE_DELAY=0 | 64 | . | . | . | 195325 | 195325 | 6300 |
| READ_DELAY=1,WRITE_DELAY=1 | 4 | . | . | . | - | 21406 | 8000 |
| READ_DELAY=1,WRITE_DELAY=1 | 16 | . | . | . | 57400 | 57400 | 6300 |
| READ_DELAY=1,WRITE_DELAY=1 | 64 | . | . | . | 196851 | 196851 | 6300 |

**axireg / asap7** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | config | 100 ps | 115 ps | 130 ps | 150 ps | 175 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | - | 54 | 54 | 54 | 54 | 115 |
| ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | - | 128 | 128 | 150 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | - | 18 | 18 | 18 | 18 | 115 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | - | 58 | 58 | 58 | 58 | 115 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | - | 131 | 131 | 150 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | - | - | 25 | 25 | 25 | 130 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | . | 64 | 64 | 64 | 130 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | 138 | 138 | 150 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | - | - | 65 | 65 | 65 | 65 | 115 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | - | 105 | 105 | 105 | 105 | 115 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | - | - | 178 | 175 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | - | 69 | 69 | 69 | 69 | 115 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | - | 110 | 110 | 110 | 110 | 115 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | - | 175 | 175 | 150 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | . | - | 74 | 74 | 74 | 130 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | - | 114 | 114 | 114 | 130 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | 187 | 187 | 150 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=0 | - | . | . | - | - | 159 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | . | . | - | - | 197 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | - | - | 262 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | . | . | - | - | 163 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | . | . | - | - | 202 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | - | - | 275 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | . | . | - | - | 170 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | . | - | - | 200 | 175 |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | - | 275 | 175 |

**axireg / sky130hd** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | config | 1000 ps | 1600 ps | 2500 ps | 4000 ps | Pmin met |
|---|---|---|---|---|---|---|
| ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | . | - | 3258 | 3258 | 2500 |
| ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | - | 6665 | 4000 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | - | 1613 | 1613 | 1613 | 1600 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | . | - | 3442 | 3442 | 2500 |
| ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | . | 6839 | 4000 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | - | 1972 | 1972 | 1972 | 1600 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | - | 3794 | 3794 | 2500 |
| ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | 7183 | 4000 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | - | . | - | 3754 | 3754 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | . | - | 5583 | 5583 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | - | 8986 | 4000 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | . | - | 3940 | 3940 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | . | - | 5771 | 5771 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | - | 9279 | 4000 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | . | - | 4263 | 4263 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | - | 6113 | 6113 | 2500 |
| ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | 9508 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=0 | - | . | . | . | 8110 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=1 | - | . | . | . | 9893 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=2 | - | . | . | . | 13342 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=0 | - | . | . | . | 8297 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=1 | - | . | . | . | 10118 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=2 | - | . | . | . | - | none |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=0 | - | . | . | . | 8578 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=1 | - | . | . | . | 10445 | 4000 |
| ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=2 | - | . | . | - | 13758 | 4000 |

**crcN / asap7** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | DW | 125 ps | 160 ps | 200 ps | 315 ps | 500 ps | 630 ps | 800 ps | Pmin met |
|---|---|---|---|---|---|---|---|---|---|
| - | 1 | - | 37 | 37 | 37 | 37 | 37 | 37 | 160 |
| - | 8 | . | . | - | 49 | 49 | 49 | 49 | 315 |
| - | 32 | . | . | . | . | 92 | 92 | 92 | 500 |
| - | 64 | . | . | . | . | . | - | 154 | 800 |

**crcN / sky130hd** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | DW | 1600 ps | 2000 ps | 2500 ps | 3200 ps | 4000 ps | 5000 ps | 6300 ps | Pmin met |
|---|---|---|---|---|---|---|---|---|---|
| - | 1 | 2273 | 2273 | 2273 | 2273 | 2273 | 2273 | 2273 | 1600 |
| - | 8 | - | 2987 | 2987 | 2987 | 2987 | 2987 | 2987 | 2000 |
| - | 32 | . | . | . | - | 5465 | 5465 | 5465 | 4000 |
| - | 64 | . | . | . | . | . | - | 10117 | 6300 |

**mulN / asap7** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | WIDTH | 200 ps | 315 ps | 500 ps | 800 ps | 1250 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| ARCH=array,STAGES=0 | 8 | . | . | . | 34 | 34 | 800 |
| ARCH=array,STAGES=0 | 12 | . | . | . | - | 72 | 1250 |
| ARCH=array,STAGES=0 | 16 | . | . | . | . | - | none |
| ARCH=array,STAGES=1 | 8 | . | . | 48 | 48 | 48 | 500 |
| ARCH=array,STAGES=1 | 12 | . | . | 97 | 97 | 97 | 500 |
| ARCH=array,STAGES=1 | 16 | . | . | . | 165 | 165 | 800 |
| ARCH=array,STAGES=2 | 8 | . | 59 | 59 | 59 | 59 | 315 |
| ARCH=array,STAGES=2 | 12 | . | . | 122 | 122 | 122 | 500 |
| ARCH=array,STAGES=2 | 16 | . | . | - | 215 | 215 | 800 |
| ARCH=array,STAGES=3 | 8 | . | 75 | 75 | 75 | 75 | 315 |
| ARCH=array,STAGES=3 | 12 | . | - | 147 | 147 | 147 | 500 |
| ARCH=array,STAGES=3 | 16 | . | . | 255 | 255 | 255 | 500 |
| ARCH=wallace,STAGES=0 | 8 | . | . | - | 37 | 37 | 800 |
| ARCH=wallace,STAGES=0 | 12 | . | . | . | 81 | 81 | 800 |
| ARCH=wallace,STAGES=0 | 16 | . | . | . | - | 132 | 1250 |
| ARCH=wallace,STAGES=1 | 8 | . | . | 49 | 49 | 49 | 500 |
| ARCH=wallace,STAGES=1 | 12 | . | . | 97 | 97 | 97 | 500 |
| ARCH=wallace,STAGES=1 | 16 | . | . | . | 159 | 159 | 800 |
| ARCH=wallace,STAGES=2 | 8 | . | - | 62 | 62 | 62 | 500 |
| ARCH=wallace,STAGES=2 | 12 | . | . | 119 | 119 | 119 | 500 |
| ARCH=wallace,STAGES=2 | 16 | . | . | . | 198 | 198 | 800 |
| ARCH=wallace,STAGES=3 | 8 | 80 | 80 | 80 | 80 | 80 | 200 |
| ARCH=wallace,STAGES=3 | 12 | - | 154 | 154 | 154 | 154 | 315 |
| ARCH=wallace,STAGES=3 | 16 | . | 236 | 236 | 236 | 236 | 315 |

**mulN / sky130hd** (F2 area band 1.0 %; Pmin met = tightest target met)

| family | WIDTH | 1600 ps | 2500 ps | 4000 ps | 6300 ps | 10000 ps | Pmin met |
|---|---|---|---|---|---|---|---|
| ARCH=array,STAGES=0 | 8 | . | . | . | - | 2261 | 10000 |
| ARCH=array,STAGES=0 | 12 | . | . | . | . | 5244 | 10000 |
| ARCH=array,STAGES=1 | 8 | . | . | - | 2955 | 2955 | 6300 |
| ARCH=array,STAGES=1 | 12 | . | . | . | 6203 | 6203 | 6300 |
| ARCH=array,STAGES=1 | 16 | . | . | . | - | 10787 | 10000 |
| ARCH=array,STAGES=2 | 8 | . | . | 3606 | 3606 | 3606 | 4000 |
| ARCH=array,STAGES=2 | 12 | . | . | - | 7649 | 7649 | 6300 |
| ARCH=array,STAGES=2 | 16 | . | . | . | 13664 | 13664 | 6300 |
| ARCH=array,STAGES=3 | 8 | . | . | 4417 | 4417 | 4417 | 4000 |
| ARCH=array,STAGES=3 | 12 | . | . | 9072 | 9072 | 9072 | 4000 |
| ARCH=array,STAGES=3 | 16 | . | . | - | 15719 | 15719 | 6300 |
| ARCH=wallace,STAGES=0 | 8 | . | . | . | 2397 | 2397 | 6300 |
| ARCH=wallace,STAGES=0 | 12 | . | . | . | 5644 | 5644 | 6300 |
| ARCH=wallace,STAGES=0 | 16 | . | . | . | - | 9488 | 10000 |
| ARCH=wallace,STAGES=1 | 8 | . | . | - | 2958 | 2958 | 6300 |
| ARCH=wallace,STAGES=1 | 12 | . | . | - | 6476 | 6476 | 6300 |
| ARCH=wallace,STAGES=1 | 16 | . | . | . | 10763 | 10763 | 6300 |
| ARCH=wallace,STAGES=2 | 8 | . | . | 3819 | 3819 | 3819 | 4000 |
| ARCH=wallace,STAGES=2 | 12 | . | . | - | 7616 | 7616 | 6300 |
| ARCH=wallace,STAGES=2 | 16 | . | . | . | 12949 | 12949 | 6300 |
| ARCH=wallace,STAGES=3 | 8 | - | 4866 | 4866 | 4866 | 4866 | 2500 |
| ARCH=wallace,STAGES=3 | 12 | - | 9620 | 9620 | 9620 | 9620 | 2500 |
| ARCH=wallace,STAGES=3 | 16 | . | - | 15283 | 15283 | 15283 | 4000 |

### Fit: ln A = b0 + b1 ln S + b2 (Pmin/P), held-out median period

| design | node | held-out P | family | n train | b1 (size exp) | b2 (period) | held-out pts | median abs err % | max abs err % | size-only err % |
|---|---|---|---|---|---|---|---|---|---|---|
| addN | asap7 | 800 | ARCH=bk | 7 | 0.96 | -0.06 | 1 | 1.8 | 1.8 | 0.8 |
| addN | asap7 | 800 | ARCH=ks | 12 | 1.11 | +0.02 | 5 | 1.6 | 4.2 | 1.8 |
| addN | asap7 | 800 | ARCH=ripple | 7 | 0.97 | -0.02 | 1 | 1.0 | 1.0 | 0.6 |
| addN | asap7 | 800 | ARCH=sklansky | 8 | 1.05 | +0.14 | 2 | 3.9 | 4.9 | 1.3 |
| addN | sky130hd | 10000 | ARCH=bk | 8 | 1.04 | +0.04 | 2 | 0.8 | 1.0 | 0.3 |
| addN | sky130hd | 10000 | ARCH=ks | 15 | 1.13 | +0.00 | 5 | 1.8 | 2.7 | 1.8 |
| addN | sky130hd | 10000 | ARCH=ripple | 8 | 0.98 | -0.01 | 1 | 0.3 | 0.3 | 0.2 |
| addN | sky130hd | 10000 | ARCH=sklansky | 9 | 1.12 | +0.03 | 3 | 4.5 | 7.5 | 4.0 |
| axififo | asap7 | 500 | READ_DELAY=0,WRITE_DELAY=0 | 7 | 0.87 | +0.03 | 3 | 3.5 | 6.9 | 3.4 |
| axififo | asap7 | 500 | READ_DELAY=0,WRITE_DELAY=1 | 3 | 0.85 | +1.10 | 3 | 13.8 | 26.8 | 3.6 |
| axififo | sky130hd | 5000 | READ_DELAY=0,WRITE_DELAY=0 | 7 | 0.86 | +0.10 | 1 | 1.7 | 1.7 | 2.3 |
| axififo | sky130hd | 5000 | READ_DELAY=0,WRITE_DELAY=1 | 7 | 0.84 | +0.10 | 1 | 1.6 | 1.6 | 2.2 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | sky130hd | 2500 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | sky130hd | 2500 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| crcN | asap7 | 315 | - | 12 | 0.29 | +0.16 | 2 | 17.8 | 29.0 | 16.5 |
| crcN | sky130hd | 3200 | - | 15 | 0.26 | -0.11 | 2 | 14.6 | 22.0 | 15.4 |
| mulN | asap7 | 500 | ARCH=array,STAGES=1 | 6 | 1.78 | +0.00 | 2 | 0.9 | 1.2 | 0.9 |
| mulN | asap7 | 500 | ARCH=array,STAGES=2 | 7 | 1.86 | +0.02 | 2 | 1.4 | 2.4 | 1.3 |
| mulN | asap7 | 500 | ARCH=array,STAGES=3 | 7 | 1.76 | +0.02 | 3 | 1.2 | 3.4 | 1.7 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=1 | 6 | 1.70 | +0.00 | 2 | 0.3 | 0.4 | 0.3 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=2 | 6 | 1.67 | +0.00 | 2 | 1.3 | 1.8 | 1.3 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=3 | 10 | 1.57 | -0.00 | 3 | 0.8 | 1.5 | 0.9 |
| mulN | sky130hd | 4000 | ARCH=array,STAGES=2 | 6 | 1.92 | +0.00 | 1 | 0.7 | 0.7 | 0.7 |
| mulN | sky130hd | 4000 | ARCH=array,STAGES=3 | 6 | 1.83 | +0.00 | 2 | 1.1 | 1.5 | 1.1 |
| mulN | sky130hd | 4000 | ARCH=wallace,STAGES=2 | 6 | 1.76 | +0.00 | 1 | 0.7 | 0.7 | 0.7 |
| mulN | sky130hd | 4000 | ARCH=wallace,STAGES=3 | 8 | 1.66 | +0.01 | 3 | 0.7 | 0.7 | 0.6 |

Per design/node (median over families of the family median error):

| design | node | families | held-out pts | fit err % | size-only err % |
|---|---|---|---|---|---|
| addN | asap7 | 4 | 9 | 1.7 | 1.0 |
| addN | sky130hd | 4 | 11 | 1.3 | 1.0 |
| axififo | asap7 | 2 | 6 | 8.6 | 3.5 |
| axififo | sky130hd | 2 | 2 | 1.6 | 2.2 |
| axireg | asap7 | 11 | 11 | 0.0 | 0.0 |
| axireg | sky130hd | 2 | 2 | 0.0 | 0.0 |
| crcN | asap7 | 1 | 2 | 17.8 | 16.5 |
| crcN | sky130hd | 1 | 2 | 14.6 | 15.4 |
| mulN | asap7 | 6 | 14 | 1.0 | 1.1 |
| mulN | sky130hd | 4 | 7 | 0.7 | 0.7 |

### Cross-node ratio: F2 area sky130hd / asap7 at each node's loosest period

| design | family | configs | median ratio | min | max |
|---|---|---|---|---|---|
| addN | ARCH=bk | 4 | 57.7 | 55.0 | 59.3 |
| addN | ARCH=ks | 5 | 63.4 | 61.7 | 65.9 |
| addN | ARCH=ripple | 4 | 55.4 | 55.0 | 56.1 |
| addN | ARCH=sklansky | 5 | 61.5 | 55.0 | 63.3 |
| **addN** | all | 18 | **60.1** | 55.0 | 65.9 |
| axififo | READ_DELAY=0,WRITE_DELAY=0 | 3 | 51.9 | 51.4 | 52.5 |
| axififo | READ_DELAY=0,WRITE_DELAY=1 | 3 | 53.1 | 51.4 | 53.2 |
| axififo | READ_DELAY=1,WRITE_DELAY=0 | 3 | 52.3 | 51.6 | 53.3 |
| axififo | READ_DELAY=1,WRITE_DELAY=1 | 3 | 52.4 | 51.3 | 53.2 |
| **axififo** | all | 12 | **52.4** | 51.3 | 53.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 60.3 | 60.3 | 60.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 52.1 | 52.1 | 52.1 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 89.6 | 89.6 | 89.6 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 59.3 | 59.3 | 59.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=2 | 1 | 52.2 | 52.2 | 52.2 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 78.9 | 78.9 | 78.9 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 59.3 | 59.3 | 59.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 52.1 | 52.1 | 52.1 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | 1 | 57.8 | 57.8 | 57.8 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 53.2 | 53.2 | 53.2 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 50.5 | 50.5 | 50.5 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 57.1 | 57.1 | 57.1 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 52.5 | 52.5 | 52.5 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=2 | 1 | 53.0 | 53.0 | 53.0 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 57.6 | 57.6 | 57.6 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 53.6 | 53.6 | 53.6 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 50.8 | 50.8 | 50.8 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=0 | 1 | 51.0 | 51.0 | 51.0 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 50.2 | 50.2 | 50.2 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 50.9 | 50.9 | 50.9 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 50.9 | 50.9 | 50.9 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 50.1 | 50.1 | 50.1 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 50.5 | 50.5 | 50.5 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 52.2 | 52.2 | 52.2 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 50.0 | 50.0 | 50.0 |
| **axireg** | all | 25 | **52.2** | 50.0 | 89.6 |
| crcN | - | 4 | 61.2 | 59.4 | 65.7 |
| **crcN** | all | 4 | **61.2** | 59.4 | 65.7 |
| mulN | ARCH=array,STAGES=0 | 2 | 69.7 | 66.5 | 72.8 |
| mulN | ARCH=array,STAGES=1 | 3 | 63.9 | 61.6 | 65.4 |
| mulN | ARCH=array,STAGES=2 | 3 | 62.7 | 61.1 | 63.6 |
| mulN | ARCH=array,STAGES=3 | 3 | 61.6 | 58.9 | 61.7 |
| mulN | ARCH=wallace,STAGES=0 | 3 | 69.7 | 64.8 | 71.9 |
| mulN | ARCH=wallace,STAGES=1 | 3 | 66.8 | 60.4 | 67.7 |
| mulN | ARCH=wallace,STAGES=2 | 3 | 64.0 | 61.6 | 65.4 |
| mulN | ARCH=wallace,STAGES=3 | 3 | 62.5 | 60.8 | 64.8 |
| **mulN** | all | 23 | **63.9** | 58.9 | 72.8 |

