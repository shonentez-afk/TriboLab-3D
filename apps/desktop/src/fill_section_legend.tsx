import type {SectionFillRequest} from './fill_section.js';
export function FillSectionLegend({stats,request}:{stats:{bearing:number;housing:number;bearingPainted:number;housingPainted:number};request:SectionFillRequest}){
 return <div className="fill-section-legend" data-testid="fill-section-legend"><b>Схема заполнения на сечении</b><div><span className="fill-swatch filled"/> Смазка (заданная доля) <span className="fill-swatch empty"/> Незанятая доля</div>
 {request.fractions.bearing!==null&&<p>Подшипник: {request.fractions.bearing}% · {stats.bearing?'контуры показаны':'контуры неоднозначны, схема недоступна'}</p>}
 {request.fractions.housing!==null&&<p>Корпус: {request.fractions.housing}% · {stats.housing?'контуры показаны':'контуры неоднозначны, схема недоступна'}</p>}
 <small>Цветные отметки показывают заданное соотношение на условном сечении GLB. Это не уровень, не измеренный объём и не физическое распределение смазки. Зазоры и непоказанные детали реконструкции не подтверждены.</small></div>
}
