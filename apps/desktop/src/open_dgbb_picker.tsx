import {QuickSection} from './quick_sections';
import {useState} from 'react';
import {openDgbbModels,dgbbReferenceRow} from './open_dgbb_catalog';
import type {ReferenceRow} from './types';
export function OpenDgbbPicker({onApply,disabled}:{onApply:(r:ReferenceRow)=>void;disabled:boolean}){
 const [id,setId]=useState('');
 const selected=openDgbbModels.find(m=>m.id===id);
 return <QuickSection className="reference-help" data-testid="open-dgbb-catalog" title={<>Каталог 3D · открытые 60/62/63 ({openDgbbModels.length})</>}>
 <p className="muted">Отдельные подшипники без корпуса. Базовые размеры и конкретные фирменные варианты. Выбор заполняет только каталожные d/D/B и обозначение; не определяет свободный объём, посадку или смазку.</p>
 <label className="field"><span>Подшипник каталога 3D</span><select aria-label="Подшипник каталога 3D" value={id} onChange={e=>setId(e.target.value)} disabled={disabled}>
 <option value="">Выберите точное исполнение</option>{['60','62','63'].map(series=><optgroup key={series} label={'Серия '+series}>{openDgbbModels.filter(m=>m.series===series).map(m=><option key={m.id} value={m.id}>{m.reference_brand?m.reference_brand+' ':''}{m.reference_designation} · {m.d_mm} × {m.D_mm} × {m.B_mm} мм</option>)}</optgroup>)}</select></label>
 {selected&&<p data-testid="open-dgbb-selected-catalog">{selected.reference_brand??'Базовое исполнение'} · {selected.reference_designation} · открытый, цилиндрическое отверстие · {selected.d_mm}/{selected.D_mm}/{selected.B_mm} мм. <span className="muted">Габариты по каталогу; внутренняя геометрия схематическая.</span></p>}
 <button type="button" className="primary" disabled={!selected||disabled} onClick={()=>{if(selected)onApply(dgbbReferenceRow(selected))}}>Выбрать каталожное исполнение</button>
 </QuickSection>
}
