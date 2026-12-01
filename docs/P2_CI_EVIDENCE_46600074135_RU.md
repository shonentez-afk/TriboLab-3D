# P2 — подтверждённая CI-приёмка 46600074135 (01.12.2026)

Статус: **CI PASS / P2 OPEN / P3 NOT STARTED / public release BLOCKED**.
Ветка `feature/bl1-foundation-20261201`; код `ef8bcd384838685671ae1a1600da157db4b3e722`; HEAD при начале прохода `7fdecfd616193fedfbf29f13f3c893e3d2326a20`. Compare подтвердил один промежуточный commit только документации (16 файлов). Новый проход также docs-only; точный HEAD этого прохода определяется по Git, не путать с SHA протестированного кода. Main не изменять.

## Происхождение и проверка байтов
[Actions 46600074135](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135), attempt 1, completed/success, 01.12.2026 07:46:11 UTC. Все 4 jobs SUCCESS: frontend dependency lock (142478796756), native Tauri WebView2 Windows x64 (142478887087), source ubuntu-24.04 (142478887140), source windows-latest (142478887298). Предшествующий run 46599957477 также success, но не используется для хешей этого кандидата.

| Артефакт этого run | Bytes | SHA-256 ZIP | Независимая сверка |
|---|---:|---|---|
| [Native diagnostics 15463447910](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15463447910) | 1741848 | `edf5ed6f6d5877d24949749505da36aff0bfc14a2717d0829adc4fb2e6b6867c` | Скачан, SHA совпал с API и upload log, CRC OK |
| [Installer 15464221175](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15464221175) | 317632870 | `e8713910025b990ece09549a0ba1850c2391034e682d91e3e1c890caf65db3d2` | Скачан полностью, SHA совпал с API и upload log, CRC OK |
| [Ubuntu source 15464180139](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15464180139) | 3314653 | `9351019e80a1c40c01f83f90da24783103aa275e4db2580222d13ab16aa94d40` | Скачан, SHA/CRC OK |
| [Windows source 15463596285](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46600074135/artifacts/15463596285) | 2352655 | `2456429567073e77100ccd0a04b46d7715418cc88c4c019519bf03a6baf9bc8d` | Скачан, SHA/CRC OK |

Архив содержит TriboLab3D_P2_dev5_Windows_x64_setup.exe (317554854 bytes) и TriboLab3D_P2_dev5_Windows_x64_setup.sha256 (66 bytes). SHA-256 EXE пересчитан из байтов ZIP: `6e5389ab006076566a883ee96c35650d777b5ea006684f475d40a9a4233a108d`; совпал с внутренним .sha256 и installer.sha256/size в diagnostics artifacts/bundle-evidence/installed-files.json. Не смешивать с предыдущими dev5. Срок хранения Actions metadata — до 01.03.2027, не постоянный релизный URL.

## Извлечённые результаты
- Все три pytest.xml: 375 tests, 0 failures/errors/skips на каждом задании. Source P2 browser 28, BL1 browser 14 на каждой ОС. unit-audit/3, Pint 0.25.2: 100 method contracts, 216 numeric field contracts, 89 active output checks = 82 independent formula + 7 manual transfers; 11 expected blocks; 27 supplemental outputs, 180 conversions. Это независимая арифметическая/размерностная проверка, не валидация применимости/первоисточников.
- Native actual installed WebView2 first-launch/result.json: 28 checks SUCCESS, включая exact OEM reference/draft (4 карточки), SKF side/ring, сравнение A/B, разрез и вращение, архив, legacy replay, JSON/PDF/XLSX, backup/merge, tamper rejection. WebDriver/runtime 157.0.4341.60, driver signature Valid, SHA `f56e074d3a994b37add6a197f5e6c3fc22de8b9443ad3d8858874b56ba7cc4a6`. native-engine stdio SHA `528eabeffb6a2ea3be64f8f693378fcea979bae7eb140c42806a54a093136a21`. Both normal-exit.json: WM_CLOSE host=0, worker=0, no sidecar; uninstall host/engine removed; user data retention policy.
- installed-files/2 verified=true; 523 expected, 524 observed incl uninstall.exe, 81 EXE/DLL/PYD, 56856372 bytes, missing/mismatches/extra sidecar=0. Tauri CLI 2.13.0 original host SHA `c43626bcbe549098e402383de90dfe91d347cf31609f25fd3d9284e19fdc2ba9`, expected/observed installed `9e0e10236a56890d4e6cb2d158fc5ae62e1037ea6b1d29cfd37dfb2c91a95124`, exact marker at 7167812. No normalization beyond documented marker. Not a signed-release gate.
- third-party-evidence/2: 245 components, 245 with original notices, 433 indexed notice/provenance files, zero text gaps, five release-bound recoveries, legal_approval=false. Independently joined each of 433 bundle paths and SHA/size in index to actual installed file evidence under sidecar/third-party: 433/433, zero mismatches; 435 installed files under that prefix incl README/index. Diagnostic JSON verifies recorded CI inventory, not a local Windows execution.
- Read native screenshot 09a-full-window-narrow.png: housing base, central path arrows, schematic qualification, and controls visible without base clipping on that captured view; 16-oem-reference.png: 4/4 reference search, historic values distinguished, warning visible. No confirmed SKF defect in these checks; do not rewrite.
- Actual first-launch/passport.xlsx independently inspected as ZIP/OOXML: CRC OK, sheets Паспорт, Исходные, Результаты, Сравнения, Ход расчёта; zero worksheet formula nodes and no externalLinks parts. Not a visual Excel/Office test.
- Authenticode: setup, tribolab3d.exe, tribolab-engine.exe all NotSigned. The signed WebDriver is not a signature of TriboLab.
- Actual render-diagnostics/1: WebGL2, unmasked renderer ANGLE/Google Vulkan SwiftShader, software_hint=true, context_lost=false, 525x318 px, 3.0312 s / 54 intervals, FPS 17.81, p95 62.6 ms. These are measurements of CI software renderer only. native-webview2/result.json explicitly physical_offline_amd_test=false.

## Gates left
| Gate | State | Reason / required evidence |
|---|---|---|
| CI source, native, bytes, original notices | PASS | Exact run above |
| Clean Windows without Python and WebView2, network isolated | BLOCKED / NOT RUN | No clean Windows VM available in current environment |
| Actual Radeon 780M hardware WebGL2, save/reopen, real Excel visual | BLOCKED / NOT RUN | No access to target machine/Office |
| NKE original pp.151–154 / fig.9.3 | BLOCKED | Fersa original PDF retrieval failed (13,588,646 bytes exceeds web fetch limit; screenshot unavailable; container DNS failed); indexed text is not visual review. Table 9.4 stays blocked; no method change. Table 9.4 (fill) is separate from equation 9.4 (relubrication) on p.153 |
| Redistribution | BLOCKED | See [release readiness](P2_RELEASE_READINESS_RU.md); no legal approval |
| Authenticode | BLOCKED | No publisher certificate/authorized signing service; signed candidate requires new acceptance |
| P3 / L2/L3 | NOT STARTED | P2 mandatory acceptance still open. Follow [scientific study](audit/2026-12-01/CFD_RESEARCH_RU.md): conservative sector mass model separately from reproducible CFD R0–R7; no physical prediction claim |

Use [physical acceptance protocol](PHYSICAL_ACCEPTANCE_RU.md) with exactly this artifact. Do not remove WebView2 from production Windows, change SmartScreen/AV, or override policy. If blocked by policy, record FAIL/BLOCKED. No release, no main merge.
