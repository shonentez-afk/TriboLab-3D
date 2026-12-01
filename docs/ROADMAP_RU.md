# Дорожная карта TriboLab 3D
BL0: проектная документация интегрирована; D01/D05/D06/D07/D09 остаются открыты. P1 / BL1 dev2: диагностический A/B стенд, SQLite и portable EXE прошли CI Windows/Linux; целевая оболочка, чистая Windows/AMD, Pint/lock не пройдены. Кандидат на пользовательскую приёмку. P2 dev1 в приёмке, см. актуальный блок ниже. Все BL/R остаются критериями и зависимостями; не выдавать prototype за Engineering 1.0.

| ID | Задачи | Критерий приёмки / выход |
|---|---|---|
| BL0 | требования, архитектура, лицензирование, источники, ADR, риски | пакет документов и решение о baseline |
| BL1.1 | monorepo, Python/TS, schema, CI, versions, units | Windows/Linux smoke, сборка, dimension tests |
| BL1.2 | вертикальный прототип 22220: Python → UI → Three.js → snapshot | 41.4/16.56 г, корректная маркировка учебной модели, reload |
| BL2.1 | Q-SKF, свободный объём, заполнение | 4 эталона и validation failures |
| BL2.2 | FAG/NKE/NSK/NACHI/SNR/Klüber/STLE, спец. дозы | полное покрытие reviewed методов, независимые единицы |
| BL2.3 | корпус/уплотнение, замена, auto, planning | нет двойного учёта, 120 г fixture |
| BL3.1 | STLE/NKE, температуры, нагрузка | golden и граничные случаи |
| BL3.2 | SKF, FAG, SNR, NTN, NSK, NACHI, JTEKT nomograms | двойная оцифровка или ручной вход; SNR/NTN контроль |
| BL3.3 | GPF, ресурс NSK/NACHI/JTEKT/GfT, переменные режимы | ресурс отдельно от интервала; sealed guard |
| BL4.1 | каталог обозначений, размеры, exact variants, CRUD/import | 4 эталонных типоразмера, затем открытый набор после лицензии |
| BL4.2 | корпуса, seals, OEM, данные нагрузок и скоростей | проверенная совместимость и ссылки |
| BL4.3 | TDS library, profiles, revisions, document extraction review | каталожная смазка без выдуманной реологии |
| BL5.1 | процедурные шариковый и сферический G1 | размеры, разрез, exploded, кинематика |
| BL5.2 | цилиндрический, конический, игольчатый, упорный и angular | параметризация и geometry tests |
| BL5.3 | CadQuery/OCP STEP/IGES, G2/G3, mesh pipeline | проверка замкнутости, объёма и единиц |
| BL6 | конструктор вала, корпуса, уплотнений, каналов и полостей | отдельные зоны без пересечений, совместимость |
| BL7 | L1 mass balance, дозы, вращение, разрез, режимы, overflow | масса сохраняется; никакого фальшивого CFD |
| BL8 | A/B, multi-method, linked cameras, snapshots, отчёты | reproducible scenario, экспорт, UX/e2e |
| BL8-R | Engineering 1.0 Windows offline | установщик, приёмка на AMD, docs, verified registry |
| BL9 | rheology fit: HB/Bingham/Cross/Carreau; CSV/T curves | fit synthetic+published, residuals, units |
| BL10 | зональная физика, SPH/MPM/VoF spikes | benchmark, выбор solver на основании тестов, L2 |
| BL11 | thermal RC, friction, heat transfer, duty cycles | analytical + measured benchmark, uncertainty |
| BL12 | Hertz, load distribution, EHL, kappa/lambda, starvation research | independent contact benchmark, validated scope |
| BL12-R | Simulation 2.0 | L2 limitations, calibration, A/B physics |
| BL13.1 | OpenFOAM adapter, mesh, Linux/WSL, jobs, export VTK | small VoF benchmark + cancellation + logs |
| BL13.2 | grease non-Newtonian channel and moving boundary | convergence and mass balance |
| BL13.3 | reproduce WES 2026 bearing case in feasible scale | documented inputs/mesh/results/errors; no full reproduction claim without data |
| BL14 | DOE/SALib, batch sweeps, measured CSV, uncertainty/report | repeatable run manifests and comparisons |
| BL15 | Research 3.0, validation, optimization, installer/optional workers | scope-specific V&V report, hardware tests, licenses |
| BL16+ | oil lubrication, journal bearings, gears, channels, chains, seals, automatic systems | separate domain plugins and benchmarks per family |

## Release policy
Early demo after BL1.2; alpha after BL4 + basic BL5; Engineering after BL8-R. No need to wait for CFD to demonstrate value. Stages BL2–BL7 can overlap after contracts frozen. Research features remain experimental until validated. No phase silently removed from concept PDF.

## Initial work
1. ADR-001 compare Tauri vs alternative Windows packaging with Python/CAD.
2. Create schemas, tests, units, method card template, source register.
3. Verify SKF original B.4 and license for reference data; golden fixture four sizes.
4. 3D G1 22220 spike with controlled fill; clearly label schematic.
5. Build CI zip and test on target laptop; record performance and decide baseline.

## Уточнение после независимой экспертизы (приоритет над исходной трактовкой)
- BL0: интегрировать оба отчёта, фиксировать D01–D09 как условные решения/открытые вопросы, сохранить исходные материалы вне публичной базы при неизвестных правах.
- BL1.1: минимальные Python/TS contracts, units (Pint после проверки зависимости), handshake, snapshot, Windows/Linux smoke, два packaging spikes. Отдельно проверять clean offline Windows, путь с кириллицей, отсутствие Python, запуск/отмена/сбой sidecar, воспроизводимость и AMD 780M. Без фактического прогона не закрывать BL1.1.
- BL1.2: один вертикальный прототип 22220 с G1 и массой/объёмом, 41,4/16,56 г, A/B paths, immutable snapshot; не ждать полного каталога/CAD/CFD. 
- BL2–BL4: независимые карточки источников, права, результаты различного типа, nomogram digitization или blocked_source. 
- BL5–BL8: контракты CAD и измерений, mass balance L1, UI/отчёты, Windows release.
- BL9: реометрия, пенетрация и механическая стабильность, fit и независимые данные; R0/R1 аналитика.
- BL10: консервативные секторы и калибровка L2, сравнение 24/48/96, альтернативы только после эталона.
- BL11–12: тепловая сеть, маслоотделение/старение отдельно, Hertz/EHL, не выводить плёнку из G1/CFD bulk.
- BL13.1 R2: OpenFOAM version-pinned worker, HB/VoF/AMI, лог, сетка, отмена.
- BL13.2 R3–R4: ролик и зазор, 32224-XL аналог, качественное сравнение кадров.
- BL13.3 R5–R6: **собственная открытая двухрядная наклонная задача**, 21/35/45%, 0/±5°, реверс, остановка, pressure, баланс. WES 2026 — качественный ориентир, точная репликация возможна только при доступе и разрешении на исходные данные.
- BL14–15 R7: интеграция, measured hold-out, DOE/SALib, калибровка, scientific release; BL16+ остаётся.
Параллельные линии: источники/права, инженерное ядро, G1, Windows упаковка, получение измерений, исследовательские эталоны. См. BENCHMARKS, SOLVER_SELECTION и полный CFD-отчёт. Не назначать календарные сроки без фактических измерений.

## Фактический результат BL1.1 foundation
38 локальных pytest, TypeScript, JSON Schema, A/B snapshot, wheel; CI 46566379343 Windows/Linux success. Дозы SKF в статусе conditional (draft), источник и actual geometry должны быть подтверждены. Осталось: dependency lock/Pint, clean offline installer/sidecar, сравнение Tauri/PySide6, AMD. Не отмечать BL1.2 как выполненный до GUI/G1.

## Порядок исполнения с 01.12.2026
[Крупные функциональные проходы P1–P6](DEVELOPMENT_PASSES_RU.md) — обязательный уровень выполнения. BL/R сохраняются. P1 dev2: 61 локальных + 61 на каждой CI OS, source WebGL2 + SQLite + JSON + packaged Windows EXE E2E; [CI 46568461455 SUCCESS](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455) · [portable](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455/artifacts/15447939927). Код 4db0038. Принять пользователем на реальном ПК; native shell/Pint/lock остаются открыты. Следующий P2: единый проход BL2–BL4 (методы количества/интервала/ресурса, каталог, источники, сравнение, паспорт, хранение/отчёт). Не дробить по формулам; сохранять предыдущий стенд и тесты. Обновлять пять handoff-документов и факты проверок после каждого прохода.

## Текущий срез P2 dev1
Код 953de29 + c2eaf47, https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326. Реализация BL2–BL4 начата сквозным сценарием: 45 карточек, 23 условно вычислимых, 22 blocked_source; каталог/ревизии, расчётный паспорт/архив, React/Three.js A/B, Tauri + Python stdio. Native shell перенесён в P2 по решению владельца, P3 остаётся CAD/конструктор/G2/G3/L1. Linux CI 89 + 11 + 14 checks; Windows source regression 89, E2E race исправлен, повтор и native не завершены. Открыты точные первоисточники, полный охват методов/каталогов, Pint/locks, actual installation/AMD и миграции. Не закрывать BL2–BL4 и не переходить к P3 как к принятому.

## Повторная CI-приёмка P2 — подтверждённые результаты
Код c2eaf47e413c4510c2026bed4f2ff20c2792388b, [run 46571481326](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326). Оба jobs P2 source and renderer Windows/Linux — SUCCESS: 89/89 pytest на каждой ОС (0 failures/errors/skips), TS/Vite, 11 P2 браузерных checks и 14 BL1 регрессий, wheel/schema. Артефакты скачаны, ZIP integrity и SHA256 совпадают: [Windows QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326/artifacts/15449787978) ca5e4c22f18e4e9b32c1552df329ace2e0953ba001ac6fd0b6fc27c52554b830; [Linux QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326/artifacts/15450113380) cfd13e92d4c72fef27dfd35f2ef77b043237f5c3c9da490242374640c6ebe1e7. result.json и junit.xml подтверждают обе проверки. 94 npm lock packages семантически идентичны; lock-файлы пока CI evidence, не фиксированы в Git. Native Tauri/NSIS ещё in progress (Python regression and worker build SUCCESS, frontend and installer step running); окончательный статус run не проверен. Не считать Windows browser QA installed WebView2 QA. Реальная AMD/clean offline, Pint, Cargo/Python/npm lock, источники и полный P2 остаются открыты.