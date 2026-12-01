# Независимый аудит единиц P2 (Pint, QA-only)
Скрипт читает реальный артефакт method-evidence.json и независимо проверяет:
- 100 карточек, вид результата и физическую единицу; пустая единица только у ожидаемо заблокированных методов;
- каждый числовой параметр по явному контракту ключа/метода, диапазон и числовое значение;
- все совместимые преобразования существующего Quantity, запрет несовместимых, абсолютная и дифференциальная температура, rpm/rad/s, процент/доля;
- отдельную размерную алгебру выбранных формул с явными размерными коэффициентами, сравнение с результатами контрольных сценариев.
Запуск: `python -m pip install -c requirements-prototype.txt Pint==0.25.2`, `PYTHONPATH=engine python scripts/audit_method_evidence.py --output artifacts/method-evidence`, `python tools/unit_audit/audit.py --evidence artifacts/method-evidence/method-evidence.json --output artifacts/unit-audit.json`.
Pint закреплён как QA-only зависимость на source CI, не упакован в EXE, не изменяет численную арифметику и SHA паспортов. Проверка не доказывает физическую применимость/точность эмпирических зависимостей, не восстанавливает OEM номограммы. Размерности не заменяют семантические различия между абсолютной/разностной температурой, процентом/долей, частотой вращения и угловой скоростью, календарной/операционной длительностью. Полный runtime Pint/более широкие преобразования и hash-lock транзитивных QA зависимостей остаются открыты.

## Expanded active-output coverage (schema /2)
All 89 conditional fixture outputs must have a separate check; 82 dimensional formula reproductions and 7 manual OEM/graph transfers. Unknown active ID fails, not silently skipped. Exponents are reconstructed with canonical Celsius relative to 0°C and dimensionless speed ratios; empirical coefficient units are software conventions, not a new verification of source validity. The 11 blocked methods remain without numeric results. Output contracts and all existing guard tests retained.
