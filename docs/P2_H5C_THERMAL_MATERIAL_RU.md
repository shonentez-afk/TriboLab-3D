## 02.12.2026 — H5c-thermal/material automated acceptance PASS

Foundation RPM `78ee0c2eb256cd6629df9cae64abe3c46d94ff45`: [Actions 46877724933](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46877724933) 6/6 SUCCESS. H5c-thermal/material `9604abd6b14f7f4884dbf32987849d6f42b5023f`: [Actions 46877993557](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46877993557) 6/6 SUCCESS, 631 pytest each Ubuntu/Windows/native, 58 native and source UI checks. Actual valid dev5 fixtures cover 89 active methods + 11 blocked; thermal/density/material partition and two bounded old arithmetic pilots pass. [Native 15602321242](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46877993557/artifacts/15602321242) actual 6486322 bytes SHA256 8e777707719650352d5fc601793544062bd298999e0a4887c59ccf2e04192e1c, CRC OK, restart/graceful_exit true, physical_offline_amd_test false. h5c-thermal-bounded.png independently reviewed: old arithmetic explicitly separate, original SHA, stale auto hidden, no new passport. Recovered RPM native ZIP 6373038 bytes SHA256 89f55d18dce58c7878b94c00645742d5422fff5f73f19618fef2ee36e75588b1 CRC OK. Source Ubuntu 15602556876 actual 11230368 bytes SHA256 3bb5ec62603ebdcf0ef42e53272d6f81639245bce1222c1004ad9deb8d2b8932 CRC OK; exact wheel extracted for bearing audit. [Installer 15602321257](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46877993557/artifacts/15602321257) API 317723419 bytes SHA256 838499b261c4df0eb772099e6773308487c189afb289e24f35ecdea411968d66, independent installer bytes pending. Exact tested code promoted with docs only. Next bearing dimensions/type/width and assembly linkage/route audit. No formula changes, no physical or legal acceptance. P2 OPEN / P3 NOT STARTED / main untouched.

---

# H5c-thermal/material — температурные и материальные зависимости (кандидат)

База `78ee0c2eb256cd6629df9cae64abe3c46d94ff45`. H5c-RPM 6/6 PASS 46862799619, 440 pytest в каждой среде. Аудит текущих multicalc.py (run_one/check_common_needs/MultiInput/Grease), handbook_methods.py (execute), assembly.py (check_context/zone_fills), nke_domain.py, units.py. Исходные blob SHA неизменны и проверяются обязательным тестом. Формулы, схемы/ревизии паспортов, источники и ручные коэффициенты не меняются.

## Температура: 100 карточек

| Категория | Количество |
|---|---:|
| Непосредственное использование общей T в арифметике / ветвях | 9 |
| Дополнительная граница применимости (NKE life, JTEKT manual) | 2 |
| Отдельная температура / поправка корпуса (STLE) | 2 |
| Общий контроль диапазона материала; внешние условия могут зависеть от T | 76 |
| Заблокированы | 11 |

Общий контроль диапазона материала действует на все 89 активных карточек. MultiInput ограничивает вход T -100…500, Grease валидирует min/max и их порядок. Неизвестный предел НЕ подтверждает применимость. T-STLE и T-STLE-CATEGORIES используют отдельные подтверждённые f_temp / housing_temp, не заменять их общей T. T-NKE-INITIAL выше 70°C требует подтверждённое минеральное базовое масло. Никаких температурных зависимостей плотности или реологии не выдумывается.

## Материал: 100 карточек

| Плотность | Количество |
|---|---:|
| Необходима в численном расчёте | 20 |
| Обязательное ограничение (NACHI 0.9) | 2 |
| Дополнительный массовый эквивалент при известной плотности | 5 |
| Не читается в текущей ветви вычисления | 62 |
| Заблокированы | 11 |

Имена, NLGI, пенетрация, диапазон и стандарт пенетрации, загуститель, ν40/ν100 и TDS не читаются формулами этих 89 карточек напрямую. Это НЕ делает материалы взаимозаменяемыми. Grease проверяет согласованность диапазона и класса, фактическое исполнение и ручная применимость требуют источника. Базовое масло имеет отдельный guard для T-NKE-INITIAL; флаги same_grease / grease_compatible проверены против полного реестра needs. Изменение любого материала или подтверждения остаётся строгим stale.

## Поведение интерфейса

Детализированы причины устаревания: конкретные поля материала, обязательная плотность/ограничение/массовый эквивалент, температурный диапазон и отдельная поправка корпуса. Только PLAN-STROKE и PLAN-EQUIVALENT-LOAD (из уже проверенных 8 RPM-пилотов) получают новое узкое исключение: изменена исключительно общая T, обе температуры конечны и находятся внутри обеих неизменных явно указанных границ материала; исходный паспорт dev5, conditional, собственные параметры/подтверждение/источник неизменны. Показано число прежнего паспорта с предупреждением, без признания применимости к новому режиму. Не распространяется на одновременно изменённые RPM/T, неизвестные пределы, заполнение полостей или объёмную подачу. Ни нового паспорта, ни графика, ни 3D; sticky stale сохраняется после выхода за пределы. All other fields full_context.

## Проверки

Новый tests/test_thermal_material_dependencies.py: 60 ранее проверенных handbook fixtures и 29 явно заданных прочих сценариев, все в текущей ревизии dev5 с корректным synthetic assembly context; 89/89 положительных базовых сценариев являются обязательным gate. Для каждого: общий температурный guard, низкая/высокая T, класс прямой зависимости, плотность/нет плотности, optional mass equivalent, изменённые (валидные) NLGI и метаданные, same_grease/grease_compatible, base_oil при 70°C. Отдельно NKE hot, JTEKT method guard, STLE housing_temp/f_temp, два bounded pilots, 11 blocked. Тесты сравнивают полный ответ, а не только число. В E2E реальный PLAN-STROKE: известные границы, старый scalar/SHA, превышение, отсутствие восстановления, неизвестные границы. Не ослаблены прежние тесты. CI ещё требуется; локальная среда сейчас недоступна (container/Python), поэтому не заявляем запуск новой матрицы локально. P2 OPEN / P3 NOT STARTED / main untouched.
