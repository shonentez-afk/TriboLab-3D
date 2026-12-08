# Grease Engineering — программная приёмка L1 / backup v6

08.12.2026. **AUTO_ACCEPTED / физическая и научная приёмка OPEN.** Ветка `feature/grease-engineering-integration-20261208`; main не изменять. Этот документ закрывает реализованный программный сценарий, а не весь замысел Grease Engineering, P2, исходное автономное приложение или физическую достоверность моделей.

## Точная бинарная ревизия и артефакты

- Код `310a8f7a525d2f08d0a5b85368a8e62fe24e69b4`. [CI 48011028907](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48011028907) 6/6 PASS. Linux 1420 passed + 3 skipped; Windows source и native по 1423 passed. Установленный Tauri/WebView2, повторные запуски и штатный WM_CLOSE, удаление приложения и sidecar — PASS.
- [Windows ZIP 16146956283](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48011028907/artifacts/16146956283): 379604330 bytes, SHA-256 `77384812dfe3a7af917e39a55d74fddedb66c0ad949c4c007ac808d75ee04ff8`. Скачан, SHA пересчитан, CRC обоих файлов проверен. EXE 379507401 bytes, SHA-256 `78f914be9933ebc4c2cfac17c146b7acbbbc87c97d0fc5a57b328b29d4f644a7`: совпадает с .sha256 внутри ZIP и installer.sha256 в installed-files.json.
- [Native diagnostics 16146567610](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48011028907/artifacts/16146567610): 15842428 bytes, SHA-256 `1067e3e506783ae06e580d6823bf02aa7562fe6cba641b8ea76a652cd321b64e`, самостоятельно проверены SHA и CRC всего архива.
- [Linux source diagnostics 16145686851](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48011028907/artifacts/16145686851): 98425441 bytes, SHA-256 `7fb314f2e986084dbd172275c6d59eb2e18fa083f31c35ecfb1a5759b7a0ebcd`, скачаны, SHA и CRC сверены. [Windows source diagnostics 16145533003](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48011028907/artifacts/16145533003): CI PASS, в этом проходе отдельно не скачивались.
- installed-files.json: 523 ожидаемых, 524 фактически с одним штатным файлом установщика, 0 missing, 0 mismatches, 0 extra sidecar; verified=true. Scope: каталог приложения, не полная инвентаризация Windows и статических зависимостей. legal_approval=false; source_availability_review_required=1.
- Реальный native gate WebView2 158.0.4370.45. render-diagnostics.json: WebGL2, SwiftShader, software_hint=true, context_lost=false; 525×318 px, 3015.6 ms, 9.95 fps, p95=109.5 ms. Это программный рендерер на CI, не скорость Radeon 780M и не измерение на ПК пользователя.

## Прямые доказательства восстановления

В native comparison-restart/grease-backup-v6-check.json и grease-restart/grease-persistence.json: success; idempotent_ui_merge, semantic_tamper_rejected, unchanged_after_rejection, native_restart, backup_identity, pen_identity, l1_identity — true.

Количество записей в native копии: calculations=1, catalog=6, projects=1, grease_observations=1, grease_fits=2, grease_cycles=1, grease_l1_reports=3, grease_penetrations=2. Всего 17. Распакованный body SHA-256 fe76fd0c272810acdeb3fdedf4dd560e34839fc96d8c201f9f575a856bae9573 самостоятельно пересчитан; количества совпадают.

Побайтно проверены comparison-restart/ и grease-restart/:
| Файл | SHA-256 совпадающих байтов |
|---|---|
| grease-backup-v6.json / grease-backup-v6-restored.json | 4fe439d3a674bf13319ac91a223203ade29ed0de156e5fa1452e393249e02852 |
| grease-pen-record.json / grease-pen-record-restored.json | 74e35e61bccecb6bc71dca45f8651a7d47789b65cfc5f6f0d5fe3b3182a8cec1 |
| grease-l1-with-pen.json / grease-l1-with-pen-restored.json | d6de674e07c801ce6522ab11a0657bd3711a06fac50499d318895a7826c16042 |

Отдельный Linux source-browser restore: before-restore.json schema v1, calculations=0, catalog=0, projects=0. Восстановление v6 через UI и повторное открытие отчёта/записи — success; все три исходных и восстановленных JSON побайтно совпали. В Windows source полный gate PASS по CI; установленная Windows в отдельной пустой VM не проверена.

Скриншоты в native ZIP: comparison-restart/grease-backup-v6-tamper-blocked.png, grease-restart/grease-pen-after-restart.png, grease-restart/grease-l1-after-restart.png. Просмотрены два последних: источник/партия видны, несовпадение A/B блокирует назначение, таблица отчёта читаема. Синтетические QA 270/200 (0,1 мм) не являются свойствами указанных каталожных смазок.

## Матрица остатка работ

| Контур | Статус |
|---|---|
| P2: регрессия существующих методик/сравнения/паспортов | PASS в CI, физическая приёмка отдельно |
| L1: ручные карточки, реометр/HB, циклы, архивный инженерный отчёт | AUTO_ACCEPTED |
| Измерительное воспроизведение пенетрометра и точная привязка A/B | AUTO_ACCEPTED |
| Архив, переносимый отчёт L1 v1/v2, backup v1–v6 и восстановление | AUTO_ACCEPTED |
| Полный перенос неизвестных функций автономного Grease Engineering | BLOCKED: полный исходник отсутствует |
| Научная прогнозная пенетрация, реология/структурная кинетика, маслоотделение/подпитка | BLOCKED: нужны измерения и независимая валидация |
| Реальная пространственная расчётная область подшипника, L2 не цилиндр | NOT STARTED; существующий цилиндрический опыт остаётся исследовательским |
| CFD/L3 | NOT STARTED; не начинать без разрешения и физических предпосылок |
| Radeon 780M, чистая Windows offline, Office visual, лицензии/подпись | OPEN / NOT RUN в данном проходе |

Следующий практический шаг: [GREASE_PHYSICAL_AND_MEASUREMENTS_RU.md](GREASE_PHYSICAL_AND_MEASUREMENTS_RU.md). Не назначать новый бинарный SHA из документационного коммита; не пересобирать и не продвигать main без причины.
