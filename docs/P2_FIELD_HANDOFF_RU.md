# P2-FINAL-FIX R1 — полевой комплект и остаток приёмки

Точный принятый CI-кандидат: `10105653a783e3a325d8e91a4ab2aca76baf2cb4`; [Actions 46926000473](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473), 6/6 PASS, 1126 pytest, 61 native checks, 52 viewport checks. [Установщик 15630409620](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473/artifacts/15630409620), ZIP 317727457 bytes SHA256 `e5eba4ee4e7b877225c66326c5f910b37228b2f3e19a991a637a83a9f3eebcdc`. Бинарный код не меняется.

## Отдельный локальный комплект передачи

Экспортирован в чат `TriboLab3D_P2_R1_Physical_Acceptance_Kit_RU.zip`, 20309 bytes, SHA256 `55fc0f4f7b631c4655645eb93d0e1973c164b60c955a967924c67ff74f59fba0`, CRC и внутренние SHA проверены. Не хранится в репозитории; оригинальные CAD, installer и личные данные в него не включены. Включает:

- 00_START_RU.html — локальная инструкция и 18 контрольных пунктов, исходно NOT_RUN, три стенда: clean VM, runtime VM, физический Radeon; отдельное поле инженерно-юридического решения.
- Collect-TriboLabEvidence.ps1 — точный исходный файл из R1 (Git blob 59b6f4f138a002adbe6581ff391972434e29f06f, 5181 bytes), неизменён; запустить на тестовом Windows вручную, не обходить security policy.
- R1_expected.json — точные ZIP/EXE/installed host/worker SHA/размеры, 23 ID+SHA манифестов из registry blob f437e1279f099fa9d16ace98531f4b3b30945302, эталон B46→B50.
- R1_checklist.tsv, operator_template.json — пустые протоколы; не доказательства.
- review_r1.py — вспомогательная проверка возвращённой папки evidence на отдельном ПК с Python, не устанавливать Python на чистой VM; проверяет согласованность SHA, этапы, отсутствие/наличие процессов, registry, CAD кадры, WebGL и паспорта. Не выдаёт физический PASS, не устанавливает подлинность/изоляцию/легальность.
- TOOL_QA.json: 24 локальные проверки PASS, в том числе actual native CI JSON неизменного паспорта и отказ SwiftShader, отрицательные синтетические проверки, 23 манифеста; Windows/PowerShell на реальном ПК не исполнялся. SHA256SUMS.json — контроль комплектности.

## CAD: сохранение ранее полученных доказательств

Сопоставление Git tree точек ca56d5e922eb7db8dfc3347d76cc1c6e0eb700bd и R1: cad_library.ts, cad_library_index.json, cad_library_match.ts, cad_manifest.ts, cad_reference.ts, cad_reference_view.tsx, CLI build/runner/tests, package-lock/package.json и converter неизменны. cad_library_audit.ts отличается только расширением типа RenderFrame (baseline_rgba, baseline_uniform); cad_scene.ts — усиленный контроль однородного пустого кадра без submitted triangles, по-пиксельное сравнение с тем же пайплайном. Пределы foreground и обязательные ракурсы сохранены. [Предыдущие 23/23 geometry, отдельный визуальный VTK review](P2_H4_CAD_BATCH_AUDIT_RU.md) остаются валидной исторической записью о конкретном архиве. Оригинальный ZIP H4c2b SHA256 7455a7efcf76fbb6eeea28f0fa103d077118570c40e329f1fe144274e75fe801 в текущем рабочем контейнере недоступен; поиск по файлам не нашёл ZIP, сырой старый JSON не материализовался. Не утверждать свежий прогон 23/23 на R1. Нужна проверка оригиналов в реальном WebView2, а не только CLI/CI fixtures. Не распространять исходники моделей.

## Следующая точка

Операторский запуск точного R1 на физическом ПК и отдельных VM по [протоколу](PHYSICAL_ACCEPTANCE_RU.md); передать только папку evidence ZIP, без установщика, CAD-моделей, личных БД. Проверить результаты/скриншоты отдельно от статуса машины. При неполноте — NOT_RUN/REVIEW, при отказе — FAIL с причиной. Остаются инженерные источники, OEM, legal/signing. P2 OPEN / P3 NOT STARTED; main/foundation не трогать. 

## Повторная проверка оригинальной CAD-библиотеки (03.12.2026)

Пользователь повторно предоставил `TriboLab3D_CAD_Local_Pack_H4c2b(2).zip`, 1753839 bytes, SHA256 `7455a7efcf76fbb6eeea28f0fa103d077118570c40e329f1fe144274e75fe801`: точное совпадение с ранее проверенной библиотекой H4c2b. CRC OK, 66/66 внутренних SHA совпадают; 23 манифеста, 23 GLB (10 исходных и 13 производных), 13 исходных STEP. 8 mounted units, 10 ball bearings, 3 roller envelopes, 2 housing envelopes. Заявленные лицензии 18 CC0-1.0, 5 CC-BY-4.0; юридическое согласование не выполнено. Новых моделей относительно реестра нет.

Скачан и независимо сверён [точный CLI R1 из CI 46926000473 / artifact 15631273333](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473/artifacts/15631273333), ZIP 99296 bytes SHA256 `5006fc40c04619eb2c5e8cbe01655ba5bc9925812ba535745e03359b5423af71`, CRC OK. Локально выполнен Node v22.16.0, actual shared app parser, `node cad-audit.mjs MODELS_DIR OUTPUT.json --confirm-local-rights --require-full-registry`, exit 0. Прогон на исходных пользовательских файлах, не синтетических CI fixtures: source_commit 10105653a783e3a325d8e91a4ab2aca76baf2cb4, filesets=23, processed=23, geometry_pass=23, registered_geometry_pass=23, rejected=0, full_registry_geometry_pass=true. Локальный JSON `R1_original_CAD_geometry_audit.json` 18107 bytes SHA256 `50f6a8c442f81de4173179f9ef14c772bda66d66ebe54f7effa58e6f1020446c`, выдан пользователю. Исходные модели, манифесты и архив не опубликованы в GitHub. Parser/index unchanged between R1 and 325ce9f; no claim of a separate new candidate runtime test.

render_requested=false, render_pass=0, full_registry_render_pass=false, human_visual_review=false, physical_windows_acceptance=false. Сохранены false для geometry_verified_for_oem/free_volume_calculated/production_approved/legal_approval. STEP выступает исходником и provenance, отображается производный GLB; модели номинальные/габаритные, не считать внутреннюю геометрию физически проверенной. По-прежнему требуется аппаратный WebView2/Radeon batch render и визуальный контроль.

Второй полученный ZIP `TriboLab3D_P2_R1_Physical_Acceptance_Kit_RU(2).zip` 20309 bytes SHA256 `55fc0f4f7b631c4655645eb93d0e1973c164b60c955a967924c67ff74f59fba0` — неизменённый полевой комплект, CRC и 7/7 внутренних хешей/размеров PASS, 18/18 operator rows NOT_RUN; это не результаты испытаний. P2 OPEN / P3 NOT STARTED; текущая переработка интерфейса method-first отдельно, автоматическая регрессия нового кандидата ещё не подтверждена.
