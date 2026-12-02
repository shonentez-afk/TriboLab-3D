# P2 — замечания к UX-7 и новая приёмка (02.12.2026)

## H1-R1 — исправление маршрута приёмки

Actions 46808184048: lock PASS; Ubuntu/Windows source FAIL in final populated layout matrix at compatible-row expected 2, actual 0. Previous arithmetic and result viewport assertions reached/passed. Root cause: test's transition Home -> continue calculation intentionally restored the independent editable draft and closed the historical report. Use existing explicit “К открытому паспорту” when matrix intends to retain that passport. Add exact original SHA assertion for every comparison page; preserve compatible-row assertion and separate draft recovery regression. Main button accurately labels resuming editable draft when historical report is open. No change to calculation results, no weakened assertion. Repeat full CI before H2 branch integration.

## CI H1 — точка передачи 02.12.2026

Код `c1deda7452c7404fd743248942109a18c0a9f505`, [Actions 46808184048](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46808184048) — при фиксации: Frontend dependency lock verification: success; P2 source and renderer (ubuntu-24.04): in_progress; P2 source and renderer (windows-latest): in_progress; Tauri WebView2 Windows x64: in_progress. Полный PASS H1 ещё не подтверждён; проверять фактические job logs, quick-result screenshot и новую матрицу viewport, исправлять отказ без ослабления gate. Следующие проходы H2–H5 и 14 критериев подробно в [P2_HANDOFF_20261202_RU.md](P2_HANDOFF_20261202_RU.md). Четыре рабочие вкладки уже внесены, но полноценный focused single-method editor, явное независимое сравнение, точные OEM-комплекты, интегрированный STEP/GLB viewer и точный dependency contract ещё не завершены. Не считать P2 принятым. В H1 список недавних паспортов информационный, открытие через существующий архив; требуется дальнейшая UX-проверка удобства, сохранения scroll/filter и поиска.

Последняя зелёная база UX-7 `979745190bc7a399c681c700413e7117fe5252ab` / [46634403347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347) all 4 SUCCESS. Повторно проверен фактический native diagnostics ZIP 15481233828: 3906963 bytes, SHA-256 `45fc6cbf42f381783797282d15c5141bf69b1410103183ea879291f88d18d1e2`, CRC OK, first-launch result.json 40 checks success, layout matrix 48 checks success; 391 pytest in CI. [Installer UX-7 15481033888](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347/artifacts/15481033888) ZIP expected 317663383 bytes, API SHA `8e517fc07988ba16726509fa790a76b9c6b9db230a333b41cefa144fbd7493c3`; not independently inspected installer bytes in this pass. Do not mix builds. Offline VM/Radeon/Excel, scientific sources/OEM, redistribution and signing OPEN; no main merge and P3 NOT STARTED.


Источник требований — предоставленный пользователем `TriboLab3D_P2_UX_CAD_Handoff.zip`, SHA-256 `56e848bf784ab5d7e913d90887d01af0465a3761a98d2420fc6d2ad126fcabaa`. Начато с 00_НАЧАТЬ_ЗДЕСЬ.md; полностью прочитаны 01_ТЗ_инженерное_рабочее_место.md, 02_Реализация_и_приёмка.md, CAD/README_RU.md, REGISTER.md, MANIFEST.json, SHA256SUMS.txt. HEAD before changes `2137f59d968ed4982b24e2175f91311505e12072`, same as handoff. UX-7 code 979745190bc7a399c681c700413e7117fe5252ab / [Actions 46634403347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347) all 4 jobs SUCCESS. User acceptance NOT granted. Archive's independent Chromium measurement: result y=767 at 1366x768, y=1197 at 390x844, full report y=2358/4652. Not a new measurement in current pass.

## Pass H1 — workflow shell and immediate result (code pending CI)

One shared CalcInput/draft remains. Four tabs Узел | Смазка и режим | Методики | Сравнение (N), no duplicate work tabs in sidebar; stand and independent A/B via calculation/comparison, secondary pages remain accessible. Main start page continue/new, recent saved report list, tutorial separate, preserved named draft/checkpoint operations. Grease/rpm/T/flags moved without duplicated fields; source and density retained; grease search rows show documented temperature bounds if known. Compact shared context strip and common four purposes in methods, all six via selector. Existing batch editor and 100-method library kept pending focused-method pass. Quick result is the actual verified Report result, adjacent to action bar, automatically focused/scrolled after calculation. Selection only changes displayed row; no invented calculation, no changes to scientific methods. Tab navigation remembers scroll between work tabs within current session; operation/filter preserved. Existing report/export, 3D and archive actions preserved. Prior E2E adapted to real tabs, separate grease, positive viewport assertions for SKF 41.4/16.56 at 1366/390, 13 pages x 4 widths (52), old numerical/guard tests preserved. Complete new CI not yet verified.

## CAD intake (file evidence, NOT integrated application geometry)

Independent ZIP CRC, count, byte length and SHA-256: all 23/23 match MANIFEST; 13 STEP, 10 GLB; manifest declares 18 CC0-1.0, 5 CC-BY-4.0. Independent local OpenCascade: all 13 STEP parse, transfer roots, valid B-rep and matching solid counts/extents. Independent local trimesh glTF 2.0 parsing: all 10 GLB mesh counts and triangle counts match, self-contained files, extents in meters ×1000 correspond to manifest Blender XYZ with Y/Z exchanged. Examples UCP205 STEP 8 solids 140×38.8×75.35 mm; UCFL205 GLB 6 meshes 6672 triangles 138.9413×78.6×34.1 mm glTF axes; 6206 open GLB 4 meshes 7214 triangles 61.9638×61.9819×16 mm; NU210 STEP 1 solid 90×90×20 mm envelope only. No shaft orientation/fit/cavity/route/CFD validation. No exact SKF 22220 E or internal SNL/SNV geometry. Source metadata and rights declared by handoff, not independent legal clearance. Original binary assets not committed or redistributed this pass. Preserve original bytes, ID/SHA/source/license/class/units/orientation on later integration; no computed free volumes from envelope. STEP/GLB isolated reference preview required by STAND-01 is P2 preparation; exact CAD construction P3 remains NOT STARTED.

## Open acceptance matrix (exact IDs from handoff)

| ID | Status after H1 implementation | Required completion |
|---|---|---|
| UX-01 | Partial, new CI pending | Four-tab workflow; verify filter, focused method and scroll restore; recent project/passport UX |
| NODE-01 | OPEN | UCP205 ready unit preview + explicit apply, OEM confirmation separate from mesh |
| NODE-02 | OPEN | Actual OEM complete rows; bidirectional lookup; shaft vs bearing bore and adapter |
| NODE-03 | Existing partial guards | Show dependency impact; preserve grease/mode and archived report |
| GREASE-01 | Separate material screen added, CI pending | Manual material; no default density; g vs volume; change invalidation |
| METHOD-01 | OPEN | One compact method list + focused editor, engine-backed applicability and field links |
| METHOD-02 | OPEN | Symbols/units/trace and coefficient provenance, fixed/table/manual/derived, locale decimal |
| METHOD-03 | Existing numeric tests retained | NKE wrong 223 rejected, 222 conditional 3300 h; readable table selection; NKE table 9.4 still blocked |
| METHOD-04 | Existing numeric tests retained | SKF 41.4/16.56 after route confirmation |
| UX-02 | New adjacent result and viewport regression, CI pending | Verify focus, warning and result visible without manual scrolling |
| CMP-01 | OPEN | Separate explicit comparison checkboxes; no cross-operation merge |
| CMP-02 | OPEN | Retain selected IDs, distinguish stale results; audited meaningful input dependency fingerprints |
| STAND-01 | Intake checked only | Actual STEP/GLB reference preview, correct unit/orientation and license, separate A/B; no invented actual fill |
| DATA-01 | Prior UX-6/7 regression retained | Repeat exact passport/history/restart/exchange tests after refactor |

Next H2: one node search across saved units / verified OEM complete rows / bearings. Never construct confirmed kit by cross-row combination; source gaps = unknown. H3: focused method list/editor with source-backed conditions and formula/table pilot SKF/NKE/fill; then all 100 cards. H4: independent comparison flags/stale statuses and dependency contracts (no unsafe reuse), actual result-bound 3D/reference preview + immutable passport. H5: full source/native QA plus user acceptance; repeat physical, source/OEM, redistribution/signing gates. No main merge, no P3–P6 implementation or production/public approval before P2 acceptance.
