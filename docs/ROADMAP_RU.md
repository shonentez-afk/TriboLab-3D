# Дорожная карта TriboLab 3D
Статус всех этапов: запланированы. Этапы закрываются по результатам тестов, а не наличию меню. Первоначальный документ BL0 — проектирование. Без обещания календарных сроков.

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
