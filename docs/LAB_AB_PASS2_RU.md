## 09.12.2026 — CI №188 PASS; справка 2B1 кандидат

[CI №188](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48207995576) 6/6 PASS на `297f43d49a1ecf7b04058cd4e056459c78abb8d1`. [Windows ZIP](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48207995576/artifacts/16240076734). Упрощение по коммиту Додика принято автоматически. Встроенная справка обновляется 54 реальными кадрами №188, всего 17 статей. [Проход 2B1, доказательства и открытые задачи](LAB_AB_PASS2B_RU.md). После приёмки — довести навигацию ошибок и иллюстрации результатов, затем изолированное демо. main, расчётное ядро, каталоги и архивы не менять.

---

## 09.12.2026 — проход 2A CI №186 PASS, упрощение полей кандидат

[CI №186](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48200993967) 6/6 PASS, проверенный бинарный SHA `965628deba8cbdf45e2a0b7dd45557c59367bfc4`, [Windows ZIP](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48200993967/artifacts/16236623504). Следующий кандидат реализует решение `7d8faaee` об удалении справочных полей с автоматическим происхождением. [Протокол приёмки](LAB_INPUT_SIMPLIFICATION_ACCEPTANCE_RU.md). Приёмка нового SHA, обновление встроенных кадров, полный справочник 2B и изолированное демо 3 OPEN.

---

# Лаборатория: проход 1 AUTO_ACCEPTED, проход 2A — кандидат

Бинарный SHA прохода 1: `7efde8132cd336f66aadb129de041bd5a04c8a3e`, [CI №185](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48071402082) 6/6 PASS, 1420 + 3 skip Linux, 1423 Windows source/native. Source A/B 6/9 целевых действий на обеих ширинах, проверка 7 статей, inline PNG, оба состояния увеличения, offline-эмуляция; установленный WebView2 gate PASS. [Windows ZIP](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48071402082/artifacts/16172934000) digest GitHub sha256:5f4a9a4c9db4978a80c4cb3d0c4c80e214c86646eda97e6ea940975f092915e9; [native evidence](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48071402082/artifacts/16175250703), [Windows source](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48071402082/artifacts/16173636211), [Linux source](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/48071402082/artifacts/16172277832). Проверены GitHub metadata и логи, независимая SHA/CRC и визуальная проверка всех новых PNG ещё OPEN. Clean offline без установленного WebView2, Radeon, измерение времени человека, scientific validation OPEN.

## Проход 2A — ввод и CSV
В существующих формах реометра, пенетрометра A/B — локальный импорт с шаблоном, строгим UTF-8, предварительным разбором строк, единиц, диапазона, подтверждением, отменой, сохранением прежнего ввода при ошибке. Проверка не меняет физику, архивы и протокол. Ручной ввод использует тот же preflight; Pen передаёт в прежний replay исходный текст с нормализованными переводами строк. Словарь 96 коротких видимых источников и учебных примеров в полях реометра, пенетрометра, пяти физических карточек, цикла и L2; не подставляет числа. Все шесть исходных синтетических CSV остаются в docs/lab_demo_inputs.

Добавлены обязательные тесты preflight и реальный source/native E2E предпросмотра, отмены, ошибок, повторного выбора файла, всех шести CSV, расчёта HB и воспроизведения Pen на 5 с. Новый CI обязателен. Полный подробный справочник со свежими встроенными иллюстрациями, навигация от ошибок, итоговая визуальная приёмка и связанное изолированное демо ещё не завершены. Не объявлять весь проход 2 закрытым. main, формулы, CAD, каталоги, Pen/L1/v6 не менять. CFD не начинать.
