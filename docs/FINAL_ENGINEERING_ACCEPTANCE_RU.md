# Заключительная приёмка TriboLab 3D — проходы 1–2 из 4

14.12.2026. Заморозка функционала: завершение текущей внутренней инженерной версии, не публичный сертифицированный релиз и не CFD. Бинарный код `8c1fd74e9a5de0a944ad9c070af66f0567313b8f`, [CI №229](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/49232115142) 6/6 SUCCESS, [Windows ZIP №229](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/49232115142/artifacts/16727805567) 383304874 байт, SHA-256 по GitHub `e3c128c20b7b59be7904dd1ec0dbb93b2f4845d4a7861ce261201435951e2451`. EXE SHA-256 из фактической installed-files.json `eb7b1def349de13f5d3535c9dda461b8b86e99a5a05be0373a8e458e72e7aa04`, 383206818 байт. Сам ZIP установщика отдельно не скачивался; независимую проверку его байтов выполнить на окончательном кандидате.

## Проход 1 — 4D.4a принят

| QA ZIP | Записей | Проверенный локально SHA-256, CRC OK |
|---|---:|---|
| [Native WebView2](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/49232115142/artifacts/16727462254) | 760 | `dd25165f7e2a08f7ecc003f5fecf1958999167649176be31e865d069c7429d1b` |
| [Windows source](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/49232115142/artifacts/16726461608) | 875 | `bd41aa7a4e3872ede0df2c9ec3a7b1843e5090d057ba5f0ec92f2dc442ceeb4c` |
| [Linux source](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/49232115142/artifacts/16725637926) | 875 | `5fe1cab38c847b4de9b2a7a4b4267764006c20e4436830fd3bc840d205324cc0` |

Всего 2510 записей. 18 реальных PNG (3 карточки, 2 ширины, 3 среды) просмотрены; все 15 исходных характеристик и стандарты читаемы, плотность/вязкость базового масла отделены от свойств смазки, каплепадение и DIN 51817 отделены от рабочих пределов и d_b. На 390 вертикальная прокрутка; на 1366 native/source число колонок различается, потери значений нет. Три протокола aging подтверждают 60 предыдущих и 15 дополнительных значений на обеих ширинах, no_overflow, signed changes, prior thermal mode independent. 18 JSON шести научных экранов (старение, теплопередача, температурные точки, 3ITT, подбор, повтор) имеют success, offline/no requests, backup/quick recovery/material/manual report count equal, engine_eligible/production_approved/report_compatible/physical_offline_amd_test=false. Таблицы статьи text_verified_visual_pending; оригиналы и неопределённость OPEN.

## Проход 2 — комплексная техническая сверка

| Область | Фактическое свидетельство | Граница |
|---|---|---|
| 100 карточек методик | method-evidence.json во всех трёх ZIP побайтно одинаков SHA-256 `a15b6a7862d1d2ec3027ed6a6f7b5efb97b70819280f63dc24d279b6e4d84c6f`; 89 conditional и 11 blocked_source, expected/actual совпадают | Условная арифметика, не 89 утверждённых OEM норм |
| Повторный локальный прогон | Точный Linux wheel SHA-256 `8437390e085f1ab9dee25467fff51666180634cb06e2faf911a3f5f423a2ec66`, MultiInput.model_validate → make_report → verify_report на записанных входах всех 100 карточек; все 100 чисел/статусов/хешей паспортов совпали с CI | Повтор на том же ядре, не независимое доказательство формул |
| Размерности и зависимости | unit-audit.json: 100 контрактов, 216 numeric field contracts, 82 независимых воспроизведения формул, 7 ручных source transfers, 27 дополнительных выходов, 180 преобразований единиц. dependency-audit.json: 100 кейсов, 379 manual fields, 621 probes | Не сертифицирует оригинальные источники |
| Регрессия | JUnit: Windows и native 1463 PASS, Linux 1460 PASS/3 skipped (2 Win32 process inventory, 1 WinRT PDF rasterizer). Node lab 114/114, CAD selection 15/15. Source result.json и installed first-launch success, 14 экранов × 4 ширины, 56 проверок, page_errors=[] | Нового локального GUI-прогона не выполняли, просмотр кадров 4D.4a и проверка протоколов текущего CI |
| Каталоги и 3D | 656 стандартных размеров в тесте; 134 mounted-cad + 159 snl-range + 116 DGBB = 409 исходных GLB. Сравнение полных Git trees с кодом `9dc0aa3577d656102d4d8de28a4848a35aca42cf` от 07.12: 409/409 одинаковые blob IDs; test_p2_housing_assets и test_open_dgbb проверяют фактические хеши/структуру. WebGL2, движение пикселей, разрез и разные маршруты в сценариях source/native | Не каждый GLB индивидуально отрисован на новой сборке; G1 визуализация, не CFD |
| Импорт внешних CAD | h4c3b-library-audit: две тестовые модели geometry/render PASS, 23 внешние записи не присутствуют в текущем CI. [Предыдущий локальный audit](P2_H4_CAD_BATCH_AUDIT_RU.md): 23/23 geometry, независимая визуальная проверка; внешний пакет не включён в поставку | Повторный аппаратный WebView2 batch на доступном локальном пакете OPEN; не подменять 2/2 fixtures результатом 23/23 |
| Лаборатория, обучение | 18 исследовательских протоколов, CSV/pen/teaching/правки/сброс и L2 observation присутствуют в трёх архивах; Node/Python/GUI gates SUCCESS | L2 исследовательский, не физически валидированная симуляция |
| Планирование и архивы | engineer-4g.json success; целевые SNL/closed/STLE UI, native planning persistence/alternative true, по 6 отдельных запусков процесса; backup v6 idempotent merge/tamper rejection/unchanged; source fresh DB restore true, native restart true | Физическое чистое восстановление и пользовательский сценарий на новом ПК отдельно |
| Установка | installed-files verified=true, 523 expected/524 actual, 81 binaries, 0 mismatches/missing/extra sidecars, 245 components/433 notices, native restart/graceful_exit true | Software SwiftShader; clean offline Windows/Radeon/Office и юридическое разрешение не подтверждены |

Статусы источников 100 карточек: methodology_draft 36, manual_source 30, analytical 13, blocked_source 11, text_reviewed 8, page_reviewed 2. Сохранять ограничения. Блокировки CONTACT, OEM, OIL-GEAR-JOURNAL-SEAL, Q-AUTO-OEM, Q-FAG-CONTINUOUS, Q-STLE-M/W/Y, Q-T-PRECISION, T-JTEKT, T-NTN корректны; не включать ради процента покрытия. Методики с неполным первичным источником остаются условными.

Локальный пакет TriboLab_CI229_final_passes_1_2.zip: 103 файла, 1821948 байт, SHA-256 `402d7de446ca01e4a206cce8dc9507231ca5327d4f6084425c71a59120715670`; CRC и manifest проверены. Содержит 18 PNG, 18 научных JSON, другие целевые evidence и локальный повтор 100 методов. Не релизный артефакт.

## Оставшиеся два прохода (не расширять охват)

3. Финальный UX: короткий проход по реальным рабочим экранам калькулятора, выбора узла/смазки, сравнения/3D, лаборатории и справке. Приоритет только воспроизводимые ошибки, мешающие понять ввод/результат, вводящие в заблуждение подписи, недоступные действия/переполнение. Сохранить методы, CAD, каталоги, рабочие архивы. Не перерабатывать интерфейс заново и не добавлять физические модели. Сверить изменения на 1366/390, проверить актуальные тексты release status. Мелкие непрепятствующие UX замечания переносить в backlog.

4. Итоговый release candidate: full CI 6/6 на финальном коде, отдельный SHA/CRC ZIP и EXE, краткий протокол пользовательской приёмки на актуальной сборке; чистая Windows/offline и Radeon, рабочий сценарий, экспорт/восстановление на изолированной базе, проверка 3D (внешний локальный CAD при наличии). Прежний [операторский PASS 11/11 от 07.12](P2_PHYSICAL_20261207_RU.md) остаётся действительным для старого бинарника, не заменяет проверку нового. Если оборудование/исходники/Office недоступны, фиксировать OPEN и не объявлять полную приёмку. Принятая внутренняя инженерная версия не является разрешением на публичное распространение, назначением заводских норм или научным доказательством реологии. Подпись/лицензии и CFD — отдельные этапы, не включать новые работы в текущие четыре прохода. Main не менять без отдельного решения пользователя.

Изменений кода в этой фиксации нет. Документальный коммит не новый бинарный SHA.
