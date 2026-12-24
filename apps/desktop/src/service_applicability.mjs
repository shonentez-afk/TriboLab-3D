// Applicability of the working result, independent of formula-only arithmetic.
// Never infer permission to service an installed unit from a catalogue code.
const code=s=>String(s??'').toUpperCase().replace(/[\s\-‐‑–—]+/gu,'');
export function fixedInsertRoute(node,housing,bearing,manualHousing=''){
 if(node!=='insert')return null;
 const h=code(housing?.designation||manualHousing),b=code(bearing?.designation||housing?.insert_designation);
 const u=/^UCP(\d{3})(?:[A-Z0-9]*)$/.exec(h),p=/^P(\d{3})(?:[A-Z0-9]*)$/.exec(h);
 if(u||p&&b.startsWith('UC'+p[1]))return 'ring';
 return null;
}
export function normalizeServiceFit(fit,fixed){
 return fixed&&fit.route!=='unknown'&&fit.route!==fixed?{...fit,route:'unknown'}:fit;
}
export function isDose(method){return ['relube_mass','relube_volume'].includes(method?.kind)}
export function isServiceInterval(method){return method?.kind==='relube_interval'&&(method.needs?.includes('open_serviceable')||['T-OEM-RELUBE','T-KOYO-INSERT','T-NSK-SELF-LUBE'].includes(method.id))}
export function serviceIssue(method,c){
 if(!method)return '';
 const dose=isDose(method),interval=isServiceInterval(method),needs=method.needs??[];
 const initial=method.kind==='initial_mass'&&(['Q-FILL','Q-RENEW'].includes(method.id)||needs.includes('open_serviceable'));
 if(!dose&&!interval&&!initial)return '';
 if(c.serviceable==='no')return dose?'Пополнение этого исполнения запрещено. Проверьте паспорт узла.':'Обслуживание этого исполнения запрещено. Проверьте паспорт узла.';
 if((dose||interval)&&c.serviceable!=='yes')return 'Не подтверждена обслуживаемость. Проверьте точное исполнение, OEM-инструкцию и наличие разрешённого канала подачи.';
 if((dose||interval)&&c.route==='unknown')return 'Не указан подтверждённый путь подачи. Проверьте штуцер, канал и инструкцию производителя.';
 if((dose||interval)&&c.fixedRoute&&c.route!==c.fixedRoute)return 'Для этого корпусного узла предусмотрена штатная подача через наружное кольцо. Уточните фактическое исполнение.';
 if((dose||interval)&&c.node==='insert'&&needs.includes('open_serviceable'))return 'Для вставного узла требуется методика точного производителя. Общая формула открытого подшипника неприменима.';
 const open=needs.includes('open_serviceable')||['Q-FILL','Q-RENEW'].includes(method.id);
 if(open){
  if(c.construction==='sealed'||c.construction==='shielded'||c.selectedConstruction==='sealed'||c.selectedConstruction==='shielded')return 'Метод требует открытого исполнения. Для закрытого подшипника используйте только разрешённую изготовителем операцию.';
  if((dose||interval)&&c.construction!=='open')return 'Не подтверждено открытое исполнение подшипника.';
 }
 if(needs.includes('sealed_spherical')){
  if(c.construction!=='sealed'||c.family!=='spherical'||c.selectedConstruction==='open'||c.selectedConstruction==='shielded')return 'Метод предназначен для обслуживаемого уплотнённого сферического роликоподшипника.';
  // The quick screen has no confirmation of the original factory grease.
  return c.route!=='ring'?'Выбранный способ подачи не соответствует этой методике.':'Нужно подтвердить исходную заводскую смазку и точную процедуру изготовителя в полном расчёте.';
 }
 if(dose||interval)for(const route of ['side','ring'])if(needs.includes(route)&&c.route!==route)return 'Выбранный способ подачи не соответствует этой методике.';
 if((dose||interval)&&c.node==='multi')return 'Укажите конкретную опору и её точку подачи.';
 return '';
}
export function koyoUcp205(h,b){
 return !!h&&!!b&&['JTEKT','KOYO','JTEKT/KOYO'].includes(code(h.manufacturer))&&code(h.manufacturer)===code(b.manufacturer)&&['UCP205','P205'].includes(code(h.designation))&&code(b.designation)==='UC205'&&b.dimensions_mm?.bore_mm===25&&b.dimensions_mm?.outer_mm===52&&b.dimensions_mm?.width_mm===34.1&&b.construction==='sealed'&&!!h.source_url&&!!b.source_url;
}
export const KOYO_205_SOURCE='https://koyo.jtekt.co.jp/en/support/catalog-download/uploads/catbs006en.pdf#page=73';
export const KOYO_205_ORIGIN='Корпус: JTEKT/Koyo UCP205, таблица 14.5, стр. 71, UC200 код 05; стандартное исполнение и смазка плотностью 0,9 г/см³ подтверждены пользователем; '+KOYO_205_SOURCE;
