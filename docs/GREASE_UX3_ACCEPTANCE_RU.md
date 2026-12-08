# TriboLab 3D — приёмка трёх UX-исправлений (CI №181)

08.12.2026. **AUTO_ACCEPTED** для трёх заданных переходов. Физическая приёмка OPEN. Ветка `feature/grease-engineering-integration-20261208`; main не изменять.

## Версии и границы

Дефекты воспроизведены на `310a8f7a525d2f08d0a5b85368a8e62fe24e69b4` (CI №178). Исходный HEAD `7405b5248d82b0a47ce911111309fbb729a8357d` отличался только документацией. Исправления `a4a2979208cfbce73648ed6e2ddf8f90ff35bd78`, `1ccae892736bb84d41c6140c3cb86a5e340682ae`, `e73532c89253c0bd598dfac2ba679866cad66692`. CI №179 остановился на конфликте test-id счётчика; №180 — на нестабильном доступном имени заполненного CSV textarea. Оба устранены без отключения регрессий. [CI №181](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48025050616) 6/6 PASS, точный бинарный SHA `e73532c89253c0bd598dfac2ba679866cad66692`. Python Windows source и native 1423 PASS, Linux 1420 PASS + 3 skip.

Сравнение с 310a8f7: изменены только simple_calculator.tsx, method_picker.tsx, grease_lab/penetrometer_panel.tsx, style.css, scripts/e2e_workspace.py и документация. Расчётное ядро, каталог, STEP/GLB, форматы Pen/L1 и backup v6 не менялись. CFD и общий редизайн не начаты.

## Артефакты и контрольные суммы

| Артефакт | Размер, bytes | SHA-256 |
|---|---:|---|
| [Windows ZIP 16152347685](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48025050616/artifacts/16152347685) | 379593075 | 1811f71c5567a369947de8da830f7eec62b42921ddd41812a7053b1a6aa63f1b |
| EXE внутри ZIP | 379496147 | 6a7f42fc725e17cb8ace70f6c9e4c5936142ec1aa7716833681bc17fa7143e0f |
| [Native diagnostics 16153740920](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48025050616/artifacts/16153740920) | 17397298 | 81731a258429c3c0a8ddcabfcc94db483cc47c8b0ec6cd508e824622a4870337 |
| [Linux source diagnostics 16152786415](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48025050616/artifacts/16152786415) | 100866591 | 5c2d2baae06ea29e32b44d5ce795390b37ca061847649c7db5b56f883c5a91e6 |

Все три ZIP скачаны, SHA-256 независимо пересчитаны, CRC всех файлов проверены (2/357/349 членов архива соответственно). EXE совпал с внутренним .sha256 и installed-files.json. [Windows source diagnostics 16153051182](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48025050616/artifacts/16153051182) — PASS в CI, отдельно не скачивались.

## Фактические результаты

1. **Фильтр методик.** Native restart/ux-filter-before-restart.json и comparison-restart/ux-filter-after-restart.json — success. SNL 520-617, 22220 EK, 100/180/46 мм, вал Ø90, H 320. Q-SKF-SIDE: 0,005 × 180 × 46 = 41,4 г. Объект housing, пустой поиск, сброс: список меняется, текущая методика/параметры/результат/отметка сохраняются. После реального перезапуска Q-SKF-SIDE и 41,4 г сохранены; только явная кнопка «Открыть» переключила на Q-SKF-RING, 16,56 г. Скриншоты ux-filter-housing.png, ux-filter-empty.png, ux-filter-reset.png, ux-filter-after-restart.png, ux-filter-explicit-open.png. Просмотрены.
2. **Фокус пенетрометра.** Native comparison-restart/ux-pen-keyboard-paused.json и ux-pen-keyboard-linked.json — success. На CSS viewport 1280×720 и 390×844 оба заголовка получают фактический фокус; следующий Tab остаётся в целевом разделе. Воспроизведение остановлено (0,1 / 0,15 с); значения CSV/температуры сохранены. Отдельный проход с привязкой L1: t=5 с, digest привязки не изменён. Скриншоты ux-pen-{1280,390}-{archive,input}-{linked,paused}.png. Просмотрены скриншоты linked на обеих ширинах. Сообщение о несовпадающем пересчёте на скриншоте архива — результат предшествующего намеренного импорта подменённых данных, не сбой фокуса. 390 px — эмуляция viewport, не физический мобильный аппарат.
3. **Каталожная комплектация.** Native comparison-restart/ux-catalog-restore.json — success. B: 46→50→46 мм, без автоматического восстановления точной CAD. Ручная арифметика 16,56 г не является подтверждением модели. Кнопка восстановления применяет существующий выбор точного ключа SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90, вал 90 мм, H 320 и TSN 520 L. Прежний расчёт stale, новый расчёт 16,56 г. Скриншоты ux-catalog-manual-46.png, ux-catalog-manual-stand.png, ux-catalog-restored-stale.png, ux-catalog-restored-stand.png — просмотрены. Токен восстановления сохраняется только в текущем сеансе; если закрыть приложение в ручном режиме, точную комплектацию нужно выбрать заново. Формат черновика не менялся.

Все перечисленные пути скриншотов относятся к архиву native diagnostics: artifacts/native-webview2/restart/ или comparison-restart/. Linux подтверждает все три новых сценария в соответствующих ux-*.json.

## Сохранённые регрессии

- Linux artifacts/p2-browser/p2-inventory.json: 89 арифметических методик, 89 строк PASS, 11 заблокированных. Windows source — полный gate PASS. Native first-launch/h3-method-browse.json: открыты все 100 карточек, 11 заблокировано. Native p2-comparison-restart.json: 16,56 → B=50, stale → новый расчёт 18 г. Native restart/calculator-only.json: мышь, разрез, восстановление, заполнение, STEP import/отзыв/отказ при неверном SHA/несовместимом методе PASS.
- Native comparison-restart/grease-lab.json: прежние регрессии L1, Pen, HB, цикл, защита от устаревших данных и подмены, новые проверки фокуса и привязки — true.
- Native grease-backup-v6-check.json: 17 записей, idempotent merge, semantic tamper rejected, unchanged after rejection. Native grease-restart/grease-persistence.json: success, реальный перезапуск, повторные экспорты идентичны исходным. Linux grease-clean-restore/before-restore.json: v1, calculations=0, catalog=0, projects=0. Восстановление v6 через UI и повторное открытие: success.
- Независимо сравнены исходные и восстановленные байты внутри обоих ZIP. SHA-256 совпавших пар:

| Файл | Native | Linux |
|---|---|---|
| v6 JSON | 260eb125b8250ea2bb40f1072bf0c3dabf13a1f9cf5b2ec9b9e27bb4583b2040 | ba9a3c8f52a22b73f9c943a9f68c96b8a53a8c9b08a71dcb6a5559f132a9c961 |
| Pen JSON | 74e35e61bccecb6bc71dca45f8651a7d47789b65cfc5f6f0d5fe3b3182a8cec1 | 74e35e61bccecb6bc71dca45f8651a7d47789b65cfc5f6f0d5fe3b3182a8cec1 |
| L1 JSON | e5c8ce049d019fc1444279a346f58e8df91dd69640a5c9a88f6ffd5289692018 | 911f53fda66a750aadd37aedd8eb9c8a970f994e24b4ba8db0ea6d28216bb4b5 |

Сравнение выполняется внутри соответствующего прогона; разные даты/UUID в разных ОС не являются расхождением.

## Физические ограничения

installed-files.json: 523 ожидаемых, 524 фактически с uninstall.exe, missing/mismatches/extra sidecar=0, verified=true. legal_approval=false; требуется проверка source availability selectors. Native render-diagnostics.json: WebGL2, SwiftShader, context_lost=false, 13,86 fps, p95=78,2 ms, canvas 525×318. Не выдавать за показатели Radeon 780M. Физический Windows/Radeon, чистая установка без WebView2 и научная валидация NOT_RUN/OPEN; тесты синтетических измерений не подтверждают свойства смазок. Остальные открытые вопросы [предыдущей приёмки](GREASE_INTEGRATION_V6_CLOSEOUT_RU.md) остаются открытыми. Новый документационный HEAD не является новым бинарным SHA. Следующий шаг — физическая приёмка точного ZIP из №181, а не новый редизайн/CFD.
