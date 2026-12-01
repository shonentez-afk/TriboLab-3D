"""Supplementary source review, never changes arithmetic/report revisions.

Source locators recorded on 2026-12-01; no proprietary images bundled.
A visually checked source may still require application confirmation.
"""
FAG='https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/publication/downloads_18/wl_81115_4_de_en.pdf'
STLE='https://www.stle.org/files/TLTArchives/2009/04_April/Best_Practices.aspx'
def evidence(url,edition,locator,level,finding,remaining):
    return dict(url=url,edition=edition,locator=locator,level=level,finding=finding,remaining=remaining,checked='2026-12-01')
def fag(locator,level,finding,remaining):
    return evidence(FAG,'WL 81 115/4 EA, 2002 Edition',locator,level,finding,remaining)
def stle(locator,level,finding,remaining):
    return evidence(STLE,'Mike Johnson, TLT Best Practices, April 2009',locator,level,finding,remaining)
SOURCE_EVIDENCE={
 'Q-FAG':fag('p.38, fig.36, m1','page_reviewed','В оригинале масса в граммах; три дискретные категории 0.002/0.003/0.004 при D и B в мм.','Подтвердить точное исполнение, интервал и технологию пополнения; не интерполировать категории.'),
 'Q-FAG-STANDSTILL':fag('p.38, fig.36, m3','page_reviewed','Масса 0.01·D·B г перед повторным запуском после многолетнего простоя.','Не обычное пополнение после любой остановки; подтверждение процедуры и отвода обязательно.'),
 'T-FAG-LEGACY':fag('pp.36–38, §4.1.5; p.38','page_reviewed','Верхняя и нижняя доли 0.5–0.7 относятся к скорректированному интервалу tfq, не L10.','Вводить подтверждённый tfq, не произвольный ресурс; точную область уточнить.'),
 'Q-PURGE':fag('p.38, §4.1.5','page_reviewed','Допускается увеличение порции до трёх раз при вытеснении, когда возможно беспрепятственное удаление старой смазки.','Проверить отдельную технологию и пригодность материала; не считать 3 обязательной нормой.'),
 'Q-FAG-LIMITED':fag('p.38, §4.1.5','page_reviewed','Без возможности удаления отработанной смазки подаваемое количество ограничивается.','Страница не определяет универсальную ограниченную дозу; ручной подтверждённый ввод.'),
 'Q-FAG-CONTINUOUS':fag('p.38, fig.36, m2 и сопровождающий текст','conflict_blocked','Напечатано m2=(0.5…20)·V [kg/h], V указан в м³. Текст описывает подачу, соизмеримую с количеством смазки в полости за час; масштаб и единицы требуют разъяснения.','Запросить подтверждённое исправление/разъяснение производителя. Не конвертировать предположительно в кг/ч, г/ч или проценты; оставить blocked_source.'),
 'T-STLE':stle('figs.7–8; текст раздела о частоте','text_only','Текст подтверждает эмпирический подход, шесть поправок и пределы PLV 300000/140000 для указанных типов. Изображения формулы/таблицы не проверены.','Проверить оригинальные изображения и применимость к семейству; текущая draft формула не повышена до page_reviewed.'),
 'T-STLE-CATEGORIES':stle('figs.7–8; текст раздела о частоте','text_only','Изображения коэффициентов и границ недоступны; не переносить категории из других методик.','Численные категории остаются из методички с непроверенной визуальной таблицей.'),
}
for mid in ('Q-STLE-W','Q-STLE-M','Q-STLE-Y'):
    SOURCE_EVIDENCE[mid]=stle('fig.5; текст раздела low PLV','conflict_blocked','Текст статьи явно называет граммы/унции. Изображение fig.5 не удалось открыть; единицы в методичке см³ расходятся с текстом.','Получить оригинальный рисунок, подтвердить коэффициенты и размерности. Не подменять формулой FAG или Klüber.')

# Official manufacturer's E1103c text; PDF image retrieval returned cache miss.
NSK='https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf#page=116'
for mid,lim,eq in [('L-NSK-GENERAL',110,'11.1'),('L-NSK-WIDE',130,'11.2')]:
    SOURCE_EVIDENCE[mid]=evidence(NSK,'NSK E1103c, Part A','A230–A231, eq.'+eq+' / fig.11.3','text_only',
        'Коэффициенты уравнения подтверждены официальным текстом. Средний ресурс смазки закрытого однорядного радиального шарикового подшипника. r=n/Nmax ≤1; нижние подстановки r=0.25 и T=70°C; верхняя температура '+str(lim)+'°C; нагрузка около 0.1 Cr или менее.',
        'Не L10 подшипника и не интервал пополнения. Проверить Nmax точного исполнения ZZ/VV, заводскую смазку и условия применения; визуальный просмотр PDF страницы пока недоступен.')
SOURCE_EVIDENCE['T-NSK']=evidence(NSK,'NSK E1103c, Part A','A230–A231, fig.11.2 and load factor table','text_only',
    'Текст подтверждает четыре дискретных коэффициента нагрузки 1.5/1/0.65/0.45 и отдельные строки для шариковых, цилиндрических/конических, сферических. Верхние отношения P/C соответственно 0.15/0.13/0.16. Интервал считывается из графика.',
    'Не использовать произвольный KP только потому, что он из списка: обосновать именно строку данного типа и нагрузки. Не интерполировать непроверенную диаграмму. PDF изображение недоступно; точная редакция графика и ручное чтение остаются обязательными.')
# Archive text is corroboration, not an original retrieved from manufacturer.
NKE_MIRROR='https://de.scribd.com/document/449655404/NKE-Hauptkatalog-General-Catalogue-pdf'
for mid,loc,finding in [
    ('T-NKE-LIFE','German section pp.152–153, eq.9.3 / table 9.5','Текст архивной копии подтверждает для 222 a=20, b=7, для 223 a=15, b=7; базовая оценка в часах при T≤70°C.'),
    ('T-NKE-INITIAL','German section pp.152–153, eq.9.3 / fig.9.3','Текст подтверждает начальную долю 50–60% для нового узла без опыта; для минерального масла выше 70°C сокращение вдвое за 15°C.'),
    ('Q-NKE-W','German section p.153, eq.9.4 / table 9.6','Текст подтверждает недельный множитель 2/1000; D и B в мм, результат в граммах.'),
    ('Q-NKE-M','German section p.153, eq.9.4 / table 9.6','Текст подтверждает месячный множитель 3/1000; D и B в мм, результат в граммах.'),
    ('Q-NKE-Y','German section p.153, eq.9.4 / table 9.6','Текст подтверждает годовой множитель 4/1000; D и B в мм, результат в граммах.'),
]:
    SOURCE_EVIDENCE[mid]=evidence(NKE_MIRROR,'NKE General Catalogue, архивная текстовая копия (точная редакция не подтверждена)',loc,'mirror_text_only',finding,
        'Получить оригинал производителя и проверить редакцию/визуально таблицы, все серии и условия. Текст зеркала не подтверждает применимость к реальному узлу; не повышать review.')

# SKF official catalogue: indexed original text, not a visual review of nomograms.
SKF='https://www.skf.com/binaries/pub12/Images/0901d196802809de-Rolling-bearings---17000_1-EN_tcm_12-121486.pdf#page=115'
SKF_SNL='https://www.skf.com/binaries/pub12/Images/0901d196801106cc-6112_1_EN_tcm_12-494474.pdf#page=28'
for mid,k,route in [('Q-SKF-SIDE','0.005','сбоку'),('Q-SKF-RING','0.002','через отверстия кольца')]:
    SOURCE_EVIDENCE[mid]=evidence(SKF,'PUB BU/P1 17000/1 EN, October 2018','pp.112–115, B.4, replenishment','text_only',
        'Количество пополнения '+route+': '+k+'·D·B г; размеры в мм. Для конических применяется T, для упорных H.',
        'Подтвердить реальный путь, конструкцию и отвод смазки; это доза пополнения, не объём первоначального заполнения.')
SOURCE_EVIDENCE['Q-SKF-VOL']=evidence(SKF,'PUB BU/P1 17000/1 EN, October 2018','B.4 p.112; C.1 p.218, vibrating screen example','text_only',
    'Приближённый свободный объём с металлическим сепаратором. В примере d=140, D=300, B=102 мм, M=36.5 кг; каталог приводит около 957 см³. Подстановка π=3.14 даёт 957.44, с полной π — 960.30 см³; доза через кольцо 61.2 г (округлено до 61 г).',
    'Разница округления раскрыта, формула сохранена. Не использовать как фактически измеренный объём; точную конструкцию и сепаратор проверить.')
for mid,frac,route in [('Q-HOUSING-SIDE','40','боковой'),('Q-HOUSING-RING','20','через кольцо')]:
    SOURCE_EVIDENCE[mid]=evidence(SKF_SNL,'SKF 6112/1 EN, SNL housings','p.28, initial grease filling','page_reviewed',
        'При первоначальном заполнении свободное пространство подшипника полностью, свободное пространство корпуса '+frac+'% при подаче '+route+'.',
        'Доли относятся к описанному исполнению и условиям SNL. Уточнить уплотнения, точную редакцию, скорость, загрязнение и измеренные свободные объёмы; не выводить их из схематичной 3D-модели.')
for mid in ('T-SKF','T-SKF-CHECKED'):
    SOURCE_EVIDENCE[mid]=evidence(SKF,'PUB BU/P1 17000/1 EN, October 2018','B.4 pp.112–115, diagram 2, tables 1–2','text_only',
        'Базовая диаграмма при 70°C, чистоте, горизонтальном валу и вращении внутреннего кольца. Зависимость от n·dm·bf и C/P; поправки для температуры, положения, наружного вращения, размера и некоторых сепараторов. Интервалы >30000 ч ненадёжны.',
        'Ручное чтение номограммы с подтверждением редакции и нагрузки. Непрерывная температурная интерполяция и консервативные диапазоны C/P в программе — вычислительные соглашения, не буквальная таблица OEM. Изображения графиков не получены. Не подменять номограмму или допуск производителя.')
SOURCE_EVIDENCE['PLAN-SKF-RENEW']=evidence('https://cdn.skfmediahub.skf.com/api/public/0901d1968013be94/pdf_preview_medium/SKF_Maintenance_handbook__-_10001_1_EN_pdf_preview_medium.pdf#page=200','SKF Maintenance handbook 10001/1 EN','p.196, replenishment and renewing, figs.5–6','text_only',
    'Рассмотреть полное обновление после 3–5 пополнений, когда это возможно.',
    'Не универсальное обязательное число операций. Уточнить отвод, конструкцию, условия и технологию; не считать дозой или периодичностью.')
