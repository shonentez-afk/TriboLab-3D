# 4G — промежуточная матрица автоматической и физической приёмки

11.12.2026. Срез на бинарном SHA `e386ec5d795a087ad3b42fa3113d1c2862a9240f`, [CI №208](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48685440738), 6/6 PASS. Сверка исходного [аудита 4A](ENGINEER_INPUT_AUDIT_RU.md), [карты свойств](ENGINEER_LAB_PROPERTY_READINESS_RU.md) и фактических JSON/PNG из скачанных [Windows source](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48685440738/artifacts/16473289707) и [native diagnostics](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48685440738/artifacts/16475177691). Это промежуточный аудит покрытия, а не закрытие 4G, не новый физический эксперимент и не утверждение заводских норм. Контрольные режимы синтетические. Автоматический PASS относится только к зафиксированному сценарию.

## Покрытие 4A целевыми сценариями

| Сценарий из 4A | Фактическое свидетельство CI 208 | Остаток |
|---|---|---|
| Открытый 22220, n/T и TDS | lab-ab-pass1/ab-pass1.json, обе ширины: 5 действий A, 8 A/B; κ 3,849 и 1,921; применённый режим явный | Независимая проверка источников и реальный режим узла |
| Неполный TDS, одна ν | ab-pass1.json: missing_nu100=true, distinct revisions, metadata/invalidation; карта отдельно показывает зависимость от температуры | Точный диапазон/ограничение каждой новой редакции TDS; отдельная приёмка каждого будущего источника |
| SNL с/без точного объёма | quick-snl520.json: прямая посадка 100/100, втулка H320 90/100, 41,4 г, отсутствующий/повреждённый/неизвестный/неверный вариант исключён. result.json: OEM без выдуманного объёма/маршрута, независимые capacities | Отдельный сквозной кейс SNL с и без подтверждённого объёма; не считать весь сценарий закрытым только по посадкам |
| Закрытый подшипник без нагрузки | result.json: closed-grease-life short forms, исключения 6205-2RS/ZZ при открытом DGBB | Точный кейс без нагрузки и отрицательный контроль — отдельный отчёт ещё нужен |
| NKE точная серия | nke-hint.json обе ширины: 22220 EK → spherical:222, 3300/1650 ч; ручной конфликт сохранён, неизвестное отклонено, прежний результат отозван | Оригинал таблицы/научная проверка не закрыты |
| STLE при известных категориях и неизвестной пиковой виброскорости | В данном просмотренном наборе не найдено отдельного JSON, доказывающего весь сценарий | OPEN — выделить проверку, не присваивать PASS по общему CI |
| Планирование с дозой/интервалом, без картриджа | independent-planning.json обе ширины: PLAN-AUTO partial/full parity, PLAN-FEED-DAILY independent daily/cartridge, PLAN-WORK independent calendar/resource и integer guard, PLAN-STROKE calibration/relation guard | Привязка постоянных межсессионных связей остаётся OPEN |
| A/B без HB | ab-pass1.json, property-readiness.json и native property-readiness-installed-or-source.json: 45 строк, отсутствие ρ B не блокирует независимую ν₁/ν/κ, исследовательские профили отдельно | Научная и физическая проверка конкретной коммерческой смазки |

Указанные lab-ab-pass1 файлы находятся в artifacts/p2-browser/lab-ab-pass1/{1366x768,390x844}/. Не считать целевые пункты, отмеченные частичным покрытием, завершёнными.

## Регрессия независимых инженерных и исследовательских модулей

- practical-lab.json обе ширины: 12 г → A 12 см³, B 13,3333 см³ при исходных паспортных плотностях 15 °C; 4 мм/2 м → 25,132741 см³; 2 бар → 100 Па; разность температур 40 °C; отсутствующая плотность блокирует только зависимый результат.
- planning-handoff.json обе ширины: ручные значения сохранены, cross_method=true, изменение источника/режима инвалидирует связь, no_revive=true, паспорт не повышен, сохранённый черновик отмечен устаревшим, после перезапуска связи не восстановлены. Scope conditional_session_only — это ограничение, а не готовая постоянная связь.
- published-profiles.json: исследуемый профиль при 25 °C отдельно от рабочей 60 °C; thermal-profiles.json: 184,7 Дж/К для 100 г C4 при 20 °C, 159,56233 Дж/К для 100 см³ C4 и 271,84705 Дж/К для B1; temperature-observations.json: холодное расхождение HB 221,7351 Па·с против 13,3 Па·с, fit_quarantined=true. Не присваивать выбранным маркам A/B.
- rest-recovery.json обе ширины: условная чувствительность без сдвига, полувремена 5/60/480 мин, slow_after_24h=.875; опубликованные точки 24,05 и 34,92% неизменны, source_diagnostic_only=true; не подмена L2 или разрешение на пуск.
- native comparison-restart/property-readiness-installed-or-source.json: offline и requests=[], backup_equal, quick_recovery_equal, working_material_equal, 45 строк на 1366/390, полноширинные пояснения и отсутствие переполнения. 12 действительных кадров source/native просмотрены. 
- native result.json: official matching WebDriver attach + same installed WebView2 CDP, restart=true, graceful_exit=true, calculator_only=true, legacy_qa_regression=true, grease_archive_restart=true, physical_offline_amd_test=false.
- native grease-restart/grease-persistence.json: native_restart=true, backup_identity=true, pen_identity=true, l1_identity=true; fresh_db_restore=false в этом native сценарии. Windows source grease-backup-v6-check.json: схема tribolab-backup/6, idempotent_ui_merge=true, semantic_tamper_rejected=true, unchanged_after_rejection=true. Не выдавать native restart за чистое восстановление БД.
- source ux-six/{1366x768,390x844}/results.json: это автоматизированные операции, не время человека. На 1366 6 действий до первого результата против базовых 7, 11 до сравнения против 12. Не заявлять измеренное производственное время.

## Следующий проход

1. Выделить недостающие целевые кейсы из 4A: SNL с/без подтверждённого объёма, закрытый подшипник без нагрузки, STLE без пиковой виброскорости. Приоритет — воспроизводимые тесты и отдельные JSON, без изменения формул.
2. 4B/4D: продолжить проверку первичных TDS/OEM и допустимых многотемпературных наборов; k, β и реология конкретного материала не считаются заполненными по чужим образцам.
3. 4C: постоянные связи после перезапуска остаются отдельным незавершённым проектированием с защитой ревизий, без изменения утверждённых архивов.
4. 4G физический ПК: чистая установка Windows на Radeon, офлайн запуск, визуальная 3D проверка, контрольная карта A/B, экспорт/восстановление в изолированных данных. Пользовательская БД не используется для разрушительных тестов. До фактической проверки статус OPEN.

Windows ZIP №208: https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48685440738/artifacts/16475607021 . Установщик независимо не скачан; контрольные суммы двух QA ZIP сверены отдельно. Формулы, CAD, каталожные записи, схемы Pen/L1/v6 и main сохранены; CFD не начат. Документальный коммит не является новым бинарным SHA.
