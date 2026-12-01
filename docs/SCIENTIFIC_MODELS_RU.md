# Реестр научных моделей
Статус всех физических моделей — planned; базовые аналитические проверки внедряются отдельно.
| ID | Модель | Вход/выход/ограничение |
|---|---|---|
| M01 | Mass/volume balance | масса, rho, ёмкость; не распределение |
| M02 | Кинематика | обороты колец/сепаратора/тел, ориентация, идеальный rolling без slip; проверить систему отсчёта |
| M03 | HB/Bingham/Cross/Carreau | измеренная rheogram, T, fit range; yield и кажущаяся вязкость; regularization отдельно |
| M04 | Канал HB | R,L,Delta p,tau_y,K,n; fully developed, no-slip, изотермия |
| M05 | L2 network | V_i, transfer laws, threshold, feed/drain, measured calibration; mass by zone, не local pressure |
| M06 | Thermal RC | C,R, power, ambient, contact; temperature, power losses; калибровка |
| M07 | Hertz / contact | кривизна, E, nu, силы; деформация/давление; roughness отдельная |
| M08 | EHL | viscosity-temperature/pressure, speed/load/curvature; minimum/central film; flooded vs starved |
| M09 | Grease bleeding/aging | испытания при T и shear history; никаких вымышленных kinetics |
| M10 | Multiphase VoF | geometry+mesh, phase fractions, motion, HB, BC; поле смеси, давление при V&V |
| M11 | Seals/channels | реальные зазоры, rheology, Δp, motion; leakage не выводить из одного порога |
| M12 | DOE/uncertainty | distributions, sensitivity, independent validation; optimisation с constraints |
| M13 | Gears/journal/chain/oil | отдельные предметные модели, не переносить коэффициенты |
Каждый ID привязывается к источнику/версии, тесту, единицам, диапазону, geometry class, material revision и validation scope. R0–R7 в BENCHMARKS.
