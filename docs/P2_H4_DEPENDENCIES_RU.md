## 02.12.2026 — H4b automated acceptance PASS

Foundation H4a `fc33c59af5d4455129504048ff8fa149e4761fa6`: [Actions 46832225168](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46832225168) all four jobs SUCCESS. H4b `62fdc2d425bfe62cc05fe3b7db8f286cd23d34e5`: [Actions 46832390809](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46832390809) all four jobs SUCCESS, 417 pytest each on Ubuntu/Windows/native. Three audited RPM-only arithmetic exceptions; no new passport, no shared chart/3D for arithmetic of previous conditions; strict stale fallback for other 86 active and 11 blocked. Registry/source hashes protected; formula/passport source unchanged. [Native diagnostics 15581676548](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46832390809/artifacts/15581676548) downloaded, API ZIP 5457595 bytes SHA256 c013ac14cbde76b4acafea5fa2a88222701dbe5e5a6e1b7315945be9c14e03c0; actual byte/visual recheck unavailable (container ClientError). [Installer H4b 15580828505](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46832390809/artifacts/15580828505) API ZIP 317709210 bytes SHA256 c09605a0d4200e136ddbd43c9083bfd114d3f4f1e264442d1a19a64ae002786b; bytes independently unverified. Exact tested H4b promoted, docs only added. Original handoff ZIP listed in conversation as TriboLab3D_P2_UX_CAD_Handoff (1).zip (1617977 bytes), but ZIP content extraction unavailable; no original CAD assets committed. H4c first local isolated GLB viewer using existing Three dependency; STEP conversion and verified original asset intake still OPEN. 86 exact minimal dependency contracts, visual and physical acceptance remain OPEN. P2 OPEN / P3 NOT STARTED / no main merge.

---

# H4b — точные зависимости, первый доказуемый контур

База `fc33c59af5d4455129504048ff8fa149e4761fa6`, H4a-R1 Actions 46827888259 4/4 SUCCESS. Полный CI этого изменения ещё требуется. Не изменены формулы, расчётный реестр, проверка источников, подтверждения условий, старые паспорта, A/B и схемы расчётного протокола.

## Проверенные исключения и ограничения

| Метод | Прямые числовые зависимости | Условие сохранения прежней арифметики |
|---|---|---|
| PLAN-STROKE | m до/после, число ходов, доза, допуск | Изменились только допустимые общие обороты |
| PLAN-VOLUME-RATE | Массовая подача, плотность, основание | То же, плотность и вся остальная карточка неизменны |
| PLAN-EQUIVALENT-LOAD | Fr, Fa, X, Y, источник | То же, коэффициенты и весь остальной контекст неизменны |

Источник аудита — текущие multicalc.run_one, check_common_needs, MultiInput, assembly.check_context/zone_fills, handbook_methods.execute (stroke/volume_rate/load) и StrictModel. Полные исходные Git blob SHA закреплены в comparison_dependencies.json и обязательном тесте. Изменение кода требует явного повторного аудита. Проверка 100 карточек: 3 узких исключения, 86 активных методов со строгим полным контекстом, 11 заблокированных без новых результатов. Не заявляется полный минимальный контракт остальных 86 методов: ручные коэффициенты, исходные источники, реальные пути и типы узлов могут зависеть от внешних условий, даже если формула непосредственно их не читает.

Общая проверка температурного диапазона смазки действует даже для арифметических карточек. У PLAN-VOLUME-RATE сохраняется зависимость от плотности. Пустые, нечисловые и недопустимые обороты не освобождаются от проверки. Никакая правка значимого поля, даже с последующим возвратом, не восстанавливает устаревший результат автоматически. Подтверждения и активный паспорт по-прежнему очищаются согласно прежним правилам.

Статусы: текущий результат, ожидает, устарел (конкретные группы/параметры/подтверждение/источник), исторический паспорт и отдельный статус «Арифметика прежнего паспорта». Последний показывает только подлинное число старого отчёта, не является новым паспортом, не используется в сравнительных шкалах или 3D, содержит исходные условия и SHA. Пересчёт одной карточки не восстанавливает другую.

Тесты: точное сравнение полного результата Python на разных оборотах (6 сценариев: три метода × bare/split), разные SHA оригинальных паспортов, отклонение недопустимых оборотов, температурные границы для каждого метода, плотность, привязка к исходникам/реестру. E2E: PLAN-STROKE и PLAN-AUTO при изменении оборотов, отсутствие нового паспорта/графика/3D для старой арифметики, отдельные причины, возврат значимого параметра не восстанавливает актуальность, единичный пересчёт. 

Остаток H4: расширенный инженерный аудит значимых полей 86 методов; CAD/STAND-01 из оригинального архива после повторного чтения файла, лицензии и визуальная проверка. P2 OPEN / P3 NOT STARTED / main untouched.
