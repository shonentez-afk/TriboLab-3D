// Presentation only: canonical IDs remain in report data, exports and group validation.
export const kind:Record<string,string>={relube_mass:'Пополнение · масса',relube_volume:'Пополнение · объём',initial_mass:'Заправка / замена',initial_volume:'Заправка · объём',free_volume:'Свободный объём',relube_interval:'Интервал пополнения',grease_service_life:'Ресурс смазки',sealed_grease_life:'Ресурс закрытого',average_feed:'Средняя подача',contact:'Контактная механика',research:'Исследования',factory_fill_mass:'Заводская заправка',seal_fill_mass:'Уплотнения',continuous_feed_mass:'Непрерывная подача · масса',continuous_feed_volume:'Непрерывная подача · объём',daily_feed_mass:'Суточная подача',stroke_count:'Ходы шприца',average_feed_volume:'Средняя объёмная подача',equivalent_load:'Эквивалентная нагрузка',fatigue_life:'Усталостная долговечность (не смазка)',maintenance_review:'Контроль обновления'};
export const statuses:Record<string,string>={conditional:'Условно',missing_input:'Не хватает данных',out_of_domain:'Вне области',blocked_source:'Нет проверенного источника',methodology_draft:'Черновик методички',manual_source:'Ручное считывание',text_reviewed:'Текст источника сверен',page_reviewed:'Страница источника сверена',analytical:'Аналитика'};
const basisNames:Record<string,string>={
 'open:side':'Открытый подшипник · боковая подача',
 'open:ring':'Открытый подшипник · подача через кольцо',
 'sealed:ring':'Обслуживаемый уплотнённый · через кольцо',
 'assembly:initial:side':'Первичная заправка узла · боковая подача',
 'assembly:initial:ring':'Первичная заправка узла · через кольцо',
 'bearing:free_volume':'Свободный объём подшипника',
 'bearing:initial_fill':'Первичная заправка подшипника',
 'renewal:after_removal':'Замена после удаления старой смазки',
 'interval:open':'Интервал открытого подшипника',
 'interval:open:manual':'Интервал открытого подшипника · ручное чтение источника',
 'nke:base':'Базовый ресурс NKE (не интервал)',
 'nachi:initial_reference':'Первичная заправка NACHI · эталонная плотность',
 'nachi:inner_width':'NACHI · ширина внутреннего кольца',
 'snr:manual':'Доза SNR · ручной коэффициент',
 'precision:initial_fill':'Заправка прецизионного подшипника',
 'duty:manual':'Переменный режим · ручные интервалы',
 'plan:average':'Средняя интенсивность подачи',
 'sealed:jtekt':'Ресурс закрытого подшипника JTEKT',
 'sealed:mean:mineral':'Средний ресурс закрытого · минеральная смазка',
 'sealed:mean:synthetic':'Средний ресурс закрытого · синтетическая смазка',
};
export function basisLabel(code:string|undefined){
 if(!code)return '—';
 return basisNames[code]??'Отдельное основание методики (точный код в справке)';
}
