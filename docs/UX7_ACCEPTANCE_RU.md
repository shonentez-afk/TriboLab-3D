# UX-7 — заключительный проход интерфейса P2 (01.12.2026)

## Актуализация 01.12.2026 — UX-6 CI PASS / UX-7 внесён

Код UX-6 `56b9331a61e111f7585509af33a8f1c9ac008b0e`, [Actions 46627796592](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46627796592) all 4 jobs SUCCESS. Three QA ZIP + installer independently SHA/CRC verified; 391/391 pytest, 37 P2+14 BL1 source each OS, 37 installed native checks, new-profile draft restart, 523/523 expected files, 245 components/433 notices/0 gaps, restart/uninstall PASS. [Последний принятый и byte-verified кандидат 15478036646](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46627796592/artifacts/15478036646), ZIP 317661871 bytes SHA `1378b34e742a8baa83c2f98a8c76f11736674719771553e1cfdd767714d18478`, EXE 317583835 bytes SHA `c35d921c4f8a14d432bd54f2b08e387b7c6d89aa573f20d5d140cd8dff2b1572` matches inner .sha256 and verified native diagnostics 15477182612. Physical NOT RUN.

UX-7 code `979745190bc7a399c681c700413e7117fe5252ab` in branch; [Actions 46634403347](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46634403347) at handoff: Frontend dependency lock verification: success; P2 source and renderer (ubuntu-24.04): in_progress; P2 source and renderer (windows-latest): in_progress; Tauri WebView2 Windows x64: in_progress. Grouped navigation + mobile keyboard menu, transfer hub + plan P3–P6, visible wide 3D, history context, fix independent draft preservation on snapshot-only package import and historical catalogue apply guards. New positive compatible interval group/HTML/CSV and populated 48-screen-width matrix with actual canvas bounds, no whole-window horizontal overflow. Existing scientific core/formats and all prior tests retained. [Requirements and evidence](P2_UX_V2_RU.md), [UX-7 acceptance](UX7_ACCEPTANCE_RU.md). Next: verify this full run, inspect actual matrix/screenshots/diagnostics and address any failures before recommending new installer. Exact shared dependency contract, direct external source link opening, full workspace autosave beyond editable draft, source/OEM and physical/legal/signing gates remain open. No P3 before P2 acceptance; no main merge/public release.

---


## База

HEAD before changes `c5960ac92383fd4b33fe61cc57355f88a2fca585`; UX-6 `56b9331a61e111f7585509af33a8f1c9ac008b0e` / [Actions 46627796592](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46627796592) all 4 jobs SUCCESS. Three QA ZIPs and installer bytes verified independently (see handoff). 391 Python tests, 37 P2 + 14 BL1 source scenarios, 37 actual installed WebView2 scenarios and restart recovery. P2 remains OPEN; UX-7 does not imply scientific or legal approval.

Input: the user-provided v2 UI design ZIP README_RU.md and QA_макета.txt, requirements P2_UX_V2_RU.md. Screenshot review of actual UX-6 installed WebView2 artifacts confirmed shared visual style but a long menu, current-node 3D pushed below the viewport, missing plan and unified transfer overview. Code review found stand-only/A-B-only project import clearing the independent draft and misleading catalogue apply actions in read-only history.

## Implementation and test matrix

- Grouped single navigation, current-page semantics and mobile collapsed menu (390px), page changes start at top. Footer version from package.json, no stale dev4 label.
- Existing project transfer page adds a routing overview for six different data scopes; no new file format or parser; archive stand-import label distinguished from independent A/B.
- Plan page P3/P4/P5/P6 planned only, P2 open, no fake physical/CFD results, no new privileges or external network.
- Current-node 3D adjacent to controls on wide screens; narrow stacks existing actual Three.js scene without a duplicate renderer.
- Snapshot-only project import preserves editable input/name/operation, even when viewing history. Explicitly disabled apply-from-catalogue actions during read-only passport; separate catalogue editor remains available. No change to report SHA, methods/units, catalogue data, engine or backup schemas.
- All existing source/native P2 and BL1 assertions retained. New positive comparison test uses synthetic authoritative Python report: SKF 1000 h, SNR 276 h, NKE resource 3300 h remains outside the interval graph; historical HTML/CSV exports same SHA; catalogue apply guards; stand-only package twice (history and editing) preserves saved incomplete draft. Responsive checks 12 pages × 4 widths (1366/1024/780/390) with exact viewport dimensions, active nav, page top, whole document overflow and visible canvas bounds; eighteen screenshots wide/narrow with populated historical report, compatible interval graph, A/B snapshots and current-node/teaching scenes; keyboard Enter navigation at 390px, no new uncaught page errors during this matrix. Existing actual renderer fit/pixel/route tests retained. This is automated viewport testing, not a usability trial with independent human participants and not physical GPU/DPI acceptance.

## Remaining gates

New complete CI and visual QA required. Exact per-method shared-field dependency contract still open (conservative reset on shared input edits); do not infer applicability from filter/visual. Direct opening of source websites remains intentionally deferred; links can be copied without new native permissions. Draft recovery covers editable inputs, not all open A/B/stand/study state. P2-A source/units review, P2-B OEM completeness, physical offline VM/Radeon 780M/Office, redistribution rights and Authenticode, NKE pp.151–154 / fig.9.3 remain OPEN. P3 NOT STARTED; no main merge or public release.
