| it | move | options | check | period | area | worst path (G-form) | kept |
|---|---|---|---|---|---|---|---|
| 0 | start | (none) | pass | 6.46 | 36539 | rd d(rd_data).run loop state -> wr e(wr_eng).run port ent ch ent_e slot 0 .len {beat} | yes (start) |
| 1 | +fix:9a | fix:9a | pass | 5.58 | 36081 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state left {start,issue_aw} | yes (period) |
| 2 | +bypass:c | bypass:c fix:9a | pass | 6.54 | 29731 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state left {start,issue_aw} | yes (area, same worst path) |
| 3 | +fix:10c | bypass:c fix:10c fix:9a | pass | 6.69 | 29414 | rd a(rd_addr).run state left {start,issue_ar} -> rd a(rd_addr).run state left {start,issue_ar} | no (period worse) |
| 4 | +depth:wr_sts.ent=0 | bypass:c depth:wr_sts.ent=0 fix:9a | pass | 5.79 | 28218 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state left {start,issue_aw} | yes (period) |
| 5 | +fix:10c | bypass:c depth:wr_sts.ent=0 fix:10c fix:9a | pass | 6.64 | 27817 | rd a(rd_addr).run state left {start,issue_ar} -> rd a(rd_addr).run state left {start,issue_ar} | no (period worse) |
| 6 | +depth:rd_data.cmd=0 | bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:9a | emit refused: FW-E-NB-PORT (10.1; rechecked 10.3b, eng cfg) | - | - | - | no (check) |
| 7 | +fix:10s | bypass:c depth:wr_sts.ent=0 fix:10s fix:9a | pass | 5.30 | 28967 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | yes (period) |
| 8 | +fix:10c | bypass:c depth:wr_sts.ent=0 fix:10c fix:10s fix:9a | pass | 4.74 | 28582 | wr e(wr_eng).run state addr {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | yes (period) |
| 9 | +depth:rd_data.cmd=0 | bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:9a | emit refused: FW-E-NB-PORT (10.1; rechecked 10.3b, eng cfg) | - | - | - | no (check) |
| 10 | +fix:11a | bypass:c depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a | pass | 4.51 | 28660 | wr e(wr_eng).run state left {start,issue_aw} -> wr e(wr_eng).run state addr {start,issue_aw} | yes (period) |
| 11 | +depth:rd_data.cmd=0 | bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a | emit refused: FW-E-NB-PORT (10.1; rechecked 10.3b, eng cfg) | - | - | - | no (check) |
