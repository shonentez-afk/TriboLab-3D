"""Traceability index for the 49 sections of the user's handbook (revision 1.0).

A mapping is not a claim that the source is independently verified or that a
scene is already implemented. The original document is not embedded.
"""
# section: (method IDs, planned scene(s), remaining evidence / implementation)
ROWS={
1:('Q-FILL Q-SKF-SIDE Q-RENEW PLAN-FEED-DAILY L-NSK-GENERAL','operation_compare','Раздельные операции, единицы и статистика; не объединять заправку и пополнение.'),
2:('Q-SKF-SIDE Q-SKF-RING Q-SKF-SEALED-SRB Q-NACHI-RELUB Q-OEM-SEAL','bearing_routes','P2-B: точная семантика доступа, W33/D1, корпуса и пресс-маслёнки; семейство CARB и подтипы упорных ещё не представлены отдельными типами.'),
3:('PLAN-EQUIVALENT-LOAD Q-SKF-VOL Q-FILL PLAN-WORK','dimensions','Размерности и исходные данные в карточках; полный Pint и единое хранение Fr/Fa/C/C0/температур — остаток P2.'),
4:('PLAN-EQUIVALENT-LOAD L-FATIGUE-BASE T-SKF-CHECKED T-STLE-CATEGORIES T-SCHAEFFLER','dimensions_load','P/C и C/P различаются; коэффициенты X/Y/e вручную по источнику; усталостный ресурс отдельно от ресурса смазки.'),
5:('Q-FILL Q-NACHI-INIT-CONVERT T-STLE-CATEGORIES','material','Каталог NLGI и actual/TDS penetration, вязкость, температура; полноценный подбор смазок/совместимость и реология позднее, неизвестное не подменять.'),
6:('Q-OEM-RELUBE T-OEM-RELUBE Q-OEM-INITIAL Q-OEM-SEAL','method_selection','Приоритет конкретного OEM; подтверждение применимости, не ранжировать произвольно.'),
7:('Q-SKF-VOL Q-NTN-VOL','bearing_volume','Приближённый свободный объём, точная масса/конструкция; не использовать внешний габарит как свободный объём.'),
8:('Q-FILL Q-HOUSING-SIDE Q-HOUSING-RING Q-NSK-INIT Q-SNR-FILL Q-NACHI-FILL Q-JTEKT-FILL Q-JTEKT-FILL-LOW Q-KOYO-INSERT-FACTORY Q-SNV-FILL Q-SNR-HOUSING-FILL Q-TIMKEN-RESULT Q-NTN-INIT','fill_compare','Диапазоны из методички условны. Timken — исходные таблицы/закрытый калькулятор вручную; корпус отдельно.'),
9:('Q-NACHI-INIT Q-NACHI-INIT-CONVERT Q-SNR-INIT Q-SNR-INIT-VOLUME','initial_fill','NACHI SG=0.9; отдельная инженерная конверсия; SNR г/см³ не отождествлять, +20% только при подтверждённом отводе.'),
10:('Q-HOUSING-SIDE Q-HOUSING-RING Q-ASSEMBLY-FILL Q-SNL-LOW Q-SNV-FILL Q-SNCD-FILL Q-SNR-HOUSING-FILL Q-SEAL-FILL Q-OEM-INITIAL Q-OEM-SEAL','housing_fill','P2-B: разъёмный корпус, зоны Vb/Vh, крышки/уплотнения, закладка с обеих сторон; источник объёма отдельно от G1.'),
11:('Q-SKF-SIDE Q-SKF-RING','bearing_routes','Две разные операции/пути, не универсальная меньшая доза.'),
12:('Q-SKF-SEALED-SRB Q-OEM-RELUBE Q-OEM-SEAL Q-SEAL-FILL L-SKF-GPF','sealed_and_seal','Норма обслуживаемого уплотнённого изделия; закрытое необслуживаемое не пополнять; отдельная точка уплотнения.'),
13:('Q-FAG Q-FAG-LIMITED Q-NKE-W Q-NKE-M Q-NKE-Y Q-NSK-SAF Q-NACHI-RELUB','calendar_replenishment','Оригиналы FAG/NKE/NSK SAF и точные условия требуют проверки; ограниченная подача FAG вручную, NACHI ширина внутреннего кольца.'),
14:('Q-KLUBER Q-STLE-W Q-STLE-M Q-STLE-Y Q-KLUBER-PURGE-VOLUME PLAN-VOLUME-RATE','dose_volume','Klüber M1 текст оригинала сверен, рисунок недоступен. STLE три карточки blocked_source из-за конфликта единиц; не подменять Klüber.'),
15:('Q-RENEW Q-RENEW-ASSEMBLY Q-PURGE Q-KLUBER-PURGE-VOLUME Q-GL1 Q-FAG-STANDSTILL Q-KLUBER-STANDSTILL PLAN-SKF-RENEW','renewal_purge','Разделять удаление, вытеснение, простой; отдельная пустая магистраль и подтверждённая технология. SKF 3–5 — повод рассмотреть обновление.'),
16:('PLAN-AUTO PLAN-FEED-DAILY PLAN-VOLUME-RATE Q-SKF-CONTINUOUS Q-KLUBER-CONTINUOUS Q-SCHAEFFLER-HOT-FEED Q-FAG-CONTINUOUS Q-AUTO-OEM Q-ABB-DAILY','automatic_feed','FAG WL специальная непрерывная формула blocked_source; Q-AUTO-OEM родительский backlog, специальные ветви отдельно. Никакой физики давления/расхода в P2.'),
17:('T-STLE-CATEGORIES T-SKF-CHECKED T-NKE-INITIAL','operating_limits','Условия эксплуатации не унифицировать; температура корпуса и подшипника отдельно; подтверждать материал и пределы.'),
18:('T-SKF T-SKF-CHECKED','nomogram','Ручное чтение t0 с оригинала; никаких имитаций кривой; логарифмическая шкала.'),
19:('T-SKF-CHECKED','bearing_construction','Таблица b_f и пределы A из §19–20, draft; 17 строк, отсутствующие значения блокируются. CARB и специальные подтипы требуют отдельной карточки/проверки.'),
20:('T-SKF-CHECKED T-SKF','orientation','Вертикаль, холод, размер, сепаратор, наружное кольцо, full complement. Точное назначение поправок и нагрузку сверять.'),
21:('T-SCHAEFFLER-LIFE T-SCHAEFFLER T-FAG-LEGACY T-GFT-INTERVAL T-KLUBER-F10Q-INTERVAL','nomogram','C0/P, все KT KP KR KU KS вручную; исключённые режимы; старые 50–70% отдельны.'),
22:('T-SCHAEFFLER-LIFE T-SCHAEFFLER','bearing_construction','kf по точному типу/сноске из TPI176 вручную (все строки §22 требуют проверки, в т.ч. специальные ролики). Не b_f.'),
23:('T-STLE T-STLE-CATEGORIES','bearing_construction','FD и PLV, добавлены игольчатые/конические в полной карточке, упорные не рассчитывать без FD.'),
24:('T-STLE-CATEGORIES','orientation_environment','Пять категорий/измерений, температура корпуса, peak vibration; оригинальные рис.7–8 пока не подтверждены визуально.'),
25:('T-NKE-LIFE T-NKE-INITIAL Q-NKE-W Q-NKE-M Q-NKE-Y','bearing_construction','a,b по типу/серии, 50–60% и температурная поправка; сверить оригинал и нагрузочную область.'),
26:('T-SNR Q-SNR PLAN-SNR-PAIR','paired_nomograms','Обе диаграммы и коэффициенты из одного сценария; опубликованный пример 276 ч/8.624 г; ручное чтение.'),
27:('T-NTN-MANUAL T-NTN','nomogram','2203E A-118/119; ручная кривая, температурная поправка. Автоматический T-NTN остаётся blocked_source.'),
28:('T-NSK T-NSK-SELF-LUBE','insert_housing','KP по точной строке; не округлять нагрузку автоматически. Self-Lube только соответствующий обслуживаемый корпусный узел.'),
29:('T-JTEKT-MANUAL T-JTEKT T-KOYO-INSERT T-NACHI','insert_housing','JTEKT и NACHI t0 с оригинальной диаграммы; автоматический T-JTEKT blocked_source. Не переносить KT SKF.'),
30:('T-GFT-KLUBER T-GFT-INTERVAL T-KLUBER-F10Q T-KLUBER-F10Q-INTERVAL','material_nomogram','Методичка упрощённая; полный Klüber F10q включает Kn KB F1…F6. Текст оригинала сверен, графики/коэффициенты вручную.'),
31:('L-SKF-GPF L-SKF-GPF-L1','sealed_bearing','Ресурс заводской смазки, GPF не NLGI; L1 отдельно от L10; ручная оригинальная диаграмма, не произвольное усреднение.'),
32:('L-NSK-GENERAL L-NSK-WIDE','sealed_bearing','Две отдельные формулы и верхние пределы; материал подтвердить.'),
33:('L-NACHI L-JTEKT','sealed_bearing','NACHI верхние границы по паспорту, JTEKT A/p/T; точную область и статистику проверять.'),
34:('Q-SKF-PRECISION-MANUAL T-SKF-PRECISION-MANUAL T-DUTY T-DUTY-4 Q-T-PRECISION','precision_bearing','Vref, K, C1…C8 вручную. До четырёх режимов; общий родительский backlog Q-T-PRECISION, специальные подтипы и больше режимов — P2 остаток.'),
35:('Q-TIMKEN-RESULT Q-OEM-RELUBE T-OEM-RELUBE Q-OEM-INITIAL Q-OEM-SEAL Q-ABB-DAILY OEM Q-SNV-FILL Q-SNCD-FILL Q-NSK-SAF','machine_specific','REITZ/ABB/Timken/SKF units, точное изделие/DE/NDE, отдельная первичная операция. Нет вымышленного закрытого алгоритма, OEM общий backlog.'),
36:('PLAN-WORK PLAN-STROKE PLAN-AUTO PLAN-FEED-DAILY PLAN-VOLUME-RATE','work_plan','Моточасы, средний расход, окно ППР, калибровка. Реальный календарь/последняя операция/календарный предел требуют доработки; не округлять дозу автоматически.'),
37:('Q-OEM-RELUBE T-OEM-RELUBE','approval','Все результаты production_approved=false. Технический контроль/ответственный и реальный регламент, не автоматическое утверждение.'),
38:('PLAN-WORK','passport','Паспорт JSON/HTML, trace/source/revision; точный replay dev1/dev2, остаются assembly/port evidence и расширенный шаблон.'),
39:('Q-SKF-SIDE Q-SKF-SEALED-SRB Q-FAG T-NSK T-NKE-LIFE T-SNR T-STLE','source_index','Источники [01]–[09] сохранены ссылками; оригинальные страницы и лицензии ещё не все подтверждены.'),
40:('T-NTN-MANUAL Q-NACHI-INIT T-JTEKT-MANUAL T-KOYO-INSERT Q-SNV-FILL Q-TIMKEN-RESULT Q-SNCD-FILL Q-OEM-RELUBE Q-NSK-SAF Q-KLUBER Q-GL1','source_index','Источники [10]–[20], точная редакция/права, оригинальные кривые вручную.'),
41:('T-OEM-RELUBE L-SKF-GPF Q-SKF-PRECISION-MANUAL Q-SKF-CONTINUOUS Q-ABB-DAILY T-NSK-SELF-LUBE Q-HOUSING-SIDE Q-SNV-FILL','source_index','Источники [21]–[31]. ICML55 — общий контекст, не заявление соответствия.'),
42:('Q-SKF-SIDE Q-SKF-RING Q-FAG Q-NKE-W Q-NKE-M Q-NKE-Y Q-NSK-SAF Q-KLUBER Q-NACHI-RELUB Q-STLE-W Q-STLE-M Q-STLE-Y','dose_comparison','Сравнение четырёх типоразмеров и единиц; математический пример не доказательство доступности точки.'),
43:('T-SKF-CHECKED T-OEM-RELUBE T-STLE-CATEGORIES T-NKE-LIFE T-NKE-INITIAL T-NSK T-SCHAEFFLER Q-SKF-SIDE Q-OEM-RELUBE','example_6206_a','SKF electric machines 11800 ч/0.18 oz — ручной опубликованный пример, не универсальный график.'),
44:('T-NTN-MANUAL T-SKF-CHECKED T-STLE-CATEGORIES T-NKE-LIFE T-NSK L-FATIGUE-BASE','example_6206_b','NTN 5500 ч и 3666.7 при 90°C, отдельная нагрузка 21.6/2.'),
45:('PLAN-SNR-PAIR T-STLE-CATEGORIES T-NKE-INITIAL T-SKF-CHECKED Q-SKF-SIDE Q-SKF-RING','example_22212','276 ч/8.624 г/≈250 г в год, SKF график и нагрузка отдельно.'),
46:('T-STLE-CATEGORIES T-NKE-INITIAL T-SKF-CHECKED T-NSK T-SCHAEFFLER Q-SKF-SIDE Q-NACHI-RELUB','example_NU210','Отдельные температуры 85/75, 2799.8 ч STLE; NKE, SKF и Schaeffler требуют своих параметров.'),
47:('T-STLE-CATEGORIES T-NKE-LIFE T-NKE-INITIAL T-SKF-CHECKED T-SCHAEFFLER Q-SKF-SIDE Q-SKF-RING Q-SKF-VOL Q-FAG Q-KLUBER Q-NACHI-INIT PLAN-WORK','example_22220','2400/3300/1650–1980 ч, 41.4/16.56 г; свободный объём отдельно; окно ППР 56 дней.'),
48:('L-NSK-GENERAL L-NSK-WIDE L-NACHI L-JTEKT L-SKF-GPF','example_6206_sealed','Разные статистики и смазки; no periodic relube, не заменять неизвестный GPF.'),
49:('Q-SKF-SIDE Q-SKF-RING T-NTN-MANUAL T-OEM-RELUBE L-JTEKT','comparison_policy','Не усреднять несовместимые пути, единицы, нагрузки или ресурс.'),
}
# Explicitly retained research extensions are outside the handbook/P2 scope.
EXTENSIONS={'CONTACT','OIL-GEAR-JOURNAL-SEAL'}

# Method-specific intended view. This is metadata for P2-B, not a rendered model.
SCENE_GROUPS={
 'bearing_side': 'Q-SKF-SIDE',
 'bearing_ring': 'Q-SKF-RING Q-SKF-SEALED-SRB',
 'split_side': 'Q-HOUSING-SIDE',
 'split_ring': 'Q-HOUSING-RING',
 'split_fill': 'Q-SNL-LOW Q-SNV-FILL Q-SNCD-FILL Q-ASSEMBLY-FILL Q-SNR-HOUSING-FILL Q-NSK-SAF',
 'seal_zone': 'Q-SEAL-FILL Q-OEM-SEAL',
 'insert_housing': 'Q-KOYO-INSERT-FACTORY T-KOYO-INSERT T-NSK-SELF-LUBE',
 'renewal': 'Q-RENEW Q-RENEW-ASSEMBLY PLAN-SKF-RENEW',
 'purge_outlet': 'Q-PURGE Q-KLUBER-PURGE-VOLUME Q-FAG-STANDSTILL Q-KLUBER-STANDSTILL',
 'limited_without_escape': 'Q-FAG-LIMITED',
 'automatic_feed': 'PLAN-AUTO PLAN-FEED-DAILY PLAN-VOLUME-RATE Q-SKF-CONTINUOUS Q-KLUBER-CONTINUOUS Q-SCHAEFFLER-HOT-FEED Q-FAG-CONTINUOUS Q-AUTO-OEM',
 'sealed_bearing': 'L-SKF-GPF L-SKF-GPF-L1 L-NSK-GENERAL L-NSK-WIDE L-NACHI L-JTEKT',
 'precision_bearing': 'Q-SKF-PRECISION-MANUAL T-SKF-PRECISION-MANUAL Q-T-PRECISION',
 'machine_specific': 'Q-OEM-RELUBE T-OEM-RELUBE Q-OEM-INITIAL Q-TIMKEN-RESULT Q-ABB-DAILY OEM',
 'work_planning': 'PLAN-WORK PLAN-STROKE',
 'dimensions_load': 'PLAN-EQUIVALENT-LOAD L-FATIGUE-BASE',
 'bearing_orientation': 'T-STLE T-STLE-CATEGORIES T-SKF T-SKF-CHECKED T-SCHAEFFLER T-SCHAEFFLER-LIFE',
 'bearing_fill': 'Q-FILL Q-NSK-INIT Q-SNR-FILL Q-NACHI-FILL Q-JTEKT-FILL Q-JTEKT-FILL-LOW Q-NACHI-INIT Q-NACHI-INIT-CONVERT Q-SNR-INIT Q-SNR-INIT-VOLUME Q-NTN-INIT Q-GL1',
 'bearing_dimensions': 'Q-SKF-VOL Q-NTN-VOL Q-NACHI-RELUB',
 'bearing_calendar': 'Q-FAG Q-NKE-W Q-NKE-M Q-NKE-Y Q-KLUBER Q-STLE-W Q-STLE-M Q-STLE-Y',
 'bearing_interval': 'T-NKE-LIFE T-NKE-INITIAL T-SNR Q-SNR PLAN-SNR-PAIR T-NTN T-NTN-MANUAL T-NSK T-JTEKT T-JTEKT-MANUAL T-NACHI T-FAG-LEGACY T-GFT-KLUBER T-GFT-INTERVAL T-KLUBER-F10Q T-KLUBER-F10Q-INTERVAL T-DUTY T-DUTY-4',
 'future_research': 'CONTACT OIL-GEAR-JOURNAL-SEAL',
}
SCENES={m:k for k,ids in SCENE_GROUPS.items() for m in ids.split()}


def sections(mid):
    return [n for n,(ids,_,_) in ROWS.items() if mid in ids.split()]
