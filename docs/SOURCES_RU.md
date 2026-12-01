# Источники и инструменты TriboLab 3D

## Актуальный срез 01.12.2026 (приоритет над историей ниже)
Код `d7b8fda94ec8cd094a47327f56eaca0870eef104`. Рабочая ветка `feature/bl1-foundation-20261201`. Формулы и ревизии расчётных паспортов не изменены. 100 карточек: 89 conditional, 11 blocked; 49 разделов. P2 ещё не принят.

- [d7b8fda94ec8](https://github.com/shonentez-afk/TriboLab-3D/commit/d7b8fda94ec8cd094a47327f56eaca0870eef104): 8 новых supplemental source records (итого 19) без изменения исторического результата: [NSK E1103c Part A](https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf#page=116) A230–231 eq.11.1/11.2, figs.11.2/11.3 — официальный извлечённый текст, screenshot cache miss. Формулы, mean life, r≤1, lower clamps 0.25/70°C, upper T 110/130°C и load≈0.1Cr подтверждены; KP manual, конкретные значения Nmax, исполнение, grease, график остаются ручными. [NKE archive text mirror](https://de.scribd.com/document/449655404/NKE-Hauptkatalog-General-Catalogue-pdf) pp.152–153, eq.9.3/9.4 tables 9.5/9.6: 222/223, 50–60%, /15°C, grams weekly/monthly/yearly, оригинал производителя/изображения/редакция недоступны; mirror_text_only, не повышение review. 11 blocked сохранены. Добавлен полный browser calendar test PLAN-WORK: 600 h, 16 h/day, 2 supports, 12 g, 150 days; interval 4×2=8 operations, 96 g; PPR 14d -> spacing 28d, 5×2=10 ops,120g; export/reimport. [46589146347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46589146347) в процессе; проверять результаты, не объявлять PASS до завершения.

---

## Актуальный срез 01.12.2026 — P2 follow-up (приоритет над историей ниже)

- [Schaeffler/FAG Rolling Bearing Lubrication WL 81 115/4 EA, редакция 2002](https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/publication/downloads_18/wl_81115_4_de_en.pdf): визуально титульный лист и стр. 38, рис. 36; m1, m3, интервал 0.5–0.7 tfq, renewal до 3× и limited replenishment. m2 печатное (0.5…20)·V [kg/h], V m³, текст и единицы требуют независимой сверки; не переносить коэффициент по догадке. Q-FAG-CONTINUOUS blocked_source.
- STLE: доступен текст исходной статьи, указаны grams/oz для дозы, оригинал Fig. 5 недоступен; cm³ методички конфликтует. Q-STLE-W/M/Y остаются blocked_source. Дополнительные записи `engine/tribolab/source_evidence.py` не означают полную проверку оригинала.

- **P2-A:** [46584118703](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703): lock и обе source jobs SUCCESS. Из реально скачанного [artifact 15456123085](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584118703/artifacts/15456123085): SHA-256 `b9fd09cb53ee7592053703530cfabd86f1a8a71f25e3ab174668e7092cf92dff`, CRC OK, Ubuntu 309/309, evidence 100/100 (89 численных, 11 отказов), 98 карточек связаны с 49 разделами, CONTACT и OIL-GEAR-JOURNAL-SEAL вне методички. Это контроль реализации, НЕ подтверждение всех оригиналов.
- [bd2f6ed846f1](https://github.com/shonentez-afk/TriboLab-3D/commit/bd2f6ed846f1ecd31cd669d33effaba49855e7fa): устранён ложнозелёный Windows gate (46583830322: pytest 308 pass/1 fail, следующая команда маскировала exit code). Обязательные этапы раздельны, без continue-on-error. Добавлены 11 дополнительных записей проверки источников; FAG WL 81 115/4 EA, 2002, стр. 38 рис. 36, и текст STLE; не изменены формулы, паспорта, статусы блокировки. [46584504546](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584504546) обе source jobs SUCCESS; native ещё выполнялся на момент записи.
- **P2-D:** [46583409482](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482) source обе ОС SUCCESS, native FAIL `SessionNotCreatedException: DevToolsActivePort file doesn't exist`; [artifact 15456287671](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482/artifacts/15456287671) скачан, SHA-256 `13d07d5afdcd2b6628ce13ac92f7618ed665804fb509cd233ea6dc9608c03473`, CRC OK. Из native-engine.json: установленный worker stdio, dev1/2/3 exact, SKF side/ring, каталог, кириллица SQLite и EOF PASS. Из webview-driver.json: WebView2 и подписанный matching driver 157.0.4341.60, SHA-256 driver `f56e074d3a994b37add6a197f5e6c3fc22de8b9443ad3d8858874b56ba7cc4a6`. native-uninstall.json PASS (удаление EXE и worker). UI и нормальное закрытие не приняты. Повтор 46584118703 также native FAIL. Логи показывают игнорирование переданных флагов CDP elevated runner; см. [Wry issue 1782](https://github.com/tauri-apps/wry/issues/1782), [WebView2 WebDriver attach](https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/webdriver). [e3d4a6c9835c](https://github.com/shonentez-afk/TriboLab-3D/commit/e3d4a6c9835c99fe7b0ffe52bb64b298b3fa192e): временный строго ограниченный HKLM policy для exact EXE только GitHub-hosted CI, loopback и проверка владельца процесса; restore в finally; Selenium attach и тот же полный Playwright сценарий в установленном WebView2, без внешнего браузера и без отладочного порта в релизном приложении. Добавлен реальный A/B bare vs split. [46584855488](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46584855488) Ubuntu source SUCCESS, Windows source и native выполнялись на момент записи. Новый [46585301902](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46585301902) повторяет полный gate с XLSX/импортом. Реальный clean-offline Windows и Radeon 780M НЕ испытаны; не считать CI доказательством аппаратной приёмки.

---

## P2-C/D implementation evidence
- [Microsoft official WebView2 WebDriver launch](https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/webdriver), [EdgeOptions](https://learn.microsoft.com/en-us/microsoft-edge/webdriver/capabilities-edge-options), [WebView2 runtime registry](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution), [Tauri webdriver CI](https://v2.tauri.app/develop/tests/webdriver/ci/). Read for replacement of failed CDP. Runtime/driver match first three version components; SHA256 and Microsoft Authenticode recorded in CI; test not yet verified by successful native run.
- Method source statuses unchanged. Evidence gate 698c7d7 records existing exact locator as recorded, original source edition verification status, units, guards and arithmetic controls for all 100; no automatic upgrade to reviewed/verified or dissemination of proprietary curves. See [METHOD_EVIDENCE](METHOD_EVIDENCE_RU.md).

---

Реестр кандидатов, 2026-12-01. Ссылки — точки входа, не разрешение на копирование. Код не исполнялся; версии закрепляются после spike. Для каждой библиотеки проверить LICENSE, зависимости, SPDX/SBOM, совместимость с Windows и распространением. Публичный репозиторий не хранит закрытые документы.

## A. Расчётные нормы и каталоги
| Источник | Что извлечь | Статус |
|---|---|---|
| [SKF Rolling bearings](https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/Rolling_bearings_-_17000_1_EN_pdf_preview_medium.pdf) 17000/1 EN B.4 | дозы, объёмы, bf, графики, ограничения | сверить оригинал и права |
| [SKF Product Select](https://www.skf.com/) / SimPro Quick / maintenance handbook / SNL / SRB / super-precision | CAD, точные исполнения, OEM-нормы, GPF, трение | интерфейс-референс, не копировать закрытый алгоритм |
| [Schaeffler TPI 176](https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf), FAG WL81 115, GK1, GL1, SNV | kf, ресурс, дозы, корпуса | сверка редакций |
| [NSK](https://www.nsk.com/am-en/tools-resources/knowledge-center/bearing-abcs/grease-lubrication/) E1103c, SAF, Self-Lube | нагрузка, ресурс, дозы | проверить графики |
| [NTN 2203E §11](https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf) | 6206 benchmark, fL/fC, T | контрольный пример |
| [SNR Industry General Catalogue](https://www.coroll.cz/files/002_katalogy_ntn-snr/hlavni-katalog-snr-general-catalogue-aj-.pdf) | 22212 EA, Fb,c,Te,Ta,Tt | архив, проверить редакцию |
| [NACHI technical](https://nachi-tool.jp/bearing/pdf/Tech.pdf) | количество, ресурс | сверка |
| [NKE General Catalogue](https://www.nke.at/) 2013/06 §9 | a,b, дозы | сверка оригинала |
| [JTEKT](https://www.jtekt.co.jp/products/bearing/en/support/bearing-knowledge/12-1000.html) | sealed life, nomograms, insert units | сверка |
| [Timken Engineering](https://www.timken.com/) | OEM таблицы и калькуляторы | не реконструировать закрытые формулы |
| [STLE TLT 2009](https://www.stle.org/files/TLTArchives/2009/04_April/Best_Practices.aspx) | PLV, F, дозы | исходная публикация |
| [Klüber Rolling Bearings](https://www.klueber.com/) / GfT | объёмные дозы, F10 | проверить данные конкретной смазки |
| [ABB](https://new.abb.com/motors-generators), [REITZ](https://www.reitzgroup.com/) | моторы DE/NDE, вентиляторы и блоки | точная модель/руководство |
| [MyBearings](https://mybearings.world/data/standard-sizes/) | стартовые габариты CSV/JSON; заявлено CC BY 4.0 | проверить лицензию/версию |
| [TraceParts](https://www.traceparts.com/), [3Dfindit](https://www.3dfindit.com/) | CAD производителей | только разрешённый импорт; не публичное зеркалирование |
| SKF, NSK, NTN-SNR, Schaeffler medias, Timken, JTEKT, NKE | exact designation, d/D/B/T/H, mass, C/C0, speed, suffix | поля с provenance |
| SKF/Mobil/Shell/Fuchs/Klüber/Castrol/TotalEnergies/Chevron/Petronas TDS/PDS | rho, nu40/100, NLGI, thickener, T limits, test methods | нет автоматического вывода rheology из NLGI |

Методика проекта, стр. 41–43 — дополнительный индекс оригинальных источников. Страницы и коэффициенты сверяются до кодирования. При отсутствии права на цифровую кривую — ручное считывание с источником либо blocked_source.

## B. Научные публикации и стандарты (кандидаты для study cards)
- [Ishaq Khan, Maccioni, Concli, WES 2026](https://doi.org/10.5194/wes-11-3427-2026): grease VoF, tilted double-row tapered bearing, ~12.5 млн ячеек; 21/35/45% заполнения; исследовательский benchmark. Проверить supplements/data availability, точные геометрии, входы, лицензии и ограничения до заявления о воспроизведении.
- [SKF Evolution](https://evolution.skf.com/): Grease lubrication mechanisms in rolling bearing systems; Lugt, фазы churning/channeling/bleeding, starved contacts. Книга Piet M. Lugt, Grease Lubrication in Rolling Bearings — справочная литература, не копировать.
- [NASA NTRS](https://ntrs.nasa.gov/): Hamrock–Dowson EHL elliptical contacts, minimum/central film thickness; искать открытые оригинальные отчёты, коэффициенты и диапазоны.
- Hertz elastic contact, Reynolds lubrication equation, Dowson–Higginson, Hamrock–Dowson: точечный/линейный контакт, fully flooded vs starved; не смешивать макро CFD и микронный EHL.
- ASTM D341 (вязкость-температура базового масла), D445 (кинематическая вязкость), D217 (пенетрация), D2265 (каплепадение), D1831 (механическая стабильность), D1742/D6184 (маслоотделение), D1264 (водостойкость), D3336 (ресурс смазки в шариковом подшипнике), D1478 (низкотемпературный момент); DIN 51825, DIN 51821 FE9, ISO 6743-9. Проверить актуальные редакции на [ASTM](https://www.astm.org/), [ISO](https://www.iso.org/), [DIN](https://www.din.de/). Не заявлять соответствие.
- ISO 15/355/104 (габариты семейств), ISO 281/76 (усталостный/статический расчёт отдельно от grease life), ISO 15243 (повреждения), ISO 5753-1 (зазор). Проверить лицензии и редакции.
- Для редукторов: ISO 6336, ISO/TR 14179, AGMA, исследования Franco Concli по churning losses и gear lubrication; искать в [OpenAlex](https://openalex.org/), [Crossref](https://www.crossref.org/), [Zenodo](https://zenodo.org/), [TU repositories](https://www.base-search.net/). Отдельно проверять доступ к данным, геометрии и опыту.
- Для подшипников скольжения: Reynolds equation, Sommerfeld number, cavitation mass-conserving Elrod-Adams, THD/TEHD; отдельные модели и эталонные задачи.
- Для уплотнений и каналов: flow pressure drop, yield stress, wall slip, thermal boundary conditions, actual pump/doser curves. SKF Lincoln, Bijur Delimon, DropsA, perma, Graco — руководства по конкретным системам, не универсальные пределы.
- Для верификации CFD: [NASA CFD V&V tutorial](https://www.grc.nasa.gov/www/wind/valid/tutorial/tutorial.html), ASME V&V 20 (редакцию проверить), GCI, analytical Couette/Poiseuille, dam break. Численный benchmark не заменяет экспериментальную валидацию смазки.

## C. GitHub и открытый софт
| Проект | Применение | Статус/лицензия |
|---|---|---|
| [moritzploss/tribology](https://github.com/moritzploss/tribology) | Hertz/EHL, rheology, учебная трибология; аудит функций и тестов | метаданные MIT, обновления 2022; кандидат |
| [Project Chrono](https://github.com/projectchrono/chrono) | multibody/contact, dynamics | метаданные BSD-3-Clause |
| [ROSS](https://ross.readthedocs.io/) | ротодинамика, опоры и валы | кандидат, не проверены лицензия/код |
| [Bearing Visual Lab](https://github.com/alsoreal-maker/bearing-visual-lab) | разрезы, движение, учебный UX | повторно проверить доступность/лицензию |
| [Uni-rolling-bearing](https://github.com/Chance-Konstruktion/Uni-rolling-bearing) | генерация bearing CAD | GPL-3.0 по концепции; повторная проверка |
| [CadQuery](https://github.com/CadQuery/cadquery) / [OCCT](https://dev.opencascade.org/) | BRep, STEP, Boolean cavities | метаданные CadQuery не определили SPDX; читать LICENSE |
| [FreeCAD](https://github.com/FreeCAD/FreeCAD), [build123d](https://build123d.readthedocs.io/) | альтернативный CAD | кандидат, проверить точный repo/license |
| [Manifold](https://github.com/elalish/manifold) | robust mesh booleans | Apache-2.0 metadata |
| [Gmsh](https://gmsh.info/), [Trimesh](https://trimesh.org/), meshio | mesh, volume, watertight | лицензии и packaging проверить |
| [OpenFOAM](https://github.com/OpenFOAM/OpenFOAM-dev) | VoF, moving mesh, Herschel–Bulkley, thermal | определить конкретную ветвь Foundation/OpenCFD, версию и license |
| [RheoTool](https://github.com/fppimenta/rheoTool) | GNF/viscoelastic flows | GPL-3.0 metadata, совместимость версии |
| [DualSPHysics](https://github.com/DualSPHysics/DualSPHysics) | SPH solver | LGPL-2.1 metadata, CPU/GPU тест |
| [SPlisHSPlasH](https://github.com/InteractiveComputerGraphics/SPlisHSPlasH) | particle fluid/rigid interaction | MIT metadata, grease rheology не гарантирована |
| [Taichi](https://github.com/taichi-dev/taichi) | MPM/SPH prototypes CPU/Vulkan | Apache-2.0 metadata, тест AMD |
| [Basilisk](https://basilisk.fr/) | adaptive mesh, multiphase | кандидат, license review |
| [OpenModelica](https://github.com/OpenModelica/OpenModelica), [Elmer FEM](https://github.com/ElmerCSC/elmerfem), [FEniCSx](https://fenicsproject.org/) | thermal networks/FEM | кандидаты, license review |
| [Three.js](https://threejs.org/), [React Three Fiber](https://r3f.docs.pmnd.rs/) | WebGL2 scene | spike |
| [ParaView](https://www.paraview.org/), [PyVista](https://pyvista.org/), [vtk.js](https://kitware.github.io/vtk-js/) | postprocessing CFD | optional |
| [SciPy](https://scipy.org/), NumPy, Pint, lmfit, [SALib](https://github.com/SALib/SALib) | fit, units, numerical integration, sensitivity | SALib MIT metadata; others verify versions |
| [WebPlotDigitizer](https://automeris.io/), [Docling](https://github.com/docling-project/docling), pdfplumber | extraction/digitization assistance | verify license and exact values manually |
| [Tauri](https://tauri.app/), React, Vite, SQLite, ECharts, pytest, Hypothesis, Playwright | app stack and QA | pin dependencies |

## D. Data pipeline
Source card: URL, owner, revision/date, page/figure, hash, allowed use, extracted fields, units, confidence, reviewer, next verification. Import staged → extraction → normalization → conflict check → review → release; no automatic scraping or publication of restricted content. OpenAlex/Crossref/Zenodo are discovery sources, not blanket permission. Separate catalog values, measured curves, inferred values and synthetic training profiles. For material fit retain raw CSV, units, T, shear history, method, fit range, residuals; NLGI alone insufficient. Real internal geometry unavailable → G1 only.

## Дополнительные источники Work
[CFD_RESEARCH_RU (оригинал)](audit/2026-12-01/CFD_RESEARCH_RU.md) включает таблицы WES, историю рецензирования, связанные исследования, прямые DOI и коммиты. [EXPERT_AUDIT_RU](EXPERT_AUDIT_RU.md) — выводы общего аудита.
- [ContactMechanics](https://github.com/ContactEngineering/ContactMechanics), [Tamaas](https://tamaas.readthedocs.io/): шероховатые контакты; [CB-Geo MPM](https://github.com/cb-geo/mpm): Bingham, тест свободной поверхности/канала; [CoolProp](https://github.com/CoolProp/CoolProp): только поддерживаемые жидкости, не свойства произвольной смазки.
- [pymoo](https://github.com/anyoptimization/pymoo), [OpenMDAO](https://github.com/OpenMDAO/OpenMDAO): многокритериальная оптимизация, не MVP; [Palabos](https://gitlab.com/unigespc/palabos), [OpenLB](https://www.openlb.net/): LBM кандидаты; [asammdf](https://github.com/danielhrisca/asammdf), [PyModbus](https://github.com/pymodbus-dev/pymodbus): импорт измерений, позднее read-only стенд с разрешением.
- NASA IMS, Paderborn Bearing DataCenter: диагностические наборы, не валидация течения. Результаты экспертизы не равны испытаниям кода.
- [Mastrone/Concli grease gear CFD](https://doi.org/10.1016/j.jnnfm.2021.104652); [Benetti et al. rheometry](https://doi.org/10.11159/icmie25.167); [meshing](https://doi.org/10.3390/lubricants8040046); [TRB PIV/CFD](https://doi.org/10.1016/j.triboint.2023.108824); [Papanastasiou](https://doi.org/10.1122/1.549926); [Hysing](https://doi.org/10.1002/fld.1934). Проверять исходную редакцию, dataset availability, лицензию отдельно от статьи.
SourceEvidence: source_kind=publication/code/data, access_date, exact revision/commit, location, hash, permission_local_read/redistribute/derive, review_level=document/code/arithmetic/executed/validated. Не извлекать автоматически закрытые данные и не распространять CAD или чужие таблицы без оснований.

## Проверки P2 dev2 (2026-12-01)
- [NTN 2203E chapter 11](https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf): визуально просмотрены PDF pages 3 and 5 (печатные A-114/115 и A-118/119); eq.11.1 V=K W, table11.4, fill 30–40% bearing, housing 30–60% отдельно; fig11.2 published 6206 5500h. K and t0 manual; not digitized; ULTAGE excluded. 
- [NACHI technical catalogue](https://nachi-tool.jp/bearing/pdf/Tech.pdf) PDF pages 258/259 text; [B2100E-4](https://www.nachi-fujikoshi.co.jp/dcms_media/other/B2100E-4.pdf) search-extracted eq.8.18–21. Screenshot Tech.pdf cache miss; do not claim visual verification. Q initial d^2.5/900 or /350 and Q replenishment .005D B_inner, SG=.9. L-NACHI pending upper scope and source page.
- [SKF super-precision initial grease fill](https://www.skf.com/il/products/super-precision-bearings/principles/bearing-selection-process/lubrication/suitable-grease), manufacturer web text: G=K G_ref in cm³, exact reference and coefficient manual. 
- Individual material records (no copied catalogue image/table): [LGMT2 web](https://www.skf.com/gr/products/lubrication-management/lubricants/general-purpose-nlgi2), [LGEP2 PDS MP/P8 12045/4 EN Jan 2024 p.2](https://cdn.skfmediahub.skf.com/api/public/0901d196800628c9/pdf_preview_medium/0901d196800628c9_pdf_preview_medium.pdf) screenshot verified (nu100=18, other pages 16), [LGHP2 web](https://www.skf.com/group/products/lubrication-management/lubricants/high-performance-high-temperature?Information=true), [LGLT2 NO web](https://www.skf.com/no/products/lubrication-management/lubricants/low-temperature-extremely-high-speed) 17/3.8, [US LGLT2](https://www.skf.com/us/productinfo/productid-LGLT%202%2F1) 18/4.5. Exact source reference in record; conflicting editions not merged; actual penetration and density unknown. No distribution of proprietary catalog PDFs.

## Источники иллюстраций корпусов / точек подачи (P2)
SKF publication 6112/1 EN [p.6](https://www.skf.com/binaries/pub12/Images/0901d196801106cc-6112_1_EN_tcm_12-494474.pdf#page=6) — text verified, screenshot cache miss; [p.29 fig.4–7](https://www.skf.com/binaries/pub12/Images/0901d196801106cc-6112_1_EN_tcm_12-494474.pdf#page=29) — визуально проверено; conditional side/ring routing, offset inlet, plugs, seal/outlet options, adapter sleeve/end cover. [SKF designation system](https://www.skf.com/group/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/designation-system) — V/VU escape hole(s); [TK 48](https://www.skf.com/group/products/mounted-bearings/bearing-housings/housing_accessories/productid-TK%2048) — пример отдельной пресс-маслёнки уплотнения. Не универсальные схемы. Собственные иллюстративные mesh, никаких OEM CAD/PDF без права распространения. См. [HOUSING_VISUALIZATION_RU](HOUSING_VISUALIZATION_RU.md).
