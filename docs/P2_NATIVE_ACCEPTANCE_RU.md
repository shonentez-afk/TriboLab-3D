# Приёмка установленного Windows EXE — P2-D
## Автоматизированный CI
Отказ 46581548791: CDP urlopen timeout. Новый gate 8373e24a67b5 через официальный WebDriver launch (Microsoft docs, не ручной debug port), actual NSIS installed exe. [46583409482](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583409482), [46583676531](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583676531), [46583830322](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46583830322). Проверять результат live.
- [ ] Lock + source Windows/Linux Python, Vite, Playwright, BL1, evidence export.
- [ ] Сборка offlineInstaller NSIS, установка exact setup в кириллический путь, SHA256; установленный worker stdio, старые dev1/2/3 report import, кириллица DB, EOF.
- [ ] Runtime registry version; signed matching driver, SHA256, actual WebView2 session / actual app and sidecar processes. No external browser fallback.
- [ ] UI SKF 41.4/16.56; actual JSON download+import, tamper rejection; archive save/reopen; independent A/B bare vs split 41.4/198, 3D canvases; stand controls/save/reload; catalog/registry.
- [ ] Normal WM_CLOSE, app AND sidecar exit before cleanup; relaunch and persisted archive; silent uninstaller removes exe/sidecar. Preserve user data unless explicitly asked otherwise.
- [ ] Native diagnostics artifacts, exact installer hash. CI runner may already have runtime and network: not proof of clean offline installation.
## Реальная аппаратная приёмка отдельно
- [ ] Windows clean VM/PC, no network BEFORE installation, runtime absent; install exact offline setup, record SHA, OS/build and existing dependencies. Verify runtime + Python are available without downloading components. Repeat with runtime preinstalled.
- [ ] Radeon 780M, exact driver and hardware acceleration, real WebGL2 renderer (no SwiftShader); screenshots at 1440/960 and narrow viewport; rotate/cut/side/ring/seal/escape, A/B, CPU/RAM/FPS/no visible clipping. Note G1 conditional.
- [ ] Repeat all UI operations, Unicode path/filename, restart, child process exit, uninstall, data retention decision. No certification of physics.
- [ ] If any mandatory gate fails, retain logs and screenshots, fix and re-run. Main and P3 remain untouched.
