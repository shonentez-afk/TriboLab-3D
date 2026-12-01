# Выбор физических решателей
L1 analytical; L2 Python/NumPy/SciPy conservative network; L3 OpenFOAM. SPH/MPM/LBM optional research alternatives, no mandatory CUDA. P0 Windows packaging+G1+contracts; P1 geometry/import/rheology; P2 HB channel + VoF+moving cavity; P3 alternatives only if measurable advantage.
| Кандидат | Проверка | Gate |
|---|---|---|
| OpenCFD v2412 candidate | interFoam/interIsoFoam, HB, AMI | check dimensions, clip, phase and moving mesh flux |
| Foundation candidate | incompressibleVoF, version-specific interfaces | same physical case, not copied dictionaries |
| RheoTool | GNF/HB, viscoelastic if needed | compatible release, tests and GPL conditions |
| Basilisk | Hysing benchmark, free surfaces | independent quantitative test |
| DualSPHysics/SPlisHSPlasH | particles, CPU | same mass and flow benchmark, cost, wall behavior |
| CB-Geo MPM/Taichi | Bingham/free-surface | benchmark, validation, AMD support |
| Chrono/ROSS | motion, rotor dynamics | separate mechanical tests |
Test 50k/250k/1M cells where feasible, RAM/IO/step time and MPI; not linear extrapolation to WES. Pin build/digest; local worker optional. License each code/dependency separately. No solver selected as verified yet.
