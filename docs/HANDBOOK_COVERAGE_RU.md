# Матрица покрытия методички — P2-A dev3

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


## Уточнение приёмки 01.12.2026
Код `fdbbfbf2895436c1c306623f2a908e350a20e06c`, [Actions 46598487095](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598487095): обе source ОС SUCCESS. Скачан [Ubuntu QA artifact 15462099229](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598487095/artifacts/15462099229), SHA-256 `9cd044048c6e1cce725ae8632468d058191b628dad9b3fd27656ccda59c64140`, CRC OK. pytest.xml 375/375, 0 errors/failures/skips; browser result 28 checks PASS incl exact OEM reference and unconfirmed draft, screenshot 16-oem-reference.png visually inspected. Source evidence read-only, volumes/routes/actual association not inferred. [46598299921](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46598299921) both source jobs SUCCESS. Both native builds still in progress at snapshot; exact installed NSIS host-byte comparison pending. Current accepted installer remains 46595612734/15462485527.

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


## Уточнение по последнему CI 01.12.2026
[Actions 46597198872](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46597198872), код `ab8cc7320e2fe474b0139b66ad4170ea4f4d936f`: Ubuntu full source SUCCESS, Windows Pint PASS и P2 browser PASS (BL1 ещё выполнялся), native notice collection and NSIS plugin preparation passed, native full installation pending. Реально скачан [Ubuntu artifact 15462086703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46597198872/artifacts/15462086703), SHA-256 `c1c1cbba91625915dc06c1261c2e4f86696ddef4f7a977b14b969c8624e5b2ab`, CRC OK. pytest.xml: 349/349, failures/errors/skipped=0. unit-audit/3: 100 cards, 216 numeric fields, 89 active scalar outputs (82 formula/7 manual transfer), 11 expected blocks, 27 independently checked supplemental fields, 180 conversions. 27 include 2 booleans for stroke tolerance. Test of header-only size guard and exact allowed limit passed. [46596981781](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46596981781) both source SUCCESS, native NSIS building. Candidate with new notices/inventory not yet accepted. Current accepted candidate remains 46595612734 / 15462485527; physical tests OPEN.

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


## Уточнение CI в конце прохода 01.12.2026
- [46589146347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589146347) code d7b8fda: обе source jobs SUCCESS. Ubuntu 316 passed; скачан [artifact 15457982848](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589146347/artifacts/15457982848), SHA-256 `f1f60bf0bc8976b7bcc3874a60e7945296657a4b8084606e5f21fe8a8fdf258d`, CRC OK. Проверены реальные calendar.json (PPR 28 дней, 5 событий/опору, 10 операций, 120 г на 150 дней), browser result calendar interval/PPR + reimport SUCCESS, method-evidence.json 19 supplemental records. Native job pending.
- [46588775043](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46588775043): Rust compilation SUCCESS, EXE построен, но NSIS bundler FAIL при загрузке `nsis_tauri_utils-v0.6.1/nsis_tauri_utils.zip`: hash mismatch. Никакой tested installer не опубликован. Первопричина несовпадения байтов неизвестна. [Официальный релиз](https://github.com/tauri-apps/nsis-tauri-utils/releases/tag/nsis_tauri_utils-v0.6.1) и [исходник bundler Tauri CLI 2.13.0](https://github.com/tauri-apps/tauri/blob/tauri-cli-v2.13.0/crates/tauri-bundler/src/bundle/windows/nsis/mod.rs) независимо совпадают: ZIP SHA256 `83AEDE92017AC290A7F2BD606B01950CAB2C0E88093D5F2DC9D2AE83BD94DB96`, три DLL SHA256 тоже совпадают. [215eb3da8e54](https://github.com/shonentez-afk/TriboLab-3D/commit/215eb3da8e548874d43ba94bd05d201d04fe89c9) добавляет строго ограниченный hosted CI prefetch official ZIP с проверкой pinned SHA256 и всех трёх DLL, максимум три попытки, только verified bytes попадают в штатный cache. Tauri повторно проверяет DLL. Нет выключения hash validation/замены версии/отключения E2E; при несовпадении gate FAIL. [46589580286](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589580286) запущен, проверить live. 46588904105 и 46589146347 native jobs ещё в работе на момент записи.
- Последний code SHA `215eb3da8e548874d43ba94bd05d201d04fe89c9`. P2 OPEN. Приоритет: подтвердить prefetch/NSIS + exact installed transport/UI lifecycle, получить accepted candidate только из native SUCCESS, далее отдельные clean offline и Radeon 780M. Не менять main, P3 не начинать.

---

## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Код `d7b8fda94ec8cd094a47327f56eaca0870eef104`. Рабочая ветка `feature/bl1-foundation-20261201`. Формулы и ревизии расчётных паспортов не изменены. 100 карточек: 89 conditional, 11 blocked; 49 разделов. P2 ещё не принят.

- [d7b8fda94ec8](https://github.com/shonentez-afk/TriboLab-3D/commit/d7b8fda94ec8cd094a47327f56eaca0870eef104): 8 новых supplemental source records (итого 19) без изменения исторического результата: [NSK E1103c Part A](https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf#page=116) A230–231 eq.11.1/11.2, figs.11.2/11.3 — официальный извлечённый текст, screenshot cache miss. Формулы, mean life, r≤1, lower clamps 0.25/70°C, upper T 110/130°C и load≈0.1Cr подтверждены; KP manual, конкретные значения Nmax, исполнение, grease, график остаются ручными. [NKE archive text mirror](https://de.scribd.com/document/449655404/NKE-Hauptkatalog-General-Catalogue-pdf) pp.152–153, eq.9.3/9.4 tables 9.5/9.6: 222/223, 50–60%, /15°C, grams weekly/monthly/yearly, оригинал производителя/изображения/редакция недоступны; mirror_text_only, не повышение review. 11 blocked сохранены. Добавлен полный browser calendar test PLAN-WORK: 600 h, 16 h/day, 2 supports, 12 g, 150 days; interval 4×2=8 operations, 96 g; PPR 14d -> spacing 28d, 5×2=10 ops,120g; export/reimport. [46589146347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589146347) в процессе; проверять результаты, не объявлять PASS до завершения.

Матрица 49 разделов/100 карточек без изменения формул. 89 численных + 11 expected block. 316 tests Ubuntu на 46588904105, source both PASS; новая source revision pending. Дополнительные оригиналы подтверждены на указанных уровнях, не считать full source acceptance.

---

## Актуальный срез 01.12.2026 — P2 follow-up (приоритет над историей ниже)

- **P2-A:** [46584118703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703): lock и обе source jobs SUCCESS. Из реально скачанного [artifact 15456123085](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703/artifacts/15456123085): SHA-256 `b9fd09cb53ee7592053703530cfabd86f1a8a71f25e3ab174668e7092cf92dff`, CRC OK, Ubuntu 309/309, evidence 100/100 (89 численных, 11 отказов), 98 карточек связаны с 49 разделами, CONTACT и OIL-GEAR-JOURNAL-SEAL вне методички. Это контроль реализации, НЕ подтверждение всех оригиналов.
- [bd2f6ed846f1](https://github.com/shonentez-afk/TriboLab-3D/commit/bd2f6ed846f1ecd31cd669d33effaba49855e7fa): устранён ложнозелёный Windows gate (46583830322: pytest 308 pass/1 fail, следующая команда маскировала exit code). Обязательные этапы раздельны, без continue-on-error. Добавлены 11 дополнительных записей проверки источников; FAG WL 81 115/4 EA, 2002, стр. 38 рис. 36, и текст STLE; не изменены формулы, паспорта, статусы блокировки. [46584504546](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584504546) обе source jobs SUCCESS; native ещё выполнялся на момент записи.
- [Schaeffler/FAG Rolling Bearing Lubrication WL 81 115/4 EA, редакция 2002](https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/publication/downloads_18/wl_81115_4_de_en.pdf): визуально титульный лист и стр. 38, рис. 36; m1, m3, интервал 0.5–0.7 tfq, renewal до 3× и limited replenishment. m2 печатное (0.5…20)·V [kg/h], V m³, текст и единицы требуют независимой сверки; не переносить коэффициент по догадке. Q-FAG-CONTINUOUS blocked_source.
- STLE: доступен текст исходной статьи, указаны grams/oz для дозы, оригинал Fig. 5 недоступен; cm³ методички конфликтует. Q-STLE-W/M/Y остаются blocked_source. Дополнительные записи `engine/tribolab/source_evidence.py` не означают полную проверку оригинала.

---

## Последний контроль P2-A/C — 01.12.2026

- [46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322): Ubuntu 308 passed, 1 failed. Все 100 независимых контрольных карточек прошли; ошибочная общая проверка требовала раздел методички даже для `CONTACT` и `OIL-GEAR-JOURNAL-SEAL`, хотя они вне 49 разделов (P4/P6). Исправлено [c4e70de25d33f](https://github.com/shonentez-afk/TriboLab-3D/commit/c4e70de25d33f452a4839b4a42fd8b7cb35456c2): 98 карточек обязаны иметь разделы 1–49, две исключённые обязаны оставаться blocked_source и future_research; в экспорт добавлено поле scope. Формулы, блокировки и исторические паспорта не изменены. Повторный [CI 46584118703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703) запущен, проверить завершение и evidence JSON/CSV.
- P2-C studies 065a9d758176: Ubuntu [46583676531](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583676531) SUCCESS, 208 pytest; Windows browser/native ещё проверяются. P2-D 8373e24a67b5: [46583409482](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482) обе source jobs SUCCESS, native installer в работе. Не объявлять P2 принятым до полного gate. Реальные offline и Radeon 780M не испытаны.


## P2-C контроль всех карточек (698c7d7f4b6c)
49 разделов / 100 карточек; матрица ниже сохранена. Добавлен отдельный регрессионный gate `tests/test_method_evidence.py` (89 численных контрольных примеров + 11 отказов, current Assembly), `scripts/audit_method_evidence.py` экспортирует 100 полных строк с source locator/review, field units, applicability, fixture input, expected/actual and SHA. CI [46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322), результат ещё подтвердить. Это арифметика, не независимая проверка всех оригиналов; статус источника не повышен. [Правила evidence](METHOD_EVIDENCE_RU.md). 4270227 source CI passed G1 A/B and responsive route; exact CAD/CFD remain out of P2. 065a9d7 adds separate studies for direct methods only and calendar on PLAN-WORK; manual chart methods not swept.

---


## Контроль P2-B dev4: актуальный срез CI и визуальной проверки (01.12.2026)

- Код: `202818acc550f4e58ad298e40933864f261f9de6`; [CI 46581548791](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791). Проверка lock, Windows source и Ubuntu 24.04 source завершены SUCCESS. Локально и в исходной CI-сборке: 202 pytest. Ubuntu: 19 P2 и 14 BL1 browser checks; wheel, schema, TypeScript/Vite — PASS. Архив Ubuntu проверен по SHA256 и CRC. Windows source также SUCCESS. [Ubuntu QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791/artifacts/15455142527), [Windows QA](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791/artifacts/15455795065). SHA256 Ubuntu: `8d7e3c25df46ec2346126e5f6952f8aed70eb4a0c2aa854dc1c396c090d1dea0`. Windows artifact digest: `2cb58dda65ec663563887e4edd08735f36d256d2631740be3de0ce68445f9e79` (из CI metadata, архив отдельно не проверялся).
- Реальные снимки из Ubuntu QA: `artifacts/p2-browser/07-housing-side.png`, `08-housing-ring.png`. Проверены визуально: разъёмный корпус, вал, штуцеры и отдельные зоны видны; боковая и центральная подача различаются. **Открытые замечания:** нижняя часть основания частично обрезана, тонкие каналы местами перекрываются деталями. В P2-C требуется автоматическое кадрирование по габаритам сборки, контрастная трассировка канала и проверка разных размеров окна. Это условная иллюстрация G1, не измеренная геометрия OEM и не расчёт течения.
- Native Tauri/WebView2 Windows x64 на момент записи IN_PROGRESS (Frontend and NSIS offline installer); готовность установщика и native E2E не подтверждены. Реальная офлайн-приёмка и Radeon 780M остаются открыты. Источники и области применения P2-A: 89/100 вычисляемых условно, 11 заблокированных; покрытие 49 разделов не означает научной валидации. Не переходить к P3: следующий крупный проход P2-C с закрытием остатка источников/визуальных замечаний P2-A/B, затем P2-D. 


## P2-B dev4 implementation status
Method-to-planned_scene mapping unchanged; all 100 cards now have a selectable illustration type in UI (research extensions show limitation). 6 generic housing types + bare/unknown, independent ports/zones/volumes and scene metadata. P2-A residual column remains valid, no upgrade to source-verified status. Actual rendered quality and end-to-end UI pending CI https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46581548791; detailed variants, actual catalogue dimensions and comparison scenes OPEN. 202 local tests. Historical matrix below remains the P2-A audit.


Источник: `Metodika_smazki_podshipnikov_illyustratsii.docx`, SHA-256 `466f4ddc74c9ed30ded7ace6c44a3437d1ad5805cb9390704cc369aa09557ff2`; сверены все 49 разделов и 31 ссылка. Исходный DOCX не публикуется. Версия реестра `p2-0.2.0-dev3`.

Связь раздела с карточкой не равна полной автоматизации/научной валидации. Статусы: conditional-capable = есть алгоритм/ручная операция при подтверждённых исходных данных; blocked_source = источник/область не подтверждены либо родительская карточка без собственного алгоритма. planned_scene — обязательство P2-B, не готовая 3D-модель.

| § | Название раздела | Карточки (исполняемые/все) | Сцена P2-B (план) | Остаток / условия |
|---:|---|---|---|---|
| 1 | Что именно мы рассчитываем | 5/5: `Q-FILL`; `Q-SKF-SIDE`; `Q-RENEW`; `PLAN-FEED-DAILY`; `L-NSK-GENERAL` | `operation_compare` | Раздельные операции, единицы и статистика; не объединять заправку и пополнение. |
| 2 | Конструкции и доступ к смазке | 5/5: `Q-SKF-SIDE`; `Q-SKF-RING`; `Q-SKF-SEALED-SRB`; `Q-NACHI-RELUB`; `Q-OEM-SEAL` | `bearing_routes` | P2-B: точная семантика доступа, W33/D1, корпуса и пресс-маслёнки; семейство CARB и подтипы упорных ещё не представлены отдельными типами. |
| 3 | Исходные данные и единицы | 4/4: `PLAN-EQUIVALENT-LOAD`; `Q-SKF-VOL`; `Q-FILL`; `PLAN-WORK` | `dimensions` | Размерности и исходные данные в карточках; полный Pint и единое хранение Fr/Fa/C/C0/температур — остаток P2. |
| 4 | Скорость, нагрузка и температура | 5/5: `PLAN-EQUIVALENT-LOAD`; `L-FATIGUE-BASE`; `T-SKF-CHECKED`; `T-STLE-CATEGORIES`; `T-SCHAEFFLER` | `dimensions_load` | P/C и C/P различаются; коэффициенты X/Y/e вручную по источнику; усталостный ресурс отдельно от ресурса смазки. |
| 5 | Свойства смазки и физический смысл коэффициентов | 3/3: `Q-FILL`; `Q-NACHI-INIT-CONVERT`; `T-STLE-CATEGORIES` | `material` | Каталог NLGI и actual/TDS penetration, вязкость, температура; полноценный подбор смазок/совместимость и реология позднее, неизвестное не подменять. |
| 6 | Порядок выбора методики | 4/4: `Q-OEM-RELUBE`; `T-OEM-RELUBE`; `Q-OEM-INITIAL`; `Q-OEM-SEAL` | `method_selection` | Приоритет конкретного OEM; подтверждение применимости, не ранжировать произвольно. |
| 7 | Свободный внутренний объём: SKF / FAG | 2/2: `Q-SKF-VOL`; `Q-NTN-VOL` | `bearing_volume` | Приближённый свободный объём, точная масса/конструкция; не использовать внешний габарит как свободный объём. |
| 8 | Первичная заправка: выбор доли заполнения | 13/13: `Q-FILL`; `Q-HOUSING-SIDE`; `Q-HOUSING-RING`; `Q-NSK-INIT`; `Q-SNR-FILL`; `Q-NACHI-FILL`; `Q-JTEKT-FILL`; `Q-JTEKT-FILL-LOW`; `Q-KOYO-INSERT-FACTORY`; `Q-SNV-FILL`; `Q-SNR-HOUSING-FILL`; `Q-TIMKEN-RESULT`; `Q-NTN-INIT` | `fill_compare` | Диапазоны из методички условны. Timken — исходные таблицы/закрытый калькулятор вручную; корпус отдельно. |
| 9 | Приближённые формулы первичной заправки | 4/4: `Q-NACHI-INIT`; `Q-NACHI-INIT-CONVERT`; `Q-SNR-INIT`; `Q-SNR-INIT-VOLUME` | `initial_fill` | NACHI SG=0.9; отдельная инженерная конверсия; SNR г/см³ не отождествлять, +20% только при подтверждённом отводе. |
| 10 | Корпус, уплотнения и общая заправка | 10/10: `Q-HOUSING-SIDE`; `Q-HOUSING-RING`; `Q-ASSEMBLY-FILL`; `Q-SNL-LOW`; `Q-SNV-FILL`; `Q-SNCD-FILL`; `Q-SNR-HOUSING-FILL`; `Q-SEAL-FILL`; `Q-OEM-INITIAL`; `Q-OEM-SEAL` | `housing_fill` | P2-B: разъёмный корпус, зоны Vb/Vh, крышки/уплотнения, закладка с обеих сторон; источник объёма отдельно от G1. |
| 11 | SKF: периодическое пополнение открытого подшипника | 2/2: `Q-SKF-SIDE`; `Q-SKF-RING` | `bearing_routes` | Две разные операции/пути, не универсальная меньшая доза. |
| 12 | SKF: уплотнённые и специальные опоры | 5/5: `Q-SKF-SEALED-SRB`; `Q-OEM-RELUBE`; `Q-OEM-SEAL`; `Q-SEAL-FILL`; `L-SKF-GPF` | `sealed_and_seal` | Норма обслуживаемого уплотнённого изделия; закрытое необслуживаемое не пополнять; отдельная точка уплотнения. |
| 13 | FAG, NKE и NSK SAF: количество зависит от интервала | 7/7: `Q-FAG`; `Q-FAG-LIMITED`; `Q-NKE-W`; `Q-NKE-M`; `Q-NKE-Y`; `Q-NSK-SAF`; `Q-NACHI-RELUB` | `calendar_replenishment` | Оригиналы FAG/NKE/NSK SAF и точные условия требуют проверки; ограниченная подача FAG вручную, NACHI ширина внутреннего кольца. |
| 14 | Klüber / GfT и STLE: объём, а не масса | 3/6: `Q-KLUBER`; `Q-STLE-W` [блок]; `Q-STLE-M` [блок]; `Q-STLE-Y` [блок]; `Q-KLUBER-PURGE-VOLUME`; `PLAN-VOLUME-RATE` | `dose_volume` | Klüber M1 текст оригинала сверен, рисунок недоступен. STLE три карточки blocked_source из-за конфликта единиц; не подменять Klüber. |
| 15 | Полная замена, вытеснение и простой | 8/8: `Q-RENEW`; `Q-RENEW-ASSEMBLY`; `Q-PURGE`; `Q-KLUBER-PURGE-VOLUME`; `Q-GL1`; `Q-FAG-STANDSTILL`; `Q-KLUBER-STANDSTILL`; `PLAN-SKF-RENEW` | `renewal_purge` | Разделять удаление, вытеснение, простой; отдельная пустая магистраль и подтверждённая технология. SKF 3–5 — повод рассмотреть обновление. |
| 16 | Автоматическая и непрерывная подача | 7/9: `PLAN-AUTO`; `PLAN-FEED-DAILY`; `PLAN-VOLUME-RATE`; `Q-SKF-CONTINUOUS`; `Q-KLUBER-CONTINUOUS`; `Q-SCHAEFFLER-HOT-FEED`; `Q-FAG-CONTINUOUS` [блок]; `Q-AUTO-OEM` [блок]; `Q-ABB-DAILY` | `automatic_feed` | FAG WL специальная непрерывная формула blocked_source; Q-AUTO-OEM родительский backlog, специальные ветви отдельно. Никакой физики давления/расхода в P2. |
| 17 | Интервал: физика, условия и ограничения | 3/3: `T-STLE-CATEGORIES`; `T-SKF-CHECKED`; `T-NKE-INITIAL` | `operating_limits` | Условия эксплуатации не унифицировать; температура корпуса и подшипника отдельно; подтверждать материал и пределы. |
| 18 | SKF: базовый интервал по номограмме | 2/2: `T-SKF`; `T-SKF-CHECKED` | `nomogram` | Ручное чтение t0 с оригинала; никаких имитаций кривой; логарифмическая шкала. |
| 19 | SKF: коэффициенты bᶠ и скоростные ограничения | 1/1: `T-SKF-CHECKED` | `bearing_construction` | Таблица b_f и пределы A из §19–20, draft; 17 строк, отсутствующие значения блокируются. CARB и специальные подтипы требуют отдельной карточки/проверки. |
| 20 | SKF: температурные и прочие поправки | 2/2: `T-SKF-CHECKED`; `T-SKF` | `orientation` | Вертикаль, холод, размер, сепаратор, наружное кольцо, full complement. Точное назначение поправок и нагрузку сверять. |
| 21 | Schaeffler: ресурс и интервал пополнения | 5/5: `T-SCHAEFFLER-LIFE`; `T-SCHAEFFLER`; `T-FAG-LEGACY`; `T-GFT-INTERVAL`; `T-KLUBER-F10Q-INTERVAL` | `nomogram` | C0/P, все KT KP KR KU KS вручную; исключённые режимы; старые 50–70% отдельны. |
| 22 | Schaeffler: коэффициент конструкции kf | 2/2: `T-SCHAEFFLER-LIFE`; `T-SCHAEFFLER` | `bearing_construction` | kf по точному типу/сноске из TPI176 вручную (все строки §22 требуют проверки, в т.ч. специальные ролики). Не b_f. |
| 23 | STLE: аналитическая формула интервала | 2/2: `T-STLE`; `T-STLE-CATEGORIES` | `bearing_construction` | FD и PLV, добавлены игольчатые/конические в полной карточке, упорные не рассчитывать без FD. |
| 24 | STLE: полный набор поправок | 1/1: `T-STLE-CATEGORIES` | `orientation_environment` | Пять категорий/измерений, температура корпуса, peak vibration; оригинальные рис.7–8 пока не подтверждены визуально. |
| 25 | NKE: расчёт по типу и серии | 5/5: `T-NKE-LIFE`; `T-NKE-INITIAL`; `Q-NKE-W`; `Q-NKE-M`; `Q-NKE-Y` | `bearing_construction` | a,b по типу/серии, 50–60% и температурная поправка; сверить оригинал и нагрузочную область. |
| 26 | SNR: взаимосвязь интервала и дозировки | 3/3: `T-SNR`; `Q-SNR`; `PLAN-SNR-PAIR` | `paired_nomograms` | Обе диаграммы и коэффициенты из одного сценария; опубликованный пример 276 ч/8.624 г; ручное чтение. |
| 27 | NTN: нагрузка и отношение скоростей | 1/2: `T-NTN-MANUAL`; `T-NTN` [блок] | `nomogram` | 2203E A-118/119; ручная кривая, температурная поправка. Автоматический T-NTN остаётся blocked_source. |
| 28 | NSK: расчёт интервала для открытых подшипников | 2/2: `T-NSK`; `T-NSK-SELF-LUBE` | `insert_housing` | KP по точной строке; не округлять нагрузку автоматически. Self-Lube только соответствующий обслуживаемый корпусный узел. |
| 29 | JTEKT и NACHI: графические методы | 3/4: `T-JTEKT-MANUAL`; `T-JTEKT` [блок]; `T-KOYO-INSERT`; `T-NACHI` | `insert_housing` | JTEKT и NACHI t0 с оригинальной диаграммы; автоматический T-JTEKT blocked_source. Не переносить KT SKF. |
| 30 | GfT и Klüber: ресурс конкретной смазки | 4/4: `T-GFT-KLUBER`; `T-GFT-INTERVAL`; `T-KLUBER-F10Q`; `T-KLUBER-F10Q-INTERVAL` | `material_nomogram` | Методичка упрощённая; полный Klüber F10q включает Kn KB F1…F6. Текст оригинала сверен, графики/коэффициенты вручную. |
| 31 | SKF для закрытых подшипников: GPF | 2/2: `L-SKF-GPF`; `L-SKF-GPF-L1` | `sealed_bearing` | Ресурс заводской смазки, GPF не NLGI; L1 отдельно от L10; ручная оригинальная диаграмма, не произвольное усреднение. |
| 32 | NSK: две формулы ресурса заводской смазки | 2/2: `L-NSK-GENERAL`; `L-NSK-WIDE` | `sealed_bearing` | Две отдельные формулы и верхние пределы; материал подтвердить. |
| 33 | NACHI и JTEKT: ресурс закрытого подшипника | 2/2: `L-NACHI`; `L-JTEKT` | `sealed_bearing` | NACHI верхние границы по паспорту, JTEKT A/p/T; точную область и статистику проверять. |
| 34 | Прецизионные подшипники и переменный режим | 4/5: `Q-SKF-PRECISION-MANUAL`; `T-SKF-PRECISION-MANUAL`; `T-DUTY`; `T-DUTY-4`; `Q-T-PRECISION` [блок] | `precision_bearing` | Vref, K, C1…C8 вручную. До четырёх режимов; общий родительский backlog Q-T-PRECISION, специальные подтипы и больше режимов — P2 остаток. |
| 35 | Корпусные узлы, двигатели и OEM оборудования | 9/10: `Q-TIMKEN-RESULT`; `Q-OEM-RELUBE`; `T-OEM-RELUBE`; `Q-OEM-INITIAL`; `Q-OEM-SEAL`; `Q-ABB-DAILY`; `OEM` [блок]; `Q-SNV-FILL`; `Q-SNCD-FILL`; `Q-NSK-SAF` | `machine_specific` | REITZ/ABB/Timken/SKF units, точное изделие/DE/NDE, отдельная первичная операция. Нет вымышленного закрытого алгоритма, OEM общий backlog. |
| 36 | Перевод расчётной нормы в рабочее задание | 5/5: `PLAN-WORK`; `PLAN-STROKE`; `PLAN-AUTO`; `PLAN-FEED-DAILY`; `PLAN-VOLUME-RATE` | `work_plan` | Моточасы, средний расход, окно ППР, калибровка. Реальный календарь/последняя операция/календарный предел требуют доработки; не округлять дозу автоматически. |
| 37 | Технический контроль и утверждение нормы | 2/2: `Q-OEM-RELUBE`; `T-OEM-RELUBE` | `approval` | Все результаты production_approved=false. Технический контроль/ответственный и реальный регламент, не автоматическое утверждение. |
| 38 | Паспорт инженерного расчёта (шаблон) | 1/1: `PLAN-WORK` | `passport` | Паспорт JSON/HTML, trace/source/revision; точный replay dev1/dev2, остаются assembly/port evidence и расширенный шаблон. |
| 39 | Справочник источников: каталоги SKF, FAG, NSK, NKE | 7/7: `Q-SKF-SIDE`; `Q-SKF-SEALED-SRB`; `Q-FAG`; `T-NSK`; `T-NKE-LIFE`; `T-SNR`; `T-STLE` | `source_index` | Источники [01]–[09] сохранены ссылками; оригинальные страницы и лицензии ещё не все подтверждены. |
| 40 | Справочник источников: NTN, NACHI, JTEKT, Klüber | 11/11: `T-NTN-MANUAL`; `Q-NACHI-INIT`; `T-JTEKT-MANUAL`; `T-KOYO-INSERT`; `Q-SNV-FILL`; `Q-TIMKEN-RESULT`; `Q-SNCD-FILL`; `Q-OEM-RELUBE`; `Q-NSK-SAF`; `Q-KLUBER`; `Q-GL1` | `source_index` | Источники [10]–[20], точная редакция/права, оригинальные кривые вручную. |
| 41 | Справочник источников: двигатели и специальные методы | 8/8: `T-OEM-RELUBE`; `L-SKF-GPF`; `Q-SKF-PRECISION-MANUAL`; `Q-SKF-CONTINUOUS`; `Q-ABB-DAILY`; `T-NSK-SELF-LUBE`; `Q-HOUSING-SIDE`; `Q-SNV-FILL` | `source_index` | Источники [21]–[31]. ICML55 — общий контекст, не заявление соответствия. |
| 42 | Сравнение доз на четырёх типоразмерах | 9/12: `Q-SKF-SIDE`; `Q-SKF-RING`; `Q-FAG`; `Q-NKE-W`; `Q-NKE-M`; `Q-NKE-Y`; `Q-NSK-SAF`; `Q-KLUBER`; `Q-NACHI-RELUB`; `Q-STLE-W` [блок]; `Q-STLE-M` [блок]; `Q-STLE-Y` [блок] | `dose_comparison` | Сравнение четырёх типоразмеров и единиц; математический пример не доказательство доступности точки. |
| 43 | Сравнение №1: шариковый 6206, 3600 об/мин | 9/9: `T-SKF-CHECKED`; `T-OEM-RELUBE`; `T-STLE-CATEGORIES`; `T-NKE-LIFE`; `T-NKE-INITIAL`; `T-NSK`; `T-SCHAEFFLER`; `Q-SKF-SIDE`; `Q-OEM-RELUBE` | `example_6206_a` | SKF electric machines 11800 ч/0.18 oz — ручной опубликованный пример, не универсальный график. |
| 44 | Сравнение №2: тот же 6206, но нагрузка NTN | 6/6: `T-NTN-MANUAL`; `T-SKF-CHECKED`; `T-STLE-CATEGORIES`; `T-NKE-LIFE`; `T-NSK`; `L-FATIGUE-BASE` | `example_6206_b` | NTN 5500 ч и 3666.7 при 90°C, отдельная нагрузка 21.6/2. |
| 45 | Сравнение №3: сферический 22212 EA, 1500 об/мин | 6/6: `PLAN-SNR-PAIR`; `T-STLE-CATEGORIES`; `T-NKE-INITIAL`; `T-SKF-CHECKED`; `Q-SKF-SIDE`; `Q-SKF-RING` | `example_22212` | 276 ч/8.624 г/≈250 г в год, SKF график и нагрузка отдельно. |
| 46 | Сравнение №4: цилиндрический NU 210 | 7/7: `T-STLE-CATEGORIES`; `T-NKE-INITIAL`; `T-SKF-CHECKED`; `T-NSK`; `T-SCHAEFFLER`; `Q-SKF-SIDE`; `Q-NACHI-RELUB` | `example_NU210` | Отдельные температуры 85/75, 2799.8 ч STLE; NKE, SKF и Schaeffler требуют своих параметров. |
| 47 | Сравнение №5: сферический 22220, 500 об/мин | 12/12: `T-STLE-CATEGORIES`; `T-NKE-LIFE`; `T-NKE-INITIAL`; `T-SKF-CHECKED`; `T-SCHAEFFLER`; `Q-SKF-SIDE`; `Q-SKF-RING`; `Q-SKF-VOL`; `Q-FAG`; `Q-KLUBER`; `Q-NACHI-INIT`; `PLAN-WORK` | `example_22220` | 2400/3300/1650–1980 ч, 41.4/16.56 г; свободный объём отдельно; окно ППР 56 дней. |
| 48 | Сравнение №6: ресурс закрытого шарикового 6206 | 5/5: `L-NSK-GENERAL`; `L-NSK-WIDE`; `L-NACHI`; `L-JTEKT`; `L-SKF-GPF` | `example_6206_sealed` | Разные статистики и смазки; no periodic relube, не заменять неизвестный GPF. |
| 49 | Выводы из сравнительных расчётов | 5/5: `Q-SKF-SIDE`; `Q-SKF-RING`; `T-NTN-MANUAL`; `T-OEM-RELUBE`; `L-JTEKT` | `comparison_policy` | Не усреднять несовместимые пути, единицы, нагрузки или ресурс. |

## Полный реестр P2-A: привязка каждого метода

| Карточка | Разделы | Проверка источника | Плановая сцена |
|---|---|---|---|
| `Q-SKF-SIDE` | 1, 2, 11, 39, 42, 43, 45, 46, 47, 49 | methodology_draft | `bearing_side` |
| `Q-SKF-RING` | 2, 11, 42, 45, 47, 49 | methodology_draft | `bearing_ring` |
| `Q-SKF-SEALED-SRB` | 2, 12, 39 | text_reviewed | `bearing_ring` |
| `Q-SKF-VOL` | 3, 7, 47 | text_reviewed | `bearing_dimensions` |
| `Q-FILL` | 1, 3, 5, 8 | analytical | `bearing_fill` |
| `Q-HOUSING-SIDE` | 8, 10, 41 | methodology_draft | `split_side` |
| `Q-HOUSING-RING` | 8, 10 | methodology_draft | `split_ring` |
| `Q-STLE-W` | 14, 42 | blocked_source | `bearing_calendar` |
| `Q-NKE-W` | 13, 25, 42 | methodology_draft | `bearing_calendar` |
| `Q-STLE-M` | 14, 42 | blocked_source | `bearing_calendar` |
| `Q-NKE-M` | 13, 25, 42 | methodology_draft | `bearing_calendar` |
| `Q-STLE-Y` | 14, 42 | blocked_source | `bearing_calendar` |
| `Q-NKE-Y` | 13, 25, 42 | methodology_draft | `bearing_calendar` |
| `T-NKE-LIFE` | 25, 39, 43, 44, 47 | methodology_draft | `bearing_interval` |
| `T-NKE-INITIAL` | 17, 25, 43, 45, 46, 47 | methodology_draft | `bearing_interval` |
| `T-STLE` | 23, 39 | methodology_draft | `bearing_orientation` |
| `T-SKF` | 18, 20 | manual_source | `bearing_orientation` |
| `T-SNR` | 26, 39 | manual_source | `bearing_interval` |
| `Q-SNR` | 26 | manual_source | `bearing_interval` |
| `L-NSK-GENERAL` | 1, 32, 48 | methodology_draft | `sealed_bearing` |
| `L-NSK-WIDE` | 32, 48 | methodology_draft | `sealed_bearing` |
| `L-JTEKT` | 33, 48, 49 | text_reviewed | `sealed_bearing` |
| `Q-RENEW` | 1, 15 | analytical | `renewal` |
| `PLAN-AUTO` | 16, 36 | analytical | `automatic_feed` |
| `T-DUTY` | 34 | analytical | `bearing_interval` |
| `T-JTEKT-MANUAL` | 29, 40 | manual_source | `bearing_interval` |
| `Q-NACHI-INIT` | 9, 40, 47 | text_reviewed | `bearing_fill` |
| `Q-NACHI-RELUB` | 2, 13, 42, 46 | text_reviewed | `bearing_dimensions` |
| `Q-SNR-INIT` | 9 | methodology_draft | `bearing_fill` |
| `Q-FAG` | 13, 39, 42, 47 | methodology_draft | `bearing_calendar` |
| `Q-NSK-SAF` | 13, 35, 40, 42 | methodology_draft | `split_fill` |
| `Q-KLUBER` | 14, 40, 42, 47 | text_reviewed | `bearing_calendar` |
| `Q-AUTO-OEM` | 16 | blocked_source | `automatic_feed` |
| `T-SCHAEFFLER` | 4, 21, 22, 43, 46, 47 | manual_source | `bearing_orientation` |
| `T-NTN` | 27 | blocked_source | `bearing_interval` |
| `T-NSK` | 28, 39, 43, 44, 46 | manual_source | `bearing_interval` |
| `T-JTEKT` | 29 | blocked_source | `bearing_interval` |
| `T-NACHI` | 29 | manual_source | `bearing_interval` |
| `T-GFT-KLUBER` | 30 | manual_source | `bearing_interval` |
| `L-SKF-GPF` | 12, 31, 41, 48 | manual_source | `sealed_bearing` |
| `L-NACHI` | 33, 48 | methodology_draft | `sealed_bearing` |
| `Q-T-PRECISION` | 34 | blocked_source | `precision_bearing` |
| `OEM` | 35 | blocked_source | `machine_specific` |
| `CONTACT` | P4+ | blocked_source | `future_research` |
| `OIL-GEAR-JOURNAL-SEAL` | P4+ | blocked_source | `future_research` |
| `Q-NTN-VOL` | 7 | page_reviewed | `bearing_dimensions` |
| `Q-NTN-INIT` | 8 | page_reviewed | `bearing_fill` |
| `T-NTN-MANUAL` | 27, 40, 44, 49 | manual_source | `bearing_interval` |
| `Q-SKF-PRECISION-MANUAL` | 34, 41 | manual_source | `precision_bearing` |
| `Q-NSK-INIT` | 8 | methodology_draft | `bearing_fill` |
| `Q-SNR-FILL` | 8 | methodology_draft | `bearing_fill` |
| `Q-NACHI-FILL` | 8 | methodology_draft | `bearing_fill` |
| `Q-JTEKT-FILL` | 8 | methodology_draft | `bearing_fill` |
| `Q-JTEKT-FILL-LOW` | 8 | methodology_draft | `bearing_fill` |
| `Q-KOYO-INSERT-FACTORY` | 8 | methodology_draft | `insert_housing` |
| `Q-ASSEMBLY-FILL` | 10 | analytical | `split_fill` |
| `Q-SNL-LOW` | 10 | methodology_draft | `split_fill` |
| `Q-SNV-FILL` | 8, 10, 35, 40, 41 | methodology_draft | `split_fill` |
| `Q-SNCD-FILL` | 10, 35, 40 | methodology_draft | `split_fill` |
| `Q-SNR-HOUSING-FILL` | 8, 10 | methodology_draft | `split_fill` |
| `Q-SEAL-FILL` | 10, 12 | analytical | `seal_zone` |
| `Q-SNR-INIT-VOLUME` | 9 | methodology_draft | `bearing_fill` |
| `Q-RENEW-ASSEMBLY` | 15 | analytical | `renewal` |
| `Q-PURGE` | 15 | methodology_draft | `purge_outlet` |
| `Q-GL1` | 15, 40 | methodology_draft | `bearing_fill` |
| `Q-FAG-STANDSTILL` | 15 | methodology_draft | `purge_outlet` |
| `Q-KLUBER-STANDSTILL` | 15 | methodology_draft | `purge_outlet` |
| `PLAN-FEED-DAILY` | 1, 16, 36 | analytical | `automatic_feed` |
| `Q-SKF-CONTINUOUS` | 16, 41 | methodology_draft | `automatic_feed` |
| `Q-KLUBER-CONTINUOUS` | 16 | text_reviewed | `automatic_feed` |
| `Q-SCHAEFFLER-HOT-FEED` | 16 | methodology_draft | `automatic_feed` |
| `Q-FAG-CONTINUOUS` | 16 | blocked_source | `automatic_feed` |
| `T-SCHAEFFLER-LIFE` | 21, 22 | manual_source | `bearing_orientation` |
| `T-FAG-LEGACY` | 21 | manual_source | `bearing_interval` |
| `T-NSK-SELF-LUBE` | 28, 41 | manual_source | `insert_housing` |
| `T-KOYO-INSERT` | 29, 40 | manual_source | `insert_housing` |
| `T-GFT-INTERVAL` | 21, 30 | manual_source | `bearing_interval` |
| `T-KLUBER-F10Q` | 30 | manual_source | `bearing_interval` |
| `L-SKF-GPF-L1` | 31 | methodology_draft | `sealed_bearing` |
| `T-SKF-PRECISION-MANUAL` | 34 | manual_source | `precision_bearing` |
| `Q-OEM-RELUBE` | 6, 12, 35, 37, 40, 43 | manual_source | `machine_specific` |
| `T-OEM-RELUBE` | 6, 35, 37, 41, 43, 49 | manual_source | `machine_specific` |
| `Q-OEM-INITIAL` | 6, 10, 35 | manual_source | `machine_specific` |
| `Q-OEM-SEAL` | 2, 6, 10, 12, 35 | manual_source | `seal_zone` |
| `Q-TIMKEN-RESULT` | 8, 35, 40 | manual_source | `machine_specific` |
| `Q-ABB-DAILY` | 16, 35, 41 | manual_source | `machine_specific` |
| `PLAN-WORK` | 3, 36, 38, 47 | analytical | `work_planning` |
| `PLAN-STROKE` | 36 | analytical | `work_planning` |
| `T-STLE-CATEGORIES` | 4, 5, 17, 23, 24, 43, 44, 45, 46, 47 | methodology_draft | `bearing_orientation` |
| `PLAN-VOLUME-RATE` | 14, 16, 36 | analytical | `automatic_feed` |
| `T-DUTY-4` | 34 | manual_source | `bearing_interval` |
| `PLAN-SNR-PAIR` | 26, 45 | manual_source | `bearing_interval` |
| `Q-NACHI-INIT-CONVERT` | 5, 9 | methodology_draft | `bearing_fill` |
| `PLAN-EQUIVALENT-LOAD` | 3, 4 | analytical | `dimensions_load` |
| `L-FATIGUE-BASE` | 4, 44 | analytical | `dimensions_load` |
| `T-SKF-CHECKED` | 4, 17, 18, 19, 20, 43, 44, 45, 46, 47 | manual_source | `bearing_orientation` |
| `T-KLUBER-F10Q-INTERVAL` | 21, 30 | manual_source | `bearing_interval` |
| `Q-FAG-LIMITED` | 13 | manual_source | `limited_without_escape` |
| `Q-KLUBER-PURGE-VOLUME` | 14, 15 | text_reviewed | `purge_outlet` |
| `PLAN-SKF-RENEW` | 15 | manual_source | `renewal` |

## Не закрытые карточки

- `Q-STLE-W`: В методичке результат записан в см³; текст TLT упоминает grams/ounces. Рисунок 5 недоступен для повторной проверки. Единицы и формулу подтвердить до включения.
- `Q-STLE-M`: В методичке результат записан в см³; текст TLT упоминает grams/ounces. Рисунок 5 недоступен для повторной проверки. Единицы и формулу подтвердить до включения.
- `Q-STLE-Y`: В методичке результат записан в см³; текст TLT упоминает grams/ounces. Рисунок 5 недоступен для повторной проверки. Единицы и формулу подтвердить до включения.
- `Q-AUTO-OEM`: Подтвердить специальные условия и коэффициенты
- `T-NTN`: Нужны графики и fL/fC
- `T-JTEKT`: Нужна проверенная номограмма
- `Q-T-PRECISION`: Нужны Vref/K и конкретный подшипник
- `OEM`: Требуется точная модель и OEM руководство
- `CONTACT`: Отдельный исследовательский проход P4
- `OIL-GEAR-JOURNAL-SEAL`: Проход P6
- `Q-FAG-CONTINUOUS`: Уточнить формулу и систему единиц оригинального WL; не переносить из Klüber.

## Контроль покрытия
- `tests/test_handbook_methods.py`: все новые активные карточки имеют положительный независимый fixture; проверены отрицательные случаи, §42 (4 типоразмера), §43–48 (6 примеров), replay dev2, все 49 разделов и все ID сцен. Старый dev1 CI fixture и остальные тесты сохранены.
- Проверяются численная арифметика, единицы и отсутствие ложной production approval, а не пригодность смазки к реальной машине.
- Автоматические графики не оцифрованы. Ссылки, source status и ручной ввод из оригинала в карточках. Для каждого метода зафиксирована будущая сцена; P2-B должен реализовать и испытать её.
- Для `Q-STLE-W/M/Y` конфликт единиц не разрешён. Статья STLE переадресуется на maintenance; точный рисунок не подтверждён. Не подменять формулу Klüber.
- `CONTACT` и `OIL-GEAR-JOURNAL-SEAL` — будущие исследования, не методы данной методички; простая базовая усталостная долговечность §4 реализована отдельно.

## Дополнение по источнику Klüber
Текст B013002002 (06.14) p.13–17: объём M1, M2, M3, полная F10q. [Брошюра](https://hvhindustrial.com/pdfs/Kluber-Lubrication-Rolling-Bearing-Brochure.pdf). [B010000502 Edition 12.20](https://www.klueber.com/ecoma/files/B_Rolling_Bearings_EN_1220.pdf?download=1) p.10–12 подтверждает полную формулу. Снимки страниц не загрузились: статус text_reviewed, не page_reviewed. Отдельная упрощённая карточка §30 требует подтверждения остальных факторов; полная F10q не выводится из NLGI.

## Ссылки из методички (не все независимо сверены)
- [01] https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/0901d196802809de_pdf_preview_medium.pdf
- [02] https://help.bdsbearing.com/hubfs/Knowledge%20Base/SKF/SKF%20Bearing%20Maintenance%20Handbook.pdf
- [03] https://santent.in/wp-content/uploads/2021/07/Schaeffler-lubrication.pdf
- [04] https://www.skf.com/binaries/pub12/Images/0901d196808a4ad1-Spherical-roller-bearings_18406-EN_tcm_12-480491.pdf
- [05] https://www.ahrinternational.com/PDF_catalogues/FAG/WL%2081115%20EA_ROLLING_BEARING_LUBRICATION.PDF
- [06] https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf
- [07] https://www.stalp.ru/userfiles/filebrowser/file/NKE_General_Directory.pdf
- [08] https://www.tuli.si/files/SNR_general_catalogue.pdf
- [09] https://www.stle.org/images/pdf/STLE_ORG/BOK/LS/Grease/Lubricant%20Application_Grease%20Volumes%20and%20Frequencies_tlt%20article_April09.pdf
- [10] https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf
- [11] https://nachi-tool.jp/bearing/pdf/Tech.pdf
- [12] https://www.jtekt.co.jp/products/bearing/en/support/bearing-knowledge/12-1000.html
- [13] https://www.jtekt.co.jp/products/bearing/en/support/catalog-download/uploads/catbs006en.pdf
- [14] https://www.schaeffler.de/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/catalogue_1/downloads_6/gk1_de_en.pdf
- [15] https://engineering.timken.com/engineering-tools/
- [16] https://www.ntn-snr.com/sites/default/files/2020-09/DOC.I_SNCD_CAT1_GBa-09012020.pdf
- [17] https://www.skf.com/au/products/mounted-bearings/roller-bearing-units/flanged-units/lubrication
- [18] https://rodac.cl/wp-content/uploads/2022/03/TPI-RODAC-NSK-EN-Soportes-de-rodamientos-SAF.pdf
- [19] https://hvhindustrial.com/pdfs/Kluber-Lubrication-Rolling-Bearing-Brochure.pdf
- [20] https://nomo.com/files/FAG%20Large%20Size%20Bearings.pdf
- [21] https://cdn.skfmediahub.skf.com/api/public/0901d19680056c36/pdf_preview_medium/140-430_Bearing_EM_Handbook_Nov_2020_pdf_preview_medium.pdf
- [22] https://www.skf.com/ro/products/rolling-bearings/principles-of-rolling-bearing-selection/bearing-selection-process/lubrication/grease-life-and-relubrication
- [23] https://www.skf.com/id/products/super-precision-bearings/principles/bearing-selection-process/lubrication/suitable-grease
- [24] https://tratco.com/wp-content/uploads/2015/01/SKFSphericalRollerBearingCatalog.pdf
- [25] https://library.e.abb.com/public/86dc32be9e2e4f99a8afd1a97dec5bc4/3GZF500730-85%20RevH_EN%2006-2022_lowres.pdf
- [26] https://bearingprk.ru/upload/catalogs/nsk/EU_EN_Self_Lube_Bearings_SLB_Product-Brochure_low-res.pdf
- [27] https://www.manualslib.com/manual/1485530/Reitz-Design-Kxe.html
- [28] https://www.icmlonline.com/icml55.aspx
- [29] https://www.skf.com/binaries/pub12/Images/0901d196803969af-13186_1-EN-SKF-bearing-housings-and-roller-bearing-units_tcm_12-315185.pdf
- [30] https://www.lager-techniek.eu/catalogi/SKF-SNL-Plummer-Block-Housings.pdf
- [31] https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_175_de_en.pdf
