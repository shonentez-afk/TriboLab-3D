# Эталонные задачи
Паспорт: id, input snapshot, source, expected/range, units, tolerance, method revision, status, run manifest. Не подменять измерение публикацией.
| ID | Эталон | Критерий |
|---|---|---|
| A01 | SKF 22220 D180 B46 | side 41.4 g; ring 16.56 g; разные сценарии |
| A02 | 6206 D62 B16, 22212 D110 B28, NU210 D90 B20 | 4.96/1.984; 15.4/6.16; 9/3.6 g |
| A03 | 60 g, rho .9 g/cm³, V200 cm³ | side 56.3333%, ring 42.5333%; no drain; учебный |
| A04 | NKE/STLE | 3300/1650–1980 h; 2400 h, различать ресурс |
| A05 | SNR 22212 | 276 h, 8.624 g, published ≈9 g |
| A06 | NTN 6206 | 5500 h по оригинальной кривой |
| R0 | WES geometry/kinematics | T_cage≈7.0744 s; Fr пересчёт 3.898/.851, не считать опубликованные числа бесспорным эталоном |
| R1 | HB R1mm L100mm, WES 25°C tau_y210.1345 K31.5743 n.6626 | threshold 42026.9 Pa; ideal Q 0.292/8.166/55.427 mm³/s при 1.2/2/4×; compare regularization |
| R2 | Hysing/dam-break, AMI, hydrostatic/rotating cavity | mass/phase/mesh/time convergence, GCL |
| R3 | Ролик и зазор | motion signs, normal flux, 0.98/0.99 geometry sensitivity |
| R4 | 32224-XL analogue | 500 rpm, 25% fill, 25°C; qualitative frames 0–4 ring turns, ramp |
| R5 | Открытый двухрядный аналог | 21/35/45%, 0/+5/-5°, reversal, net transfer |
| R6 | Стоп/давление | checkpoint, independent hydrostatic baseline; 40°C only measured HB or labelled assumption |
| R7 | Integration | reproducible artifacts, scope-specific validation |
WES full 41513219 replication NOT claimed. Original tables/review and R1 formula: [CFD report](audit/2026-12-01/CFD_RESEARCH_RU.md). Proposed thresholds subject to mesh and measurement uncertainty. Windows baseline smoke, dependency/installer, IPC and offline AMD benchmarks separate.
