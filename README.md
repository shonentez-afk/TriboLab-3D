# TriboLab 3D

## Актуальное уточнение P2: корпуса, пресс-маслёнки и маршруты смазывания (01.12.2026)
По требованию владельца калькулятор P2 должен использовать собственные облегчённые G1-иллюстрации соответствующих подшипниковых узлов, воссозданные по доступным размерам, внешнему виду и проверенным схемам. Пресс-маслёнки (тавотницы), их ориентация, активная/закрытая точка, канал подачи, зона назначения, уплотнения, выход отработанной смазки и отсутствие подтверждённого выхода являются самостоятельными элементами. Положение штуцера не определяет автоматически путь подачи. Ввод/выбор реальных данных для расчёта отделён от условной картинки: никакого вывода объёма полости, совместимости, наличия канала, давления и расхода по render mesh. См. [HOUSING_VISUALIZATION_RU.md](docs/HOUSING_VISUALIZATION_RU.md). G1 illustrations и привязка к методам входят в крупный проход P2 (BL2–BL4); полноценный CAD, OEM STEP/IGES, точное построение/редактирование полостей и каналов остаются P3. Физические расчёты течения P4/P5. Требование записано, код ещё не реализован.

**Уточнение CI предыдущего кода:** [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635), code+lock 71dbc7f, завершён FAILURE: source Windows и Ubuntu SUCCESS, frontend lock SUCCESS, Tauri/NSIS build и silent install SUCCESS, installed engine stdio smoke SUCCESS, actual WebView2 E2E FAILURE (CDP unavailable, urlopen timeout); публикация проверенного setup пропущена. Предыдущий 46573548770 также завершён FAILURE на WebView2 E2E при успешных source jobs. Не считать P2 принятым. Следующий инженерный gate: исправить native E2E, не включать диагностический порт в штатную сборку; затем offline/AMD.

## Предыдущие записи (история; при расхождении действует актуальное уточнение выше)

Фактическое уточнение CI: [46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) — frontend-lock SUCCESS, Ubuntu 24.04 source/renderer SUCCESS (107 pytest, полные P2 и BL1 browser E2E, TS/Vite, schema/wheel), [Linux QA artifact 15451666676](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770/artifacts/15451666676), SHA256 ZIP 68089652aad3abb5234378ac57e7d5b07e23a34a58c38fa6a58a47ac385f2acd. Windows source и native NSIS/WebView2 ещё выполнялись при фиксации. Code+exact lock 71dbc7fcf6233ca35922ce30cf1810c2dd5b6a46; новый [46573732635](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573732635) queued на момент проверки. Окончательный статус каждого run проверять в GitHub, P2 gate остаётся OPEN.

Независимая инженерная среда расчёта, сравнения и виртуальных испытаний трибологических систем. Первый объект — подшипники качения с пластичной смазкой; расширения — зубчатые передачи, подшипники скольжения, уплотнения, каналы, централизованная смазка.

**Статус:** P2 / 0.2.0-dev2 — расширенный инженерный кандидат, 107 локальных тестов, 49 карточек (29 расчётных условно, 20 заблокированы). Tauri family 2.13.0 lock verified. Повторный [CI 46573548770](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46573548770) выполняется; native E2E и реальная offline машина ещё не приняты. Не аттестованный комплекс.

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
