# H5c-RPM — аудит 100 карточек по оборотам и пять дополнительных балансов

База `83ea38f8be6ea81d56f3414b0c2f0c68acd16fee`. H5b 6/6 PASS 46859943243. Источник исследования — точный engine wheel из source Ubuntu artifact 15593244944 (ZIP SHA256 9066f734071b532c95bd149fd3dab9ae2886067060481ae83e827b1619a3d5bf, CRC OK), исходники multicalc.py (run_one/check_common_needs/MultiInput), handbook_methods.py (execute), assembly.py (check_context/zone_fills), units.py и nke_domain.py. Их Git blob SHA закреплены. Никаких изменений формул, реестра, JSON паспортов или rules of replay.

## Разделение зависимостей оборотов
Реестр 100: 89 активных и 11 blocked. Перечень всех ID распределён ровно один раз в comparison_dependencies.json. Это аудит чтения RPM текущим исполняемым кодом, не полный минимальный инженерный контракт всех остальных полей.
| Категория | Число | Значение |
|---|---:|---|
| scalar | 9 | Скорость участвует непосредственно в арифметике (NKE/STLE/NSK/JTEKT/NACHI/L10h) |
| branch_guard | 3 | NSK initial fraction, NTN manual ratio, SKF checked speed limits; изменяются ограничения/ветвь/trace |
| trace | 5 | SKF, Schaeffler, GPF, precision: даже если scalar прежний, trace зависит от RPM |
| positive_guard | 11 | Нужна положительная скорость; ручной график/коэффициенты могут зависеть от режима |
| not_read | 61 | После распаковки общей переменной нет фактического использования RPM в данной ветви/проверке; валидатор MultiInput всё равно проверяет допустимые RPM |
| blocked | 11 | Нет активной арифметики |

Не освобождать весь not_read. Например PLAN-AUTO, T-DUTY, OEM manual readings и коэффициенты могут зависеть от прежних условий вне текущей формулы. Нельзя выводить исключение из равенства двух чисел или только needs. Не меняются shared approval invalidation, stale latch, registry comparison, exact passport grouping. Значимый ввод или изменение подтверждения/источника по-прежнему требует пересчёта; арифметика не формирует новый паспорт/график/3D.

## Дополнительные пять узких исключений
Условие: исходный условный конечный scalar, та же карточка/ревизия/own params/confirmation, изменены только допустимые общие RPM, а все остальные shared поля и паспорт неизменны. Показано прежнее число с исходным SHA и предупреждением: применимость введённых долей к новому режиму не подтверждена. Не новая норма. Всего 8 узких исключений (из 89 активных), 81 full_context.

| ID | Прямые числовые зависимости | Критичные условия, НЕ исключаются |
|---|---|---|
| Q-FILL | rho, capacity, fraction | известная плотность, диапазон T, исходная ёмкость/доля |
| Q-RENEW | rho, capacity, fraction | плюс old_removed=yes |
| Q-ASSEMBLY-FILL | rho,Vb,phi_b,Vh,phi_h,additional_mass | связь корпуса с bearing ref, housing_applicable, open/serviceable, раздельные объёмы, distinct_zones=yes |
| Q-RENEW-ASSEMBLY | то же | плюс old_removed=yes |
| Q-SEAL-FILL | rho,Vseal,phi | соответствующий корпус, seal, seal_zone, exact volume matching, housing_applicable, distinct_zone=yes; маршрут и zone_fills являются частью результата |

Локально проверено на точном извлечённом engine wheel: все пять conditional, 54/54/113/113/5.4 g при синтетических значениях; RPM 0/1/700/10^7 дают одинаковый полный results (trace, scene, notes), но разные SHA паспортов. Это арифметический тест, не OEM норма. Добавлены параметризованные тесты bare/split/pillow, температурных/плотностных/долевых изменений, связи и объёмов, удаления смазки, изменения стороны уплотнения при равном числе. E2E Q-RENEW: новый arithmetic при RPM-only, исходный SHA, нет 3D/группы/паспорта, плотность меняет stale, возврат значений не оживляет результат. Полный CI ещё требуется. Аудит остальных полей и ручных источников, 23 оригинала в физическом WebView2, физическая/юридическая приёмка остаются OPEN. P2 OPEN / P3 NOT STARTED / main untouched.
