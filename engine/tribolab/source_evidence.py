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
