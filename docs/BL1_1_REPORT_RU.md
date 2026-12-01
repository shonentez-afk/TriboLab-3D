# BL1.1 foundation — 0.1.0-dev1
Дата 2026-12-01. Код 23658631d714a844d6bf0a65ac82898eadd18fff; 13 исходных файлов в GitHub сверены побайтно Git SHA. Рабочая ветка отдельно от main.

## Реализовано
- Python/Pydantic 2: Quantity, Evidence, InputValue, DoseRequest, Fill, DoseResult, Request, Snapshot; extra forbidden, strict types, finite values, schema generation.
- Временный ограниченный реестр преобразований единиц (длина, масса, объём, плотность, угловая скорость, абсолютная/разностная температура, сила, момент, давление, время); Pint не установлен в локальном окружении, не считать интегрированным. Native SKF g/mm², width B/T/H проверяется.
- Draft Q-SKF-SIDE (0.005 DB) и Q-SKF-RING (0.002 DB); условная дозировка, источник SKF B.4, gate serviceable/open/path/geometry; unknown block, no production approval. Не обещает полный реестр.
- No-drain арифметика массы и объёма, явный overflow (не удалять массу), provenance, условная геометрия; никакой анимации/CFD.
- JSONL stdio protocol 1, hello, calculate, snapshot.make/verify, request_id, errors, 1 MiB cap, duplicate JSON key/nonfinite rejection; invalid request не останавливает worker. Hash + повторный расчёт (не электронная подпись).
- TS статический контракт, генератор Pydantic JSON Schema. Полный кодогенератор/автопроверка схемы TS/Python — позже.
- pyproject wheel и CI Windows/Linux. Нет упаковки сторонних зависимостей, lock, Tauri/PySide6, GUI, SQLite/CAD, native installer.

## Приёмка выполненной части
Локально Python 3.13.5, Pydantic 2.13.5, pytest 9.0.2; 38 passed. TypeScript 5.8.3 noEmit success; schema generation 4 models; demo A/B; wheel build success (без внешних зависимостей в wheel).
GitHub Actions [46566379343](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46566379343), code 2365863: smoke windows-latest и ubuntu-latest success, Python 3.12, TS 5.9.3, tests, demo/schema artifact upload. Не равнозначно чистой установке без сети или испытанию Radeon 780M.
| Fixture | side g | ring g |
|---|---:|---:|
| 6206 | 4.96 | 1.984 |
| 22212 | 15.4 | 6.16 |
| NU210 | 9 | 3.6 |
| 22220 | 41.4 | 16.56 |
22220 training: V=200 cm³, rho=.9 g/cm³, mass=60 g, no drain: 56.333333/42.533333%. Not actual bearing volume.

## Запуск (при установленном Python и Pydantic)
```powershell
$env:PYTHONPATH='engine'
python -m pip install "pydantic>=2.10,<3" "pytest>=8,<10"
python -m pytest -q
python examples/demo.py
python -m tribolab.schema
python -m tribolab.protocol
```
Linux: export PYTHONPATH=engine. Install needs network unless deps available locally. Protocol accepts one JSON request per line, e.g. {"protocol":1,"request_id":"hello-1","method":"hello","params":{}}. Ctrl+C or EOF closes worker. Demo JSON includes reproducible snapshot hash. For code use git clone branch or source archive; no EXE release.

## Оставшиеся gates
1. Доверенный lock dependencies, Pint and property tests; independent primary-source verification before method verified.
2. Persist/import snapshot to project store with migrations, backup and invalid version tests.
3. Two minimal diagnostic shells with identical IPC, G1 scene; clean Windows without internet/Python; WebView2 offline prerequisite; Cyrillic path, child crash/cancel, memory, AMD.
4. BL1.2 G1 22220, actual interactive A/B, visible assumptions. Full scientific R0–R7 remain planned.
