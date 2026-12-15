"""P2 method registry. Explicit units, source/operation, and domain guards.

Source review is not an approval to use a result on production equipment.
No digitized proprietary curves are shipped. Every manual reading has provenance.
"""
from hashlib import sha256
from math import pi, sqrt, prod, isfinite
from typing import Literal
from pydantic import Field, model_validator
from .units import StrictModel
from .protocol import canonical
from .stand import _same_json
from .assembly import Assembly, ASSEMBLY_REV, ASSEMBLY_V4_REV, ASSEMBLY_V5_REV, ASSEMBLY_REVISIONS, scene_binding, check_context, zone_fills
from .nke_domain import check_series, check_mineral, check_displacement
from .engineering_validation import ASSEMBLY_FILL, BEARING_INITIAL, full_precheck, check_initial_capacity, cross_capacity_warnings
from .fill_balance import GENERAL, current_fields, prepare_fill, check_zones, balance

LEGACY_REV = 'p2-0.2.0-dev1'
DEV2_REV = 'p2-0.2.0-dev2'
REV = 'p2-0.2.0-dev3'
SK = 'https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/Rolling_bearings_-_17000_1_EN_pdf_preview_medium.pdf'
SRB = 'https://www.skf.com/binaries/pub12/Images/0901d196808a4ad1-Spherical-roller-bearings_18406-EN_tcm_12-480491.pdf'
ST = 'https://www.stle.org/files/TLTArchives/2009/04_April/Best_Practices.aspx'
NE = 'https://www.irbis.ua/storage/downloadpdf/nke/NKE_Hauptkatalog_General_Catalogue.pdf'
NS = 'https://www.nsk.com/am-en/tools-resources/knowledge-center/bearing-abcs/grease-lubrication/'
JT = 'https://koyo.jtekt.co.jp/en/support/bearing-knowledge/pdf/catb2001-8_a.pdf'

def num(key, label, unit, lo, hi, default=None):
    return dict(key=key,label=label,unit=unit,type='number',min=lo,max=hi,default=default)
def choice(key,label,values,default=None):
    return dict(key=key,label=label,type='choice',options=values,default=default)
def field_text(key,label): return dict(key=key,label=label,type='text',default=None)
def card(id, name, kind, unit, source, loc, formula, fields=(), *, basis='', status='text_reviewed', notes='', needs=(), handler=None):
    return dict(id=id,name=name,kind=kind,unit=unit,source_url=source,source_location=loc,formula=formula,fields=list(fields),basis=basis or id,review=status,notes=notes,needs=list(needs),handler=handler or id,revision=LEGACY_REV)
D=[]
def add(*args,**kw): D.append(card(*args,**kw))
for path,k in [('side',.005),('ring',.002)]:
    add('Q-SKF-'+path.upper(), 'SKF: пополнение '+('сбоку' if path=='side' else 'через кольцо'), 'relube_mass','g', SK,'B.4 p.113; SKF Installation and Maintenance Guide p.100, fig.10/11',f'G={k} D B',basis='open:'+path, status='methodology_draft',needs=('open_serviceable',path),notes='B/T/H по типу; путь подачи должен быть подтверждён.')
add('Q-SKF-SEALED-SRB','SKF: обслуживаемый уплотнённый сферический','relube_mass','g',SRB,'Spherical roller bearings, p.7','G=0.0015 D B',basis='sealed:ring',status='text_reviewed',needs=('sealed_spherical','ring','same_grease'),notes='Только обслуживаемое исполнение с отверстиями и совместимой исходной смазкой.')
add('Q-SKF-VOL','SKF: свободный объём подшипника','free_volume','cm3',SK,'B.4 p.112; TLT April 2009, net capacity','V=π B(D²−d²)/4000−M/0.0078',[num('mass_kg','Масса подшипника','kg',.000001,1e6)],basis='bearing:free_volume',status='text_reviewed',needs=('metal_cage',),notes='Приближение для металлического сепаратора; реальные полости предпочтительнее.')
add('Q-FILL','Первичная заправка по известной ёмкости','initial_mass','g',None,'Баланс массы и объёма; не норма OEM','G=ρ V φ',[num('capacity','Свободная ёмкость подшипника','cm3',.000001,1e8),num('fraction','Доля заполнения','%',0,100,30)],basis='bearing:initial_fill',status='analytical',needs=('density',),notes='Доля задаётся пользователем, а не выбирается автоматически.')
for path,k in [('side',.4),('ring',.2)]:
    add('Q-HOUSING-'+path.upper(),'SKF: заправка свободной полости корпуса '+('40%' if path=='side' else '20%'),'initial_mass','g',SK,'B.4 p.113; Installation Guide p.100',f'G=ρ (V_b+{k} V_h)',[num('bearing_volume','Свободный объём подшипника','cm3',.000001,1e8),num('housing_volume','Свободная полость корпуса без подшипника','cm3',0,1e8)],basis='assembly:initial:'+path,status='methodology_draft',needs=('open_serviceable',path,'density','housing_applicable'),notes='Открытый подшипник полностью заполнен; корпус отдельно, без двойного учёта. Не универсальная норма корпуса.')
for code,label,k in [('W','неделя',.002),('M','месяц',.003),('Y','год',.004)]:
    add('Q-STLE-'+code,'STLE: '+label,'relube_volume','cm3',ST,'TLT April 2009, fig.5 metric coefficients',f'V={k} D B',basis='generic:calendar:'+code,needs=('open_serviceable',),status='blocked_source',notes='В методичке результат записан в см³; текст TLT упоминает grams/ounces. Рисунок 5 недоступен для повторной проверки. Единицы и формулу подтвердить до включения.',handler='STLE-dose')
    add('Q-NKE-'+code,'NKE: '+label,'relube_mass','g',NE,'General Catalogue, eq.9.4, table 9.6, p.153',f'G={k} D B',basis='generic:calendar:'+code,status='methodology_draft',needs=('open_serviceable',),notes='Предварительная норма вытеснения; проверить реальный отвод.',handler='NKE-dose')
# Full list of source table series labels; explicit selection, never infer by designation alone.
NKE_SERIES={
 'ball:160/60/62':(75,18),'ball:63':(65,18),'ball:64':(55,18),
 'angular:72 B':(65,18),'angular:73 B/32/33':(55,18),'angular:QJ2':(65,18),'angular:QJ3':(55,18),
 'self_aligning:12/22':(75,18),'self_aligning:13/23':(65,18),
 'cylindrical:N10/N2/N2E':(75,18),'cylindrical:N3/N3E':(65,18),'cylindrical:N4':(55,18),
 'tapered:302/320/322':(20,7),'tapered:303/313':(18,7),'tapered:323':(15,7),
 'spherical:222':(20,7),'spherical:223':(15,7)}
series=choice('series','Серия по таблице NKE 9.5',list(NKE_SERIES))
extra=num('environment_factor','Дополнительная поправка по подтверждённым условиям','1',.0001,1)
proof=field_text('reading_ref','Источник/редакция/строка или график (проверяемая запись)')
add('T-NKE-LIFE','NKE: базовая оценка ресурса','grease_service_life','h',NE,'General Catalogue eq.9.3/table 9.5 pp.152–153','tₙ=a·10⁶/(n√d)−bd',[series],needs=('rpm_positive','open_serviceable'),basis='nke:base',status='methodology_draft',notes='Базовая оценка при нормальных условиях ≤70°C; при высокой T и иных условиях использовать скорректированный интервал. Это не L10.')
add('T-NKE-INITIAL','NKE: начальный интервал нового узла','relube_interval','h',NE,'General Catalogue eq.9.3/table 9.5 pp.152–153','t=tₙ·(0.5…0.6)·F_T·F_env',[series,num('initial_fraction','Начальная доля ресурса','1',.5,.6,.5),extra,proof],needs=('rpm_positive','open_serviceable'),basis='interval:open',status='methodology_draft',notes='Сокращение вдвое за 15°C выше 70°C для минерального масла; F_env вводится по условиям, не автоматически.')
add('T-STLE','STLE: аналитический интервал','relube_interval','h',ST,'TLT April 2009, figs.7–8','t=F_T F_C F_M F_V F_P F_D [14·10⁶/(n√d)−4d]',[num(k,l,'1',.0001,1) for k,l in [('f_temp','F_T: температура корпуса'),('f_dust','F_C: загрязнение'),('f_moisture','F_M: влажность'),('f_vibration','F_V: вибрация'),('f_position','F_P: ориентация')]]+[proof],needs=('rpm_positive','open_serviceable'),basis='interval:open',status='methodology_draft',notes='Формула из методички, графическое подтверждение рис.7–8 пока недоступно; введите коэффициенты с проверяемой ссылкой. PLV=n·dm, ≤300000 для ball/cylindrical, ≤140000 для spherical. Температурная поправка F_T относится к корпусу. Не использовать как утверждённую норму.')
add('T-SKF','SKF: интервал по ручному считыванию номограммы','relube_interval','h',SK,'B.4 diagram 2 p.112, table 2 p.115','t=t₀·F_T·F_env',[num('base_interval','t₀, вручную с диаграммы','h',.01,50000),num('bf','b_f по таблице 1','1',.01,100),extra,choice('allow_cold_extension','Разрешено увеличение ниже 70°C',['no','yes'],'no'),proof],basis='interval:open:manual',status='manual_source',needs=('rpm_positive','open_serviceable'),notes='Проверить b_f, C/P, n·dm, предел скорости, grease type/HTL. Максимум ×2 ниже 70°C только если разрешено, выше 70°C ×0.5 за каждые 15°C. >30000 ч не выдаётся как надёжный интервал. Без вымышленных графиков.')
add('T-SNR','SNR: интервал с ручными коэффициентами','relube_interval','h','https://www.coroll.cz/files/002_katalogy_ntn-snr/hlavni-katalog-snr-general-catalogue-aj-.pdf','Industry General Catalogue: Fb, Te, Ta, Tt; example 22212 EA','t=Fb·Te·Ta·Tt',[num('fb','Fb с исходной диаграммы','h',.01,1e6)]+[num(k,l,'1',.0001,100) for k,l in [('te','Te'),('ta','Ta'),('tt','Tt')]]+[proof],basis='interval:open:manual',status='manual_source',needs=('open_serviceable','rpm_positive'),notes='Параметры из оригинальной методики; редакция/номограмма требуют независимой проверки. Только условная арифметика.')
add('Q-SNR','SNR: доза по ручному коэффициенту','relube_mass','g','https://www.coroll.cz/files/002_katalogy_ntn-snr/hlavni-katalog-snr-general-catalogue-aj-.pdf','Industry General Catalogue: coefficient c','G=c D B',[num('c','c, из оригинального графика','g/mm2',.0000001,1),proof],basis='snr:manual',status='manual_source',needs=('open_serviceable',),notes='Не выводить c из NLGI. Результат и каталожное округление раздельны.')
for id,name,limit in [('L-NSK-GENERAL','обычная минеральная',110),('L-NSK-WIDE','широкотемпературная синтетическая',130)]:
    add(id,'NSK: ресурс закрытого шарикового — '+name,'sealed_grease_life','h',NS,'Technical information eq.11.1/11.2; NSK ch.10.2','10^(A−B r−(C−D r)T)',[num('nmax','Предельные обороты по каталогу','rpm',.01,1e7),num('load_ratio','P/C','1',0,.1)],basis='sealed:mean:'+('mineral' if id.endswith('GENERAL') else 'synthetic'),status='methodology_draft',needs=('sealed_ball','rpm_positive','grease_compatible'),notes=f'Средний ресурс, не интервал. T≤{limit}°C; r≥0.25, T≥70°C подстановочные нижние границы. Проверить диапазон конкретного материала.')
add('L-JTEKT','JTEKT: ресурс закрытого шарикового','sealed_grease_life','h',JT,'CAT. B2001E-7 eq.12-1 pp.A118–119','10^(6.10−4.4·10⁻⁶·ndm−3.125(P/C−0.04)−(0.021−1.8·10⁻⁸·ndm)T)',[num('load_ratio','Pr/Cr','1',0,.16)],basis='sealed:jtekt',status='text_reviewed',needs=('sealed_ball','rpm_positive','grease_compatible'),notes='Нижние подстановки: ndm≥125000, T≥50°C, Pr/Cr≥0.04. Верхние пределы 500000,120°C,0.16. Не сравнивать статистику с NSK как одинаковый показатель.')
add('Q-RENEW','Полная замена после удаления старой смазки','initial_mass','g',None,'Баланс объёма; не OEM норма','G=ρ V φ',[num('capacity','Свободная ёмкость','cm3',.000001,1e8),num('fraction','Целевая доля заполнения','%',0,100,30),choice('old_removed','Старая смазка удалена',['no','yes'],'no')],basis='renewal:after_removal',status='analytical',needs=('density',),notes='Не складывать со старой смазкой; если не удалена, расчёт блокируется.')
add('PLAN-AUTO','План подачи и картридж','average_feed','g/h',None,'Инженерный баланс, не норма непрерывной смазки OEM','q=G/t',[num('dose','Подтверждённая доза','g',.000001,1e7),num('interval','Интервал','h',.000001,1e7),num('operating_hours','Наработка за год','h',0,8784),num('cartridge','Масса картриджа','g',.000001,1e7),num('stroke','Масса за ход шприца','g',.000001,1e5),proof],status='analytical',basis='plan:average',notes='Среднее q, а не проверенная скорость насоса. Картридж по часам работы; округление ходов требует допуска.')
add('T-DUTY','Переменный режим: накопление долей ресурса','relube_interval','h',None,'Инженерная модель двух режимов, SKF super-precision — область переноса требует проверки','t=1/(f/t₁+(1−f)/t₂)',[num('share','Доля первого режима','%',0,100),num('t1','Интервал первого режима','h',.001,1e7),num('t2','Интервал второго режима','h',.001,1e7),proof],basis='duty:manual',status='analytical',notes='Только если интервалы одного смысла и модель накопления применима. Не обнулять календарное старение.')
# Manual readings for published graph-based methods. Not automated nomogram evaluation.
add('T-JTEKT-MANUAL','JTEKT: интервал по диаграмме','relube_interval','h',JT,'CAT. B2001E-7, fig.12-2 A118–119','t=t₀·a',[num('base_interval','t₀, с диаграммы','h',.01,1e6),num('a','Температурный коэффициент a','1',.0001,1),proof],basis='interval:open:manual',status='manual_source',needs=('rpm_positive','open_serviceable'),notes='Диаграмма по типу, d, n; a по шкале при T>70°C. До 70°C a=1; границы диаграммы подтверждает пользователь.',handler='JTEKT-manual')
# Explicit backlog. No calculation is fabricated for these cards.
for id,name,kind,source,reason in [
 ('Q-NACHI-INIT','NACHI: первичная заправка','initial_mass','https://nachi-tool.jp/bearing/pdf/Tech.pdf','Проверить точную область и плотность'),('Q-NACHI-RELUB','NACHI: пополнение','relube_mass','https://nachi-tool.jp/bearing/pdf/Tech.pdf','Подтвердить ширину внутреннего кольца'),('Q-SNR-INIT','SNR: первичная заправка','initial_mass','https://www.ntn-snr.com/','Проверить назначение +20% и отвод'),('Q-FAG','FAG: доза','relube_mass','https://www.schaeffler.com/','Сверить редакцию и категории'),('Q-NSK-SAF','NSK SAF: специальная доза','relube_mass',NS,'Точная конструкция и руководство'),('Q-KLUBER','Klüber/GfT: объём','relube_volume','https://www.klueber.com/','Сверить исходные единицы и документ'),('Q-AUTO-OEM','SKF/FAG/ABB: непрерывная подача','average_feed',SK,'Подтвердить специальные условия и коэффициенты'),('T-SCHAEFFLER','Schaeffler: ресурс и интервал','relube_interval','https://www.schaeffler.com/','Нужны графики и kf/KT/KP/KR/KU/KS'),('T-NTN','NTN: интервал','relube_interval','https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf','Нужны графики и fL/fC'),('T-NSK','NSK: открытый подшипник','relube_interval',NS,'Нужна исходная номограмма'),('T-JTEKT','JTEKT: интервал','relube_interval',JT,'Нужна проверенная номограмма'),('T-NACHI','NACHI: интервал','relube_interval','https://nachi-tool.jp/bearing/pdf/Tech.pdf','Нужна проверенная номограмма'),('T-GFT-KLUBER','GfT/Klüber: ресурс','grease_service_life','https://www.klueber.com/','Нужны FE9/F10 конкретной смазки'),('L-SKF-GPF','SKF: ресурс GPF','sealed_grease_life',SK,'Нужна применимая диаграмма GPF'),('L-NACHI','NACHI: ресурс закрытого','sealed_grease_life','https://nachi-tool.jp/bearing/pdf/Tech.pdf','Проверить формулу и область'),('Q-T-PRECISION','SKF: прецизионные','initial_mass',SK,'Нужны Vref/K и конкретный подшипник'),('OEM','REITZ/ABB/Timken: норма узла','relube_mass',None,'Требуется точная модель и OEM руководство'),('CONTACT','Hertz/EHL','contact',None,'Отдельный исследовательский проход P4'),('OIL-GEAR-JOURNAL-SEAL','Прочие трибосистемы','research',None,'Проход P6')]:
    add(id,name,kind,'',source,'Backlog исходного реестра','—',status='blocked_source',notes=reason)
# Freeze the exact historical card definitions before expanding the registry.
# Old passports are reproduced with their own revision, including blocked cards.
LEGACY_METHODS={x['id']:x for x in D}
NTN='https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf'
NACHI='https://nachi-tool.jp/bearing/pdf/Tech.pdf'
PREC='https://www.skf.com/il/products/super-precision-bearings/principles/bearing-selection-process/lubrication/suitable-grease'
# Numerical values only; no reproduced proprietary graph or table image.
NTN_K={'ball':(61,), 'angular':(54,33), 'cylindrical':(50,36,55,37,33,34,35), 'tapered':(46,), 'spherical':(35,28,33,31)}
NEW=[
 card('Q-NACHI-INIT','NACHI: первичная заправка','initial_mass','g',NACHI,'Technical Information, PDF p.258, eq.8.18–8.19; B2100E-4 same equations','Q=d^2.5/900 (шариковый) или /350 (роликовый)',[proof],basis='nachi:initial_reference',status='text_reviewed',needs=('open_serviceable','density'),notes='Расчёт при reference specific gravity 0.9; плотность 0.9 г/см³ должна быть подтверждена отдельно. Ограничено радиальными типами, проверить заполнение полости, скорость и назначение. Оригинальный текст сверен; изображение страницы пока недоступно.'),
 card('Q-NACHI-RELUB','NACHI: пополнение по ширине внутреннего кольца','relube_mass','g',NACHI,'Technical Information, PDF p.258, eq.8.20','Q=0.005 D B_inner',[num('inner_width','Ширина именно внутреннего кольца','mm',.001,3000),proof],basis='nachi:inner_width',status='text_reviewed',needs=('open_serviceable','density'),notes='Reference specific gravity 0.9. B_inner вводится отдельно; не подменять шириной сборки T или H. Путь подачи SKF не выводится из этой формулы.'),
 card('Q-NTN-VOL','NTN: свободный объём по массе и конструкции','free_volume','cm3',NTN,'2203E, §11.3.2, A-114, eq.11.1/table 11.4','V=K W',[num('mass_kg','Масса точного исполнения','kg',.000001,1e6),num('k_space','K по строке таблицы 11.4','cm3/kg',28,61),proof],basis='bearing:free_volume',status='page_reviewed',needs=('open_serviceable',),notes='Открытый подшипник из каталога NTN. Подтвердите тип, сепаратор и серию по таблице; 160, NU4, N4 и специальные исполнения могут быть исключены. K не выбирается по одному обозначению.'),
 card('Q-NTN-INIT','NTN: первичная заправка подшипника','initial_mass','g',NTN,'2203E, §11.3.2, A-114, eq.11.1/table 11.4','G=ρ K W φ',[num('mass_kg','Масса точного исполнения','kg',.000001,1e6),num('k_space','K по строке таблицы 11.4','cm3/kg',28,61),num('fraction','Доля свободного объёма подшипника','%',30,40,30),proof],basis='bearing:initial_fill',status='page_reviewed',needs=('open_serviceable','density'),notes='Общее правило 30–40%; при повышенных скоростях может потребоваться меньшая доля, тогда применять отдельно подтверждённый расчёт. Корпус в этот результат не входит.'),
 card('T-NTN-MANUAL','NTN: интервал по ручному считыванию диаграммы','relube_interval','h',NTN,'2203E, §11.3.3, fig.11.2 A-118, пример A-119','n₀=fL fC n_lim; t=t₀ (2/3)^(max(T−80,0)/10)',[num('n_limit','Допустимая скорость из каталога','rpm',.01,1e7),num('f_load','fL с графика 9.1','1',.0001,1),num('f_contact','fC с графика 9.2','1',.0001,1),num('base_interval','t₀, вручную с fig.11.2','h',300,30000),choice('ultage','Серия ULTAGE',['no','yes']),proof],basis='interval:open:manual',status='manual_source',needs=('rpm_positive','open_serviceable'),notes='Проверена оригинальная страница и пример 6206: 10560/3600=2.93, около 5500 ч. ULTAGE требует консультации NTN; исключён. Консервативная общая область реализации: d 20–280 мм, радиальные типы, n₀/n 0.7–20, коэффициенты ≤1. Кривая не оцифрована.'),
 card('Q-SKF-PRECISION-MANUAL','SKF: первичная заправка прецизионного подшипника','initial_volume','cm3',PREC,'SKF Super-precision bearings, Selecting a suitable grease / Initial grease fill','G=K G_ref',[num('v_ref','G_ref по таблице точного исполнения','cm3',.000001,1e8),num('k','K по диаграмме для n·dm','1',.000001,10),proof],basis='precision:initial_fill',status='manual_source',needs=('open_serviceable',),notes='Только подтверждённые открытые прецизионные angular/cylindrical в текущем модуле. G_ref и K вводятся по каталогу; никакой встроенной вымышленной кривой. Масса при известной плотности отдельно.'),
]
DEV2_METHODS={**LEGACY_METHODS, **{c['id']:{**c,'revision':DEV2_REV} for c in NEW}}
from .handbook_methods import cards as handbook_cards, execute as handbook_execute
METHODS={**DEV2_METHODS, **{c['id']:c for c in handbook_cards(card,num,choice,field_text,REV)}}
from .handbook_coverage import sections as handbook_sections, SCENES
from .source_evidence import SOURCE_EVIDENCE
METHODS={mid:{**c,'handbook_sections':handbook_sections(mid),'planned_scene':SCENES[mid],**({'source_evidence':SOURCE_EVIDENCE[mid]} if mid in SOURCE_EVIDENCE else {})} for mid,c in METHODS.items()}
# Freeze report-visible source/formula/notes for dev3/4. The supplementary
# source evidence never participates in historical passport hashes.
DEV4_METHODS=METHODS
METHODS=dict(DEV4_METHODS)
for mid in ('T-NKE-LIFE','T-NKE-INITIAL','Q-NKE-W','Q-NKE-M','Q-NKE-Y'):
    c=DEV4_METHODS[mid];e=SOURCE_EVIDENCE[mid]
    fields=list(c['fields'])
    if mid.startswith('Q-'):
        fields += [choice('displacement','Способ удаления старой смазки',['outlet','receiver_space']),
                   field_text('displacement_ref','Подтверждение отвода или достаточной приёмной полости')]
        note='Для пополнения с вытеснением. Указать подтверждённый отвод или достаточный свободный объём приёмной полости; не исходное заполнение.'
    else:
        note=c['notes']+' Проверяется соответствие стандартного обозначения строке таблицы 9.5.'
        if mid=='T-NKE-INITIAL':note+=' Выше 70°C требуется подтверждённое минеральное базовое масло; межточечная экспонента — вычислительная интерполяция.'
    METHODS[mid]={**c,'revision':ASSEMBLY_V5_REV,'source_url':e['url'],
                  'source_location':e['edition']+'; '+e['locator'],
                  'fields':fields,'notes':note}


DEV5_METHODS=METHODS
METHODS=dict(DEV5_METHODS)
for mid in (ASSEMBLY_FILL | BEARING_INITIAL | {'T-SKF','T-SKF-CHECKED','Q-NTN-VOL','L-NSK-GENERAL','L-NSK-WIDE','T-NKE-LIFE','T-NKE-INITIAL'}):
    METHODS[mid]={**DEV5_METHODS[mid],'revision':ASSEMBLY_REV}
for mid in GENERAL:
    METHODS[mid]={**DEV5_METHODS[mid],'revision':ASSEMBLY_REV,'fields':current_fields(DEV5_METHODS[mid],num,choice,field_text)}

METHODS['T-SKF']={**METHODS['T-SKF'],'fields':[*METHODS['T-SKF']['fields'],{**num('n_limit_verified','Подтверждённый предел скорости по точной карточке','rpm',.01,1e7),'optional':True}]}

class Bearing(StrictModel):
    designation:str=Field(min_length=1,max_length=100)
    family:Literal['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']
    bore_mm:float=Field(gt=0,le=5000)
    outer_mm:float=Field(gt=0,le=6000)
    width_mm:float=Field(gt=0,le=3000)
    width_kind:Literal['B','T','H']='B'
    construction:Literal['open','sealed','unknown']='unknown'
    serviceable:bool|None=None
    side:bool|None=None
    ring:bool|None=None
    metal_cage:bool|None=None
    housing_applicable:bool|None=None
    single_row_deep_groove:bool|None=None
    reference:str=Field(min_length=1,max_length=1000)
    @model_validator(mode='after')
    def dimensions(self):
        if self.outer_mm<=self.bore_mm or self.width_kind!={'tapered':'T','thrust':'H'}.get(self.family,'B'): raise ValueError('Некорректные размеры или тип ширины')
        return self

NLGI_RANGES={'000':(445,475),'00':(400,430),'0':(355,385),'1':(310,340),'2':(265,295),'3':(220,250),'4':(175,205),'5':(130,160),'6':(85,115)}
class Grease(StrictModel):
    name:str=Field(min_length=1,max_length=100)
    nlgi:Literal['000','00','0','1','2','3','4','5','6','1-2','2-3']|None=None
    penetration:float|None=Field(default=None,ge=0,le=1000)
    penetration_min:float|None=Field(default=None,ge=0,le=1000)
    penetration_max:float|None=Field(default=None,ge=0,le=1000)
    penetration_standard:str=Field(default='',max_length=150)
    density:float|None=Field(default=None,gt=.01,le=10)
    base_oil:str=Field(default='',max_length=150)
    thickener:str=Field(default='',max_length=150)
    nu40:float|None=Field(default=None,gt=0,le=1e6)
    nu100:float|None=Field(default=None,gt=0,le=1e6)
    t_min:float|None=Field(default=None,ge=-100,le=500)
    t_max:float|None=Field(default=None,ge=-100,le=500)
    reference:str=Field(min_length=1,max_length=1000)
    @model_validator(mode='after')
    def check(self):
        if self.t_min is not None and self.t_max is not None and self.t_min>self.t_max: raise ValueError('min T > max T')
        if (self.penetration_min is None)!=(self.penetration_max is None): raise ValueError('Укажите обе границы паспортной пенетрации или оставьте обе неизвестными')
        if self.penetration_min is not None:
            if self.penetration_min>self.penetration_max: raise ValueError('Некорректный диапазон пенетрации')
            if not self.penetration_standard.strip(): raise ValueError('Нужен стандарт/условия паспортной пенетрации')
        if self.nlgi:
            bands=[NLGI_RANGES[x] for x in self.nlgi.split('-')];lo=min(x[0] for x in bands);hi=max(x[1] for x in bands)
            if any(not lo<=v<=hi for v in (self.penetration,self.penetration_min,self.penetration_max) if v is not None): raise ValueError('Пенетрация после 60 ходов вне указанного NLGI; уточните метод измерения и паспорт')
        return self

class Selection(StrictModel):
    id:str=Field(min_length=1,max_length=64)
    params:dict=Field(default_factory=dict)
    conditions_confirmed:bool=False
class MultiInput(StrictModel):
    bearing:Bearing
    grease:Grease
    rpm:float=Field(ge=0,le=1e7)
    temperature_c:float=Field(ge=-100,le=500)
    same_grease:bool|None=None
    grease_compatible:bool|None=None
    methods:list[Selection]=Field(min_length=1,max_length=64)
    assembly:Assembly|None=None
    @model_validator(mode='after')
    def ids(self):
        if len(set(s.id for s in self.methods))!=len(self.methods):raise ValueError('Duplicate method')
        return self

class Domain(ValueError): pass
class Missing(ValueError): pass

def require(v,name):
    if v is None: raise Missing(name)
    if not v: raise Domain(name)

def params(card, raw):
    if set(raw)-{f['key'] for f in card['fields']}: raise ValueError('Unexpected parameter')
    p={}
    for f in card['fields']:
        k=f['key'];v=raw.get(k)
        if v is None or v=='':
            if f.get('optional'):continue
            raise Missing(f['label'])
        if f['type']=='number':
            if type(v) not in (int,float) or not isfinite(v) or not f['min']<=v<=f['max']:raise Domain(f['label']+' — вне диапазона')
            v=float(v)
        elif f['type']=='choice':
            if v not in f['options']:raise Domain(f['label']+' — неизвестное значение')
        elif not isinstance(v,str) or not v.strip() or len(v)>1000:raise Domain(f['label']+' — нужна текстовая ссылка')
        p[k]=v
    return p

def check_common_needs(x:MultiInput,c):
    """Shared applicability guards. Keep wording and order for report replay."""
    b,g=x.bearing,x.grease;n,T=x.rpm,x.temperature_c;rho=g.density
    for k in c['needs']:
        if k=='open_serviceable':
            require(None if b.construction=='unknown' else b.construction=='open','Открытое исполнение');require(b.serviceable,'Обслуживаемый узел')
        elif k=='sealed_spherical':
            require(None if b.construction=='unknown' else b.construction=='sealed','Уплотнённое исполнение');require(b.family=='spherical','Сферический подшипник');require(b.serviceable,'Обслуживаемое исполнение')
        elif k=='sealed_ball':
            require(None if b.construction=='unknown' else b.construction=='sealed','Закрытое исполнение');require(b.family=='ball','Шариковый подшипник');require(b.single_row_deep_groove,'Однорядный радиальный шариковый')
        elif k=='density':
            if rho is None:raise Missing('Плотность смазки')
        elif k=='rpm_positive': require(n>0,'Нужна положительная рабочая скорость')
        elif k in ('same_grease','grease_compatible'): require(getattr(x,k),k)
        else:require(getattr(b,k),k)
    if (g.t_min is not None and T<g.t_min) or (g.t_max is not None and T>g.t_max):raise Domain('Температура вне указанного рабочего диапазона смазки')

def evaluate_formula(x,c,p,res,revision,*,formula_only=False):
    """Single arithmetic implementation, including numerical domain guards.

    Sparse formula previews do not assert physical assembly or source proof.
    Full reports always use formula_only=False and their original checks.
    """
    b,g=x.bearing,x.grease;d,D,B=b.bore_mm,b.outer_mm,b.width_mm;n,T=x.rpm,x.temperature_c;rho=g.density
    dm=(d+D)/2 if d is not None and D is not None else None
    id=c['id']; trace=res['trace']; h=c['handler']; value=None
    if h.startswith('handbook:'):
        value=handbook_execute(x,c,p,res,require,Missing,formula_only=formula_only)
    elif id in ('Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'):
        k={'Q-SKF-SIDE':.005,'Q-SKF-RING':.002,'Q-SKF-SEALED-SRB':.0015}[id];value=k*D*B;trace.append(dict(D=D,B=B,k=k))
    elif id=='Q-SKF-VOL':value=pi/4000*B*(D*D-d*d)-p['mass_kg']/.0078;require(value>0,'Масса несовместима с габаритным объёмом');trace.append(dict(d=d,D=D,B=B,M=p['mass_kg'],steel_density=7.8))
    elif id in ('Q-FILL','Q-RENEW'):
        if id=='Q-RENEW' and not formula_only:require(p['old_removed']=='yes','Старую смазку нужно удалить')
        value=rho*p['capacity']*p['fraction']/100;trace.append(dict(rho=rho,V=p['capacity'],phi=p['fraction']/100))
    elif id.startswith('Q-HOUSING-'):
        k=.4 if id.endswith('SIDE') else .2;value=rho*(p['bearing_volume']+k*p['housing_volume']);trace.append(dict(rho=rho,bearing_volume=p['bearing_volume'],housing_volume=p['housing_volume'],k=k))
    elif h in ('STLE-dose','NKE-dose'):
        if revision in (ASSEMBLY_V5_REV,ASSEMBLY_REV) and h=='NKE-dose' and not formula_only:
            check_displacement(x.assembly,p,require,Missing)
            trace.append(dict(displacement=p['displacement'],displacement_ref=p['displacement_ref']))
        require(b.width_kind=='B','Только подтверждённая обычная ширина B для этой карточки');k={'W':.002,'M':.003,'Y':.004}[id[-1]];value=k*D*B;trace.append(dict(D=D,B=B,k=k))
        if h=='STLE-dose' and rho is not None:res['mass_equivalent_g']=value*rho
    elif id.startswith('T-NKE-'):
        require(p['series'].split(':')[0]==b.family,'Серия не соответствует типу')
        if revision in (ASSEMBLY_V5_REV,ASSEMBLY_REV):
            if not formula_only:
                row=check_series(b.designation,b.family,p['series'],require,Missing)
                trace.append(dict(table_95_row=row,designation=b.designation))
            if id=='T-NKE-INITIAL' and T>70:check_mineral(g.base_oil,require,Missing)
        a,beta=NKE_SERIES[p['series']];base=a*1e6/(n*sqrt(d))-beta*d;require(base>0,'Неположительная оценка ресурса, формула неприменима');trace.append(dict(a=a,b=beta,d=d,n=n,base_hours=base))
        if id=='T-NKE-LIFE':
            require(T<=70,'Базовая оценка только при T≤70°C');value=base
        else:
            ft=2**(-max(0,T-70)/15);value=base*p['initial_fraction']*ft*p['environment_factor'];trace.append(dict(F_T=ft,fraction=p['initial_fraction'],F_env=p['environment_factor']))
    elif id=='T-STLE':
        f={'ball':10,'cylindrical':5,'spherical':1}.get(b.family);require(f is not None,'Тип не поддержан текущей карточкой STLE');plv=n*dm;limit=140000 if b.family=='spherical' else 300000;require(plv<=limit,'PLV выше области');base=14e6/(n*sqrt(d))-4*d;require(base>0,'Неположительный интервал');K=f*prod(p[k] for k in ('f_temp','f_dust','f_moisture','f_vibration','f_position'));value=base*K;trace.append(dict(PLV=plv,limit=limit,F_D=f,K=K,base=base))
    elif id=='T-SKF':
        cold=p['allow_cold_extension']=='yes' and b.family!='thrust';ft=2**(-(T-70)/15) if T>=70 else (min(2,2**((70-T)/15)) if cold else 1);value=p['base_interval']*ft*p['environment_factor'];require(value<=30000,'Расчётный интервал свыше 30000 ч ненадёжен');trace.append(dict(n_dm_bf=n*dm*p['bf'],F_T=ft,F_env=p['environment_factor'],base=p['base_interval']))
    elif id in ('Q-NACHI-INIT','Q-NACHI-RELUB'):
        require(b.family in ('ball','angular','self_aligning','cylindrical','spherical','tapered'),'Только радиальный тип текущей карточки')
        require(abs(rho-.9)<1e-9,'Формула NACHI приведена для specific gravity 0.9; другое значение требует отдельно подтверждённого метода')
        if id=='Q-NACHI-INIT':
            k=900 if b.family in ('ball','angular','self_aligning') else 350;value=d**2.5/k;trace.append(dict(d=d,k=k,reference_density=.9))
        else:
            w=p['inner_width'];require(w<=B,'Ширина внутреннего кольца превышает ширину радиального подшипника текущей карточки');value=.005*D*w;trace.append(dict(D=D,B_inner=w,k=.005,reference_density=.9))
    elif id in ('Q-NTN-VOL','Q-NTN-INIT'):
        require(p['k_space'] in NTN_K.get(b.family,()),'K не относится к допустимым значениям для данного типа; сверить точное исполнение')
        volume=p['k_space']*p['mass_kg'];require(volume<pi/4000*B*(D*D-d*d),'Расчётный объём превышает габаритное кольцо; проверить массу и K')
        value=volume;trace.append(dict(K=p['k_space'],W=p['mass_kg'],free_volume_cm3=volume))
        if id=='Q-NTN-INIT':value=rho*volume*p['fraction']/100;trace.append(dict(rho=rho,phi=p['fraction']/100))
    elif id=='T-NTN-MANUAL':
        require(p['ultage']=='no','Для ULTAGE требуется консультация NTN');require(b.family in ('ball','cylindrical','tapered','spherical'),'Тип вне текущей области диаграммы');require(20<=d<=280,'Диаметр вне консервативного диапазона текущей карточки 20–280 мм')
        n0=p['n_limit']*p['f_load']*p['f_contact'];ratio=n0/n;require(.7<=ratio<=20,'n0/n вне шкалы fig.11.2');ft=(2/3)**(max(T-80,0)/10);value=p['base_interval']*ft;trace.append(dict(n0=n0,ratio=ratio,F_T=ft,base_hours=p['base_interval']))
    elif id=='Q-SKF-PRECISION-MANUAL':
        require(b.family in ('angular','cylindrical'),'Тип вне текущей области прецизионной карточки');value=p['k']*p['v_ref'];trace.append(dict(K=p['k'],G_ref=p['v_ref'],n_dm=n*dm));
        if rho is not None:res['mass_equivalent_g']=value*rho
    elif id=='T-JTEKT-MANUAL':
        require(T<=130,'Температура вне шкалы JTEKT');require(T>70 or p['a']==1,'При T≤70°C a=1');value=p['base_interval']*p['a'];trace.append(dict(base=p['base_interval'],a=p['a']))
    elif id=='T-SNR':value=prod(p[k] for k in ('fb','te','ta','tt'));trace.append({k:p[k] for k in ('fb','te','ta','tt')})
    elif id=='Q-SNR':require(b.width_kind=='B','Нужна ширина B');value=p['c']*D*B;trace.append(dict(D=D,B=B,c=p['c']))
    elif id.startswith('L-NSK-'):
        general=id.endswith('GENERAL');r=n/p['nmax'];require(r<=1 and T<=(110 if general else 130),'Превышен предел скорости/температуры');r=max(.25,r);t=max(70,T);A,C,Beta,E=(6.54,2.6,.025,.012) if general else (6.12,1.4,.018,.006);value=10**(A-C*r-(Beta-E*r)*t);trace.append(dict(r_raw=n/p['nmax'],r=r,T_used=t,load_ratio=p['load_ratio']))
    elif id=='L-JTEKT':
        ndm=n*dm;require(ndm<=500000 and T<=120,'Превышен предел ndm/T');ndm2=max(125000,ndm);t=max(50,T);r=max(.04,p['load_ratio']);value=10**(6.10-4.4e-6*ndm2-3.125*(r-.04)-(.021-1.8e-8*ndm2)*t);trace.append(dict(ndm_raw=ndm,ndm=ndm2,T_used=t,load_ratio_used=r))
    elif id=='PLAN-AUTO':
        value=p['dose']/p['interval'];res['planning']=dict(annual_average_g=value*p['operating_hours'],cartridge_operating_h=p['cartridge']/value,strokes_exact=p['dose']/p['stroke']);trace.append(dict(dose=p['dose'],interval=p['interval']))
    elif id=='T-DUTY':
        f=p['share']/100;value=1/(f/p['t1']+(1-f)/p['t2']);trace.append(dict(f=f,t1=p['t1'],t2=p['t2']))
    else:raise ValueError('Unimplemented active method')
    require(value is not None and isfinite(value) and value>=0,'Некорректный численный результат')
    return value


def run_one(x:MultiInput,s:Selection,revision=REV):
    c=({LEGACY_REV:LEGACY_METHODS,DEV2_REV:DEV2_METHODS,REV:DEV4_METHODS,ASSEMBLY_V4_REV:DEV4_METHODS,ASSEMBLY_V5_REV:DEV5_METHODS,ASSEMBLY_REV:METHODS}[revision]).get(s.id)
    if not c:raise ValueError('Unknown method '+s.id)
    res=dict(method_id=s.id,revision=revision,kind=c['kind'],basis=c['basis'],unit=c['unit'],source_url=c['source_url'],source_location=c['source_location'],review=c['review'],formula=c['formula'],status='conditional',value=None,trace=[],notes=[c['notes'],'Не утверждённая производственная норма.'],production_approved=False)
    if revision in ASSEMBLY_REVISIONS:res['scene']={**scene_binding(c),'route':'unknown','zone_fills':{}}
    if c['review']=='blocked_source':return {**res,'status':'blocked_source'}
    try:
        p=params(c,s.params)
        if revision==ASSEMBLY_REV:p=prepare_fill(c,p,x.grease.density,require,Missing)
        if revision in ASSEMBLY_REVISIONS:
            if x.assembly is None:raise Missing('Контекст узла не задан')
            res['scene']['route']=check_context(x.assembly,x.bearing,c,s.model_copy(update={'params':p}) if revision==ASSEMBLY_REV else s,require,Missing)
        check_common_needs(x,c)
        if not s.conditions_confirmed and c['review']!='analytical': raise Missing('Подтвердите применимость исходной методики к сценарию')
        if revision==ASSEMBLY_REV:
            full_precheck(x,c,p,res,require,Missing)
            check_zones(c,p,x.assembly,x.grease.density,require,Missing)
        value=evaluate_formula(x,c,p,res,revision)
        if revision==ASSEMBLY_REV:check_initial_capacity(c,value,x.grease.density,x.assembly.bearing_volume,require)
        res['value']=value
        if revision==ASSEMBLY_REV:
            fb=balance(c,p,x.grease.density,value,assembly=x.assembly)
            if fb is not None:res['fill_balance']=fb;res['notes'].append(fb['note'])
        if revision in ASSEMBLY_REVISIONS:res['scene']['zone_fills']=zone_fills(c,p,x.assembly)
    except Missing as e:res['status']='missing_input';res['notes'].append(str(e))
    except Domain as e:res['status']='out_of_domain';res['notes'].append(str(e))
    return res

def make_report(x:MultiInput,revision=None):
    revision=revision or (ASSEMBLY_REV if x.assembly is not None else REV)
    if (revision in ASSEMBLY_REVISIONS)!=(x.assembly is not None):raise ValueError('Assembly context/revision mismatch')
    if revision not in (REV,DEV2_REV,LEGACY_REV,*ASSEMBLY_REVISIONS):raise ValueError('Unsupported report revision')
    if revision==LEGACY_REV and x.grease.nlgi not in (None,*NLGI_RANGES):raise ValueError('Unsupported legacy material class')
    results=[run_one(x,s,revision) for s in x.methods]
    if revision==ASSEMBLY_REV:cross_capacity_warnings(x,results)
    # Compare only genuinely identical bases and units; never auto-rank feed paths.
    groups={}
    for r in results:
        if r['value'] is not None:groups.setdefault((r['kind'],r['basis'],r['unit']),[]).append(r)
    comparisons=[dict(kind=k[0],basis=k[1],unit=k[2],methods=[r['method_id'] for r in v],minimum=min(r['value'] for r in v),maximum=max(r['value'] for r in v)) for k,v in groups.items() if len(v)>1]
    inp=x.model_dump(mode='json')
    if revision not in ASSEMBLY_REVISIONS:inp.pop('assembly')
    if revision==LEGACY_REV:
        for k in ('penetration_min','penetration_max','penetration_standard'):inp['grease'].pop(k)
    data=dict(schema=1,revision=revision,input=inp,results=results,comparisons=comparisons,approved=False,source_note='Условная арифметика; карточки methodology_draft перенесены из методички, не проверены полностью по первоисточнику. Сверить OEM, материал, условия и редакцию; не автоматическая норма. NLGI/пенетрация не входят в формулы без источника.')
    return {**data,'sha256':sha256(canonical(data)).hexdigest()}

def verify_report(obj):
    if not isinstance(obj,dict) or obj.get('revision') not in (REV,DEV2_REV,LEGACY_REV,*ASSEMBLY_REVISIONS) or type(obj.get('schema')) is not int or obj.get('schema')!=1:raise ValueError('Unsupported report revision; preserve original')
    expected=make_report(MultiInput.model_validate(obj.get('input')),obj['revision']);canonical(obj)
    if not _same_json(obj,expected):raise ValueError('Report hash or recalculated content mismatch')
    return expected

# Small illustrative catalogue; never masquerade as exact OEM revisions.
BEARINGS=[Bearing(designation=name,family=f,bore_mm=d,outer_mm=D,width_mm=B,construction='open',reference='Учебный габаритный пример из методички; фактическое исполнение/OEM не подтверждено').model_dump(mode='json') for name,f,d,D,B in [('22220','spherical',100,180,46),('22212 EA','spherical',60,110,28),('6206','ball',30,62,16),('NU 210','cylindrical',50,90,20)]]
GREASES=[Grease(name='Учебный NLGI 2',nlgi='2',density=.9,reference='Условный материал, не TDS реальной марки').model_dump(mode='json'),Grease(name='WES 2026 — профиль NLGI 1',nlgi='1',density=.93,reference='DOI 10.5194/wes-11-3427-2026; 25°C; реология хранится отдельно, не универсальная').model_dump(mode='json')]

# Individual source-specific material records. Do not mix values from editions.
# A catalogue range is not a measured penetration; missing density remains None.
for row in [
 dict(name='SKF LGMT 2 — web 2026-12-01',nlgi='2',base_oil='Минеральное',thickener='Литиевый',nu40=110,nu100=10,t_min=-30,t_max=120,penetration_min=265,penetration_max=295,reference='SKF LGMT 2, technical data, просмотр 2026-12-01: https://www.skf.com/gr/products/lubrication-management/lubricants/general-purpose-nlgi2 ; nu100=10 в этой редакции. Типовые значения, уточнить TDS партии.'),
 dict(name='SKF LGEP 2 — MP/P8 12045/4 EN 2024',nlgi='2',base_oil='Минеральное',thickener='Литиевый',nu40=200,nu100=18,t_min=-20,t_max=110,penetration_min=265,penetration_max=295,reference='SKF PUB MP/P8 12045/4 EN, January 2024, p.2, сверена страница: https://cdn.skfmediahub.skf.com/api/public/0901d196800628c9/pdf_preview_medium/0901d196800628c9_pdf_preview_medium.pdf ; nu100=18 в этой редакции; другие каталоги/страницы указывают 16. Не усреднять.'),
 dict(name='SKF LGHP 2 — web 2026-12-01',nlgi='2-3',base_oil='Минеральное',thickener='Диуреа',nu40=96,nu100=10.5,t_min=-40,t_max=150,penetration_min=245,penetration_max=275,reference='SKF LGHP 2, technical data, просмотр 2026-12-01: https://www.skf.com/group/products/lubrication-management/lubricants/high-performance-high-temperature?Information=true ; NLGI 2–3 по источнику, не принудительно 2.'),
 dict(name='SKF LGLT 2 — web NO 2026-12-01',nlgi='2',base_oil='Синтетическое PAO',thickener='Литиевый',nu40=17,nu100=3.8,t_min=-50,t_max=110,penetration_min=265,penetration_max=295,reference='SKF LGLT 2, NO technical data, просмотр 2026-12-01: https://www.skf.com/no/products/lubrication-management/lubricants/low-temperature-extremely-high-speed ; 17/3.8 в этой записи, другие SKF product pages 18/4.5; уточнить TDS поставщика.'),
]:
    GREASES.append(Grease(**row,penetration_standard='DIN ISO 2137, 60 ходов, 0.1 мм').model_dump(mode='json'))
