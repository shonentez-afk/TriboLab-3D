# Журнал функциональных проходов
| Дата | Проход | Код | Проверки | Артефакты и состояние |
|---|---|---|---|---|
| 2026-12-01 | BL0 | c21502a, 57dc3d6 | originals Git SHA exact | оба Work отчёта в audit |
| 2026-12-01 | P1 foundation dev1 | 2365863 / 34ab245 | 38 local, Actions 46566379343 и 46566765583 SUCCESS | foundation wheel, JSON |
| 2026-12-01 | P1 diagnostic dev2 | bc161dc | 60 pytest local, tsc, JS syntax; новый CI pending | source, SQLite, WebGL G1, CI portable + browser; runtime hardware and native shell pending |
| 2026-12-01 | P1 CI correction | 5644d37 | Ubuntu 26.04/Playwright incompatible; pinned 24.04, 46568243008 Linux SUCCESS; Windows EXE failed CP1252 Cyrillic DB log | root cause verified from artifact server.log |
| 2026-12-01 | P1 dev2 portable candidate | 4db0038 | **[46568461455 SUCCESS](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455)**, 61/61 local, 61/61 each Windows/Linux, source E2E + Windows packaged E2E (14 checks), wheel; Cyrillic regression passed | [Portable](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455/artifacts/15447939927) ID 15447939927, inner SHA256 1ec8cface132332591ef257315dcee74356712185ccb25babcda68db0765c2d5; [Windows QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455/artifacts/15449082541) · [Linux QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455/artifacts/15449387268) |
P1 automatic gate passed; user/hardware/native installer gates open, P2 next after user check. Source archive 26 code files Git blob SHA matched. Main unchanged. При смене чата начать с актуальных документов и head, не доверять одному старому статусу. 
