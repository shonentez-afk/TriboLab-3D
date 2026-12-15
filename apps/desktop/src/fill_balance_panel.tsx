import type {FillBalance} from './types';
const fmt=(x:number|null)=>x==null?'Не задано':x.toLocaleString('ru-RU',{maximumFractionDigits:4});
export function FillBalancePanel({balance:b}:{balance:FillBalance}){
 return <section className="notice" data-testid="assembly-balance" data-balance-status={b.status}>
  <h4>{b.status==='complete_balance'?'Баланс всего заданного узла':'Баланс рассчитанных полостей — неполный'}</h4>
  <div className="quick-grease-metrics"><div><small>Расчётная масса</small><strong>{fmt(b.calculated_mass_g)} г</strong></div><div><small>Ёмкость всех полостей</small><strong>{fmt(b.total_capacity_cm3)}{b.total_capacity_cm3!=null?' см³':''}</strong></div></div>
  {b.zones.map(z=><div key={z.id} className="quick-grease-zone" data-testid="assembly-balance-zone" data-zone={z.id} data-mass-g={z.mass_g??''} data-capacity-cm3={z.capacity_cm3??''} data-filled-cm3={z.filled_cm3??''}>
   <div><b>{z.label}</b><span>{fmt(z.fraction_percent)}{z.fraction_percent!=null?'%':''}</span></div>
   {z.fraction_percent!=null&&<progress aria-label={'Доля '+z.label} max={100} value={z.fraction_percent}/>}
   <dl className="quick-fill-breakdown"><div><dt>Ёмкость, см³</dt><dd>{fmt(z.capacity_cm3)}</dd></div><div><dt>Смазка, см³</dt><dd>{fmt(z.filled_cm3)}</dd></div><div><dt>Смазка, г</dt><dd>{fmt(z.mass_g)}</dd></div><div><dt>Остаток полости, см³</dt><dd>{fmt(z.unfilled_cm3)}</dd></div></dl>
  </div>)}
  {b.status==='complete_balance'&&<dl className="quick-fill-breakdown" data-testid="assembly-balance-totals"><div><dt>Объём смазки, см³</dt><dd>{fmt(b.total_filled_cm3)}</dd></div><div><dt>Свободно, см³</dt><dd>{fmt(b.remaining_cm3)}</dd></div><div><dt>Заполнение всего узла, %</dt><dd>{fmt(b.total_fraction_percent)}</dd></div></dl>}
  <small>{b.note}</small>
 </section>;
}
