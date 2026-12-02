# P2-FINAL-FIX — автоматическая приёмка R1 PASS, физическая OPEN

База: `cef1b88c2c37412e9c4bb7e9fa9f6fe04f176878`, [Actions 46886904211](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46886904211), 6/6 SUCCESS, 1126 pytest, 60 native UI checks. Независимый осмотр CI выявил перекрытие числа закреплёнными вкладками на 390 px, недостаточно явные входы SKF и технические коды в сравнении. Это не ручная аппаратная приёмка.

## Изменения кандидата

- P2-UX-01: динамическая высота закреплённых рабочих вкладок через ResizeObserver, отступ к focused-result/quick-result и другим целям. Никакого отключения sticky или скрытия обязательных элементов.
- P2-UX-02: над собственными параметрами компактный общий контекст. Для SKF side/ring/sealed — D, B/T/H, коэффициент из исходной формулы, без пересчёта ядра; для исторического снимка только его формула. Собственные поля до развёрнутых пояснений и ограничения остаются доступными.
- P2-UX-03: локализованные вид/статус/известные основания, формула сохранённого результата и конкретные пояснения SKF side/ring, T-SKF/T-SNR. Точные исходные коды и параметры сохраняются в деталях; не группировать разные основания и паспорта. Не показывать устаревшие строки как актуальные.
- P2-DOC-01: актуальная ссылка и SHA предыдущего проверенного установщика. Новый кандидат ещё не принят.
- Обязательный E2E: два метода SKF на 1366/1024/780/390, actual elementFromPoint и пересечение со sticky, значение, заголовок, входы, исходный рабочий выбор, реальные снимки. Старые checks остаются; никаких force click или ослабления gate. Отдельная проверка обеих строк сравнения.

## Границы

Формулы, исходники ядра, научные коэффициенты, геометрия, схемы/паспорта, dependency contract и правила сравнения/устаревания не меняются. Никакая CAD-оценка не объявлена измеренной. Новый полный CI обязателен; до фактического результата статус CANDIDATE. Сохраняются отдельные открытые gates: реальный Windows x64 Radeon 780M без сети, чистая Windows без runtime, Office, 23 оригинальных локальных CAD, инженерные первоисточники/OEM, юридическое согласование и подпись. P2 OPEN / P3 NOT STARTED / main и foundation не трогать.

## 02.12.2026 — R1: отказ E2E локализации сценариев A/B

- [29bb2cd / 46922729292](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46922729292) и [fcaacba / 46923626431](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46923626431): 3/6 SUCCESS, Ubuntu source, Windows source и actual WebView2 E2E FAILURE на одном и том же утверждении о тексте сценария B; во всех трёх job 1126 pytest PASS. В последнем прогоне проверки видимости двух SKF на четырёх размерах и сквозной B 46→50→исходный паспорт выполнены до точки отказа. Нет финального PASS; новый installer не принят.
- Причина: после русификации прежняя проверка ожидала видимый код `out_of_domain`, хотя карточка правильно показала «Вне области», пустое числовое значение и причину отсутствия действующего входа. Это несовместимость тестового контракта представления, а не изменение научного расчёта.
- R1 сохраняет canonical status/kind/basis как data-атрибуты карточки A/B, проверяет отдельно точный статус и локализованную надпись, числовое значение A, отсутствие значения B, исходную причину отказа, запрет числового сопоставления и неизменные машинные статусы в экспортированной паре паспортов. Предыдущие обязательные gates не ослаблены. Полный CI R1 и независимая проверка его артефактов обязательны.
- [Неуспешная native-диагностика fcaacba](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46923626431/artifacts/15630233291): API SHA256 de16e7db3c8d899a54318d064f7597972b4fd36ff09c9a3aa34b0811fb68b866, 3417341 bytes. Не смешивать с новым кандидатом. Physical NOT RUN; P2 OPEN / P3 NOT STARTED; main/foundation untouched.

## 02.12.2026 — P2-FINAL-FIX R1: автоматическая приёмка PASS, физическая OPEN

Точный проверенный код `10105653a783e3a325d8e91a4ab2aca76baf2cb4`, [Actions 46926000473](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473), attempt 1, **6/6 SUCCESS**, 1126 pytest в каждом из Ubuntu/Windows/native (native XML 0 errors/failures/skips), 61 native first-launch checks, 52 viewport checks. Фактическая установленная Tauri/WebView2 сборка; restart/graceful_exit true. Это не ручная аппаратная приёмка.

### Независимая сверка артефактов

| Артефакт | Размер, bytes | SHA-256 |
| --- | ---: | --- |
| [Windows x64 ZIP 15630409620](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473/artifacts/15630409620) | 317727457 | `e5eba4ee4e7b877225c66326c5f910b37228b2f3e19a991a637a83a9f3eebcdc` |
| Вложенный EXE | 317649403 | `d9f05e4205209c74c06487c760dcc7ed2ae9e48be52599ca973d22aeb9af6f37` |
| [Native diagnostics 15632111801](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46926000473/artifacts/15632111801) | 7938904 | `97502e5e36558a2cee1f9c56411cd2d66bb348aed40bfaf09323c95dd5996570` |

Оба ZIP скачаны, SHA-256 независимо пересчитаны, совпадают с API; CRC OK. EXE SHA/размер совпадают с вложенным .sha256 и native installed-files.json. Installed-files verified=true, 523 expected / 524 actual, 81 binaries, missing/mismatches/extra sidecar=0. Authenticode NotSigned для setup/host/engine; legal_approval=false; source_availability_review_required=['selectors'].

### Фактическая UX/данные

- Восемь PNG `p2-final-Q-SKF-{SIDE,RING}-{1366,1024,780,390}.png`: визуально проверены, значение и D=180 мм/B=46 мм/k=0.005 или 0.002 доступны ниже sticky, 41.4/16.56 g. Подстановка, NKE/ручная плотность — отдельные тесты. Сравнение только двух отмеченных строк, раздельные основания open:side/open:ring, предупреждения и формулы; `p2-final-comparison-reasons.png`. Общая шкала не создаётся.
- `p2-final-width-stale.png`: обе строки устарели, число скрыто, причина ширина B входит в число, доступ к старому 3D закрыт. После B=50 и явного подтверждения: 45/18 g, новый паспорт SHA `132018cbde46cd1e5a1c365998dc2544f9985714ea9dad96d3db14d055c07839`, approved=false. `report.json`, `comparison-base.json`, `h5b-recent-passport.json` побайтово равны; исходный паспорт SHA `4fa870ee7987dcb9eeda529785b0bff0f0e85af7131298d51ca294a11ac3634e`, B=46; исходный JSON file SHA `27883cebf79c3a70bd04a6fbda7059c01a4baee54d54882c223853babc8d9fd6`.
- A/B исправление R1: Q-HOUSING-RING A 198 g conditional, B null out_of_domain; B отображается «Вне области», no numeric comparison. `scenario-pair.json` и `scenario-pair-after-copy.json` побайтово равны. Позитивная группа интервалов T-SKF 1000 h, T-SNR 276 h; T-NKE-LIFE 3300 h ресурс отдельно; QA ручные параметры, не утверждённые номограммы.
- `23-ux-node-stand.png`: фактическая G1 схема с предупреждениями об условности, неизменяемый паспорт, без измерения ёмкости и CFD. WebGL2, Google ANGLE Vulkan SwiftShader, software_hint=true, context_lost=false; 53 intervals/3031.3 ms, 17.48 fps, p95=62.6 ms — **не Radeon 780M**.
- P2-UX-01/02/03 автоматические и визуальные критерии выполнены на двух SKF карточках. Общее замечание низкой критичности: при заведомо разных основаниях сообщение о совместном пересчёте может быть понятнее; на текущей странице прямо запрещено объединять разные пути, отдельные формулы и причины верны. Результат после прокрутки не показывает заголовок метода на узкой ширине, но значение, входы и формула видимы. Не выдавать это за полную ручную приёмку всех 100 карточек.

**Решение:** сохранять точный R1 как CI-verified private acceptance candidate, не пересобирать и не менять формулы. Документальный коммит после R1 не является новым бинарным кандидатом. Реальный Windows x64 Radeon 780M offline, отдельная чистая VM без runtime, Office, 23 оригинальных локальных CAD (CI fixtures не заменяют), инженерные источники/OEM и legal/signing остаются открыты. [Физический протокол](PHYSICAL_ACCEPTANCE_RU.md). P2 OPEN / P3 NOT STARTED; main/foundation не изменять.

