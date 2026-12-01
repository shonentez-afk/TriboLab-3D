# Открытые вопросы и блокеры

**Уточнение CI предыдущего кода:** [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635), code+lock 71dbc7f, завершён FAILURE: source Windows и Ubuntu SUCCESS, frontend lock SUCCESS, Tauri/NSIS build и silent install SUCCESS, installed engine stdio smoke SUCCESS, actual WebView2 E2E FAILURE (CDP unavailable, urlopen timeout); публикация проверенного setup пропущена. Предыдущий 46573548770 также завершён FAILURE на WebView2 E2E при успешных source jobs. Не считать P2 принятым. Следующий инженерный gate: исправить native E2E, не включать диагностический порт в штатную сборку; затем offline/AMD.

Фактическое уточнение CI: [46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) — frontend-lock SUCCESS, Ubuntu 24.04 source/renderer SUCCESS (107 pytest, полные P2 и BL1 browser E2E, TS/Vite, schema/wheel), [Linux QA artifact 15451666676](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770/artifacts/15451666676), SHA256 ZIP 68089652aad3abb5234378ac57e7d5b07e23a34a58c38fa6a58a47ac385f2acd. Windows source и native NSIS/WebView2 ещё выполнялись при фиксации. Code+exact lock 71dbc7fcf6233ca35922ce30cf1810c2dd5b6a46; новый [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635) queued на момент проверки. Окончательный статус каждого run проверять в GitHub, P2 gate остаётся OPEN.
Обновлять вместе с PROJECT_STATE, ROADMAP, START_NEW_CHAT, PASS_LOG после каждого прохода.
| ID | Вопрос | Статус / следующий gate |
|---|---|---|
| O01 | P1 dev2 CI | CLOSED 46568461455 SUCCESS |
| O02 | Real Windows offline, AMD 780M | OPEN, ни облачная source QA, ни NSIS silent install не заменяют реальный ПК |
| O03 | Целевой Tauri/WebView2 | native dev1 compile/install дважды PASS, CDP failed. Dev2 46572965090 mismatch; 2fba284 исправления и family 2.13.0, [46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) lock SUCCESS; native E2E OPEN |
| O04 | Зависимости и единицы | npm 94 packages, 2.13.0 Tauri family, exact CI lock SHA verified; Cargo 406 packages/runtime Python pinned; full native lock drift test, Pint, hash wheelhouse, SBOM OPEN |
| O05 | OEM источники/лицензия | первоисточники и права на производные каталоги/кривые; лицензия продукта владельцем |
| O06 | Реальный узел G2/G3 | exact bearing/housing CAD, масса, geometry, seals, feed/drain, measured values |
| O07 | Реология/пенетрация | NLGI class + actual/range/method в dev2; нужны измерения и температурные кривые, не выводить HB из NLGI |
| O08 | Research V&V | R0–R7, uncertainty, data, solver benchmarks, закрытые файлы WES |
| O09 | Хранение | legacy P2 dev1 replay проверен, каталог JSON atomic/dedup; .tribolab ZIP, миграции, резервные копии, большие артефакты OPEN |
| O10 | UI QA | dev1 89+11+14 обе ОС passed; dev2 107 local, 2fba284 UI import sequencing/labels fixed, повторный source/native E2E OPEN; AMD OPEN |
| O11 | Native installer | [CI 46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770), CI-only registry policy restore + CDP diagnostics, installed sidecar smoke; не выдавать setup до successful native test |
| O12 | P2 методы | 49 cards /29 conditional/20 blocked; NTN screenshot verified, NACHI text only; STLE quantity units конфликт, NKE/NSK/SKF exact source, nomograms (manual no extrapolation); production approvals отсутствуют |
| O13 | Каталог | 4 габаритных учебных bearing, 6 grease profiles (4 SKF source-specific), batch JSON 500/256KiB; реальные OEM variants, расширение, rights, density(T), rheology data OPEN |
| O14 | Конфликт ревизий TDS | LGEP2 PDS 2024 nu100=18 vs другие SKF 16; LGLT2 17/3.8 vs 18/4.5; LGMT2 web nu100=10 vs chart11. Не усреднять, сохранять exact source и актуальный TDS поставщика |
| O15 | G1 корпуса/тавотницы/маршруты в P2 | План принят; [HOUSING_VISUALIZATION_RU](HOUSING_VISUALIZATION_RU.md), единый контракт port/path/zone и method bindings, совместимость и provenance; P3 точный CAD. Реализация и тесты OPEN |
