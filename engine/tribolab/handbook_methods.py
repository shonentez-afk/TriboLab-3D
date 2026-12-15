"""Handbook coverage, revision 3. No embedded fabricated nomograms.

New OEM-specific formula cards are draft/manual-source until independently
reviewed; source-dependent manual inputs always require explicit provenance.
Analytical planning is not an OEM norm. Legacy revisions are kept in multicalc.
"""
from math import prod, floor, ceil, sqrt
from .handbook_sources import SOURCES


# Handbook §19–20, draft transcription, not a digitized OEM curve. Rows with
# absent limits deliberately return no result. Load bands are conservative.
SKF_ROWS={
 'ball':(('ball','angular','self_aligning'),1,500,400,300),
 'cyl_floating':(('cylindrical',),1.5,450,300,150),
 'cyl_locating':(('cylindrical',),2,300,200,100),
 'cyl_axial':(('cylindrical',),4,200,120,60),
 'cyl_full':(('cylindrical',),4,None,None,20),
 'needle_cage':(('needle',),3,350,200,100),
 'tapered':(('tapered',),2,350,300,200),
 'srb_213_222_238_239':(('spherical',),2,350,200,100),
 'srb_223_230_231_232_240_248_249':(('spherical',),2,250,150,80),
 'srb_241':(('spherical',),2,150,80,50),
 'srb_axial':(('spherical',),6,150,50,30),
 'srb_large_238_239':(('spherical',),2,230,130,65),
 'srb_large_230_231_232_240_248_249':(('spherical',),2,170,100,50),
 'srb_large_241':(('spherical',),2,100,50,30),
 'thrust_ball':(('thrust',),2,200,150,100),
 'thrust_cyl_needle':(('thrust',),10,100,60,30),
 'thrust_spherical':(('thrust',),4,200,120,60),
}


def cards(card, num, choice, field_text, revision):
    out=[]
    proof=field_text('reading_ref','Источник: редакция, страница, строка/график и условия')
    vol=lambda k,l: num(k,l,'cm3',0,1e8)
    mass=lambda k,l: num(k,l,'g',0,1e8)
    hours=lambda k,l: num(k,l,'h',.001,1e7)
    factor=lambda k,l: num(k,l,'1',.0001,10)
    fraction=lambda k,l,lo=0,hi=100: num(k,l,'%',lo,hi)
    yes=lambda k,l: choice(k,l,['no','yes'])
    def add(id,title,kind,unit,section,source,formula,fields,*,basis=None,needs=(),status='methodology_draft',notes='',handler=None):
        # Source URLs are handbook references, not verified by the mere import.
        loc=f'Методичка, §{section}; '+(f'ссылка [{source:02d}] (сверить оригинал)' if source else 'инженерная арифметика')
        fields=list(fields)+([] if status=='analytical' else [proof])
        d=card(id,title,kind,unit,SOURCES.get(source),loc,formula,fields,basis=basis or id,status=status,needs=needs,notes=notes or 'Уточнить оригинальную редакцию, конструкцию и область применения; не норма.',handler='handbook:'+str(handler or id))
        out.append({**d,'revision':revision})
    open_= ('open_serviceable',)
    dens=('density',)
    opend=open_+dens
    # Separate manufacturer fill ranges. Percentages describe the specified free volume only.
    for id,title,src,lo,hi,note in [
        ('Q-NSK-INIT','NSK: первичная заправка',6,100/3,200/3,'При n≤0,5 nmax: 50–66,67%; выше: 33,33–50%. Проверить каталожную границу.'),
        ('Q-SNR-FILL','SNR: первичная заправка внутренней полости',8,20,30,'Не включает отдельную боковую полость.'),
        ('Q-NACHI-FILL','NACHI: доля свободного объёма',11,33,50,'Ориентировочная доля; область точного объёма сверяется в оригинале.'),
        ('Q-JTEKT-FILL','JTEKT: первичная заправка',12,100/3,50,'Обычные условия; отдельный низкоскоростной вариант.'),
        ('Q-JTEKT-FILL-LOW','JTEKT: специальная тихоходная заправка',12,200/3,100,'Только конкретный разрешённый тихоходный режим.'),
    ]:
        fields=[vol('volume','Свободный объём подшипника'),fraction('fraction','Доля заполнения',lo,hi)]
        if id=='Q-NSK-INIT':fields.append(num('nmax','Предельные обороты изделия','rpm',.01,1e7))
        if id.endswith('LOW'):fields.append(yes('low_speed','Низкая скорость и условия подтверждены'))
        add(id,title,'initial_mass','g','8',src,'G=ρ Vb φ',fields,needs=opend,notes=note,handler='fill')
    add('Q-KOYO-INSERT-FACTORY','Koyo insert: объём заводской заправки','factory_fill_mass','g','8',13,'G=ρ Vb φ',[vol('volume','Свободный объём'),fraction('fraction','Доля по каталогу',30,35),yes('insert','Точное исполнение insert подтверждено')],needs=dens,notes='Оценка заводской заправки, не инструкция вскрывать изделие.',handler='factoryfill')
    # Bearing vs housing vs seal amounts are kept separate.
    assembly_fields=[vol('bearing_volume','Свободный объём подшипника'),fraction('bearing_fraction','Заполнение подшипника'),vol('housing_volume','Свободная полость корпуса вне подшипника'),fraction('housing_fraction','Заполнение корпуса'),mass('additional_mass','Отдельные дополнительные полости, не учтённые выше')]
    add('Q-ASSEMBLY-FILL','Общая заправка подшипника, корпуса и отдельных полостей','initial_mass','g','10',None,'G=ρ(Vb φb+Vh φh)+Gдоп',assembly_fields+[yes('distinct_zones','Полости не пересекаются и не учтены дважды')],needs=opend,status='analytical',handler='assembly')
    for id,title,src,lo,hi,note in [
        ('Q-SNL-LOW','SKF SNL: заполнение тихоходного загрязнённого узла',29,70,80,'Только низкая скорость и сильное загрязнение при разрешении OEM.'),
        ('Q-SNV-FILL','Schaeffler SNV: заправка корпуса',31,60,60,'Таблица 5; полный подшипник, 60% корпуса.'),
        ('Q-SNCD-FILL','NTN-SNR SNCD: заправка корпуса',16,60,60,'Около 60% корпуса, отдельная схема распределения.'),
        ('Q-SNR-HOUSING-FILL','SNR: соседняя полость корпуса',8,50,50,'Только указанная в источнике рядом расположенная полость; не общая заправка.'),
    ]:
        fs=[vol('housing_volume','Свободная полость корпуса'),fraction('housing_fraction','Доля корпуса',lo,hi),yes('specific_housing','Точное исполнение и условия подтверждены')]
        if id!='Q-SNR-HOUSING-FILL':fs+=[vol('bearing_volume','Свободный объём подшипника'),mass('additional_mass','Отдельные полости, не включённые в Vb/Vh')]
        add(id,title,'initial_mass','g','8,10',src,'G=ρ(Vb+Vh φh)+Gдоп' if id!='Q-SNR-HOUSING-FILL' else 'Gh=ρ Vh φh',fs,needs=opend,notes=note,handler='oem_housing')
    add('Q-SEAL-FILL','Отдельная заправка уплотнения по известному объёму','seal_fill_mass','g','10,12',None,'G=ρ Vseal φ',[vol('volume','Отдельная полость уплотнения'),fraction('fraction','Доля заполнения'),yes('distinct_zone','Не входит в массу подшипника или корпуса')],needs=dens,status='analytical',notes='Не норма подшипника; требуются фактические данные уплотнения.',handler='seal_fill')
    for unit,id in [('g','Q-SNR-INIT'),('cm3','Q-SNR-INIT-VOLUME')]:
        add(id,'SNR: приближённая первичная заправка ('+unit+')','initial_mass' if unit=='g' else 'initial_volume',unit,'9',8,'Q=0.005 D B × f',[choice('increase','Увеличение, только при подтверждённом отводе',['base','plus20']),yes('unit_confirmed','Единица именно в этой редакции подтверждена'),yes('escape_confirmed','Свободный отвод подтверждён')],needs=open_,notes='Источник/методичка допускают разные трактовки единиц. Не считать граммы равными см³. Выбрать только подтверждённую карточку.',handler='snr_init')
    calendar=choice('period','Категория интервала',['week','month','year'])
    add('Q-FAG','FAG: количество по категории интервала','relube_mass','g','13',5,'G=k D B',[calendar,yes('interval_approved','Интервал обоснован'),yes('escape_confirmed','Технология и отвод подтверждены')],needs=open_,notes='Архивный WL 81 115/4 EA. Категории дискретные, не интерполировать.',handler='calendar')
    add('Q-KLUBER','Klüber/GfT: объём по категории интервала','relube_volume','cm3','14',19,'V=k D B',[calendar,yes('interval_approved','Интервал обоснован')],needs=open_,status='text_reviewed',notes='B013002002 (06.14), p.13, M1: текст оригинала сверён, снимок страницы недоступен. Loss lubrication; объём, масса только через плотность.',handler='calendar')
    add('Q-NSK-SAF','NSK SAF: количество по категории/специальному режиму','relube_mass','g','13',18,'G=k D B',[choice('period','Категория/режим',['week','month','year','conservative','special']),yes('saf','Конкретный SAF и руководство подтверждены'),yes('escape_confirmed','Свободный отвод или контролируемая подача подтверждены'),yes('interval_approved','Интервал обоснован')],needs=open_,handler='calendar')
    add('Q-RENEW-ASSEMBLY','Полная замена общей заправки','initial_mass','g','15',None,'G=ρ(Vb φb+Vh φh)+Gдоп',assembly_fields+[yes('distinct_zones','Полости раздельны'),yes('old_removed','Старая смазка удалена')],needs=opend,status='analytical',handler='assembly')
    add('Q-PURGE','Обновление с вытеснением (FAG/Schaeffler/Klüber)','relube_mass','g','15',3,'G=k Gобычн',[mass('dose','Подтверждённая обычная порция'),num('multiplier','Выбранный множитель','1',1,3),yes('escape_confirmed','Свободный отвод подтверждён'),yes('procedure_confirmed','Утверждённая технология/критерий прекращения')],needs=open_,notes='До трёх — предел, не автоматическая инструкция.',handler='purge')
    add('Q-GL1','Schaeffler GL1: пополнение крупногабаритного подшипника','relube_mass','g','15',20,'G=Gперв φ',[mass('initial_mass','Первоначальная подтверждённая заправка'),fraction('fraction','Доля',50,80),yes('exact_gl1','Конкретная конструкция GL1 подтверждена')],needs=open_,notes='Пустая магистраль учитывается отдельно.',handler='gl1')
    for id,title,unit,src in [('Q-FAG-STANDSTILL','FAG: после многолетнего простоя','g',5),('Q-KLUBER-STANDSTILL','Klüber: после многолетнего простоя','cm3',19)]:
        add(id,title,'relube_mass' if unit=='g' else 'relube_volume',unit,'15',src,'Q=0.01 D B',[yes('standstill_confirmed','Специальные условия простоя подтверждены'),yes('escape_confirmed','Свободный отвод подтверждён'),yes('procedure_confirmed','Технология обновления подтверждена')],needs=open_,handler='standstill')
    add('PLAN-FEED-DAILY','Средняя подача, расход и срок картриджа','average_feed','g/h','16,36',None,'q=G/t; Gсут=q H; tкарт=Gкарт/q',[mass('dose','Подтверждённая доза'),hours('interval','Интервал работы'),num('hours_day','Часы подачи в сутки','h',.001,24),mass('cartridge','Полезная масса картриджа'),num('operating_hours','Наработка за год','h',0,8784),field_text('basis_ref','Источник дозы и интервала')],status='analytical',handler='daily')
    add('Q-SKF-CONTINUOUS','SKF: специальная непрерывная подача','continuous_feed_mass','g/h','16',24,'q=k D B ×10⁻⁴',[num('k','Коэффициент по каталогу','1',.3,.5),yes('continuous_confirmed','Конструкция и непрерывная подача разрешены'),yes('escape_confirmed','Отвод подтверждён')],needs=open_,handler='continuous_skf')
    add('Q-KLUBER-CONTINUOUS','Klüber: особые короткие интервалы','continuous_feed_volume','cm3/h','16',19,'qV=k Vb',[vol('volume','Свободный объём'),num('k','Коэффициент из источника','1/h',.5,20),yes('continuous_confirmed','Специальный режим подтверждён'),yes('escape_confirmed','Отвод подтверждён')],needs=open_,status='text_reviewed',notes='Klüber B013002002 (06.14), p.14, M2; текст сверен, только специальные очень короткие интервалы.',handler='continuous_volume')
    add('Q-SCHAEFFLER-HOT-FEED','Schaeffler: специальная высокотемпературная подача','continuous_feed_volume','cm3/h','16',3,'qV=Vb φ/100',[vol('volume','Свободный объём'),fraction('fraction','Процент объёма в час',1,2),yes('continuous_confirmed','Высокотемпературный режим подтверждён'),yes('escape_confirmed','Отвод подтверждён')],needs=open_,handler='continuous_percent')
    # No assumption of missing FAG units. Keep explicit separate blocker.
    add('Q-FAG-CONTINUOUS','FAG WL: специальные непрерывные режимы','continuous_feed_mass','','16',5,'—',[],status='blocked_source',notes='Уточнить формулу и систему единиц оригинального WL; не переносить из Klüber.',handler='blocked')
    # Manual graph values with trace. No digitized curves or default coefficients.
    sc=[hours('base_interval','t₀, с оригинальной диаграммы'),num('kf','kf точного типа','1',.001,100),num('c0_p','C₀/P','1',.001,1e6)]+[factor(k,l) for k,l in [('kt','K_T'),('kp','K_P'),('kr','K_R'),('ku','K_U'),('ks','K_S')]]+[yes('scope_confirmed','Исключённые условия отсутствуют')]
    for id,title,kind,mul in [('T-SCHAEFFLER-LIFE','Schaeffler: ресурс смазки','grease_service_life',1),('T-SCHAEFFLER','Schaeffler: интервал пополнения','relube_interval',.5)]:
        add(id,title,kind,'h','21,22',3,'t=t₀ KT KP KR KU KS'+(' ×0.5' if mul==.5 else ''),sc,needs=open_+('rpm_positive',),status='manual_source',notes='C₀/P, не C/P; коэффициенты из одного источника. Не применять при прямом поступлении воды, постоянной потере смазки и исключённых режимах.',handler='schaeffler')
    add('T-FAG-LEGACY','FAG WL: интервал по известному ресурсу','relube_interval','h','21',5,'tf=φ tG',[hours('life','Подтверждённый ресурс смазки'),fraction('fraction','Доля ресурса',50,70)],needs=open_,status='manual_source',handler='life_fraction')
    add('T-NSK','NSK: интервал открытого подшипника','relube_interval','h','28',6,'tf=t₀ KT KP',[hours('base_interval','t₀, с оригинальной диаграммы'),num('load_ratio','P/C','1',0,1),num('kp','KP по таблице точного типа','1',.45,1.5)],needs=open_+('rpm_positive',),status='manual_source',notes='KP вручную, не округлять P/C до табличной строки. KT=1 до 70°C, выше ×0.5/15°C.',handler='nsk_interval')
    add('T-NSK-SELF-LUBE','NSK Self-Lube: интервал','relube_interval','h','28',26,'tf=tG/3',[hours('life','Ресурс именно обслуживаемого узла'),yes('insert_confirmed','Точное Self-Lube подтверждено')],needs=('rpm_positive',),status='manual_source',handler='insert_life')
    add('T-KOYO-INSERT','JTEKT/Koyo Insert Bearing Units: интервал','relube_interval','h','29',13,'tf=φ tG',[hours('life','Ресурс именно обслуживаемого узла'),fraction('fraction','Доля ресурса',25,100/3),yes('insert_confirmed','Точное исполнение подтверждено')],needs=('rpm_positive',),status='manual_source',handler='insert_life')
    add('T-NACHI','NACHI: интервал по оригинальной диаграмме','relube_interval','h','29',11,'tf=t_graph',[hours('base_interval','Интервал с Fig.8.37'),yes('scope_confirmed','Тип, скорость, диаметр и температура соответствуют графику')],needs=open_+('rpm_positive',),status='manual_source',handler='graph')
    gft=[hours('f10','F10 данной смазки по испытаниям/графику')]+[factor(k,l) for k,l in [('f1','F1 загрязнение'),('f2','F2 динамика'),('f5','F5 наружное кольцо'),('f6','F6 установка')]]+[yes('other_factors_accounted','Остальные поправки равны 1 либо уже учтены в F10; источник подтверждает')]
    add('T-GFT-KLUBER','GfT/Klüber: ресурс конкретной смазки','grease_service_life','h','30',19,'F10actual=F10 F1 F2 F5 F6',gft,needs=('rpm_positive',),status='manual_source',handler='gft')
    add('T-GFT-INTERVAL','GfT/Klüber: интервал по ресурсу','relube_interval','h','30',19,'tf=φ F10 F1 F2 F5 F6',gft+[fraction('fraction','Доля ресурса',50,70)],needs=open_+('rpm_positive',),status='manual_source',handler='gft')
    full_gft=[hours('f10','F10 по кривой конкретной смазки')]+[factor(k,l) for k,l in [('kn','Kn скорость'),('kb','KB конструкция'),('f1','F1'),('f2','F2'),('f3','F3'),('f4','F4'),('f5','F5'),('f6','F6')]]+[yes('scope_confirmed','Все значения из одной применимой редакции') ]
    add('T-KLUBER-F10Q','Klüber: полный теоретический ресурс F10q','grease_service_life','h','30',19,'F10q=F10 Kn KB F1 F2 F3 F4 F5 F6',full_gft,needs=('rpm_positive',),status='manual_source',notes='Оригинал Klüber 06.14 p.16–17 и 12.20 p.10–12: текст формулы сверен. Не подменять полную формулу упрощённой. Коэффициенты и кривые вручную.',handler='gft_full')
    add('L-SKF-GPF','SKF: ресурс L10 по оригинальной диаграмме GPF','sealed_grease_life','h','31',22,'L10=Lgraph·Kload',[num('gpf','GPF именно заводской смазки','1',.001,100),hours('base_interval','L10 с оригинальной диаграммы'),factor('load_factor','Поправка по нагрузке'),yes('scope_confirmed','Исполнение, материал и диапазон подтверждены')],needs=('sealed_ball','rpm_positive','grease_compatible'),status='manual_source',notes='GPF не NLGI. L10 смазки, не L10 металла. График и поправка из одного источника.',handler='gpf')
    add('L-SKF-GPF-L1','SKF: оценка L1 по известному L10','sealed_grease_life','h','31',22,'L1≈L10/2.7',[hours('l10','Подтверждённый L10 смазки'),yes('scope_confirmed','Статистическое соотношение применимо')],needs=('sealed_ball','grease_compatible'),handler='l1')
    add('L-NACHI','NACHI: ресурс заводской литиевой минеральной смазки','sealed_grease_life','h','33',11,'L=10^((.018r−.025)T−2.77r+6.3)',[num('nmax','Предельная частота точного закрытого изделия','rpm',.001,1e7),num('r_limit','Верхняя граница r по источнику','1',.25,1),num('temperature_limit','Верхняя T по источнику','°C',30,500),yes('mineral_lithium','Именно соответствующая заводская литиевая/минеральная смазка')],needs=('sealed_ball','rpm_positive','grease_compatible'),notes='Формула из методички; верхние границы должны быть подтверждены оригиналом. Не выдавать интервал пополнения.',handler='nachi_life')
    add('T-SKF-PRECISION-MANUAL','SKF: интервал прецизионного подшипника по каталогу','relube_interval','h','34',23,'t=t₀∏Cᵢ',[hours('base_interval','Базовый интервал по источнику')]+[factor('c'+str(i),'C'+str(i)+' по оригинальной таблице') for i in range(1,9)],needs=open_+('rpm_positive',),status='manual_source',notes='Проверить, что редакция предусматривает именно произведение выбранных поправок; только подтверждённая модель. Никаких коэффициентов по умолчанию.',handler='precision')
    # OEM direct values, not reverse-engineering closed algorithms.
    for id,title,src,kind,unit in [('Q-OEM-RELUBE','OEM: доза из таблицы конкретного узла (REITZ/ABB/Timken/SKF и др.)',None,'relube_mass','g'),('T-OEM-RELUBE','OEM: интервал из таблицы конкретного узла',None,'relube_interval','h'),('Q-OEM-INITIAL','OEM: первоначальная/полная заправка по таблице',None,'initial_mass','g'),('Q-OEM-SEAL','OEM: отдельная норма уплотнения',None,'seal_fill_mass','g'),('Q-TIMKEN-RESULT','Timken: результат оригинального Engineering Tool',15,'relube_mass','g')]:
        add(id,title,kind,unit,'12,35',src,'Q=Q_OEM' if unit=='g' else 't=t_OEM',[num('value','Значение оригинала',unit,.001,1e8),field_text('equipment','Оборудование, модель, исполнение, точка'),yes('scope_confirmed','Операция, режим, единицы и точное исполнение совпадают')],needs=(),status='manual_source',notes='Ручная запись подтверждённого результата источника, не воспроизведение закрытого алгоритма.',handler='oem')
    add('Q-ABB-DAILY','ABB: подача по подтверждённой таблице двигателя','daily_feed_mass','g/day','35',25,'Gсут=k·24·G/t',[mass('dose','Доза конкретной стороны DE/NDE'),hours('interval','Интервал по руководству'),choice('system','Исполнение системы',['single','central_approved']),field_text('equipment','Модель, габарит, полюсы, частота, сторона'),yes('system_confirmed','Условие и множитель именно этого руководства подтверждены')],needs=(),status='manual_source',handler='abb')
    add('PLAN-WORK','План моточасов и окно ППР','relube_interval','h','36',None,'tдн=tf/H; N=Hгод/tf; Gгод=N·G·Nопор',[hours('interval','Интервал в моточасах'),num('hours_day','Средняя наработка в сутки','h',.001,24),num('annual_hours','Годовая наработка','h',0,8784),mass('dose','Доза одной опоры'),num('supports','Число одинаковых опор','1',1,100000),num('ppr_days','Цикл ППР, календарные сутки','day',.001,365),field_text('basis_ref','Основание дозы и интервала')],status='analytical',handler='work')
    add('PLAN-STROKE','Калибровка шприца и число ходов','stroke_count','1','36',None,'gход=(mпосле−mдо)/N; Nдоза=G/gход',[mass('before','Масса тары до'),mass('after','Масса после серии'),num('strokes','Число полных ходов при калибровке','1',1,100000),mass('dose','Необходимая доза'),mass('tolerance','Допуск по массе')],status='analytical',handler='stroke')
    add('T-STLE-CATEGORIES','STLE: полный набор категорий поправок','relube_interval','h','23,24',9,'tf=FD FT FC FM FV FP [14·10⁶/(n√d)−4d]',[num('housing_temp','Измеренная температура корпуса','°C',-100,500),choice('dust','Пыль',['light_nonabrasive','heavy_nonabrasive','light_abrasive','heavy_abrasive']),choice('moisture','Влажность',['below80','80to90','condensation','water']),num('peak_vibration','Пиковая виброскорость (не RMS)','mm/s',0,1e4),choice('orientation','Ориентация',['horizontal','45deg','vertical'])],needs=open_+('rpm_positive',),notes='Таблица из методички, исходные рисунки STLE не подтверждены визуально; PLV по dm приближённо. Граничные категории консервативны.',handler='stle_categories')
    add('PLAN-VOLUME-RATE','Пересчёт массовой подачи в объёмную','average_feed_volume','cm3/h','16',None,'qV=qG/ρ',[num('mass_rate','Средняя массовая подача','g/h',0,1e8),field_text('basis_ref','Основание и режим подачи')],needs=dens,status='analytical',handler='volume_rate')
    add('T-DUTY-4','Переменный режим: до четырёх интервалов','relube_interval','h','34',23,'tf=100/Σ(ai/ti)',[f for i in range(1,5) for f in (num('a'+str(i),'Доля режима '+str(i),'%',0,100),hours('t'+str(i),'Интервал режима '+str(i)))]+[yes('scope_confirmed','Модель накопления применима ко всем режимам')],status='manual_source',handler='duty4')
    add('PLAN-SNR-PAIR','SNR: проверенный интервал и доза в одной карточке','relube_interval','h','26',8,'tf=Fb Te Ta Tt; G=c D B',[hours('fb','Fb с исходной диаграммы')]+[factor(k,k) for k in ('te','ta','tt')]+[num('c','c из диаграммы дозы','g/mm2',.0000001,1),yes('pair_confirmed','Обе диаграммы относятся к одному сценарию и редакции')],needs=open_+('rpm_positive',),status='manual_source',handler='snr_pair')
    add('Q-NACHI-INIT-CONVERT','NACHI: пересчёт справочного объёма на другую плотность','initial_mass','g','9',11,'G=(d^2.5/k) ρ/0.9',[yes('same_volume','Неизменный объём и допустимость пересчёта подтверждены')],needs=opend,notes='Инженерный пересчёт, не норма NACHI; исходная формула для плотности 0.9.',handler='nachi_convert')
    add('PLAN-EQUIVALENT-LOAD','Эквивалентная динамическая нагрузка по каталожным X, Y','equivalent_load','kN','4',None,'P=X Fr+Y Fa',[num('fr','Радиальная нагрузка','kN',0,1e7),num('fa','Осевая нагрузка','kN',0,1e7),num('x','X по строке каталога','1',0,10),num('y','Y по строке каталога','1',0,100),field_text('basis_ref','Источник X/Y/e и условия')],status='analytical',handler='load')
    add('L-FATIGUE-BASE','Базовая усталостная долговечность L10h (не ресурс смазки)','fatigue_life','h','4',None,'L10h=10^6/(60 n) (C/P)^p',[num('c','Динамическая грузоподъёмность C','kN',.0001,1e7),num('p','Эквивалентная динамическая нагрузка P','kN',.0001,1e7),choice('exponent','Подтверждённая группа',['ball','roller']),field_text('basis_ref','Каталог и область применимости')],needs=('rpm_positive',),status='analytical',notes='Не интервал пополнения. Базовая оценка, без модифицированных коэффициентов ресурса.',handler='fatigue')
    add('T-SKF-CHECKED','SKF: номограмма, выбор b_f и проверка скоростной области','relube_interval','h','18,19,20',1,'A=n dm; X=A b_f; tf=t0 KT Kenv Kpos Ksize Kcage Kfull',[choice('row','Точная строка таблицы b_f',list(SKF_ROWS)),num('c_p','C/P, динамическая грузоподъёмность','1',4,1e6),num('nmax','Предельные обороты изделия','rpm',.01,1e7),hours('base_interval','t0 с оригинальной диаграммы'),choice('ring_rotation','Вращение',['inner','outer_confirmed']),choice('orientation','Ориентация',['horizontal','vertical']),yes('cold_extension','Разрешено увеличение ниже 70°C'),yes('cage_reduction','Требуется уменьшение для конкретного сепаратора'),num('environment_factor','Прочие подтверждённые влияния, без повторного учёта','1',.0001,1),yes('row_confirmed','Строка, нагрузка, Fa/Fr/e и ограничения оригинала подтверждены')],needs=open_+('rpm_positive',),status='manual_source',notes='Таблица §19–20 из методички, не автоматическая оцифровка. Для промежуточного C/P консервативная колонка 4/8/15; согласовать источник, значения отсутствуют для CARB и некоторых специальных исполнений.',handler='skf_checked')
    add('T-KLUBER-F10Q-INTERVAL','Klüber: интервал по полному ресурсу F10q','relube_interval','h','30',19,'tf=φ F10q',[hours('life','F10q из полной карточки или оригинала'),fraction('fraction','Доля ресурса',50,70)],needs=open_,status='manual_source',handler='life_fraction')
    add('Q-FAG-LIMITED','FAG: ограниченное пополнение без свободного отвода','relube_mass','g','13',5,'G=G_confirmed',[mass('value','Допустимая ограниченная порция по руководству'),field_text('equipment','Конкретный узел/доступное пространство'),yes('scope_confirmed','Обоснование ограниченной подачи и технология подтверждены')],needs=open_,status='manual_source',notes='Не применять календарный коэффициент вытеснения при отсутствии свободного отвода. Ручная норма, не восстановленная формула.',handler='oem')
    add('Q-KLUBER-PURGE-VOLUME','Klüber: обновление с вытеснением в объёмных единицах','relube_volume','cm3','14,15',19,'V=k Vобычн',[vol('dose','Подтверждённая порция в см³'),num('multiplier','Выбранный множитель','1',1,3),yes('escape_confirmed','Свободный отвод подтверждён'),yes('procedure_confirmed','Утверждённая технология/критерий прекращения')],needs=open_,status='text_reviewed',notes='B013002002 (06.14), p.13: M1, допустимое повышение до трёх раз; не автоматическая инструкция.',handler='purge')
    add('PLAN-SKF-RENEW','SKF: контроль числа пополнений до рассмотрения обновления','maintenance_review','1','15',2,'Nremaining=max(0,Nlimit−Ndone)',[num('limit','Подтверждённая граница рассмотрения обновления','1',3,5),num('done','Фактическое число пополнений','1',0,100000),yes('scope_confirmed','Применимость условия и технология подтверждены')],needs=open_,status='manual_source',notes='Только напоминание о технической оценке обновления; не обязательная автоматическая замена и не указание качать смазку.',handler='renew_review')
    return out


def execute(x, c, p, res, require, Missing, *, formula_only=False):
    """Returns a scalar; all fields already strictly validated by multicalc.params."""
    id=c['id'];h=c['handler'].split(':',1)[1];b=x.bearing;g=x.grease;rho=g.density;n=x.rpm;T=x.temperature_c;d=b.bore_mm;D=b.outer_mm;B=b.width_mm;dm=(d+D)/2 if d is not None and D is not None else None
    trace=res['trace'];trace.append(dict(p))
    def yes(k):
        if not formula_only:require(p.get(k)=='yes',k+' — требуется подтверждение')
    def positive(k):require(p[k]>0,k+' — требуется положительное значение')
    def assembly_check():
        # This is manual source confirmation for the methods pass; P2-B adds the
        # explicit assembly/port selection contract. No volume from render mesh.
        if not formula_only:require(b.housing_applicable,'Конструкция корпуса должна быть подтверждена')
    def volume_equiv(v):
        if rho is not None:res['mass_equivalent_g']=v*rho
        return v
    if h in ('fill','factoryfill','seal_fill'):
        positive('volume')
        if id=='Q-NSK-INIT':
            require(n<=p['nmax'],'Рабочие обороты выше предельных');lo,hi=(50,200/3) if n<=.5*p['nmax'] else (100/3,50);require(lo<=p['fraction']<=hi,'Доля не соответствует отношению скоростей NSK')
        if id.endswith('LOW'):yes('low_speed')
        if h=='factoryfill':
            yes('insert')
            if not formula_only:require(b.construction=='sealed','Только подтверждённое заводское заполнение закрытого insert')
        if h=='seal_fill':yes('distinct_zone');assembly_check()
        return rho*p['volume']*p['fraction']/100
    if h=='assembly':
        assembly_check();yes('distinct_zones');positive('bearing_volume')
        if p.get('fill_mode')!='zones':positive('housing_volume')
        if id=='Q-RENEW-ASSEMBLY':yes('old_removed')
        gb=rho*p['bearing_volume']*p['bearing_fraction']/100;gh=rho*p['housing_volume']*p['housing_fraction']/100;trace.append(dict(bearing_g=gb,housing_g=gh,additional_g=p['additional_mass']));return gb+gh+p['additional_mass']
    if h=='oem_housing':
        assembly_check();yes('specific_housing');positive('housing_volume');gh=rho*p['housing_volume']*p['housing_fraction']/100
        if id=='Q-SNR-HOUSING-FILL':return gh
        positive('bearing_volume');gb=rho*p['bearing_volume'];trace.append(dict(bearing_g=gb,housing_g=gh,additional_g=p['additional_mass']));return gb+gh+p['additional_mass']
    if h=='snr_init':
        yes('unit_confirmed');require(b.width_kind=='B','Требуется ширина B');f=1
        if p['increase']=='plus20':yes('escape_confirmed');f=1.2
        v=.005*D*B*f
        return volume_equiv(v) if c['unit']=='cm3' else v
    if h=='calendar':
        require(b.width_kind=='B','Требуется ширина B');yes('interval_approved')
        if id=='Q-FAG':yes('escape_confirmed')
        if id=='Q-NSK-SAF':
            assembly_check();yes('saf')
            yes('escape_confirmed')
        k={'week':.002,'month':.003,'year':.004,'conservative':.005,'special':.001}[p['period']];v=k*D*B;trace.append(dict(k=k,D=D,B=B))
        return volume_equiv(v) if c['unit']=='cm3' else v
    if h=='purge':
        positive('dose');yes('escape_confirmed');yes('procedure_confirmed');v=p['dose']*p['multiplier'];return volume_equiv(v) if c['unit']=='cm3' else v
    if h=='gl1':positive('initial_mass');yes('exact_gl1');return p['initial_mass']*p['fraction']/100
    if h=='standstill':
        require(b.width_kind=='B','Требуется ширина B');yes('standstill_confirmed');yes('escape_confirmed');yes('procedure_confirmed');v=.01*D*B;return volume_equiv(v) if c['unit']=='cm3' else v
    if h=='daily':
        positive('dose');positive('cartridge');q=p['dose']/p['interval'];res['planning']=dict(daily_g=q*p['hours_day'],cartridge_feed_hours=p['cartridge']/q,cartridge_days=p['cartridge']/q/p['hours_day'],annual_average_g=q*p['operating_hours']);return q
    if h.startswith('continuous_'):
        yes('continuous_confirmed');yes('escape_confirmed')
        if h=='continuous_skf':require(b.family=='spherical' and b.width_kind=='B','Только соответствующий сферический подшипник');return p['k']*D*B*1e-4
        positive('volume');v=p['volume']*(p['k'] if h=='continuous_volume' else p['fraction']/100);return v
    if h=='schaeffler':
        yes('scope_confirmed');base=p['base_interval']*prod(p[k] for k in ('kt','kp','kr','ku','ks'));trace.append(dict(n_dm_kf=n*dm*p['kf'],corrected_life_h=base));return base*(.5 if id=='T-SCHAEFFLER' else 1)
    if h=='life_fraction':return p['life']*p['fraction']/100
    if h=='nsk_interval':
        require(b.family in ('ball','cylindrical','tapered','spherical'),'Тип вне таблицы NSK');require(p['kp'] in (.45,.65,1,1.5),'KP должен соответствовать подтверждённой строке');limit={'ball':.15,'cylindrical':.13,'tapered':.13,'spherical':.16}[b.family];require(p['load_ratio']<=limit,'P/C выше приведённой области');ft=2**(-max(T-70,0)/15);trace.append(dict(KT=ft));return p['base_interval']*ft*p['kp']
    if h=='insert_life':
        assembly_check()
        if not formula_only:require(b.serviceable,'Обслуживаемый узел')
        yes('insert_confirmed');return p['life']*(1/3 if id=='T-NSK-SELF-LUBE' else p['fraction']/100)
    if h=='graph':yes('scope_confirmed');return p['base_interval']
    if h=='gft':
        yes('other_factors_accounted');v=p['f10']*prod(p[k] for k in ('f1','f2','f5','f6'));trace.append(dict(F10_actual=v));return v*(p['fraction']/100 if 'fraction' in p else 1)
    if h=='gft_full':yes('scope_confirmed');return p['f10']*prod(p[k] for k in ('kn','kb','f1','f2','f3','f4','f5','f6'))
    if h=='gpf':yes('scope_confirmed');trace.append(dict(n_dm=n*dm));return p['base_interval']*p['load_factor']
    if h=='l1':yes('scope_confirmed');return p['l10']/2.7
    if h=='nachi_life':
        yes('mineral_lithium');r=max(.25,n/p['nmax']);t=max(30,T);require(r<=p['r_limit'] and t<=p['temperature_limit'],'За подтверждённым диапазоном модели');trace.append(dict(r=r,T_used=t));return 10**((.018*r-.025)*t-2.77*r+6.3)
    if h=='precision':require(b.family in ('angular','cylindrical'),'Только подтверждённая прецизионная конструкция');return p['base_interval']*prod(p['c'+str(i)] for i in range(1,9))
    if h=='oem':
        yes('scope_confirmed')
        if not formula_only and c['kind'] in ('relube_mass','relube_interval'):require(b.serviceable,'Обслуживаемый узел')
        if id=='Q-OEM-SEAL':assembly_check()
        return p['value']
    if h=='abb':
        yes('system_confirmed')
        if not formula_only:require(b.serviceable,'Обслуживаемый узел')
        positive('dose');k=3 if p['system']=='central_approved' else 1;trace.append(dict(k=k));return k*24*p['dose']/p['interval']
    if h=='work':
        require(p['supports'].is_integer(),'Число опор должно быть целым');days=p['interval']/p['hours_day'];cycles=floor(days/p['ppr_days']);nops=p['annual_hours']/p['interval'];res['planning']=dict(interval_days=days,ppr_cycles=cycles,ppr_days=cycles*p['ppr_days'],remaining_hours=p['interval']-cycles*p['ppr_days']*p['hours_day'],operations_per_support_average=nops,annual_average_g=nops*p['dose']*p['supports']);return p['interval']
    if h=='stroke':
        require(p['strokes'].is_integer(),'Число ходов калибровки должно быть целым');require(p['after']>p['before'],'Масса после должна превышать исходную');gstroke=(p['after']-p['before'])/p['strokes'];v=p['dose']/gstroke;down,up=floor(v),ceil(v);res['planning']=dict(g_per_stroke=gstroke,floor_strokes=down,ceil_strokes=up,floor_mass=down*gstroke,ceil_mass=up*gstroke,floor_within_tolerance=abs(down*gstroke-p['dose'])<=p['tolerance'],ceil_within_tolerance=abs(up*gstroke-p['dose'])<=p['tolerance']);return v
    if h=='stle_categories':
        fd={'ball':10,'cylindrical':5,'needle':5,'tapered':1,'spherical':1}.get(b.family);require(fd is not None,'Тип вне таблицы FD');limit=140000 if b.family=='spherical' else 300000;require(n*dm<=limit,'PLV выше области');base=14e6/(n*sqrt(d))-4*d;require(base>0,'Неположительный интервал');th=p['housing_temp'];ft=1 if th<65.6 else .5 if th<79.4 else .2 if th<93.3 else .1
        fc={'light_nonabrasive':1,'heavy_nonabrasive':.7,'light_abrasive':.4,'heavy_abrasive':.2}[p['dust']];fm={'below80':1,'80to90':.7,'condensation':.4,'water':.1}[p['moisture']];vv=p['peak_vibration'];fv=1 if vv<5.08 else .6 if vv<10.16 else .3;fp={'horizontal':1,'45deg':.5,'vertical':.3}[p['orientation']];trace.append(dict(FD=fd,FT=ft,FC=fc,FM=fm,FV=fv,FP=fp,PLV=n*dm,base=base));return base*fd*ft*fc*fm*fv*fp
    if h=='volume_rate':return p['mass_rate']/rho
    if h=='duty4':
        yes('scope_confirmed');a=[p['a'+str(i)] for i in range(1,5)];t=[p['t'+str(i)] for i in range(1,5)];require(abs(sum(a)-100)<1e-8,'Сумма долей должна равняться 100%');terms=[ai/ti for ai,ti in zip(a,t)];total=sum(terms);trace.append(dict(resource_shares_percent=[100*q/total for q in terms]));return 100/total
    if h=='snr_pair':
        yes('pair_confirmed');require(b.width_kind=='B','Требуется B');t=prod(p[k] for k in ('fb','te','ta','tt'));dose=p['c']*D*B;res['planning']=dict(dose_g=dose,average_feed_g_h=dose/t);return t
    if h=='nachi_convert':
        yes('same_volume');require(b.family in ('ball','angular','self_aligning','cylindrical','spherical','tapered'),'Только радиальный тип');k=900 if b.family in ('ball','angular','self_aligning') else 350;return d**2.5/k*rho/.9
    if h=='load':return p['x']*p['fr']+p['y']*p['fa']
    if h=='fatigue':
        ball=b.family in ('ball','angular','self_aligning');require(b.family!='thrust','Упорный тип требует дополнительной классификации');require((p['exponent']=='ball')==ball,'Показатель степени не соответствует типу');exponent=3 if ball else 10/3;ratio=p['c']/p['p'];trace.append(dict(C_over_P=ratio,P_over_C=1/ratio,exponent=exponent));return 1e6/(60*n)*ratio**exponent
    if h=='skf_checked':
        yes('row_confirmed');row=p['row'];families,bf,*limits=SKF_ROWS[row];require(b.family in families,'Строка не соответствует семейству');require(n<=p['nmax'],'Выше предельной скорости');require(not row.startswith('srb_large') or dm>800,'Строка крупногабаритного подшипника');require(not row.startswith('srb_') or row.startswith('srb_large') or row=='srb_axial' or dm<=800,'Требуется строка dm>800');band=0 if p['c_p']>=15 else 1 if p['c_p']>=8 else 2;limit=limits[band];require(limit is not None,'В выбранной колонке нет общего предела');a=n*(D if p['ring_rotation']=='outer_confirmed' else dm);require(a<=1000*limit,'Скоростной параметр выше табличного предела');full=row=='cyl_full';ft=2**(-max(0,T-70)/15)
        if T<70 and p['cold_extension']=='yes' and not full and b.family!='thrust':ft=min(2,2**((70-T)/15))
        require(p['cage_reduction']=='no' or b.family=='cylindrical','Поправка сепаратора только для подтверждённой цилиндрической конструкции');kp=.5 if p['orientation']=='vertical' else 1;ks=.5 if d>300 else 1;kc=.5 if p['cage_reduction']=='yes' else 1;kfull=.1 if full else 1;v=p['base_interval']*ft*kp*ks*kc*kfull*p['environment_factor'];require(v<=30000,'Интервал свыше 30000 ч требует отдельного решения');trace.append(dict(A=a,bf=bf,X=a*bf,A_limit=1000*limit,C_over_P=p['c_p'],conservative_band=(15,8,4)[band],KT=ft,Kpos=kp,Ksize=ks,Kcage=kc,Kfull=kfull));return v
    if h=='renew_review':
        yes('scope_confirmed');require(p['limit'].is_integer() and p['done'].is_integer(),'Число операций должно быть целым');return max(0,p['limit']-p['done'])
    raise ValueError('Unimplemented handbook handler '+h)
