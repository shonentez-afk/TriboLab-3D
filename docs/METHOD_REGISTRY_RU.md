# Реестр расчётных методов (черновой backlog)

## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Последний код `ef8bcd384838685671ae1a1600da157db4b3e722`, ветка `feature/bl1-foundation-20261201`; dev5, P2 OPEN.

### P2-B: расширение справочных OEM исполнений
Code `ef8bcd384838685671ae1a1600da157db4b3e722`. Four SKF product snapshots (previous 512-610 VU, 513-611 unchanged; two new exact metric product pages reviewed 01.12.2026):
- [SNL 511-609](https://www.skf.com/id/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20511-609): seat diameter/width 100/44 mm, axis 70, L/W/H 255/95/127, bolt centres 210, foot height 28; initial fill 20/40% = 55/90 g. Historical same basic name 60/100 g.
- [SNL 532](https://www.skf.com/ke/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20532): seat 290/114 mm, axis 170, L/W/H 550/235/344, bolt centres 470, foot height 60; initial fill 20/40% = 1300/2000 g. Historical 1300/2000 g. 
Both manufacturer pages show thread 1/8-27 NPSF, included AH 1/8-27 PTF. Escape-hole data not retrieved: UNKNOWN not absent. Historical [SKF 6112/1 EN p.28 table 1](https://cdn.skfmediahub.skf.com/api/public/0901d196801106cc/pdf_preview_medium/0901d196801106cc_pdf_preview_medium.pdf#page=28) visually rechecked for these rows; no equivalence between revisions assumed even if same numbers. No full OEM tables/images copied, no dimensions inferred from imperial rounded web data. Draft transfers designation/family/source only. UI search by designation/manufacturer, case/whitespace and typographic dash normalization, explicit no-match, visible count; browser tests verify 532 and 511–609 search and missing result. Native/source [Actions 46600074135](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135) pending at snapshot. 100 method cards, 89 conditional/11 blocked, 49 handbook sections and dev5 report hashes unchanged.

### Следующий порядок
1. Сверить live [Actions 46600074135](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135) and [Actions 46599957477](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46599957477); download/check latest source/native artifact, verify actual installed recovered notice set and full lifecycle; do not promote before all mandatory gates PASS. 2. Physical clean offline Windows/no prior WebView2 or Python and actual Radeon 780M/Office acceptance using updated PHYSICAL_ACCEPTANCE_RU. 3. NKE original visual pp.151–154/fig.9.3 remains blocked; need original PDF/selected pages; no enable table 9.4. Expand exact OEM entries only with source, clarify source availability/rights (MPL et al), bundled Microsoft/NSIS/native runtime/signing. P2 OPEN, P3 NOT STARTED; no main merge. Local network DNS unavailable; changes via GitHub API and CI.

---


## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Последний код `fdbbfbf2895436c1c306623f2a908e350a20e06c`, ветка `feature/bl1-foundation-20261201`; dev5, P2 OPEN.

### P2-B: точные справочные исполнения SKF, не расчётные нормы
`fdbbfbf2895436c1c306623f2a908e350a20e06c`: engine/tribolab/oem_catalog.py and UI "Справочник точных исполнений OEM". Two exact product snapshots (manufacturer indexed web text, checked 01.12.2026):
- [SNL 512-610 VU](https://www.skf.com/group/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20512-610%20VU?failover=true): seat diameter/width 110/48 mm, envelope L/W/H 255/105/134 mm, axis height 70, bolt centres 210, foot height 30; initial 20%/40% 80/135 g. Catalog escape hole J_V=37 mm, H_V=24 mm, thread 1/8-27 NPSF, actual working route UNKNOWN. 
- [SNL 513-611](https://www.skf.com/ee/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20513-611): seat 120/51 mm, envelope 275/110/149 mm, axis height 80, bolt centres 230, foot height 30; initial 20%/40% 100/160 g. Escape-hole data not retrieved, not declared absent. Both show relube thread 1/8-27 NPSF and supplied AH 1/8-27 PTF fitting; no actual installed fitting inference.
Visually checked [SKF 6112/1 EN p.28 table 1 and fig.3](https://cdn.skfmediahub.skf.com/api/public/0901d196801106cc/pdf_preview_medium/0901d196801106cc_pdf_preview_medium.pdf#page=28): older family designations SNL 512-610 90/150 g and SNL 513-611 110/180 g respectively; 20%/40% free housing space, bearing fully filled. Historical values remain separate, not treated as equivalent current revision/variant. [SKF 13186/1 EN Feb 2015 p.78 table 11](https://cdn.skfmediahub.skf.com/api/public/0901d196803969af/pdf_preview_medium/0901d196803969af_pdf_preview_medium.pdf#page=82) contextual text: typical lithium grease density ~0.95 g/cm3, open bearing, standard seals; labyrinth/taconite excluded, sealed bearing needs adjustment. PDF image unavailable (cache miss), so this contextual record text-only; it is not automatic exact model approval. No source images/full tables redistributed.
Reference snapshots are read-only, not user DB/backup/export contents; a user can explicitly start an unconfirmed draft transferring designation/family/source only, origin unknown, bearing_ref null, no ports, no volume, no grease/mass or seal inference. Current G1 shape stays illustrative, exact dimensions are reference text only. No new method or change to old hashes. Added Python tests and actual browser draft/unknown-state checks; [Actions 46598487095](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598487095) in progress.

### Следующий порядок
- Current accepted diagnostic dev5 installer remains [artifact 15462485527](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46595612734/artifacts/15462485527) (ZIP 317555294 bytes, GitHub artifact SHA `1639c45076c3cf07d1771af37c58ed6af7c468b6c7a88805f5797fea57867394`). New candidates not accepted until exact install file comparison and all native gates PASS.
- Check live [Actions 46598299921](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598299921), [Actions 46598487095](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598487095); download evidence and verify SHA/CRC; repair any failure without disabling gate. 100 method cards / 89 conditional / 11 blocked / 49 handbook sections unchanged; prior Pint 82 formulas, 7 manual transfers, 27 secondary fields, 180 conversions remain.
- Complete clean offline Windows without prior WebView2/Python, actual Radeon 780M and Office visual via PHYSICAL_ACCEPTANCE_RU. Need genuine visual NKE p.151–154 / fig.9.3 (original PDF retrieval remains unresolved, do not enable table 9.4 or promote source status), expanded OEM data/rights and remaining license/system-runtime proof. P2 OPEN, P3 NOT STARTED; no main merge.

---


## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Последний код `ab8cc7320e2fe474b0139b66ad4170ea4f4d936f`, ветка `feature/bl1-foundation-20261201`; dev5, P2 OPEN.

## P2-A: independent output coverage
`0bed260e59b492ad3a055c59833c9126ebc65535`: expanded Pint QA to every active scalar: 82 dimensionful formula reproductions (incl existing scalar interval passthrough for planning) and 7 manual OEM/graph value transfers; 11 expected blocks; no silent uncovered ID. Empirical coefficient dimensions transcribed for canonical calculation, Celsius relative to 0°C in regression, not claim OEM validation. Both source jobs of [Actions 46596743731](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46596743731) SUCCESS. Downloaded [artifact 15462415984](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46596743731/artifacts/15462415984), SHA-256 `1dc0b8ef7c95a9a775fd08fe0a6f98053c99aca3e647dd37719381302d2b367d`, CRC OK, schema unit-audit/2, counts 100 cards/216 numeric fields/89 active/82 formula/7 transfer/11 blocked/180 conversions. Native job failed unrelated existing flaky HTTP oversized-body test, not a formula or installed executable failure. Native log WinError10053 at tests/test_stand.py::test_http_guards, 346 pass/1 fail; sending large body races early deliberate server close. `ab8cc7320e2fe474b0139b66ad4170ea4f4d936f`: replace race with header-only HTTP request that proves 413 before reading any body; add 2 parametrized regression cases for 256 KiB and 1 MiB limits, zero/very large declared lengths, exact legal legacy limit and recovery. Server/limits/token guard unchanged. Also add method-evidence/2 supplemental_outputs and unit-audit/3: 27 additional fields in 10 cards (planning annual dose/cartridge, daily feed, strokes/tolerance, PPR calendar, paired SNR dose, volume-to-mass) with independent quantities/boolean checks and exact key coverage. [Actions 46597198872](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46597198872) both source Pint gates SUCCESS at snapshot, E2E/source and native still running. No formula, catalogue or historical hash changes.

## Далее
1. Сверить live [Actions 46597198872](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46597198872), [Actions 46596981781](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46596981781), download native and unit artifacts; if failure, repair and rerun full gate without suppressing tests. Only promote new candidate after full native SUCCESS and exact file/notice evidence. 2. Physical guide now points to accepted diagnostic dev5 (46595612734). Clean offline without WebView2/Python, actual Radeon 780M, Office GUI separate. 3. Continue visual original NKE p.151–154 / fig.9.3 and other OEM sources; previous direct PDF retrieval failure still unresolved, no enable NKE 9.4 or source-status promotion. Exact OEM variants, runtime Pint, full linked/native inventory, license gaps, font embedding policy and code signing remain open. No P3 before P2 acceptance. Main untouched.

---


## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Код `1a1ca081b72a127472e633cb2ecf5bdc5add2647` (последние code changes: Pint audit, renderer diagnostics, physical collector); branch `feature/bl1-foundation-20261201`; dev5, P2 OPEN.

## Pint independent QA gate
`d63720491524680901774cf774ccd1c1572282c9`: tools/unit_audit, Pint==0.25.2 QA-only; обязательный gate в source CI Windows/Ubuntu. Проверяет 100 карточек, вид/единицу результата, 216 числовых полей по независимому ключевому контракту, 180 совместимых преобразований Quantity и отказ несовместимых, 57 независимо вычисленных размерностных формул. Семантика абсолютной температуры/delta, percent/ratio, operating/calendar time, rpm/angle остаётся явной. Не меняет runtime deps, formula/revision/SHA старых паспортов, не включает Pint в EXE. [Actions 46595422187](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46595422187) Pint step PASS на обеих ОС; Ubuntu full source PASS. Реально скачан [artifact 15461088382](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46595422187/artifacts/15461088382) SHA256 `c0c1609f05062d53fc79fa438e3ba59425d22d063ce3c3eeb7b2684907bdb71f`, CRC OK, unit-audit.json counts 100/216/57/180, 11 expected blocks; 4 guard tests. Полный runtime Pint, оставшиеся эмпирические формулы/номограммы и hash-lock транзитивных QA deps OPEN. Source code unchanged in arithmetic.

## Далее
Сначала сверить live Actions 46595612734, 46595422187 (native and all source); принять новый dev5 installer only after full SUCCESS, record artifact hashes. Use PHYSICAL_ACCEPTANCE_RU separately on clean offline Windows and physical Radeon 780M; no actual hardware access in current environment. Continue source review: Fersa NKE direct PDF retry again failed (13.6 MB exceeds web fetch limit; local container download failed); do not claim visual p.151–154/fig.9.3 or enable table 9.4 until genuine review. Exact OEM variants, rest of empirical dimensions/Pint integration, license and bundled binary inventory, actual Office visual remain OPEN. P2 OPEN, P3 NOT STARTED; main untouched.

---


## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Код `efc02cb513d330a986c86afc7bd7196e4efa5cf7`; ветка `feature/bl1-foundation-20261201`; dev5, P2 OPEN.

## P2-A/C — новая расчётная ревизия dev5
Код `4ee5597ad3d6e9035af77e8a3e1eb9a39b65250c`. Формулы и коэффициенты NKE неизменны. Dev5 для расчётов с контекстом сборки: только распознанный стандартный основной код в сочетании с выбранным семейством/строкой таблицы 9.5; неверная строка — out_of_domain, специальные/неоднозначные обозначения — missing_input, без автоматического угадывания. Это не универсальный декодер обозначений или проверка фактического OEM исполнения. T-NKE-INITIAL выше 70°C требует подтверждённую минеральную основу, синтетика запрещена для данного правила, неизвестная — запрос данных. Q-NKE-W/M/Y требуют явный способ вытеснения и ссылку на подтверждение: внешний действующий отвод (для корпуса подтверждённый port escape) либо достаточное приёмное пространство корпуса (отдельно заданные свободные объёмы + подтверждение технологии). Источник [NKE fifth edition pp.153–154](https://www.fersa.com/en/wp-content/uploads/sites/2/2025/06/NKE_Hauptkatalog_General_Catalogue_ENDE_compressed.pdf#page=158), текст о выводе отработанного материала и приёмных полостях; оригинальные изображения PDF всё ещё не доступны (13.6 MB, screenshot failed, local DNS failed). Не определять достаточность по 3D или моделировать давление. Для учебного bare расчёта пользователь отдельно подтверждает путь и процедуру. 
Новые паспорта содержат прямой Fersa locator; dev1–4 сохраняют прежние source_url/notes/params/hash. Прямой legacy API без assembly сохраняет прежнюю совместимость dev3; текущий UI всегда отправляет assembly. Старые dev4 studies можно импортировать с их прежней ревизией, новые исследования только dev5. Не переписывать или ослаблять exact verification.
[Actions 46592742569](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46592742569) обе source jobs SUCCESS. Скачан [artifact 15460077446](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46592742569/artifacts/15460077446), SHA256 `307abd081dee3e2bd9a6e85b69db790f5a6821aa91322d1128e06d71dd54b7f0`, CRC OK, Ubuntu 347/347 (0 fail/error/skip); browser 26 checks PASS incl wrong-series rejection. Windows source SUCCESS. Независимая проверка реально полученным wheel: архивы старого CI 46591002580 и нового 46592742569, old/new verified base reports, studies, project bundles, backup unpack PASS. Dev4 base SHA `58e916dabc2051ef6bc013f7f1a21c80eea7b5b68ce0bd3247aef7a5fac5e563`, study `c6bd3a58fc3fa06c687321e6d02725beec6960ffe76a5caebad4321ebf9f84e1`; dev5 base `0e40182aae693f12b645f3464894d3cfa271b5cbcbd4aa2b807ab70e52e9c2d4`. 100 method cards, 89 conditional/11 blocked, 49 handbook sections; 27 supplemental source records. 
NKE table 9.4 (p.151) remains research: original indexed text gives ranges 80–90%, 30–50%, 25% of housing space according to speed ratio ≤20%, >20–75%, >75%; exact footnotes/visual/full conditions and OEM speed to verify. No new method or invented interpolation. Source review remains methodology_draft; visual table/fig.9.3 not credited.

## Следующий порядок
1. Сверить live [Actions 46593272802](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46593272802), [Actions 46592742569](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46592742569). Fix any failure without disabling gates. Publish only verified dev5 candidate after exact installed transport/UI lifecycle, restart, uninstall, lock gates. 2. Actual clean offline Windows no runtime/no Python and Radeon 780M acceptance separately; use exact installer SHA, preserve diagnostics. 3. Full original NKE p.151–154, PDF pages 155–158 and p.189; user can provide PDF locally to enable real visual review. Continue exact OEM variants, other primary source limits, full Pint, license and bundled binary inventory, Office GUI. P2 OPEN, P3 NOT STARTED; no main merge. GitHub API used (local git DNS remains unavailable).

---


## NKE: первоисточник Fersa (текстовая сверка 01.12.2026)
Пять карточек уже реализованы: T-NKE-LIFE, T-NKE-INITIAL, Q-NKE-W/M/Y. В supplementary source evidence заменена ссылка на Scribd на официальный каталог, предоставленный пользователем: [стр.152, формула 9.3/таблица 9.5](https://www.fersa.com/wp-content/uploads/2025/06/NKE_Hauptkatalog_General_Catalogue_ENDE_compressed.pdf#page=156), [стр.153, формула 9.4/таблица 9.6/рис.9.3](https://www.fersa.com/wp-content/uploads/2025/06/NKE_Hauptkatalog_General_Catalogue_ENDE_compressed.pdf#page=157), [предисловие, PDF p.189](https://www.fersa.com/wp-content/uploads/2025/06/NKE_Hauptkatalog_General_Catalogue_ENDE_compressed.pdf#page=189). Пятое издание подтверждается также индексированным текстом [предисловия NKE](https://www.nke.at/images/brochures/catalogue/NKE_Hauptkatalog_General_Catalogue.pdf#page=189); старый URL NKE теперь перенаправляет на новый сайт. Официальный текст получен через поисковый индекс Fersa; прямой PDF отклонён из-за размера 13 588 646 bytes, screenshot не предоставлен, container download/DNS недоступны. **Визуальная проверка оригинальных страниц, особенно рис.9.3, НЕ выполнена**. Уровень дополнительного evidence text_only; review methodology_draft, не page_reviewed. Не включать оригинальные страницы в публичный Git. Для визуальной сверки использовать предоставленный локальный PDF/страницы 156,157,189 PDF; не выдавать индексированное описание графика за просмотр изображения.
Формула 9.3: t_n=a·10^6/(n√d)−b·d [h], n rpm, d mm. Все 17 объединённых групп таблицы 9.5 совпадают с NKE_SERIES. 9.4: m=D·B·i/1000 [g], D/B mm, i=2/3/4 (неделя/месяц/год). Новый узел без опыта: 50–60% оценённого ресурса. Для минеральной основы и постоянной T>70°C: сокращение вдвое за 15°C; точки 70/85/100/115°C → 100/50/25/12.5%. Непрерывная экспонента между ними — программная интерполяция текстового правила. Особые условия требуют сокращения; численные F_env не даны. Доза пополнения с вытеснением, не первоначальная заправка; календарные частоты не усреднять. 
Ограничения dev4: код проверяет семейство, но не соответствие выбранной строке точному обозначению; не блокирует автоматически температурную поправку при неминеральной/неизвестной основе, требуется подтверждение пользователем. Запланировать усиление в отдельной совместимой расчётной ревизии (не переписывать dev1–4, старые SHA). Таблица 9.4 на [стр.151](https://www.fersa.com/wp-content/uploads/2025/06/NKE_Hauptkatalog_General_Catalogue_ENDE_compressed.pdf#page=155) даёт отдельные рекомендации по заполнению свободного объёма корпуса в зависимости от доли каталожной скорости при пластичной смазке; пока не отдельная карточка NKE, общий Q-ASSEMBLY-FILL не равен автоматически таблице 9.4. Изучить отдельно после визуальной сверки и подтверждения точной каталожной скорости; G1 не источник физических объёмов.
## Независимый контроль
Скачан [Linux source QA 46591002580, artifact 15458519197](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46591002580/artifacts/15458519197), SHA-256 `1a2cf23ce34e823121930d93bcc5d9ad2849aa8b3a81188aae0276570b6506af` совпал, ZIP CRC OK. Из опубликованного wheel `tribolab_foundation-0.2.0.dev4-py3-none-any.whl`, Python/Pydantic 2.13.5, независимо выполнено 27 проверок: 17 групп (d=100, n=500, 200a−100b), 4 температурные точки, 3 дозы и 3 отказа; все PASS. Учебный 22220 d100 D180 B46 n500: ресурс 3300 h; интервал 50%=1650 h; 85/100/115°C 825/412.5/206.25 h; 60%=1980 h; дозы 16.56/24.84/33.12 g; три разных basis не смешаны. Все созданные паспорта успешно verify_report. Это проверка арифметики, не эмпирическая валидация.
Код `22b587361bb637aa4e4486cef2970a7720107ce5`: обновлены 5 из 27 дополнительных записей, 3 новых pytest-функции (17 групп, температурные/дозовые/отказные сценарии, неизменность ревизий). Сохранены 100 карточек, 89 conditional/11 blocked, 49 разделов. Historical source_url/review/results/hash неизменны. Новый [Actions 46591776122](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46591776122) запущен, полный итог проверить.

---


## Последний проход 01.12.2026 — актуальный срез

- Code `19145521ff21bf0991707c0774cd39ba5b036f5b`: eight SKF supplemental source records (27 total; existing 100 cards, 89 conditional/11 blocked, 49 handbook sections unchanged). [SKF 17000/1 EN Oct 2018 B.4 pp.112–115](https://www.skf.com/binaries/pub12/Images/0901d196802809de-Rolling-bearings---17000_1-EN_tcm_12-121486.pdf#page=115) original indexed text, images cache miss. Side/ring .005/.002*D*B g; metallic cage approximate free volume; diagram 2/tables 1–2 and temperature, C/P, speed limitations. Continuous temperature interpolation and conservative load bands are software conventions, not literal OEM table. Manual graph reading and confirmed exact model/load required. [C.1 p.218 published example](https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/0901d196802809de_pdf_preview_medium.pdf#page=220) d140 D300 B102 mm M36.5 kg: 61.2 g vs printed 61 g; 3.14 gives 957.44 cm³ vs full π 960.2999522372174 cm³. Added independent control; no arithmetic or old passport revision changes.
- [SKF SNL 6112/1 EN p.28](https://www.skf.com/binaries/pub12/Images/0901d196801106cc-6112_1_EN_tcm_12-494474.pdf#page=28) page reviewed: full bearing free space plus housing free space 40% side / 20% ring, conditional to described SNL conditions. [13186 EN small SNL p.78 table11](https://www.skf.com/binaries/pub12/Images/13186%20EN%20-%2002%20SNL%20small_tcm_12-107270.pdf#page=25) image reviewed, depends on seals/design; historical SNL512-610 90/150 g vs current [SNL 512-610 VU](https://www.skf.com/group/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20512-610%20VU?failover=true) 80/135 g, do not mix revisions or assume equivalence. No exact geometry inferred. [SKF Maintenance handbook 10001/1 EN p.196](https://cdn.skfmediahub.skf.com/api/public/0901d1968013be94/pdf_preview_medium/SKF_Maintenance_handbook__-_10001_1_EN_pdf_preview_medium.pdf#page=200) extracted text, consider renewal after 3–5 replenishments where feasible. Not mandatory universal norm. Rights/visual original nomograms/OEM exact variants open. Source records separate from report hashes, review statuses not promoted. [46591002580](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46591002580) running (lock PASS, source/native pending at snapshot); confirm before claiming 323 tests.
- Code `7c74ed4050afa7f35c0007daf132c41515cbc8be`: direct offline searchable PDF A4 via ReportLab, verified original passport, revision/hash, all input/trace/source/results/comparison, conditional warning. System Cyrillic font; explicit error if no suitable font, unsupported characters escaped with code point; no font downloads. Pinned dependencies ReportLab/Pillow/charset-normalizer; QA pypdf. [46590506354](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46590506354) Linux/Windows source PASS, native in progress. [artifact 15458659022](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46590506354/artifacts/15458659022) SHA-256 `4902bf44284a998b6200a3b85b61809368a49f356f318da7581031aec16ace8d`, CRC OK, pytest 322/322, browser result includes offline searchable PDF + Cyrillic/sha. Real passport.pdf 59127 bytes, 4 pages, rendered all pages locally, readable, no clipping. PDF subject/hash `58e916dabc2051ef6bc013f7f1a21c80eea7b5b68ce0bd3247aef7a5fac5e563`; PDF is human-readable view, canonical JSON remains authoritative. Installed export still gated by native run.
- Next: check live [46591002580](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46591002580), [46590506354](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46590506354), [46590341467](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46590341467); resolve any failure, especially close/worker exit codes and installer export PDF+backup. Use only native SUCCESS accepted candidate; then actual clean offline Windows on real PC and Radeon 780M acceptance. Source browser software renderer and hosted native QA do not substitute for either. Continue remaining source nomograms/units, exact OEM data and rights, Pint/hash-locked Python wheelhouse/SBOM, Office GUI acceptance. G1 illustration not CAD/CFD; no P3 until P2 accepted. Main untouched.

---


## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Код `d7b8fda94ec8cd094a47327f56eaca0870eef104`. Рабочая ветка `feature/bl1-foundation-20261201`. Формулы и ревизии расчётных паспортов не изменены. 100 карточек: 89 conditional, 11 blocked; 49 разделов. P2 ещё не принят.

- [d7b8fda94ec8](https://github.com/shonentez-afk/TriboLab-3D/commit/d7b8fda94ec8cd094a47327f56eaca0870eef104): 8 новых supplemental source records (итого 19) без изменения исторического результата: [NSK E1103c Part A](https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf#page=116) A230–231 eq.11.1/11.2, figs.11.2/11.3 — официальный извлечённый текст, screenshot cache miss. Формулы, mean life, r≤1, lower clamps 0.25/70°C, upper T 110/130°C и load≈0.1Cr подтверждены; KP manual, конкретные значения Nmax, исполнение, grease, график остаются ручными. [NKE archive text mirror](https://de.scribd.com/document/449655404/NKE-Hauptkatalog-General-Catalogue-pdf) pp.152–153, eq.9.3/9.4 tables 9.5/9.6: 222/223, 50–60%, /15°C, grams weekly/monthly/yearly, оригинал производителя/изображения/редакция недоступны; mirror_text_only, не повышение review. 11 blocked сохранены. Добавлен полный browser calendar test PLAN-WORK: 600 h, 16 h/day, 2 supports, 12 g, 150 days; interval 4×2=8 operations, 96 g; PPR 14d -> spacing 28d, 5×2=10 ops,120g; export/reimport. [46589146347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589146347) в процессе; проверять результаты, не объявлять PASS до завершения.

Не изменены 100 карточек, исторические расчёты и 11 блокировок. Source evidence хранится отдельно от result SHA.

---

## Контроль P2-C
`tests/test_method_evidence.py`: по одному явному контролю на каждую из 100 карточек; 11 blocked_source сохраняются. `scripts/audit_method_evidence.py` создаёт полный CSV/JSON со всеми field specs, unit/basis, source locator/review, requirements/limitations, expected + actual, passport SHA. [Контракт](METHOD_EVIDENCE_RU.md); [CI 46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322). Не считать черновую ссылку подтверждённой редакцией. Недостающие номограммы/коэффициенты не подставлять. Сценарии sensitivity допускаются только для 7 explicit direct methods; calendar только PLAN-WORK. Старые паспорта сохраняют свои rules.

---


## Текущее уточнение dev4
100 карточек, 89 conditional-capable / 11 blocked_source, [полная матрица](HANDBOOK_COVERAGE_RU.md); scene binding G1 и context guards для new report revision. Не повышать source-review автоматически; 202 local tests, CI https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791.

Основа: пособие «Расчёт количества и периодичности смазки подшипников качения», ред.1.0, 51 стр.; концепция TriboLab 3D, 29 стр. Реализован P2 dev2 (см. актуальный блок ниже); ни один метод не аттестован. Перед кодированием сверить первоисточник, редакцию, формулу, единицы, пределы и права на данные. Не использовать текст пособия как замену первоисточнику.

| ID family | Метод | Выход | Реализация |
|---|---|---|---|
| Q-SKF-VOL | свободный объём по массе/геометрии | см³ | аналитика, допущения плотности |
| Q-FILL | первичная заправка SKF/NSK/SNR/NACHI/JTEKT/Timken/FAG | г/см³ | доли по типу и скорости, таблицы |
| Q-HOUSING | SNL/SNV/SNCD/SAF и уплотнения | г | точная комплектация и OEM |
| Q-NACHI-INIT | d^2.5/900, /350 | г | условия NACHI, rho reference |
| Q-SNR-INIT | 0.005DB, спец. +20% | г/см³ | разрешённый отвод, сверить трактовку |
| Q-SKF-SIDE/RING | 0.005DB / 0.002DB | г | разные пути, B/T/H |
| Q-SKF-SEALED-SRB | 0.0015DB | г | обслуживаемые сферические |
| Q-FAG/NKE/NSK-SAF | kDB | г | категории интервала, особые условия |
| Q-NACHI-RELUB | 0.005DB | г | B внутреннего кольца |
| Q-KLUBER/STLE | kDB | см³ | масса через rho |
| Q-RENEW | полная замена, вытеснение, простой, GL1 | г/см³ | не суммировать полную заправку со старой |
| Q-AUTO | q=G/t, SKF continuous, FAG/Klüber/GfT, ABB | г/ч, см³/ч | специальные нормы только по источнику |
| T-SKF | ndm,bf,C/P, графики и поправки | ч | оригинальная номограмма, t корпуса отдельно |
| T-STLE | 14e6/(n√d)-4d и F | ч | PLV, корпус, тип и категории |
| T-NKE | a*1e6/(n√d)-bd | ресурс/интервал | серия, начальная доля, поправки |
| T-SCHAEFFLER | t0*KT*KP*KR*KU*KS | ресурс/интервал | C0/P, kf, диаграммы |
| T-SNR | Fb*Te*Ta*Tt и cDB | ч, г | обе номограммы, версия |
| T-NTN | fL*fC*nlim, r, график | ч | температурная поправка |
| T-NSK | t0*KT*KP, Self-Lube | ч | отдельные группы подшипников |
| T-JTEKT/NACHI | каталожные графики | ч | тип, скорость, температура |
| T-GFT/KLUBER | F10 и коэффициенты | ч | данные конкретной смазки |
| L-SKF-GPF | ресурс закрытого изделия | ч | GPF не NLGI |
| L-NSK | стандартная и широкотемпературная | ч | log10, пределы, r |
| L-NACHI/JTEKT | ресурс закрытого шарикового | ч | исходные границы |
| Q/T-PRECISION | SKF прецизионные, переменный режим | г/ч | отдельный контекст |
| OEM-REITZ/ABB/TIMKEN | каталог и точная модель | г, ч | таблицы и официальные калькуляторы; закрытый алгоритм не имитировать |
| PLAN | график, картридж, годовой расход, ход шприца | г, ч, дни | аналитика, округление отдельно |
| CONTACT | ISO 281/76, Hertz, EHL | ресурс/давление/плёнка | независимые модули, не интервал смазки |
| OIL/GEAR/JOURNAL/SEAL | расширение | различные | отдельные научные модели и этапы |

## Паспорт каждого метода
ID, semver, статус draft/reviewed/verified/deprecated; источник/редакция/страница/таблица/рисунок/URL/лицензия; операция; типы/суффиксы; поля и единицы; формула/таблица; область допустимости и неизвестные условия; коэффициенты с пояснениями; шаги trace; ожидаемый выход и статистический смысл; golden tests и tolerance; reviewer; изменения.
Номограмма: хранить калибровочные точки, тип осей (log/linear), digitized points, исходный hash, допустимую интерполяцию, диапазон и оценку ошибки. Двойная независимая оцифровка. Запрет экстраполяции. Если кривая недоступна/не разрешена к распространению — ручной вход с provenance либо blocked_source.

## Контракт публикации
result_kind, subject_zone, operation, feed_path, source_revision, domain predicates, clamp/extrapolation mode, statistic, numeric_tolerance, published_rounding, input_field_provenance; неизвестные входы не подменять. Для каждого метода независимый fixture, source card, тесты диапазонов и единиц. Раздельно число и допуск метода. SKF/NACHI совпадение арифметики не доказывает одинаковую область. Необслуживаемые изделия: дозу блокировать, grease life отдельно. Нормы OEM приоритет, противоречия требуют согласования. Пользовательские методы только декларативные, не произвольный Python/JS. Пенетрация не добавляется в формулы без подтверждённого источника.

## Состояние P2 dev1
Исполняемый реестр: engine/tribolab/multicalc.py. 45 карточек, 23 вычислимых с conditional output, 22 blocked_source. 4 analytical, 12 methodology_draft, 4 manual_source, 3 text_reviewed. Карточка не означает независимую научную валидацию. Отчёт P2_REPORT_RU.md описывает источники и конфликты; blocked_source сохраняется в UI. Текст STLE Fig.5 расходится с объёмной трактовкой методички — Q-STLE-W/M/Y не исполняются. NACHI, NKE, NSK, SKF require exact primary-source review. Не усреднять несовместимые feed paths / result kind; подтверждение применимости пользователем не переводит draft в approved.

## Реестр dev2 — новые проверяемые операции
| ID | Результат | Источник и ограничение |
|---|---|---|
| Q-NACHI-INIT | g | eq.8.18–8.19, Tech.pdf p.258; 0.9 reference density, radial subset |
| Q-NACHI-RELUB | g | eq.8.20, actual inner ring width, не автоматически B/T/H |
| Q-NTN-VOL | cm³ | 2203E A-114 eq.11.1/table11.4, W kg, K exact source row |
| Q-NTN-INIT | g | тот же свободный объём, 30–40%, rho known, housing separately |
| T-NTN-MANUAL | h | A-118/119 fig11.2, n0=fL*fC*nlim, manual t0, >80°C (2/3) per 10°C; ULTAGE excluded |
| Q-SKF-PRECISION-MANUAL | cm³ | SKF super-precision web, K and Gref exact manual reading |
Итого 49 cards, 29 вычислимых условно, 20 blocked_source (автоматический T-NTN всё ещё blocked). page_reviewed значит проверена страница, не валидация. NACHI screenshot cache miss, текст сверён; L-NACHI остаётся blocked. Legacy 45 cards/dev1 сохранены для старого паспорта, текущий revision p2-0.2.0-dev2. Все выводы conditional, не утверждённые нормы.

## MethodSceneBinding для P2 (план)
Каждый метод получает явные требуемую конструкцию/зону, route_kind, required_features, template ID/revision. Не смешивать side/ring/isolated seal. Q-HOUSING-SIDE/RING требуют отдельно V_b/V_h и совместимый путь. Пресс-маслёнка, пробка, канал и отвод имеют status/provenance; неизвестные не подменять условным G1. Не выдумывать нормы для уплотнений. Legacy replay сохраняется. См. [HOUSING_VISUALIZATION_RU](HOUSING_VISUALIZATION_RU.md).
