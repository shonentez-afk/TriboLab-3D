# Открытые вопросы и блокеры
Обновлять вместе с PROJECT_STATE, ROADMAP, START_NEW_CHAT, PASS_LOG после каждого прохода.
| ID | Вопрос | Статус / следующий gate |
|---|---|---|
| O01 | CI Windows/Linux для P1 dev2 | CLOSED: 46568461455 SUCCESS, 61+61 tests, source/EXE E2E, код 4db0038 |
| O02 | Portable EXE, чистый ПК, AMD 780M | portable artifact 15447939927 verified; actual user offline/AMD acceptance OPEN |
| O03 | React/Three.js/Tauri vs PySide6 | целевой Tauri/WebView2 + React/Three.js + stdio реализован в коде 953de29 по решению владельца; Rust/NSIS/WebView2 CI и actual PC ещё открыты; PySide6 резерв |
| O04 | Pint/lock/единицы | 89 tests; CI package-lock получен, Cargo.lock ожидается; фиксация lock и Pint не завершены |
| O05 | SKF и другие источники/лицензии | подтвердить оригинальные нормы, права на кривые, каталоги; product license владельцем |
| O06 | Реальный узел и G2/G3 | exact bearing/housing CAD, mass, geometry, seals, feed/drain, measured values |
| O07 | Реология и пенетрация | получить измерения/источники; не выводить HB из NLGI |
| O08 | Research V&V/solver/ресурсы | R0–R7, uncertainty, data, benchmark; WES закрытый, не обещать точное воспроизведение |
| O09 | Проект и хранение | SQLite v1 и exact version; миграции, резервные копии, большие артефакты и safety |
| O10 | UI QA | P1 14 E2E passed; P2 repeat Windows/Linux 89+11+14 PASS, run 46571481326; native/AMD OPEN |

| O11 | P2 CI и native installer | [46571481326](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326) — source jobs both SUCCESS; native in progress. Не выдавать setup до успешного installed WebView2 E2E |
| O12 | P2 методики и каталог | 45 карточек, 23 условных / 22 blocked_source; STLE quantity units конфликт grams/oz vs cm³, NACHI scope/figures, NKE original, NSK source extraction, SKF exact original. Никаких production approvals |
| O13 | P2 хранение/GUI | отдельная SQLite v1 calculations/catalog, старые проекты сохранены; миграции/.tribolab ZIP, расширение каталога, actual Windows UX и dependency locks открыты |