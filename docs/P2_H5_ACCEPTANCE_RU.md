## 02.12.2026 — H5a comparison readability automated acceptance PASS

Foundation H4c3b `ade65ee4579e36203d67cf7b2261675728100411`: [Actions 46856697735](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46856697735) 6/6 SUCCESS. H5a `b303fe3ae8476a2f23e3a03e5cfe8225294b407f`: [Actions 46857006339](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46857006339) 6/6 SUCCESS, 417 pytest each Ubuntu/Windows/native. [Native diagnostics 15591967618](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46857006339/artifacts/15591967618) independently downloaded 6134773 bytes SHA256 a5bfbfc2ef004affc86b158ca1720c07a3ad31d494d141487b6b5e1e651ca7fb CRC OK. Actual H5a 1366 and 390 screenshots reviewed: table column widths 196.27/134.28/278.91/175.61/247.94 px; 1024 and 780 two-column cards, 390 all five cells 323 px; exact values/state and source SHA retained. [Installer 15590933923](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46857006339/artifacts/15590933923) API 317724585 bytes SHA256 4cc66f95f28df077ccea4ea304cd8f37d9ba12125e2e69e5ffd652e4189691fe, downloaded; independent byte/EXE inspection interrupted by container ClientError. Last independently byte-verified installer H4c3b-R1 remains distinct. Exact tested H5a code promoted with docs only. Next UX-01 navigation paths (direct page transitions bypass scroll), direct recent passport opening, separate session/physical checks; 86 minimal dependency contracts and other outstanding gates retained. P2 OPEN / P3 NOT STARTED / main untouched.

---

# H5 — сверка требований и приёмка P2 (02.12.2026)

База `ade65ee4579e36203d67cf7b2261675728100411`. Последний полностью проверенный исходный код `10843719fe547ea5012386aa931c12c61f5e1995`, [Actions 46852082712](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46852082712), 6/6 PASS, 417 pytest на каждой среде, 54 нативных UI проверок, 52 populated layout checks, 100/100 открытий карточек, 11 blocked. [Installer 15589434051](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46852082712/artifacts/15589434051), ZIP 317725799 bytes SHA256 6b3f659cdbf44156dd3fcfc7a69eeab5e4bed5dd160aa7d82538697fd8c9c962, EXE 317647752 bytes SHA256 569090db5262c0bd23cbcfece2a5e87396e607e9b7a2f9a5ea304c5aa1366a84; оба хеша и CRC пересчитаны, EXE соответствует installed-files.json. [Native evidence 15591175101](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46852082712/artifacts/15591175101), SHA256 944593d4ab1cdf3d466768c9a0de4a9d7e6c4b997b6dc7f79e7bf87a6894356d. 

Повторно прочитан оригинальный 02_Реализация_и_приёмка.md из пользовательского архива SHA256 56e848bf784ab5d7e913d90887d01af0465a3761a98d2420fc6d2ad126fcabaa. Ниже оценка конкретных наблюдаемых сценариев, не принятие всего P2; PASS-CI означает проверенные автоматизированные сценарии, PARTIAL — остались явные требования. Пользовательская приёмка отсутствует для всех строк.

| ID | Статус | Подтверждено / что ещё проверить |
|---|---|---|
| UX-01 | PARTIAL | Четыре вкладки, единый проект, 52 ширинных/навигационных проверки, рабочий черновик/архив. Полный возврат фильтра, цели, фокуса и прокрутки при всех переходах, UX недавних проектов — отдельная приёмка. |
| NODE-01 | PASS-CI | UCP205 SKF/NTN, отдельное превью, явное применение, CAD как справочный аналог. |
| NODE-02 | PASS-CI scoped | 11 подтверждённых комплектов и 5 отдельных корпусов; прямой/конический вариант SNL520, втулки и вал, обратный поиск; FAG SES unknown. Не полнота OEM рынка. |
| NODE-03 | PASS-CI scoped | Смена узла очищает привязки/маршруты/объёмы/подтверждения, смазка/режим и архив сохраняются. |
| GREASE-01 | PASS-CI | Ручной материал/неизвестная плотность, контроль температуры, применимости и объёма. |
| METHOD-01 | PASS-CI scoped | 100 карточек, фильтр, фокус, все 11 blocked; расчётные эталоны сохранены. |
| METHOD-02 | PARTIAL | Символы и трасса SKF, NKE выбор, ручные/производные параметры, локальный ввод. Полная источниковая/метрологическая сверка всех карточек и коэффициентов остаётся. |
| METHOD-03 | PASS-CI scoped | Учебный 22220, серия 223 отклоняется, 222 даёт 3300 ч условно; NKE 9.4 недоступна, не подставлена. |
| METHOD-04 | PASS-CI | 41,4 г сбоку / 16,56 г через кольцо при подтверждённых тестовых условиях; не норма эксплуатации. |
| UX-02 | PARTIAL | Результат и предупреждение в видимом окне 1366/390, 52 viewport checks. На H4b screenshot колонки сравнения слишком узки; H5a кандидат исправляет это и проверяет четыре размера; реальный DPI/keyboard/user UX остаётся. |
| CMP-01 | PASS-CI | Независимые галочки, точное число строк, безопасные группы одного оригинального паспорта, архив отдельно. |
| CMP-02 | PARTIAL | Маршрут/значимый ввод обесценивает результат, галочки остаются, пересчёт одной карточки. 3 узких RPM arithmetic exceptions, 86 активных методов ещё требуют точного минимального контракта (strict conservative fallback). |
| STAND-01 | PARTIAL | STEP конвертер, GLB/JSON, визуальная отсечка A/B, 23/23 оригинала actual parser, независимый VTK обзор; 2/2 синтетических B-rep в installed WebView2, 23/23 оригиналов в WebView2 ещё не выполнены, ориентация вала/OEM/юридическая проверка открыты. |
| DATA-01 | PASS-CI scoped | Подлинные SHA паспортов, отдельные draft/scenario, restart, импорт/экспорт/backup, installed regression. Физический Excel/PDF viewer и офлайн машина ещё не приняты. |

## H5a: читаемость сравнения

Только presentation: прежний screenshot h4b-audited-arithmetic.png показывает дробление заголовка Значение/Вид и тесные числовые колонки из-за длинного объяснения. На широком окне фиксированное пропорциональное распределение пяти колонок, читаемое число и единица, статус, источники. При <=1180 CSS px карточки с подписанными полями; <=520 одна колонка. DOM row IDs/checkboxes, status, exact values, report SHA, original source, chart rules and data model unchanged. New E2E uses actual stale and arithmetic rows with long details open; records all five cell bounds and scroll widths at 1366/1024/780/390, proves exact values, status, row count and original SHA, desktop min result/basis widths, narrow single-column order, no hidden horizontal overflow. Full CI pending; do not claim H5a visual PASS before inspecting screenshots.

## Физическая приёмка

См. PHYSICAL_ACCEPTANCE_RU.md and tools/physical_acceptance/Collect-TriboLabEvidence.ps1. Для H4c3b-R1 использовать именно указанную выше сборку, не старый dev5 с тем же именем. Права на исходные CAD локально, геометрия отдельно от установщика; в приложении 3D-стенд → Справочный CAD → Выбрать папку моделей → models из распакованного локального ZIP SHA256 7455a7efcf76fbb6eeea28f0fa103d077118570c40e329f1fe144274e75fe801 → подтвердить право проверки всех файлов → Проверить библиотеку → сохранить JSON. Ожидается geometry 23/23, WebGL 23/23, registry 23/23; любые отказы остаются FAIL, отдельно визуальный обзор, лицензия и юридическое разрешение не выдаются автоматически. Не требуются Node или Python для приложения. Не обходить политики Windows/подписи/антивирус, не удалять рабочие данные. Physical AMD/offline VM, Office, legal/signing, remaining source/OEM and exact dependency contracts OPEN.

P2 OPEN / P3 NOT STARTED / main untouched. 
