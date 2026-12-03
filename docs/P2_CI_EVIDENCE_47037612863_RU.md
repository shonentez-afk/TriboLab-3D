# P2 — подтверждённая автоматизированная приёмка открытых одиночных подшипников, 03.12.2026

**CI PASS / P2 OPEN / P3 NOT STARTED.** Этот документ фиксирует именно уже собранный код, а не новый установщик.

## 03.12.2026 — актуальный P2 DGBB CI PASS / физическая приёмка OPEN

Проверенный бинарный код `96b4c92a29075a524994c5af248340d9b31c4ab6`, ветка `feature/p2-cad-intake-20261203`; [Actions 47037612863](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47037612863) 6/6 SUCCESS, Windows 1339 pytest, 62 проверки установленного WebView2, 116/116 original GLB parser PASS, 24 смены моделей/видов. [Точный Windows ZIP 15686824816](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47037612863/artifacts/15686824816) 327959627 bytes SHA-256 `2841efbc7d3136515f91dd9f72d7bac9645d3a19992fb2410e30915c309fde04`; EXE 327878461 bytes SHA-256 `5b10def27d3021550fb5d4f221d31f0fe24e51c8d20e50db042e5dfaf217f915`. [Native diagnostics 15688245104](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47037612863/artifacts/15688245104) 9749080 bytes SHA-256 `c24f1c004c6d39c4f01cce8c282482bea265feb6caed3d3e1086d0cb41081b72`. Оба архива скачаны, SHA-256 и CRC независимо сверены, EXE совпал с внутренней контрольной суммой и installed-files.json. 523/523 ожидаемых файлов, 0 mismatches/missing, startup/restart/WM_CLOSE/uninstall PASS. [Запись фактических доказательств](P2_CI_EVIDENCE_47037612863_RU.md); [актуальный физический протокол DGBB](P2_DGBB_PHYSICAL_20261203_RU.md). Старая история ниже не является текущим кандидатом. CI использовал SwiftShader; Radeon 780M/чистая offline VM/Office NOT_RUN. Новые 293 GLB UC/UK и SNL/SE ранее не интегрированы; по последнему указанию пользователя корпусную часть в DGBB-проходе не менять. Источники/права/подпись открыты. P2 OPEN, P3 NOT STARTED, main untouched. Документальный коммит не меняет бинарный код.

---


## Подтверждённые результаты

- Шесть jobs в desktop workflow 47037612863: STEP conversion fixtures, frontend dependency lock, offline CAD parser audit, Windows source/browser, Ubuntu source/browser, installed Tauri WebView2 — SUCCESS. Отдельный CAD intake workflow [47037613023](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47037613023) SUCCESS, не означает приёмку 293 корпусных GLB.
- Предыдущий native job 144012702354 (47036078979) не дошёл до запуска EXE из-за WMI timeout. На новом коде `96b4c92a29075a524994c5af248340d9b31c4ab6` новый native job [144017830764](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/47037612863/job/144017830764) завершился SUCCESS. Реальные Win32 inventory tests включены в 1339/1339 pytest (0 failures/errors/skips). Не увеличены тайм-ауты и не отключены критерии.
- Фактически скачаны оба ZIP: 15686824816, 15688245104; CRC OK, независимо пересчитаны три SHA-256 (ZIP, EXE, diagnostics ZIP), внутренний .sha256 и installed-files.json совпадают. Внутренний EXE 327878461 bytes. Бинарная подпись setup/host/engine NotSigned; это кандидат для внутреннего теста, не публичный релиз и не юридическое разрешение.
- installed-files/2: verified=true, expected_count=523, installed_count=524 (единственный дополнительный файл uninstall.exe), missing/mismatches/extra_sidecar=0, 81 EXE/DLL/PYD, 67110212 bytes actual installed payload. Host expected/observed SHA256 3ce881d747e7fa6874958c26e550af73d9dab057a2cb118eb400242e90211a95; штатное exact NSIS marker comparison. Worker SHA256 71bf442fea05db77a93bdb732c8e386949132fc93e41fcb9c3a7d07ea9d0291a. 245 components / 433 notice files / 0 notice text gaps, legal_approval=false; separate MPL/source/legal review remains open.
- actual installed WebView2 version 157.0.4341.60, 62 scenario checks, 14 screens x 4 widths (56 layout checks). Native result.json: success, restart=true, graceful_exit=true, physical_offline_amd_test=false. Both first-launch and restart normal-exit.json: WM_CLOSE host=0/worker=0/no sidecar. Uninstall removed host and worker, retained user data policy. Native quick restart: own density 0.92 g/cm3, capacity 10 cm3, empty fraction restored, 30% -> 2.76 g, prior_result_restored=false. Legacy passport reopens unchanged, per result.json assertions. Actual installed E2E used matching WebDriver and WebView2 CDP, not external Chromium fallback.

## DGBB: сверка исходного архива и доказательства реального WebView2

Повторно локально проверен оригинальный ZIP TriboLab_6_до_6326_01_Каталог_GLB.zip: SHA256 09ad6ff18b0674ba7feb09061085b65d2024826093409a71b39b4061c99f9d49, CRC OK, original registry b626b6ac60603f1c9f0f10655aa12e4d9afbc8365af12ccd901d7be2be87f9fb, 116/116 исходных GLB SHA совпадают. Actual native log: application parser 116/116 PASS. Git tree: только 116 новых GLB (60:36; 62:39; 63:41), отдельный staged namespace 293 моделей отсутствует. Корпусные каталоги не интегрировались в данном проходе, существующий корпусной viewer сохранён. Диагностический JSON `artifacts/native-webview2/first-launch/open-dgbb-calculator.json` подтверждает шесть выбранных записей, оригинальные SHA ниже независимо сверены с архивом, 24 switches и семь negative cases. Восемь реальных скриншотов (шесть assembled, два branded cage) просмотрены контактным листом, отдельный Timken cage screenshot — полноразмерно; это визуальный осмотр скриншотов CI, не физический рендер.

| Запись | d/D/B, мм | SKF сбоку | SHA256 исходного GLB, совпал с загруженным |
|---|---|---|---|
| 6000 | 10/26/8 | 1,04 г | 09e770d8699bb8b5d604714fa81167637cd13536748ab957166600e2d4175837 |
| 6205 | 25/52/15 | 3,9 г | c7d0fb6bea03e378b9a1b612f837a1e0570f4426f2d640a117455252ee8cad7a |
| 62/22 | 22/50/14 | 3,5 г | 9f112fa93043c912c8d731dbb30cf68a115d1a46c8b3e128440ebc452b4b409e |
| 6326 | 130/280/58 | 81,2 г | 298ebaa536bbc0a5fc8ac41c2b36aeed55748f3982dd7cd5d47aa54939a329ea |
| Timken 6326MB | 130/280/58 | 81,2 г | 85562c004fde6bd4c36c74cd3d6a64e819cdc77779de00fcbe0b5fc82fe26fe4 |
| SKF 6326 M | 130/280/58 | 81,2 г | 2005ee7819cbf4710f2ce75a05ddc6547bbb5d83309a0f65b0b6f1ec390b43d2 |

Negative cases: wrong_dimensions, 6205-2RS, 6205-ZZ, wrong_brand, missing, corrupt, housing (no bare substitution). Calculation continues without valid model; no old built-in bare geometry; no inference of free volume. All three views and exact identity checked through actual native calculator. Same dose for all three 6326 is due to unchanged SKF 0.005×D×B arithmetic, not geometry substitution. Original source documents mark geometry as schematic/catalogue-dimensioned reconstruction, not OEM manufacturing geometry.

## Не выполнено

Actual render diagnostics `first-launch/render-diagnostics.json` recorded WebGL2 ANGLE Google SwiftShader, software_hint=true, context_lost=false, 525×318, 12.21 fps, p95=93.8 ms **for existing G1 side scene only**, not a DGBB benchmark and not a Radeon measurement. Physical offline AMD 780M, isolated clean Windows without runtime/Python, Excel visual acceptance NOT_RUN. Separate 293-model UC/UK and SNL/SE integration not completed; user instructed not to redesign it in the DGBB pass. Need user decision on further scope, not restart P2. Source verification, actual geometry provenance/rights, legal/source availability and signing remain separate open release gates. Use [physical checklist](P2_DGBB_PHYSICAL_20261203_RU.md) with exact installer; never count CI as physical PASS.
