import {FILL_COLOR,EMPTY_COLOR} from './fill_section.js';
import type {FillSectionStats,SectionFillRequest} from './fill_section.js';
export function FillSectionLegend({stats,request}:{stats:FillSectionStats;request:SectionFillRequest}){
 return <div className="fill-section-legend" data-testid="fill-section-legend"><b>Схема заполнения на сечении</b><div><span className="fill-swatch filled"/> Смазка (заданная доля) <span className="fill-swatch empty"/> Незанятая доля</div>
 {request.fractions.bearing!==null&&<p>Подшипник: {request.fractions.bearing}% · {stats.bearing?'контуры показаны':'контуры неоднозначны, схема недоступна'}</p>}
 {request.fractions.housing!==null&&<p>Корпус: {request.fractions.housing}% · {stats.housing?'контуры показаны':'контуры неоднозначны, схема недоступна'}</p>}
 {stats.detail&&stats.detail.views.length>0&&<div className="fill-section-drawings" data-testid="fill-section-drawings">
 {stats.detail.views.map((view,i)=><figure key={view.title} data-testid="fill-section-detail" data-cells={view.cells} data-painted={view.painted}><figcaption>{view.title} · продольное полусечение</figcaption><svg viewBox={view.viewBox} role="img" aria-label={view.title+' — увеличенное условное сечение, ось Z горизонтально'} preserveAspectRatio="xMidYMid meet"><path d={view.empty} fill={EMPTY_COLOR} shapeRendering="crispEdges"/><path d={view.grease} fill={FILL_COLOR} shapeRendering="crispEdges"/><path d={view.contours} fill="none" stroke="#45596a" strokeWidth=".8" vectorEffect="non-scaling-stroke"/></svg>{i===0&&<small>Ось Z вдоль вала; контуры исходного GLB, увеличено.</small>}</figure>)}
 </div>}
 <small>Цветные отметки показывают заданное соотношение на условном сечении GLB. Это не уровень, не измеренный объём и не физическое распределение смазки. Зазоры и непоказанные детали реконструкции не подтверждены.</small></div>
}
