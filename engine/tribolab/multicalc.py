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

REV = 'p2-0.2.0-dev1'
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
    return dict(id=id,name=name,kind=kind,unit=unit,source_url=source,source_location=loc,formula=formula,fields=list(fields),basis=basis or id,review=status,notes=notes,needs=list(needs),handler=handler or id,revision=REV)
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
METHODS={x['id']:x for x in D}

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
    nlgi:Literal['000','00','0','1','2','3','4','5','6']|None=None
    penetration:float|None=Field(default=None,ge=0,le=1000)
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
        if self.nlgi and self.penetration is not None and not NLGI_RANGES[self.nlgi][0]<=self.penetration<=NLGI_RANGES[self.nlgi][1]: raise ValueError('Пенетрация после 60 ходов вне указанного NLGI; уточните метод измерения и паспорт')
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
    methods:list[Selection]=Field(min_length=1,max_length=48)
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
        if v is None or v=='':raise Missing(f['label'])
        if f['type']=='number':
            if type(v) not in (int,float) or not isfinite(v) or not f['min']<=v<=f['max']:raise Domain(f['label']+' — вне диапазона')
            v=float(v)
        elif f['type']=='choice':
            if v not in f['options']:raise Domain(f['label']+' — неизвестное значение')
        elif not isinstance(v,str) or not v.strip() or len(v)>1000:raise Domain(f['label']+' — нужна текстовая ссылка')
        p[k]=v
    return p

def run_one(x:MultiInput,s:Selection):
    c=METHODS.get(s.id)
    if not c:raise ValueError('Unknown method '+s.id)
    res=dict(method_id=s.id,revision=REV,kind=c['kind'],basis=c['basis'],unit=c['unit'],source_url=c['source_url'],source_location=c['source_location'],review=c['review'],formula=c['formula'],status='conditional',value=None,trace=[],notes=[c['notes'],'Не утверждённая производственная норма.'],production_approved=False)
    if c['review']=='blocked_source':return {**res,'status':'blocked_source'}
    b,g=x.bearing,x.grease;d,D,B=b.bore_mm,b.outer_mm,b.width_mm;n,T=x.rpm,x.temperature_c;dm=(d+D)/2;rho=g.density
    try:
        p=params(c,s.params)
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
        if not s.conditions_confirmed and c['review']!='analytical': raise Missing('Подтвердите применимость исходной методики к сценарию')
        id=s.id; trace=res['trace']; h=c['handler']; value=None
        if id in ('Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'):
            k={'Q-SKF-SIDE':.005,'Q-SKF-RING':.002,'Q-SKF-SEALED-SRB':.0015}[id];value=k*D*B;trace.append(dict(D=D,B=B,k=k))
        elif id=='Q-SKF-VOL':value=pi/4000*B*(D*D-d*d)-p['mass_kg']/.0078;require(value>0,'Масса несовместима с габаритным объёмом');trace.append(dict(d=d,D=D,B=B,M=p['mass_kg'],steel_density=7.8))
        elif id in ('Q-FILL','Q-RENEW'):
            if id=='Q-RENEW':require(p['old_removed']=='yes','Старую смазку нужно удалить')
            value=rho*p['capacity']*p['fraction']/100;trace.append(dict(rho=rho,V=p['capacity'],phi=p['fraction']/100))
        elif id.startswith('Q-HOUSING-'):
            k=.4 if id.endswith('SIDE') else .2;value=rho*(p['bearing_volume']+k*p['housing_volume']);trace.append(dict(rho=rho,bearing_volume=p['bearing_volume'],housing_volume=p['housing_volume'],k=k))
        elif h in ('STLE-dose','NKE-dose'):
            require(b.width_kind=='B','Только подтверждённая обычная ширина B для этой карточки');k={'W':.002,'M':.003,'Y':.004}[id[-1]];value=k*D*B;trace.append(dict(D=D,B=B,k=k))
            if h=='STLE-dose' and rho is not None:res['mass_equivalent_g']=value*rho
        elif id.startswith('T-NKE-'):
            require(p['series'].split(':')[0]==b.family,'Серия не соответствует типу');a,beta=NKE_SERIES[p['series']];base=a*1e6/(n*sqrt(d))-beta*d;require(base>0,'Неположительная оценка ресурса, формула неприменима');trace.append(dict(a=a,b=beta,d=d,n=n,base_hours=base))
            if id=='T-NKE-LIFE':
                require(T<=70,'Базовая оценка только при T≤70°C');value=base
            else:
                ft=2**(-max(0,T-70)/15);value=base*p['initial_fraction']*ft*p['environment_factor'];trace.append(dict(F_T=ft,fraction=p['initial_fraction'],F_env=p['environment_factor']))
        elif id=='T-STLE':
            f={'ball':10,'cylindrical':5,'spherical':1}.get(b.family);require(f is not None,'Тип не поддержан текущей карточкой STLE');plv=n*dm;limit=140000 if b.family=='spherical' else 300000;require(plv<=limit,'PLV выше области');base=14e6/(n*sqrt(d))-4*d;require(base>0,'Неположительный интервал');K=f*prod(p[k] for k in ('f_temp','f_dust','f_moisture','f_vibration','f_position'));value=base*K;trace.append(dict(PLV=plv,limit=limit,F_D=f,K=K,base=base))
        elif id=='T-SKF':
            cold=p['allow_cold_extension']=='yes' and b.family!='thrust';ft=2**(-(T-70)/15) if T>=70 else (min(2,2**((70-T)/15)) if cold else 1);value=p['base_interval']*ft*p['environment_factor'];require(value<=30000,'Расчётный интервал свыше 30000 ч ненадёжен');trace.append(dict(n_dm_bf=n*dm*p['bf'],F_T=ft,F_env=p['environment_factor'],base=p['base_interval']))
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
        res['value']=value
    except Missing as e:res['status']='missing_input';res['notes'].append(str(e))
    except Domain as e:res['status']='out_of_domain';res['notes'].append(str(e))
    return res

def make_report(x:MultiInput):
    results=[run_one(x,s) for s in x.methods]
    # Compare only genuinely identical bases and units; never auto-rank feed paths.
    groups={}
    for r in results:
        if r['value'] is not None:groups.setdefault((r['kind'],r['basis'],r['unit']),[]).append(r)
    comparisons=[dict(kind=k[0],basis=k[1],unit=k[2],methods=[r['method_id'] for r in v],minimum=min(r['value'] for r in v),maximum=max(r['value'] for r in v)) for k,v in groups.items() if len(v)>1]
    data=dict(schema=1,revision=REV,input=x.model_dump(mode='json'),results=results,comparisons=comparisons,approved=False,source_note='Условная арифметика; карточки methodology_draft перенесены из методички, не проверены полностью по первоисточнику. Сверить OEM, материал, условия и редакцию; не автоматическая норма. NLGI/пенетрация не входят в формулы без источника.')
    return {**data,'sha256':sha256(canonical(data)).hexdigest()}

def verify_report(obj):
    if not isinstance(obj,dict) or obj.get('revision')!=REV or type(obj.get('schema')) is not int or obj.get('schema')!=1:raise ValueError('Unsupported report revision; preserve original')
    expected=make_report(MultiInput.model_validate(obj.get('input')));canonical(obj)
    if not _same_json(obj,expected):raise ValueError('Report hash or recalculated content mismatch')
    return expected

# Small illustrative catalogue; never masquerade as exact OEM revisions.
BEARINGS=[Bearing(designation=name,family=f,bore_mm=d,outer_mm=D,width_mm=B,construction='open',reference='Учебный габаритный пример из методички; фактическое исполнение/OEM не подтверждено').model_dump(mode='json') for name,f,d,D,B in [('22220','spherical',100,180,46),('22212 EA','spherical',60,110,28),('6206','ball',30,62,16),('NU 210','cylindrical',50,90,20)]]
GREASES=[Grease(name='Учебный NLGI 2',nlgi='2',density=.9,reference='Условный материал, не TDS реальной марки').model_dump(mode='json'),Grease(name='WES 2026 — профиль NLGI 1',nlgi='1',density=.93,reference='DOI 10.5194/wes-11-3427-2026; 25°C; реология хранится отдельно, не универсальная').model_dump(mode='json')]
