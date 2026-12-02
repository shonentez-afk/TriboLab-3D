## 02.12.2026 — H5c-RPM automated acceptance PASS

Foundation H5b `83ea38f8be6ea81d56f3414b0c2f0c68acd16fee`: [Actions 46862543567](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46862543567) 6/6 SUCCESS. H5c-RPM `5ccc9ea14b1f2078c493ddadbdc6cdecd8bad35c`: [Actions 46862799619](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46862799619) 6/6 SUCCESS; 440 pytest in each Ubuntu, Windows and native job (143396415757/143396415722/143396415747). 100/100 RPM code-path partition, eight narrow old-arithmetic exceptions, 81 conservative active methods and 11 blocked. [Native diagnostics 15593569748](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46862799619/artifacts/15593569748) API ZIP 6373038 bytes SHA256 89f55d18dce58c7878b94c00645742d5422fff5f73f19618fef2ee36e75588b1, downloaded; independent byte and visual review currently blocked by local container/Python execution failure. [Installer 15596220171](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46862799619/artifacts/15596220171) API ZIP 317723756 bytes SHA256 7dfc6b989ea2c4402497b01b114e7d7fb882225f61e2e0879db75c4270401e64; independent byte check pending. Exact tested H5c-RPM promoted, docs only. Next H5c thermal/material audit: explicit code-level categories for all 100; common material temperature guard on every active method, density numerical/guard/optional mass-equivalent distinguished, actual dev5 positive fixtures and perturbation tests; no inference of physical independence from code-level equality. Original CAD WebView2, physical AMD/offline/Office, legal and source reviews remain OPEN. P2 OPEN / P3 NOT STARTED / no main merge.

---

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
