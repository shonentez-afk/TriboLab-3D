# Дорожная карта TriboLab 3D

## Последний контроль P2-A/C — 01.12.2026

- [46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322): Ubuntu 308 passed, 1 failed. Все 100 независимых контрольных карточек прошли; ошибочная общая проверка требовала раздел методички даже для `CONTACT` и `OIL-GEAR-JOURNAL-SEAL`, хотя они вне 49 разделов (P4/P6). Исправлено [c4e70de25d33f](https://github.com/shonentez-afk/TriboLab-3D/commit/c4e70de25d33f452a4839b4a42fd8b7cb35456c2): 98 карточек обязаны иметь разделы 1–49, две исключённые обязаны оставаться blocked_source и future_research; в экспорт добавлено поле scope. Формулы, блокировки и исторические паспорта не изменены. Повторный [CI 46584118703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703) запущен, проверить завершение и evidence JSON/CSV.
- P2-C studies 065a9d758176: Ubuntu [46583676531](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583676531) SUCCESS, 208 pytest; Windows browser/native ещё проверяются. P2-D 8373e24a67b5: [46583409482](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482) обе source jobs SUCCESS, native installer в работе. Не объявлять P2 принятым до полного gate. Реальные offline и Radeon 780M не испытаны.


## Актуальные gates P2

| Gate | Состояние |
|---|---|
| P2-A | 49/49 sections traced; 100 method evidence fixtures added; 11 blocked; source review/units/full Pint OPEN |
| P2-B | G1 responsive fit and route overlay source CI passed for 4270227; actual catalogue variants and new screenshot visual QA OPEN |
| P2-C | A/B, compatible charts, CSV, JSON, source metadata implemented; sensitivity/calendar added 065a9d7; latest complete CI and UX pending |
| P2-D | official WebDriver launch gate implemented; installed EXE success not established; real offline and Radeon 780M OPEN |
| P3 | NOT STARTED; no main merge before P2 acceptance |

See [P2_REPORT](P2_REPORT_RU.md), [METHOD_EVIDENCE](METHOD_EVIDENCE_RU.md), [native checklist](P2_NATIVE_ACCEPTANCE_RU.md).

---


## Контроль P2-B dev4: актуальный срез CI и визуальной проверки (01.12.2026)

- Код: `202818acc550f4e58ad298e40933864f261f9de6`; [CI 46581548791](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791). Проверка lock, Windows source и Ubuntu 24.04 source завершены SUCCESS. Локально и в исходной CI-сборке: 202 pytest. Ubuntu: 19 P2 и 14 BL1 browser checks; wheel, schema, TypeScript/Vite — PASS. Архив Ubuntu проверен по SHA256 и CRC. Windows source также SUCCESS. [Ubuntu QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791/artifacts/15455142527), [Windows QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791/artifacts/15455795065). SHA256 Ubuntu: `8d7e3c25df46ec2346126e5f6952f8aed70eb4a0c2aa854dc1c396c090d1dea0`. Windows artifact digest: `2cb58dda65ec663563887e4edd08735f36d256d2631740be3de0ce68445f9e79` (из CI metadata, архив отдельно не проверялся).
- Реальные снимки из Ubuntu QA: `artifacts/p2-browser/07-housing-side.png`, `08-housing-ring.png`. Проверены визуально: разъёмный корпус, вал, штуцеры и отдельные зоны видны; боковая и центральная подача различаются. **Открытые замечания:** нижняя часть основания частично обрезана, тонкие каналы местами перекрываются деталями. В P2-C требуется автоматическое кадрирование по габаритам сборки, контрастная трассировка канала и проверка разных размеров окна. Это условная иллюстрация G1, не измеренная геометрия OEM и не расчёт течения.
- Native Tauri/WebView2 Windows x64 на момент записи IN_PROGRESS (Frontend and NSIS offline installer); готовность установщика и native E2E не подтверждены. Реальная офлайн-приёмка и Radeon 780M остаются открыты. Источники и области применения P2-A: 89/100 вычисляемых условно, 11 заблокированных; покрытие 49 разделов не означает научной валидации. Не переходить к P3: следующий крупный проход P2-C с закрытием остатка источников/визуальных замечаний P2-A/B, затем P2-D. 


## Текущий срез P2-B dev4 (01.12.2026)
Код 202818acc550f4e58ad298e40933864f261f9de6, 22 Git blobs сверены побайтно. 202/202 local pytest (181 P2-A +21 P2-B), schema/compileall, TS/TSX syntax 6 файлов; wheel dev4 собран до финальной доработки зон, повторить финальный wheel в CI. [CI 46581548791](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791) запущен, frontend-lock job SUCCESS; source Windows/Linux и native пока не завершены. Не считать P2 принятым. Main неизменён.
- P2-A dev3, код 47aa9f3: 100 карточек, 89 conditional-capable, 11 blocked_source, полная трассировка всех 49 разделов и 31 ссылки исходного DOCX (SHA256 466f4ddc74c9ed30ded7ace6c44a3437d1ad5805cb9390704cc369aa09557ff2). 181 local pytest. [46580132221](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46580132221) FAILURE: frontend-lock, Python и TS/Vite прошли, source E2E обе ОС остановились на повторном импорте dev2 (UI статус остался «Архив расчётов загружен»), native CDP E2E также failed. В dev4 переход в архив после окончания загрузки + ожидание статуса в E2E. Повторную проверку не пропускать.
- P2-B dev4: новый Assembly/Port/BearingRef + ASSEMBLY_REV p2-0.2.0-dev4; 6 собственных G1 корпусов split/pillow/flange2/flange4/take_up/machine, bare и unknown (8 шаблонных записей). Не OEM CAD, габариты подшипника из карточки, формы корпусов типовые пропорции; конкретные каталожные габариты корпуса и специальные конструкции ещё не подтверждены. Scene binding всех 100 карточек через planned_scene; выбор метода/3D-схемы, вращение, разрез, скрытие кольца. G1 uses own Three.js mesh only, no physical solver.
- Шесть смысловых точек side_left/side_right/ring/seal_left/seal_right/escape; state installed/plugged/prepared/not_present/unknown + reference; отдельные bearing/housing left-right/seal left-right capacities, origin/evidence, связь с обозначением/типом/d/D/B текущего подшипника; координаты и ось допускаются в JSON, графическое расположение пока условное. Установка не доказывается рисунком. Запрет несовместимых путей, заглушек и неподтверждённого отвода для соответствующих операций; неизвестный объём не равен нулю. Применимость источника и bearing flags остаются отдельными проверками. Нет автоматического подтверждения OEM. Для Q-HOUSING-SIDE/RING при заданных Vb=200/Vh=100/rho=.9 контроль 216/198 g, 100% подшипника и 40/20% полости корпуса; доли рисуются только после условно допустимого расчёта, никакого объёма из mesh. Для дозы пополнения не выводить процент заполнения без исходной массы.
- Каталог сохранённых узлов SQLite и обмен JSON с атомарным импортом/дедупликацией; новые паспорта с assembly и scene metadata, dev1/dev2/dev3 replay прежними версиями. dev3 fixture SHA256 паспорта 72b626efc1fafa1f37740ce9749e4b75b980856909be2a44d6558fb09f442b52. 21 новый тест: границы и связи, 216/198, seal, plugged/unknown, purge outlet, no housing, сохранение, tamper, stdio. UI E2E добавлен, не подтверждён до CI и осмотра реальных скриншотов.
- P2-A остаётся открытым: 11 blocked_source (включая 2 будущих расширения и родительские aliases), точные оригинальные страницы/единицы/номограммы, области применимости и данные OEM, полный Pint, переменные режимы/нагрузки. Полное покрытие разделов не равно автоматизации/научной валидации. Не терять [HANDBOOK_COVERAGE_RU](HANDBOOK_COVERAGE_RU.md) и список ограничений.
- P2-B остаток: source-reviewed габариты/варианты конкретных корпусов, отдельные каналы/подтипы/точные визуальные источники, подтверждение визуального UX/3D screenshot, совместимость и P2-C A/B иллюстрации для разных сборок, расширение паспорта/экспорта. Не переносить точный CAD/STEP/IGES/геометрический объём из P3, физику P4/P5. P2-C — сравнение, графики, паспорта, сценарии и планирование; P2-D — native E2E/UX/installer/offline/AMD. Не повторять неработающий CDP без изменения подхода: официальный WebDriver/tauri-driver как отдельный gate. Не выдавать installer до полного native pass.

## История предыдущих записей (актуальное состояние выше)

## Актуальное уточнение P2: корпуса, пресс-маслёнки и маршруты смазывания (01.12.2026)
По требованию владельца калькулятор P2 должен использовать собственные облегчённые G1-иллюстрации соответствующих подшипниковых узлов, воссозданные по доступным размерам, внешнему виду и проверенным схемам. Пресс-маслёнки (тавотницы), их ориентация, активная/закрытая точка, канал подачи, зона назначения, уплотнения, выход отработанной смазки и отсутствие подтверждённого выхода являются самостоятельными элементами. Положение штуцера не определяет автоматически путь подачи. Ввод/выбор реальных данных для расчёта отделён от условной картинки: никакого вывода объёма полости, совместимости, наличия канала, давления и расхода по render mesh. См. [HOUSING_VISUALIZATION_RU.md](HOUSING_VISUALIZATION_RU.md). G1 illustrations и привязка к методам входят в крупный проход P2 (BL2–BL4); полноценный CAD, OEM STEP/IGES, точное построение/редактирование полостей и каналов остаются P3. Физические расчёты течения P4/P5. Требование записано, код ещё не реализован.

**Уточнение CI предыдущего кода:** [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635), code+lock 71dbc7f, завершён FAILURE: source Windows и Ubuntu SUCCESS, frontend lock SUCCESS, Tauri/NSIS build и silent install SUCCESS, installed engine stdio smoke SUCCESS, actual WebView2 E2E FAILURE (CDP unavailable, urlopen timeout); публикация проверенного setup пропущена. Предыдущий 46573548770 также завершён FAILURE на WebView2 E2E при успешных source jobs. Не считать P2 принятым. Следующий инженерный gate: исправить native E2E, не включать диагностический порт в штатную сборку; затем offline/AMD.

## Предыдущие записи (история; при расхождении действует актуальное уточнение выше)

Фактическое уточнение CI: [46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) — frontend-lock SUCCESS, Ubuntu 24.04 source/renderer SUCCESS (107 pytest, полные P2 и BL1 browser E2E, TS/Vite, schema/wheel), [Linux QA artifact 15451666676](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770/artifacts/15451666676), SHA256 ZIP 68089652aad3abb5234378ac57e7d5b07e23a34a58c38fa6a58a47ac385f2acd. Windows source и native NSIS/WebView2 ещё выполнялись при фиксации. Code+exact lock 71dbc7fcf6233ca35922ce30cf1810c2dd5b6a46; новый [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635) queued на момент проверки. Окончательный статус каждого run проверять в GitHub, P2 gate остаётся OPEN.
BL0: документация интегрирована; P1 portable CI пройден; P2 dev2 расширенный кандидат, 107/107 local, 49 карточек, 29 conditional/20 blocked. Lock Tauri 2.13.0 verified; повторный CI 46573548770 ещё выполнялся. P2 gate не закрыт; P3 только после приёмки. BL/R остаются критериями и зависимостями.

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

## P2 dev2 / 0.2.0-dev.2 — текущий кандидат
Код 7038c619f81b46582166497d041d1925569c12f2, 20 изменённых/новых файлов сверены по Git blob SHA. Локально 105/105 pytest (61 BL1 + 28 dev1 P2 + 16 новых), Python compileall, 4 TS/TSX syntax, wheel. Полная компиляция TS с зависимостями и Rust — новый CI, не объявлять выполненной по локальному syntax. [CI 46572965090](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46572965090) запущен, финал не проверен.
- 49 карточек: 29 conditional-capable, 20 blocked_source. 4 analytical, 12 methodology_draft, 6 manual_source, 5 text_reviewed, 2 page_reviewed. Q-NACHI-INIT/RELUB активированы условно по двум оригинальным текстам; Q-NTN-VOL, Q-NTN-INIT, T-NTN-MANUAL, Q-SKF-PRECISION-MANUAL добавлены. Автоматический T-NTN остаётся blocked_source. Формулы не утверждают норму. NACHI screenshots недоступны; reference SG .9, точная ширина внутреннего кольца, radial subset. NTN 2203E A-114 и A-118/119 проверены визуально; K вручную из таблицы, пример 6206 5500 ч ручной, >80°C поправка (2/3) за 10°C; ULTAGE исключён. SKF precision K/Gref только из источника.
- Материалы: 4 исходных учебных подшипника, 2 учебных/исследовательских материала + 4 карточки SKF с конкретной редакцией. NLGI 1-2/2-3, actual penetration отдельно от min/max TDS, стандарт/условия. Плотность и фактическая пенетрация новых записей неизвестны (null), не 0.9. LGEP2 2024 PDS nu100=18, другие SKF страницы 16; LGLT2 NO page 17/3.8, другие 18/4.5; не усреднять. LGHP2 NLGI2-3, диапазон 245–275. Нет выведения HB из NLGI.
- Каталог JSON: импорт/экспорт пользовательских ревизий, schema_version strict integer 1, 500 записей / 256 КиБ, валидация всех до транзакции, дубликаты пропускаются, прежние записи не меняются, без передачи файловых путей/команд. Legacy P2 dev1 passports воспроизводятся по frozen registry и прежней форме input; тест реального CI JSON 561aa7c7c413c2e1d70f006405563c9ab003dc9d04a40837be4587c0e5e9a5b0. Старые BL1 stand snapshots без изменения. 
- Закреплены package-lock (94 packages, из успешных source CI обеих ОС) и Cargo.lock (406 packages из успешной компиляции native dev1, изменена версия только корневого пакета), runtime Python versions по CI. npm ci, проверка git diff lock drift после сборки. Rust toolchain пока stable; полный reproducible hash wheelhouse/SBOM и Pint ещё нет. Локальная typing-inspection 0.4.4, CI pinned 0.4.5; подтвердить новым прогоном.
- Native dev1: оба CI 46571233336 и 46571481326 завершились FAILURE из-за WebView2 CDP gate. Оба Tauri NSIS build и silent install SUCCESS, но env WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS не обеспечила подключение CDP; secondary temp cleanup error. Не выдавать installer как прошедший тест. Dev2: CI-only временная per-executable policy HKCU AdditionalBrowserArguments (Microsoft WebView2 debug docs), restore в finally, direct CDP diagnostics, cleanup tree, никаких debug flags в релизном приложении. Добавлен отдельный installed sidecar stdio smoke (точная установленная копия, Cyrillic DB, EOF, legacy report и 49 методов). Native и новый E2E пока не подтверждены.
- Предыдущий подтверждённый baseline P2 dev1: source Windows/Linux 89 pytest + 11 P2 + 14 BL1 browser checks SUCCESS в 46571481326; [Windows QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326/artifacts/15449787978), [Linux QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326/artifacts/15450113380). P1 dev2 portable 46568461455 SUCCESS; внешний браузер, не целевой native.
- Следующий шаг: проверить новый run https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46572965090, actual source, installed engine, WebView2 E2E, lock drift; если failure, логи/диагностика, исправление и повтор. После native success проверка clean offline Windows/AMD у владельца, продолжить оставшиеся источники/каталоги, BL2–BL4 P2 не закрывать автоматически. P3 CAD/конструктор/G2/G3/L1 после P2. Main 52294fe неизменён.
