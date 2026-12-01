# Физическая приёмка TriboLab 3D P2 — Windows offline и Radeon 780M

Статус: **не выполнена на реальном ПК**. GitHub-hosted CI не заменяет эти испытания. Цель — получить отдельные наблюдаемые доказательства, не включать диагностические порты, не отключать антивирус/подписи/защиту и не удалять рабочие данные. Использовать отдельную чистую VM для теста отсутствующего WebView2, а реальный ПК — для аппаратной проверки. Не удалять системный WebView2 из рабочего Windows ради теста. Проверки с учебными данными, а не назначения на производство.

## 1. Какой установщик
**Актуальный CI-кандидат UX-6 (независимо проверены байты)**: [Actions 46627796592 / artifact 15478036646](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46627796592/artifacts/15478036646), code 56b9331a61e111f7585509af33a8f1c9ac008b0e. ZIP 317661871 bytes SHA-256 1378b34e742a8baa83c2f98a8c76f11736674719771553e1cfdd767714d18478; EXE 317583835 bytes SHA-256 c35d921c4f8a14d432bd54f2b08e387b7c6d89aa573f20d5d140cd8dff2b1572. Downloaded exact installer archive, CRC OK, independently calculated both SHA-256, EXE matched inner .sha256 and [verified diagnostics 15477182612](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46627796592/artifacts/15477182612). 391 pytest, 37 actual installed P2 checks, native new-profile restart recovery, uninstall and exact payload PASS. Older candidates below historical; do not mix SHA. UX-7 still in CI. Offline VM/Radeon/Office NOT RUN, no public distribution approval, no disabling Windows protection.

**Актуальный CI-кандидат UX-5 (независимо проверены байты)**: [Actions 46625898875 / artifact 15476921103](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46625898875/artifacts/15476921103), code 5376ca246122936244ed88e65ca556ef451d9023. ZIP 317653671 bytes SHA-256 5a4455dfa032312475166d475d31b88d4409d7befaff620d0f046c7f0c3a1147; EXE 317575649 bytes SHA-256 655f33deaadb28fa5118544d8df4f629646b851bceeea5cd37b10c2b4b8e949b. Downloaded exact installer archive, CRC OK, independently calculated both SHA-256, EXE matched inner .sha256 and verified diagnostics [15477140896](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46625898875/artifacts/15477140896). 377 pytest, 36 actual installed P2 checks, native restart/uninstall and exact payload PASS. Older candidates below historical; do not mix SHA. UX-6 new CI still in progress. Offline VM/Radeon/Office NOT RUN, no public distribution approval, no disabling Windows protection.

**Новый CI-кандидат UX-4**: [Actions 46624161743 / artifact 15475415339](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46624161743/artifacts/15475415339), code 68a1fcad41ba498d251637659c08fa3dd69c5adc, all four CI jobs SUCCESS, 377 native pytest, actual installed WebView2 E2E/stdio/uninstall PASS. Expected ZIP SHA-256 d4196a555613129e120914ae6b5f68a0545f594d2a8d680bebc388dc13a6bc9c (317648727 bytes, API+upload log); native diagnostics 15473584311 expected SHA 29e6a4461ebbc2868917f9dcad487f1877cbee74140c8ac93a44a5e1a539be0e (2311442 bytes). This pass: container/Python ClientError; independent archive/EXE verification not performed. Before using UX-4 verify ZIP digest and extracted EXE against inner .sha256 and diagnostics installed-files.json from this exact run. Last fully byte-verified candidate UX-2 below remains distinct. UX-5 not accepted. No change to physical status or security policy.

**Новый CI-кандидат UX-3**: [Actions 46622722273 / artifact 15474681116](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46622722273/artifacts/15474681116), code 476a30ad2464f02ea9cd143b30e67e2bcd1a47e4, 377 pytest / 33 actual native checks, CI SUCCESS. Expected ZIP SHA-256 4aa80101757483de26a3e25472770df720f236900f91334215f1deff5a20b7a2 (317647258 bytes, API+upload log), expected EXE SHA-256 96bcc3ec86762a35e4db9935856cb995d7414a8b5bfce47436b25b388c429a66 (317569234 bytes, verified diagnostics 15475155425). Connector downloaded ZIP; independent hash/CRC inspection of this installer blocked by container ClientError. Before using UX-3, independently verify both hashes + internal checksum; stop on mismatch. The UX-2 candidate below is the last fully independently byte-verified candidate; no mixing. UX-4 not yet accepted.

Последний подтверждённый CI-кандидат UX-2 (unsigned, internal acceptance): [dev5 / Actions 46621117018 / artifact 15472164793](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46621117018/artifacts/15472164793), code 059dc2dfb6a0d1cb020127410d9606468a92a2bc. ZIP SHA256 4d6cc9853b1e215d575ffab3c493e75ae2a95ed2b38bc7a280a5427b10784b1f (317641102 bytes). EXE SHA256 e3fdb80d93c05b2338d5a2c9aae15ba65da75da9439db3cda29bde8ba8b86467 (317563081 bytes). Оба SHA пересчитаны из скачанных байтов, CRC OK, EXE совпал с внутренним .sha256 и [native evidence](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46621117018/artifacts/15472579049). [Подробный CI-отчёт UX-v2](P2_UX_V2_RU.md). 377 pytest, actual native 31 checks, exact installed-file gate PASS. CI SwiftShader, software_hint=true; физическая приёмка BLOCKED/NOT RUN (нет доступа к чистой Windows VM, Radeon 780M и Office). Authenticode setup/host/worker NotSigned; не отключать Windows security, фиксировать policy blocker. Не смешивать SHA других dev5. UX-3 ещё в CI, не подменять им этот кандидат до проверки.

## 2. Сбор свидетельств
В каталоге tools/physical_acceptance находится Collect-TriboLabEvidence.ps1. Он только считывает параметры ОС, CPU/GPU/драйвера, состояние физических адаптеров, записи WebView2, наличие команд Python в PATH, SHA256 файлов и список процессов по точному пути установки. Сохраняет локальный JSON; не устанавливает, не останавливает процессы, не меняет сеть/реестр/политики. Не включает имена компьютера/пользователя, IP/MAC/SSID. Наличие/отсутствие записей — вспомогательное свидетельство, не автоматический PASS. Если запрос не удался, отражается query_errors. Ознакомиться со скриптом перед запуском. 
Пример команд в PowerShell (подставить свои пути, SHA и каталог выбранной тестовой установки):
```powershell
$zip = 'C:\QA\TriboLab3D-dev5.zip'
Get-FileHash -LiteralPath $zip -Algorithm SHA256
$setup = 'C:\QA\TriboLab3D_P2_dev5_Windows_x64_setup.exe'
$sha = (Get-Content 'C:\QA\TriboLab3D_P2_dev5_Windows_x64_setup.sha256' -Raw).Trim()
Get-FileHash -LiteralPath $setup -Algorithm SHA256
.\Collect-TriboLabEvidence.ps1 -Stage before-install -OutputDir 'C:\QA\evidence' -InstallDir 'C:\QA\ТрибоЛаб' -InstallerPath $setup -ExpectedSha256 $sha -OfflineDeclared
```
Передавать -OfflineDeclared только если сеть действительно вручную отключена/изолирована. Для следующих стадий заменить Stage: after-install, running, after-close, after-restart, after-uninstall. Не путать отсутствие активного физического адаптера с гарантией отсутствия сети через виртуальные адаптеры. Перед публикацией доказательств проверить JSON и скриншоты на отсутствие приватной информации.

## 3. Сценарий A — чистая Windows, offline
1. Снимок чистой VM, x64, записать версию ОС, отсутствие установленного приложения, зарегистрированного WebView2 и отдельного Python. Если runtime уже есть, этот сценарий не засчитывается как clean/no-runtime. Использовать штатный образ/чистую VM, а не удалять системные компоненты на рабочем компьютере.
2. Заранее перенести проверенный ZIP и тестовые файлы локально; изолировать сеть до установки и не подключать её до завершения сценария. Сохранить before-install JSON. Зафиксировать способ изоляции сети вручную.
3. Установить EXE в новый кириллический путь (отдельный тестовый профиль, не существующие данные). Записать выход/сообщения установщика. Сохранить after-install JSON; должны появиться host, worker, зарегистрированный runtime. Не подменять отсутствие загрузок наличием надписи offlineInstaller.
4. Запустить приложение обычным способом без внешнего Python. Убедиться, что статус показывает stdio; сохранить running JSON. Выполнить контрольные проверки ниже.
5. Закрыть окно штатно. Сохранить after-close JSON после завершения процессов; отсутствие exact-path процессов, unresolved пуст. Если процесс остался — FAIL, не исправлять принудительным завершением и не засчитывать. Повторить запуск, открыть сохранённые данные, закрыть. Сохранить after-restart/after-close.
6. Удалить через штатный деинсталлятор только тестовую копию, не удалять user data вручную. Сохранить after-uninstall JSON, проверить отсутствие файлов host/worker, отдельно проверить ожидаемое сохранение данных. Повторить сценарий на другой VM с заранее установленным WebView2. 
7. Сеть не включать до окончания и фиксации результатов. Зафиксировать PASS/FAIL/SKIP с причинами и приложить журнал.

## 4. Сценарий B — реальный Radeon 780M
Использовать штатный драйвер AMD и обычный режим запуска (без SwiftShader/CDP/CI флагов). Сохранить ОС, GPU и версию драйвера через collector. На стенде открыть «Диагностика 3D», записать actual renderer/unmasked renderer и WebGL2; если имя скрыто, не заявлять автоматически аппаратное ускорение. Признак software_hint=true — аппаратная проверка не пройдена. Запустить вращение, держать окно видимым минимум 3 секунды; экспортировать JSON каждого из двух стендов после завершённого замера. Измерение интервалов кадров — наблюдение в конкретном UI, не универсальный GPU benchmark. Снять скриншоты широкого и узкого окна при одинаковом масштабе/заданном разрешении, сохранить размеры буфера и actual fps/p95/max. Повторить с разрезом, вращением, сменой камеры, боковой и центральной подачей. Зафиксировать отсутствие обрезания основания, зависаний, потери контекста и чрезмерной нагрузки в покое. Измерять RAM/CPU через диспетчер задач, вручную указать длительность и условия, не выдавать предельные FPS за обещанный KPI. G1 — иллюстрация, не CAD/CFD.

## 5. Контрольный набор интерфейса
| Проверка | Ожидается | Факт |
|---|---|---|
| Учебный 22220, D180 B46 | SKF сбоку 41.4 г, через кольцо 16.56 г | |
| NKE 22220, d100, n500, 70°C, серия 222 | 3300 ч, условно | |
| NKE 22220 с выбранной строкой 223 | Числа нет, причина несоответствия | |
| NKE начальный, 85°C, 50%, минеральная, Fenv=1 | 825 ч, условно | |
| NKE начальный при той же T, PAO/unknown | Отказ/нужны данные | |
| Боковой/центральный маршрут корпуса | Цвета читаемы, основание не обрезано; заглушка блокирует | |
| A/B, разные сборки | Раздельные паспорта, разные основания не усредняются | |
| Экспорт/импорт JSON, XLSX, PDF | Сохраняются исходные SHA, кириллица; XLSX открыть реальным Excel/LibreOffice, PDF просмотрщиком | |
| График NKE 250/500/750/1000 rpm | 7300/3300/1966.666.../1300 ч, exact повторное открытие | |
| PLAN-WORK: 600 ч, 16 ч/сут, 12 г, 2 опоры, 150 дней | 8 операций/96 г; ППР 14 дней: 10/120 г | |
| Пакет рабочего места / backup | Вложенные паспорта проверены, повторный merge без дубликатов, повреждённый файл отказ | |
| Повторный запуск и архив | Сохранённые результаты доступны, хеши прежние | |
| Штатное закрытие / удаление | Нет точных процессов host/worker; файлы удалены, user data сохранены | |

## 6. Передача
Сохранить ZIP с JSON collector, скриншотами, экспортами диагностики и паспортами, заполненной таблицей, точным ID CI/artifact и SHA EXE, причинами FAIL/SKIP. Не включать сам установщик/персональную БД/чужие документы. Не менять статусы физической приёмки на основании наличия скрипта или его hosted smoke. Принятие P2 отдельно после проверки источников, единиц, применимости и результатов обоих сценариев.
