# Архитектура TriboLab 3D — проект ADR-001

## Dev4 assembly context
Assembly/BearingRef/Port context added (semantic fields, explicit evidence, capacity/route guards), method registry still dev3, report p2-0.2.0-dev4 with assembly and scene. Legacy dev1/dev2/dev3 exact replay when no assembly. New UI always passes context. Six own housing templates, bare/unknown, Three.js rendering is independent of calculation. Same SQLite catalogue store, new kind assembly, JSON batch validation. CAD and exact geometry in P3. No new native HTTP/API. CI https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791.


## Целевой формат
Windows x64 offline-first, Web Lite позднее, Research как опциональный внешний worker Linux/WSL2. Один пользователь, локальное хранение; нет обязательного облака, CUDA, платного API. UI на русском, локализация en предусмотрена. Целевой тестовый ПК Ryzen 7 8745HS/Radeon 780M/32 GB; подтвердить измерениями.

## Компоненты
- apps/web: React/TypeScript/Vite, Three.js + React Three Fiber после прототипа, ECharts; WebGL2 baseline, WebGPU optional. Разрезы, сцена, измерения, выбор деталей, A/B.
- apps/desktop: Tauri 2/Rust, WebView2, NSIS/MSI после проверки упаковки. Python sidecar с версионируемым IPC (JSON-RPC через stdio), контроль запуска/отмены, без открытого LAN-порта. При невозможности надёжной упаковки сравнить Electron или PySide6.
- packages/contracts: JSON Schema, generated TS/Python types, schema_version, migrations.
- engine/tribolab: Python 3.12 как исходный кандидат (проверить совместимость CAD), uv lock, NumPy/SciPy/Pint/Pydantic. Единственный источник инженерной арифметики; UI не дублирует формулы. Web Lite позже через проверенный API либо Pyodide с теми же fixtures.
- engine/methods: независимые функции, реестр, проверка области применимости, trace шагов, диапазоны.
- engine/catalog: SQLite/SQLAlchemy/Alembic; FTS5, ручной CRUD, CSV/XLSX, транзакции.
- engine/geometry: CadQuery/OCP/OCCT; STEP/IGES после spike, Gmsh/meshio optional, Trimesh/Manifold проверка сеток; отдельные точные BRep и render GLB/glTF. Единая система координат, явная конверсия мм↔м.
- engine/physics: mass_balance, kinematics, rheology, thermal, contact, EHL, reduced_flow; интерфейс solver.
- workers: отдельные адаптеры OpenFOAM, Chrono, SPH; не подключать все в MVP. LGPL/GPL и прочие лицензии требуют анализа способа распространения, отдельный процесс не автоматически освобождает от условий.
- data: только разрешённые записи, provenance, эталонные задачи, синтетические материалы.
- tests: unit, golden, properties, geometry, e2e, performance, validation. docs: ADR, method cards, experiment protocols.

## Контракты
Quantity(value, unit, dimension); внутренний SI, исходные единицы метода сохраняются и преобразуются явно.
Evidence(source_id, revision, page/table/figure, URL, date, hash, license, origin, reviewer, uncertainty); origin=manufacturer|measured|derived|assumed|unknown.
BearingVariant(manufacturer, designation, suffix, d,D,B,T,H, mass, C,C0, speed_reference, speed_limit, seals, relubricatable, cage, rows, internal_geometry_ref).
HousingVariant, Shaft, Seal, FeedPort, DrainPort, Zone, Assembly; связи совместимости и реальные полости.
LubricantRevision(brand,grade,base_oil,thickener,NLGI,density,nu40,nu100,temperature_limits, rheology_profiles, thermal_props, test_curves, evidence). Плотность и кривые имеют температуру/метод измерения.
MethodSpec(id,version,operation,source,inputs,conditions,formula_id,curve_ids,outputs,tests,status).
CalculationRequest(method,assembly_snapshot,material_snapshot,operating_state,inputs); Result(status,quantity/range,trace,warnings,missing,applicability,evidence,method_version).
Статусы valid / conditional / missing_input / out_of_domain / unsupported / blocked_source; не NaN или 0 вместо отсутствия.
ExperimentSnapshot(assembly,geometry_version,material,initial_mass_by_zone,profiles n(t), Fr(t), Fa(t), T(t), orientation, feed/drain, boundary_conditions, solver_version, seed, timestep, mesh, tolerances).
RunManifest(job_id, hash, state, logs, metrics, artifact_refs, units, validation_level). Статусы queued/running/cancelled/failed/completed; атомарное сохранение, resume только при поддержке solver.
ResultField(kind, origin=input|analytical|illustrative|simulated|measured, unit, coordinate_system, time, uncertainty, validation_scope).
Проект .tribolab — ZIP с manifest.json, SQLite/JSON snapshots, GLB/STEP при разрешении, arrays HDF5, контрольные суммы; не исполнять содержимое импортированного архива; защита path traversal/zip bomb; большие результаты внешним каталогом.

## Три уровня
L1: аналитика и визуализация массы/объёма; движение кинематическое, не физический прогноз. Никаких искусственных полей давления.
L2: калибруемый reduced-order solver: зональный баланс, перенесённая масса, сопротивление течению, тепловой RC-контур; затем исследование SPH/MPM. Численный шаг независим от частоты кадров.
L3: внешние задания VoF, движущиеся границы, вязкопластичность, возможная сопряжённая теплопередача. Не обещать real-time. Отдельная сетка для CFD и экранной графики.

## Производительность и поставка
LOD/instancing, Web Worker, progressive mesh loading, ограничение памяти, отмена расчётов, chunked output. Цели для проверки: 30 FPS одиночной типовой сцены, 24 FPS A/B при 1080p; простой расчёт <200 ms после прогрева; тест на реальном AMD iGPU. Не обещание измеренной производительности.
GitHub Actions Windows/Linux: locked deps, lint, typecheck, unit/golden tests, build, e2e, artifacts, SBOM CycloneDX/реестр лицензий, checksum. Подписывание установщика отдельное решение. Не скачивать исполняемый код из проектов пользователя.

## ADR-001 уточнённый (условный)
Tauri + Python sidecar является кандидатом до чистой Windows offline проверки. Сравнить PySide6 (резерв), одинаковый JSON IPC контракт и сцена G1, FPS/RAM/CPU, путь с кириллицей, обновление, удаление, обработка сбоя процесса, запуск без Python и интернета. WebView2 offline prerequisite подтвердить. На старте не интегрировать CAD, CFD и все движки; stdio протокол с request_id и version, handshake, контролируемый отказ, запрет произвольного выполнения кода. Snapshot — canonical JSON (отсортированные ключи, явные единицы, UTF-8, конечные числа, sha256), schema_version, версии методов, неизменяемые входы. G1 render mesh отдельно от BRep/solver mesh; источники координат и вектор g независимы от камеры. Сохранение и миграция отдельно от больших solver artifacts; не перезаписывать исходник при несовместимой версии. L2 — консервативная модель 24/48/96 азимутальных секторов на ряд; L3 — внешняя очередь задач. См. TECHNICAL_DECISIONS и INTERACTIVE_SIMULATION.

## Реализация P2 dev1 (решение владельца)
Целевой Tauri 2/Rust + WebView2 + React/TypeScript/Vite + Three.js теперь реализуется уже в P2, а не отложен в P3. apps/desktop содержит UI и native Rust bridge; engine/tribolab/desktop.py — JSONL stdio worker с whitelist, correlation, deadline/transport restart; PyInstaller onedir только упаковка дочернего Python. Нативный UI не требует браузера/локального HTTP. NSIS offlineInstaller WebView2 предусмотрен; CI проверяет silent install и actual WebView2 через test-only CDP, не включённый в обычную конфигурацию. Linux/Windows TS/Vite PASS; native build acceptance pending (https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46571481326). P1 HTTP loopback сохранён для QA. PySide6 только резерв если Tauri не проходит gate. Не заявлять clean offline/AMD до реального теста.
Повтор c2eaf47: Windows/Linux source and renderer fully PASS (run 46571481326), actual native NSIS/WebView2 gate всё ещё in progress. npm lock-файлы обеих CI ОС семантически совпадают (94 packages); зафиксировать после native gate, использовать npm ci, отдельно Rust/Python lock.
## P2 dev2 implementation update
Both dev1 native CI builds and NSIS install succeeded, actual CDP attachment timed out; test gate failed, not a proof of broken runtime or accepted app. Microsoft documented temporary per-app policy for WebView2 debug on disposable CI runner only; restore registry in finally. No debug port in release app. Installed worker smoke independent of CDP, capture cdp-status and process diagnostics. Lock npm (94) / Cargo (406) / runtime Python pinned; npm ci + git diff lock drift check, Rust stable toolchain and hashes/SBOM pending. Legacy report revision replay, no migration by overwriting historical input; catalogue batch JSON strict, atomic, dedup and capped. Tauri/stdio remains target. New CI https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46572965090; verify actual final result.

## Актуальное уточнение P2: корпуса, пресс-маслёнки и маршруты смазывания (01.12.2026)
По требованию владельца калькулятор P2 должен использовать собственные облегчённые G1-иллюстрации соответствующих подшипниковых узлов, воссозданные по доступным размерам, внешнему виду и проверенным схемам. Пресс-маслёнки (тавотницы), их ориентация, активная/закрытая точка, канал подачи, зона назначения, уплотнения, выход отработанной смазки и отсутствие подтверждённого выхода являются самостоятельными элементами. Положение штуцера не определяет автоматически путь подачи. Ввод/выбор реальных данных для расчёта отделён от условной картинки: никакого вывода объёма полости, совместимости, наличия канала, давления и расхода по render mesh. См. [HOUSING_VISUALIZATION_RU.md](HOUSING_VISUALIZATION_RU.md). G1 illustrations и привязка к методам входят в крупный проход P2 (BL2–BL4); полноценный CAD, OEM STEP/IGES, точное построение/редактирование полостей и каналов остаются P3. Физические расчёты течения P4/P5. Требование записано, код ещё не реализован.

Разделить общую semantic assembly (Port/FeedPath/Zone, source/revision, local frame) и G1 render templates. В P3 тот же контракт с геометрией BRep, точными точками и каналами; не делать CAD по mesh P2. Схемы версионировать, legacy dev1/dev2 паспорта воспроизводить исходным контрактом. Проект полей в HOUSING_VISUALIZATION_RU.
