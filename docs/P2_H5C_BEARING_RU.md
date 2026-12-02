## R2 — correction after mandatory perturbation gate

Run 46884704326 Ubuntu: 844 passed, 1 failed. Q-NSK-SAF uses assembly_check() in handbook_methods.py calendar handler, not in common needs. It correctly rejects false/unknown housing_applicable. Add this missing ID to the audited direct guard list; expected count 13 (not 12). No engine behavior or test predicate relaxed. R1 ee3e693 fixes TypeScript union inference of empty JSON arrays (local strict tsc reproduction). R2 needs full CI. Local exact accepted wheel checks: NTN annulus bounds, NACHI inner width, NTN bore lower limit, SKF checked d=300/301 size factor 1/.5, PLAN-SNR-PAIR 276 h with dose 8.624→8.932 g, SKF side width 46→47 rejects stale binding and gives 42.3 g only after explicit synthetic rebind. These are QA samples, not production norms.

---

# H5c — размеры, исполнение и источник подшипника (кандидат)

База `47dc5a0b92a1b9757814f10a17993e99b7368e5a`. H5c thermal/material 6/6 PASS 46877993557, 631 pytest на каждой среде, 58 native UI checks. Точный engine wheel независимо извлечён из проверенного Ubuntu артефакта 15602556876, SHA256 3bb5ec62603ebdcf0ef42e53272d6f81639245bce1222c1004ad9deb8d2b8932. Изучены полные функции Bearing, check_common_needs, run_one, handbook execute, check_context, NKE check_series; существующие source_blobs закрепляют тот же исполняемый код. Все 100 ID распределены отдельно по d, D, B/T/H. Это прямые обращения текущего кода, не полная OEM-эквивалентность.

| Поле | Число | Трасса/ветвь | Guard | Дополнительные результаты | Нет прямого обращения | Blocked |
|---|---:|---:|---:|---:|---:|---:|
| bore_mm | 8 | 6 | 3 | 0 | 72 | 11 |
| outer_mm | 18 | 8 | 2 | 1 | 60 | 11 |
| width_mm | 16 | 0 | 3 | 1 | 69 | 11 |

- T-SKF-CHECKED использует размерный порог d>300, скоростную/типовую область и trace; малое изменение d/D может не изменить число. PLAN-SNR-PAIR: D/B меняют дозу/среднюю подачу, но не основной интервал. NTN K×масса: габаритное кольцо — ограничение, не источник свободного объёма. NACHI inner width — отдельный вход, B ограничивает его. NKE серия проверяется по полному обозначению; не подменять код похожим.
- 13 карточек явно требуют обычную ширину B. Сама схема Bearing требует T для tapered и H для thrust, B для остальных; три размера строго положительны, D>d. SKF side/ring в имеющейся карточке явно допускают B/T/H по типу; не вводим новый инженерный запрет без первоисточника. Для источниковых методик область применения остаётся обязательной. Явные флаги: construction 66, serviceable 65, side 2, ring 3, metal_cage 1, housing_applicable 13, single_row_deep_groove 6; группы перекрываются. Прямые проверки семейства включают common sealed guards и 17 дополнительных ветвей.
- Связь с корпусом: 5 полей идентичности, точное сравнение при выполнении housing(), в том числе условный escape_confirmed и фактические группы доз/маршрутов. Нельзя автоматически обновлять старую связь; synthetic rebind в тесте только изолирует прямое чтение поля. Не переносить объёмы, CAD или подтверждения.
- Причина stale в интерфейсе теперь называет конкретный изменённый размер/исполнение/ссылку, а для размера — число, trace/branch, guard, planning либо необходимость сверки условий. Все bearing edits остаются strict stale, включая PLAN-STROKE и арифметические RPM/T pilots. Никаких новых исключений, новых паспортов, изменения формул, каталогов или 3D.
- Тесты: все 89 положительных dev5 сценариев из принятой thermal-матрицы, по три размерных perturbation с явным synthetic rebind и без него, проверки шести три-флагов, открытое/закрытое/неизвестное, source-only, designation и binding, восемь типов width_kind, 13 B-only методов, NTN annulus, NACHI width, NTN d, SKF size threshold, fatigue и precision, 11 blocked. Полное сравнение результатов с учётом trace/planning/scene. E2E: PLAN-STROKE d-only, stale, конкретная причина, исходный SHA и sticky revert. CI ещё требуется. Не приписывать этим тестам доказательство допустимости реального нового подшипника.
- Следующий проход: assembly fields/ports/volumes and per-method manual/source contracts. P2 OPEN / P3 NOT STARTED / main untouched; physical original 23 CAD WebView2, AMD/offline/Office, legal/source review OPEN.
