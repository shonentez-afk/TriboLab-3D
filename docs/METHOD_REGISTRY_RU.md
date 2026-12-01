# Реестр расчётных методов (черновой backlog)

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
