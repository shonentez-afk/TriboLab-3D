# Открытые вопросы и блокеры
Обновлять вместе с PROJECT_STATE, ROADMAP, START_NEW_CHAT, PASS_LOG после каждого прохода.
| ID | Вопрос | Статус / следующий gate |
|---|---|---|
| O01 | P1 dev2 CI | CLOSED 46568461455 SUCCESS |
| O02 | Real Windows offline, AMD 780M | OPEN, ни облачная source QA, ни NSIS silent install не заменяют реальный ПК |
| O03 | Целевой Tauri/WebView2 | native dev1 compile и install прошли два раза, CDP automation failed. Dev2 source/native run 46572965090; сохранить Tauri, без внешнего браузера в штатном приложении |
| O04 | Зависимости и единицы | npm 94 packages, Cargo 406 packages, runtime Python pinned из CI; повторный npm ci/lock drift gate; Pint, hash wheelhouse, полный SBOM ещё OPEN |
| O05 | OEM источники/лицензия | первоисточники и права на производные каталоги/кривые; лицензия продукта владельцем |
| O06 | Реальный узел G2/G3 | exact bearing/housing CAD, масса, geometry, seals, feed/drain, measured values |
| O07 | Реология/пенетрация | NLGI class + actual/range/method в dev2; нужны измерения и температурные кривые, не выводить HB из NLGI |
| O08 | Research V&V | R0–R7, uncertainty, data, solver benchmarks, закрытые файлы WES |
| O09 | Хранение | legacy P2 dev1 replay проверен, каталог JSON atomic/dedup; .tribolab ZIP, миграции, резервные копии, большие артефакты OPEN |
| O10 | UI QA | dev1 89+11+14 обе ОС passed; dev2 105 local, actual browser and native E2E pending; AMD OPEN |
| O11 | Native installer | [CI 46572965090](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46572965090), CI-only registry policy restore + CDP diagnostics, installed sidecar smoke; не выдавать setup до successful native test |
| O12 | P2 методы | 49 cards /29 conditional/20 blocked; NTN screenshot verified, NACHI text only; STLE quantity units конфликт, NKE/NSK/SKF exact source, nomograms (manual no extrapolation); production approvals отсутствуют |
| O13 | Каталог | 4 габаритных учебных bearing, 6 grease profiles (4 SKF source-specific), batch JSON 500/256KiB; реальные OEM variants, расширение, rights, density(T), rheology data OPEN |
| O14 | Конфликт ревизий TDS | LGEP2 PDS 2024 nu100=18 vs другие SKF 16; LGLT2 17/3.8 vs 18/4.5; LGMT2 web nu100=10 vs chart11. Не усреднять, сохранять exact source и актуальный TDS поставщика |
