# P2 — отдельный контур приёма новых CAD

**P2 OPEN / P3 NOT STARTED / main untouched.**

## Принятый автоматизированный базовый калькулятор

Код `22603774054af6735428de362f2e87ff76a88296`, [Actions 47031093800](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47031093800): все 6 jobs SUCCESS; native pytest 1320 PASS. [Windows x64 ZIP 15683698559](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47031093800/artifacts/15683698559), 317818376 bytes, GitHub SHA-256 `48e5acdddfc6e9cf5f1d4b980178ade61fcaf0b8571f3f71011fc81a84351386`. Это кандидат ДО замены старой геометрии. [Native diagnostics 15684985351](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47031093800/artifacts/15684985351): actual downloaded 8868477 bytes, SHA-256 `af00c8e5adc5377d82b54e28a02dbb1e6a8196a618126cb0f559b687ec36d3dc`, CRC OK. Actual restart/quick-restart.json: Q-FILL, density .92, volume 10, empty fraction restored, after restart 30%, 2.76 g; prior_result_restored=false. Реальный скриншот quick-restarted.png просмотрен. WM_CLOSE обоих запусков host=0/worker=0/no sidecar. physical_offline_amd_test=false. ZIP установщика скачан, локальная проверка большого архива прервана ошибкой среды, поэтому его EXE SHA независимо не подтверждён в данном проходе.

## Почему отдельная ветка

`feature/p2-cad-intake-20261203` начинается от точного принятого калькулятора. Основная рабочая feature/p2-h5c-complete-contract-20261202 не изменена. Переданы части 01–04 нового комплекта, 293 файла GLB, SHA/CRC локально проверены в предыдущем проходе. 05 — отдельно FreeCAD/STEP. Сетевой DNS в контейнере недоступен; GitHub API доступен для текста, но не умеет брать бинарные файлы из локального контейнера. Не подменять модели и не публиковать промежуточный продукт.

## Подготовленные изменения, ещё не интеграция

- Только локальная выдача GLB двух каталогов диагностическим HTTP сервером, точное имя, лимит 16 МиБ, запрет произвольного пути и сохранённый Origin guard. Tauri CSP разрешает только свой origin и существующий IPC; wheel data includes two local GLB directories.
- Независимая строго типизированная CAD-идентичность: изготовитель, корпус, подшипник, семейство, конструкция, d/D/B, точная втулка и отдельно вал. Не угадывать производителя, не определять вал по d, BRM не назначать автоматически. Привязка к старой карточке только по точному OEM kit source reference; неизвестное требует явного выбора каталожного исполнения в будущем интеграционном UI. Модуль ещё не подключён к интерфейсу.
- Проверяющий приёмник Python для оригинальных 01–04, сверка 293 файлов с manifest и обоими registry, GLB 2.0 self-contained, 185 UC/UK и 56 grease/2 oil pairs. git apply --check на настоящем клоне перед записью. Отдельный staged namespace, а не каталог приложения. Не применяет патч, не копирует STEP/FreeCAD, не делает merge, push only explicit and non-force to isolated branch.

## Единственное требуемое действие переноса бинарных файлов

На ПК, где установлены Git и Python 3 и скачаны оригинальные четыре ZIP (01–04), выполнить в PowerShell:

```powershell
git clone --branch feature/p2-cad-intake-20261203 --single-branch https://github.com/shonentez-afk/TriboLab-3D.git TriboLab3D-CAD
cd TriboLab3D-CAD
py -3 tools/cad_intake/stage_bundle.py --packs "$HOME\Downloads" --push
```

Git использует обычную авторизацию пользователя. Если архивы в другой папке, укажите её вместо Downloads. Без --push скрипт только проверяет входной набор. Скрипт не принимает токены и не загружает ничего на сторонние сервисы. После появления asset-only commit прочитать оригинальный патч и данные из GitHub, перенести проверенные blobs в активные пути в одном интеграционном коммите, не дублировать staged blobs; применить source patch после обязательного ужесточения identity и missing/error/no-legacy. Обновить E2E только в части устаревших G1 assertions, сохранить арифметику, passport SHA, ручной CAD импорт. Проверить в реальном калькуляторе UC/UK/FC216, SNL 520-617 direct/sleeve, SNL528 with/without seal, bare 23228, SE508 and SNL532; reject wrong maker/shaft/dimensions, corrupt model, SONL grease and historical without assembly. Не применять оригинальный патч вслепую: он пока не учитывает обязательную строгую identity, все legacy UI assertions и физический gate. Статус до интеграции: NOT STAGED или ASSETS VERIFIED, не PASS P2.

## Дальше

После полного нового Windows/WebView2 CI и exact ZIP/EXE SHA, физическая офлайн-приёмка Radeon 780M отдельно (20+ переключений, память, повторные загрузки, без старого G1 fallback). До этого P2 OPEN. P3 не начинать.
