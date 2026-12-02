# TriboLab 3D

## CI H1 — точка передачи 02.12.2026

Код `c1deda7452c7404fd743248942109a18c0a9f505`, [Actions 46808184048](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46808184048) — при фиксации: Frontend dependency lock verification: success; P2 source and renderer (ubuntu-24.04): in_progress; P2 source and renderer (windows-latest): in_progress; Tauri WebView2 Windows x64: in_progress. Полный PASS H1 ещё не подтверждён; проверять фактические job logs, quick-result screenshot и новую матрицу viewport, исправлять отказ без ослабления gate. Следующие проходы H2–H5 и 14 критериев подробно в [P2_HANDOFF_20261202_RU.md](docs/P2_HANDOFF_20261202_RU.md). Четыре рабочие вкладки уже внесены, но полноценный focused single-method editor, явное независимое сравнение, точные OEM-комплекты, интегрированный STEP/GLB viewer и точный dependency contract ещё не завершены. Не считать P2 принятым. В H1 список недавних паспортов информационный, открытие через существующий архив; требуется дальнейшая UX-проверка удобства, сохранения scroll/filter и поиска.

Последняя зелёная база UX-7 `979745190bc7a399c681c700413e7117fe5252ab` / [46634403347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347) all 4 SUCCESS. Повторно проверен фактический native diagnostics ZIP 15481233828: 3906963 bytes, SHA-256 `45fc6cbf42f381783797282d15c5141bf69b1410103183ea879291f88d18d1e2`, CRC OK, first-launch result.json 40 checks success, layout matrix 48 checks success; 391 pytest in CI. [Installer UX-7 15481033888](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347/artifacts/15481033888) ZIP expected 317663383 bytes, API SHA `8e517fc07988ba16726509fa790a76b9c6b9db230a333b41cefa144fbd7493c3`; not independently inspected installer bytes in this pass. Do not mix builds. Offline VM/Radeon/Excel, scientific sources/OEM, redistribution and signing OPEN; no main merge and P3 NOT STARTED.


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
- P2-A остаётся открытым: 11 blocked_source (включая 2 будущих расширения и родительские aliases), точные оригинальные страницы/единицы/номограммы, области применимости и данные OEM, полный Pint, переменные режимы/нагрузки. Полное покрытие разделов не равно автоматизации/научной валидации. Не терять [HANDBOOK_COVERAGE_RU](docs/HANDBOOK_COVERAGE_RU.md) и список ограничений.
- P2-B остаток: source-reviewed габариты/варианты конкретных корпусов, отдельные каналы/подтипы/точные визуальные источники, подтверждение визуального UX/3D screenshot, совместимость и P2-C A/B иллюстрации для разных сборок, расширение паспорта/экспорта. Не переносить точный CAD/STEP/IGES/геометрический объём из P3, физику P4/P5. P2-C — сравнение, графики, паспорта, сценарии и планирование; P2-D — native E2E/UX/installer/offline/AMD. Не повторять неработающий CDP без изменения подхода: официальный WebDriver/tauri-driver как отдельный gate. Не выдавать installer до полного native pass.

## История предыдущих записей (актуальное состояние выше)

## Актуальное уточнение P2: корпуса, пресс-маслёнки и маршруты смазывания (01.12.2026)
По требованию владельца калькулятор P2 должен использовать собственные облегчённые G1-иллюстрации соответствующих подшипниковых узлов, воссозданные по доступным размерам, внешнему виду и проверенным схемам. Пресс-маслёнки (тавотницы), их ориентация, активная/закрытая точка, канал подачи, зона назначения, уплотнения, выход отработанной смазки и отсутствие подтверждённого выхода являются самостоятельными элементами. Положение штуцера не определяет автоматически путь подачи. Ввод/выбор реальных данных для расчёта отделён от условной картинки: никакого вывода объёма полости, совместимости, наличия канала, давления и расхода по render mesh. См. [HOUSING_VISUALIZATION_RU.md](docs/HOUSING_VISUALIZATION_RU.md). G1 illustrations и привязка к методам входят в крупный проход P2 (BL2–BL4); полноценный CAD, OEM STEP/IGES, точное построение/редактирование полостей и каналов остаются P3. Физические расчёты течения P4/P5. Требование записано, код ещё не реализован.

**Уточнение CI предыдущего кода:** [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635), code+lock 71dbc7f, завершён FAILURE: source Windows и Ubuntu SUCCESS, frontend lock SUCCESS, Tauri/NSIS build и silent install SUCCESS, installed engine stdio smoke SUCCESS, actual WebView2 E2E FAILURE (CDP unavailable, urlopen timeout); публикация проверенного setup пропущена. Предыдущий 46573548770 также завершён FAILURE на WebView2 E2E при успешных source jobs. Не считать P2 принятым. Следующий инженерный gate: исправить native E2E, не включать диагностический порт в штатную сборку; затем offline/AMD.

## Предыдущие записи (история; при расхождении действует актуальное уточнение выше)

Фактическое уточнение CI: [46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) — frontend-lock SUCCESS, Ubuntu 24.04 source/renderer SUCCESS (107 pytest, полные P2 и BL1 browser E2E, TS/Vite, schema/wheel), [Linux QA artifact 15451666676](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770/artifacts/15451666676), SHA256 ZIP 68089652aad3abb5234378ac57e7d5b07e23a34a58c38fa6a58a47ac385f2acd. Windows source и native NSIS/WebView2 ещё выполнялись при фиксации. Code+exact lock 71dbc7fcf6233ca35922ce30cf1810c2dd5b6a46; новый [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635) queued на момент проверки. Окончательный статус каждого run проверять в GitHub, P2 gate остаётся OPEN.

Независимая инженерная среда расчёта, сравнения и виртуальных испытаний трибологических систем. Первый объект — подшипники качения с пластичной смазкой; расширения — зубчатые передачи, подшипники скольжения, уплотнения, каналы, централизованная смазка.

**Статус:** P2 dev4 — кандидат: 100 карточек, 202 local tests, G1 корпуса/порты/зоны. CI 46581548791, native и научная/аппаратная приёмка открыты.

## Документы проекта

- [START_NEW_CHAT_RU.md](START_NEW_CHAT_RU.md) — вход в проект для нового чата.
- [ROADMAP_RU.md](docs/ROADMAP_RU.md) — этапы и приёмка.
- [ARCHITECTURE_RU.md](docs/ARCHITECTURE_RU.md) — архитектура, стек, контракты.
- [PRODUCT_REQUIREMENTS_RU.md](docs/PRODUCT_REQUIREMENTS_RU.md) — требования, сценарии и интерфейсы.
- [SOURCES_RU.md](docs/SOURCES_RU.md) — источники, библиотеки, лицензирование, кандидаты.
- [METHOD_REGISTRY_RU.md](docs/METHOD_REGISTRY_RU.md) — реестр расчётных методов и каталогов.
- [VALIDATION_RU.md](docs/VALIDATION_RU.md) — проверка и научная валидация.
- [PROJECT_STATE_RU.md](docs/PROJECT_STATE_RU.md) — состояние и открытые решения.

## Принципы

1. Расчёт, CAD, физический решатель и визуализация — независимые слои с общими версионируемыми контрактами.
2. Источник, единицы, область применимости и контрольный пример обязательны для каждого метода; неизвестное значение не подменяется нулём или средним.
3. Уровни: инженерный расчёт и визуализация; приближённая физика; исследовательский CFD. Достоверность определяется проверкой, а не внешним видом.
4. Desktop Windows offline-first; CPU и WebGL2 как базовые цели, расширенные решатели опциональны.
5. В публичный репозиторий не добавляются закрытые каталоги, внутренние документы предприятий или CAD с неподтверждёнными правами. Лицензия собственного кода подлежит отдельному решению владельца.

Начальная проектная документация — предложение для согласования; никаких заявлений о готовности научных функций.

## Уточнение BL0 после независимой экспертизы (2026-12-01)
В рабочей ветке feature/bl1-foundation-20261201 приняты принципы [TECHNICAL_DECISIONS_RU](docs/TECHNICAL_DECISIONS_RU.md) и дополнения к дорожной карте. Оригинальный [CFD-отчёт Work](docs/audit/2026-12-01/CFD_RESEARCH_RU.md) сохранён без изменения байтов. [Итоги общей экспертизы](docs/EXPERT_AUDIT_RU.md), [научные модели](docs/SCIENTIFIC_MODELS_RU.md), [эталоны](docs/BENCHMARKS_RU.md), [реология/пенетрация](docs/LUBRICANT_PROPERTIES_RU.md), [L2](docs/INTERACTIVE_SIMULATION_RU.md), [выбор решателей](docs/SOLVER_SELECTION_RU.md).
BL1.2: 22220, две конструкции подачи, 41,4/16,56 г, учебная ёмкость, происхождение каждого входа, сохранение/повтор, G1. Не CFD. Нельзя считать научные функции реализованными, пока не закрыты соответствующие критерии.

## Срез BL1.1 — foundation 0.1.0-dev1
Коммит кода 23658631d714a844d6bf0a65ac82898eadd18fff; 38 локальных тестов, tsc, schema/demo, wheel. [Actions 46566379343](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46566379343): Windows и Linux SUCCESS. Это smoke-test ядра, а не автономная установка или приёмка 3D. BL1.1 остаётся открытым: Pint/locking, packaging Tauri/PySide6, clean offline Windows/AMD. Далее BL1.2 — визуальный стенд G1. [Отчёт BL1.1](docs/BL1_1_REPORT_RU.md).

[Оригинальная экспертиза Work — 11 файлов](docs/audit/2026-12-01/original/README.md).

## Предыдущий проход P1 — сохранённый диагностический baseline
[Регламент крупных проходов](docs/DEVELOPMENT_PASSES_RU.md) · [OPEN_QUESTIONS](docs/OPEN_QUESTIONS_RU.md) · [PASS_LOG](docs/PASS_LOG_RU.md) · [Portable Windows](docs/PORTABLE_WINDOWS_RU.md).
Код 4db00380c149707ad602af49f2b0a5e68c59c9e3, 61 локальный тест и по 61 на Windows/Linux. [CI SUCCESS](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455) · [Portable EXE ZIP](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46568461455/artifacts/15447939927). Весь архив распаковать, запустить TriboLab3D.exe. Внешний браузер WebGL2, локальная SQLite, исходники start_stand.cmd. Не native installer. G1/L1 учебная схема, не научная модель. Следующий крупный проход P2 после приёмки; актуальный статус в PROJECT_STATE.

## Текущий проход P2 dev2
[Отчёт P2](docs/P2_REPORT_RU.md) · [Актуальное состояние](docs/PROJECT_STATE_RU.md) · [CI dev2](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46572965090). 49 карточек / 29 условно вычислимых / 20 blocked_source, 105 local pytest. NTN/NACHI/SKF precision, каталог материалов и обмен JSON, legacy replay, lock files. Native installer не принят; Tauri/React/Three.js/Python stdio остаются целевым стеком. Main unchanged.
