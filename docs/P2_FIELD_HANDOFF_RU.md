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
