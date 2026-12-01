# Verification, validation and uncertainty
Цель — не абсолютная точность, а подтверждённая область использования каждой модели. Уровни L1/L2/L3 не являются автоматическими уровнями достоверности.

## V&V
- Формулы: независимая ручная подстановка, published golden examples, единицы Pint, свойства/границы Hypothesis; аналитические ошибки сравнивать до округления (предлагаемый rel tolerance 1e-8), опубликованные округления по точности источника.
- Номограммы: двойное считывание, контрольные точки и held-out примеры, локальная ошибка по лог-оси, не фиксировать универсальные 1–2% без оценки разрешения. Запрет экстраполяции.
- Каталог: источник на каждое поле, проверка диапазонов и конфликтов, версии, duplicate exact manufacturer/designation/suffix; неизвестное != 0.
- CAD: аналитические кольца/цилиндры, watertight topology, Boolean cavities, пересечения, сравнение объёма BRep и сетки. Первичная цель для аналитических тестов <1% ошибки mesh volume, уточнять по дискретизации. G1 не реальная внутренняя геометрия; G2 проверяемая CAD; G3 измеренная/чертёжная.
- L1: сохранение массы при событиях дозы/отвода, отсутствие смазки внутри твёрдой детали, счётчик переполнения, не исчезающая масса. Тест 22220 60+41.4 г, 200 см³, rho=0.9 →56.333%; альтернативно 42.533%.
- Kinematics: проверка отношения скоростей кольца/сепаратора/тел качения в идеализированном режиме без проскальзывания; реальные slip только через проверенную динамику.
- L2: аналитический тепловой RC step, Couette/Poiseuille/порог текучести, зональный баланс; положительность и сходимость шага. Цель для closed mass balance <0.1% cumulative residual, отдельно учесть граничные потоки; проверять размер шага и численную диффузию.
- L3: сеточная и временная сходимость (3 уровня по возможности), CFL, residuals, интегральный mass/energy balance, GCI при выполнении условий, измерения давления/температуры/момента; консервативная оценка неопределённости. Не считать малый residual достаточной валидацией.
- Эксперименты: калибровочные и независимые validation cases, MAE/RMSE/relative error, confidence intervals, uncertainty budget (геометрия, T, rho, rheology, sensors); критерии устанавливать ДО подгонки. Не применять один коэффициент ко всем смазкам.
- EHL: Hertz и Hamrock–Dowson эталон, размерности, fully flooded vs starved, isothermal assumptions; микронная сетка контакта отдельно от макро CFD; без входов нет вывода.
- Data: импорт временных рядов (timestamp, units, sensor location, sampling, calibration), синхронизация, пропуски, исключения документируются.

## Эталоны и порядок
V01 SKF дозы для 6206, 22212, NU210, 22220; V02 SNR 276 ч/8.624 г; V03 NTN 6206 5500 ч с исходным графиком; V04 STLE 22220 2400 ч при FT=1; V05 NKE 3300 ч ресурс, 1650–1980 ч начальный интервал; V06 NSK/NACHI/JTEKT sealed 6206 (условный профиль); V07 ABB DE/NDE exact model; V08 thermal RC; V09 Newtonian/non-Newtonian channel; V10 multiphase dam-break (численный benchmark, не grease validation); V11 WES 2026 10.5194/wes-11-3427-2026 (изотермическая, ~12.5M cells, проверить доступность геометрии, входов, экспериментальных данных; 21/35/45% и наклон); V12 реальный стенд с согласованным протоколом.
Сначала независимые элементарные задачи, затем bearing CFD; геометрическая похожесть/анимация не валидация. Отчёт о несовпадениях обязателен.

## CI / release gates
PR: lint, typecheck, unit/golden, contracts, license scan, build. Nightly/ручной: CAD, integration, e2e, performance. Research worker отдельные reproducible cases и pinned image/version. Релиз только при подтверждённых gates, открытые ограничения в changelog; неподтверждённые функции experimental, без производственных рекомендаций. Физические эксперименты на оборудовании требуют утверждённого безопасного протокола и допуска.

## Дополнение Work: проверка не равна валидации
Независимые gates для verification (численное решение и аналитика), calibration (подбор параметров), validation (измерения hold-out), метрика+геометрия+материал+режим+uncertainty. Отдельно контролировать движущуюся сетку GCL, относительный поток, AMI, подпороговый расход HB, граничные потоки, единицы p/p_rgh/gauge. 12,45M ячеек/35 суток на 24 ядрах у авторов WES — ориентир, не требование или прогноз. Исходники закрыты, качественная проверка другого подшипника, Fr и проценты требуют уточнения, 0,98 roller scaling исследовать. L2 не выдаёт локальное давление; mass residual цель <0,1%, convergence 24/48/96. См. BENCHMARKS и CFD-отчёт. Windows offline и AMD FPS/RAM/IPC — отдельные gates, не считать локальный Linux тест их заменой.

## P2 dev2 regression
105 local tests; legacy real CI passport fixture (SHA256 561aa7c7c413c2e1d70f006405563c9ab003dc9d04a40837be4587c0e5e9a5b0) replay with old registry incl blocked status, SQLite reopen, tamper rejection. NTN 6206 manual t0=5500h, n0=10560, n0/n=2.933, 90°C=3666.6667h; NACHI ref density guard and inner width guard; no graph-digitization claim. Material range and unknown density, atomic catalogue import/dedup, strict schema int. New CI source and installed-native E2E (legacy, TDS, catalog exchange, prior 3D/regression), independent installed worker stdio smoke. Previous native build/install success is not E2E success: CDP failure twice, new CI-only policy and diagnostics, no release debug flags. Actual GPU, clean offline, full primary-source and scientific validation remain open.
