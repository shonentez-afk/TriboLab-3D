// Independent, read-only thermal arithmetic for one explicitly identified
// sample. No assumed grease properties, catalogue lookups or solver inputs.
// Bounds are numerical UI limits, not material-specific validity ranges.
export const conductionFields=Object.freeze({
 k:{label:'Теплопроводность k, Вт/(м·К)',min:0.000001,max:100000},
 rho:{label:'Плотность ρ, кг/м³',min:1,max:30000},
 cp:{label:'Удельная теплоёмкость cₚ, Дж/(кг·К)',min:1,max:1000000},
 Tref:{label:'Температура свойств, °C',min:-100,max:300},
 L:{label:'Толщина слоя, мм',min:0.001,max:10000},
 A:{label:'Площадь слоя, см²',min:0.001,max:100000000},
 Tmin:{label:'Нижняя граница применимости постоянного k, °C',min:-100,max:300},
 Tmax:{label:'Верхняя граница применимости постоянного k, °C',min:-100,max:300},
 T1:{label:'Температура поверхности 1, °C',min:-100,max:300},
 T2:{label:'Температура поверхности 2, °C',min:-100,max:300}
});
const finite=v=>typeof v==='number'&&Number.isFinite(v);
const text=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.length<=max;
export const conductionDemo=Object.freeze({material:'Учебный образец (не марка)',source:'Синтетические числа для проверки размерностей; не TDS и не измерения',k:.2,rho:900,cp:2000,Tref:40,L:2,A:10,Tmin:20,Tmax:60,T1:50,T2:30});
export function conductionScreen(input={}){
 const v=input&&typeof input==='object'?input:{};
 const known=Object.fromEntries(Object.entries(conductionFields).map(([key,f])=>[key,finite(v[key])&&v[key]>=f.min&&v[key]<=f.max]));
 const identified=text(v.material,200)&&text(v.source,1000);
 const reference=identified&&known.Tref;
 const length=known.L?v.L/1000:null;
 const area=known.A?v.A/10000:null;
 let range_state='missing';
 if([v.Tmin,v.Tmax,v.Tref,v.T1,v.T2].every(x=>x!=null&&x!=='')){
  if(!['Tmin','Tmax','Tref','T1','T2'].every(k=>known[k])||v.Tmin>v.Tmax)range_state='invalid';
  else if([v.Tref,v.T1,v.T2].some(t=>t<v.Tmin||t>v.Tmax))range_state='outside';
  else range_state='ready';
 }
 const requirements={reference,range:range_state==='ready',...known};
 const rows=[];
 function metric(id,label,unit,deps,formula,calc){
  const missing=deps.filter(k=>!requirements[k]);
  const raw=missing.length?null:calc();
  const value=finite(raw)?raw:null;
  rows.push({id,label,unit,formula,value,missing:value===null&&!missing.length?['numeric_range']:missing});
 }
 metric('volume','Геометрический объём слоя','см³',['L','A'],'V = A·L',()=>length*area*1e6);
 metric('delta','Разность температур T₁ − T₂','К',['T1','T2'],'ΔT = T₁ − T₂',()=>v.T1-v.T2);
 metric('capacity-volume','Объёмная теплоёмкость при Tref','Дж/(м³·К)',['reference','rho','cp'],'ρ·cₚ',()=>v.rho*v.cp);
 metric('diffusivity','Температуропроводность при Tref','мм²/с',['reference','k','rho','cp'],'a = k/(ρ·cₚ)',()=>1e6*v.k/(v.rho*v.cp));
 metric('resistance-area','Удельное термическое сопротивление при Tref','м²·К/Вт',['reference','k','L'],'R″ = L/k',()=>length/v.k);
 metric('resistance','Термическое сопротивление слоя при Tref','К/Вт',['reference','k','L','A'],'R = L/(k·A)',()=>length/(v.k*area));
 metric('conductance','Тепловая проводимость слоя при Tref','Вт/К',['reference','k','L','A'],'Hслоя = k·A/L',()=>v.k*area/length);
 metric('flux','Плотность теплового потока 1 → 2','Вт/м²',['reference','range','k','L'],'q″ = k·(T₁ − T₂)/L',()=>v.k*(v.T1-v.T2)/length);
 metric('power','Тепловой поток через слой 1 → 2','Вт',['reference','range','k','L','A'],'Q̇ = q″·A',()=>v.k*(v.T1-v.T2)*area/length);
 return {scope:'ideal_stationary_layer_reference_arithmetic',engine_eligible:false,production_approved:false,report_compatible:false,reference_ready:reference,range_state,rows};
}
