# Открытые вопросы и блокеры P2 dev4

## Последний контроль P2-A/C — 01.12.2026

- [46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322): Ubuntu 308 passed, 1 failed. Все 100 независимых контрольных карточек прошли; ошибочная общая проверка требовала раздел методички даже для `CONTACT` и `OIL-GEAR-JOURNAL-SEAL`, хотя они вне 49 разделов (P4/P6). Исправлено [c4e70de25d33f](https://github.com/shonentez-afk/TriboLab-3D/commit/c4e70de25d33f452a4839b4a42fd8b7cb35456c2): 98 карточек обязаны иметь разделы 1–49, две исключённые обязаны оставаться blocked_source и future_research; в экспорт добавлено поле scope. Формулы, блокировки и исторические паспорта не изменены. Повторный [CI 46584118703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703) запущен, проверить завершение и evidence JSON/CSV.
- P2-C studies 065a9d758176: Ubuntu [46583676531](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583676531) SUCCESS, 208 pytest; Windows browser/native ещё проверяются. P2-D 8373e24a67b5: [46583409482](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482) обе source jobs SUCCESS, native installer в работе. Не объявлять P2 принятым до полного gate. Реальные offline и Radeon 780M не испытаны.


## Приоритетные незакрытые вопросы после P2-C/D commits

- O03: native CDP timeout подтверждён журналом 46581548791; official matching WebDriver gate 8373e24, результат pending. Если отказ, читать реальные msedgedriver/installer/worker логи и исправить причину, не отключать тест.
- O05: 100 controls, 89 positive + 11 refusal planned; source evidence audit artifact pending; original edition/permissions/nomogram and source-specific limits not certified; 11 blocked remain. Full Pint, shared loads and actual catalogues remain.
- O06/O07: auto-fit, narrow width, contrast and conditional route 4270227 source CI passed; visually inspect 07–11 screenshots before closing. Coordinates/axis require evidence; no exact OEM routing inferred.
- O09/O11: independent A/B and CSV/JSON; latest sensitivity/calendar and method evidence tests pending. No XLSX/PDF native export yet; existing HTML printable passport, JSON and CSV. Imported old reports remain historical. Pair persists by export/import, individual reports by archive; study export JSON, study re-import/verification and durable project bundle remain.
- O02/O13: real clean offline install on Windows with no existing runtime, actual Radeon 780M rendering/performance and hardware acceptance OPEN. CI Windows is not proof of offline hardware. [Native acceptance checklist](P2_NATIVE_ACCEPTANCE_RU.md).
- P2 remains OPEN; continue until all gates pass, do not switch P3/main.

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

## Список gates
| ID | Gate | Статус |
|---|---|---|
| O01 | P1 baseline 46568461455 | PASS, historical portable |
| O02 | Real Windows offline/AMD 780M | OPEN |
| O03 | Native WebView2 E2E | dev2/dev3 CDP failed; dev4 CI pending; новый WebDriver approach необходим |
| O04 | Locks / Pint / SBOM | npm/Cargo/runtime Python pinned; full Pint/hash wheelhouse/SBOM OPEN |
| O05 | Method source review | matrix 49 sections, 100 cards; 11 blocked incl parent/extension; exact original scope OPEN |
| O06 | G1 housing library | dev4 source implementation; visual QA/source dimensions/actual variants OPEN; P3 precise CAD |
| O07 | Port geometry and evidence | semantic states/routes/capacities, origin + source, linked bearing; exact positions/rendering and more variants OPEN |
| O08 | Research V&V/R0–R7 | P4/P5, no fake physics |
| O09 | Archive & export | dev1/dev2/dev3 replay + dev4 Assembly; full UI repeat import CI and richer passport, .tribolab ZIP/migrations OPEN |
| O10 | P2-A source E2E | dev3 CI failure at legacy import, dev4 sequencing correction, new CI required |
| O11 | P2-C comparison/graphs/plan | OPEN; existing report/HTML/JSON partial |
| O12 | Data rights/real catalogue | exact OEM catalogues, licensing and TDS conflicts OPEN |
| O13 | Native installer | dev4 run https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791, no artifact before native E2E success |

## Historical notes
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
