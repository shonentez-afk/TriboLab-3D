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
