| it | move | options | check | period | area | worst path (G-form) | kept |
|---|---|---|---|---|---|---|---|
| 0 | start | (none) | pass | 6.95 | 39508 | m_axi_arready -> rd a(rd_addr).run state addr | yes (start) |
| 1 | +bypass:c | bypass:c | emit refused: ValueError: bypass c: want one joined input and one joined output, got [] / [] | - | - | - | no (check) |
| 2 | +depth:rd_addr.ar=1 | depth:rd_addr.ar=1 | pass | 6.28 | 39562 | rd a(rd_addr).run state burst -> rd a(rd_addr).run state a | yes (period) |
| 3 | +bypass:c | bypass:c depth:rd_addr.ar=1 | emit refused: ValueError: bypass c: want one joined input and one joined output, got [] / [] | - | - | - | no (check) |
| 4 | +fix:11a | depth:rd_addr.ar=1 fix:11a | pass | 6.28 | 39562 | rd a(rd_addr).run state burst -> rd a(rd_addr).run state a | no (no gain) |
