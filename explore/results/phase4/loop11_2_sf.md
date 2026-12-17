| it | move | options | check | period | area | worst path (G-form) | kept |
|---|---|---|---|---|---|---|---|
| 0 | start | (none) | pass | 6.46 | 36539 | rd d(rd_data).run loop state -> wr e(wr_eng).run port ent ch ent_e slot 0 .len {beat} | yes (start) |
| 1 | +fix:9a | fix:9a | pass | 5.58 | 36081 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state left {start,issue_aw} | yes (period) |
| 2 | +fix:10s | fix:10s fix:9a | pass | 4.69 | 36928 | rd a(rd_addr).run state addr {start,issue_ar} -> rd a(rd_addr).run state addr {start,issue_ar} | yes (period) |
| 3 | +bypass:c | bypass:c fix:10s fix:9a | pass | 5.04 | 30601 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | no (period worse) |
| 4 | +fix:10c | fix:10c fix:10s fix:9a | pass | 4.94 | 35710 | rd a(rd_addr).run state addr {start,issue_ar} -> rd a(rd_addr).run state addr {start,issue_ar} | yes (area, same worst path) |
| 5 | +bypass:c | bypass:c fix:10c fix:10s fix:9a | pass | 4.74 | 30091 | rd a(rd_addr).run state addr {start,issue_ar} -> rd a(rd_addr).run state addr {start,issue_ar} | yes (period) |
| 6 | +depth:wr_sts.ent=0 | bypass:c depth:wr_sts.ent=0 fix:10c fix:10s fix:9a | pass | 4.74 | 28582 | wr e(wr_eng).run state addr {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | yes (area) |
| 7 | +fix:11a | bypass:c depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a | pass | 4.51 | 28660 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | yes (period) |
| 8 | +depth:rd_data.cmd=0 | bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a | emit refused: FW-E-NB-PORT (10.1; rechecked 10.3b, eng cfg) | - | - | - | no (check) |
