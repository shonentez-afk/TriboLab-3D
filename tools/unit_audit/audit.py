"""Independent dimensional audit, not a new calculation revision.

Pint is a QA-only dependency. The authoritative immutable passports are
still produced by the existing engine, with its canonical numeric units.
Never infer units from source text, round passports, or change old hashes.
An empirical coefficient with inferred dimensions below is a software
unit convention for checking the formula, NOT evidence of OEM applicability.
"""
import argparse
from importlib.metadata import version
import json
from math import isclose,isfinite,pi,prod
from pathlib import Path
import sys
import pint

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'engine'))
from tribolab.units import Quantity,UNITS

ureg=pint.UnitRegistry(autoconvert_offset_to_baseunit=False)
Q=ureg.Quantity
# Deliberate aliases, no user-controlled expressions.
ALIASES={
    '1':'dimensionless','%':'percent','mm':'millimeter','cm':'centimeter',
    'm':'meter','cm3':'centimeter**3','m3':'meter**3','g':'gram','kg':'kilogram',
    'g/cm3':'gram/centimeter**3','kg/m3':'kilogram/meter**3',
    'rpm':'revolution/minute','rad/s':'radian/second','degC':'degree_Celsius',
    '°C':'degree_Celsius','K':'kelvin','delta_degC':'delta_degree_Celsius','delta_K':'kelvin',
    'N':'newton','kN':'kilonewton','N*m':'newton*meter','Pa':'pascal','kPa':'kilopascal',
    'h':'hour','s':'second','day':'day','g/h':'gram/hour','g/day':'gram/day',
    'cm3/h':'centimeter**3/hour','g/mm2':'gram/millimeter**2',
    'cm3/kg':'centimeter**3/kilogram','1/h':'1/hour','mm/s':'millimeter/second',
}
OUTPUT={}
for unit,kinds in {
    'g':'initial_mass relube_mass seal_fill_mass factory_fill_mass',
    'cm3':'initial_volume relube_volume free_volume',
    'h':'relube_interval sealed_grease_life grease_service_life fatigue_life',
    'g/h':'average_feed continuous_feed_mass',
    'g/day':'daily_feed_mass',
    'cm3/h':'average_feed_volume continuous_feed_volume',
    'kN':'equivalent_load',
    '1':'maintenance_review stroke_count',
}.items():
    for k in kinds.split():OUTPUT[k]=unit

# Independently reviewed canonical parameter contract. Identical keys with
# different physical meaning require a method-specific override.
FIELDS={}
for unit,keys in {
 '1':'a bf c0_p c1 c2 c3 c4 c5 c6 c7 c8 c_p done environment_factor f1 f2 f3 f4 f5 f6 f_contact f_dust f_load f_moisture f_position f_temp f_vibration gpf initial_fraction k kb kf kn kp kr ks kt ku limit load_factor load_ratio multiplier r_limit strokes supports ta te tt x y',
 '%':'a1 a2 a3 a4 bearing_fraction fraction housing_fraction share',
 'h':'annual_hours base_interval f10 fb hours_day interval l10 life operating_hours t1 t2 t3 t4',
 'cm3':'bearing_volume capacity housing_volume v_ref volume',
 'g':'additional_mass after before cartridge dose initial_mass stroke tolerance value',
 'kN':'fa fr p',
 'kg':'mass_kg',
 'g/h':'mass_rate',
 'rpm':'n_limit nmax',
 '°C':'housing_temp temperature_limit',
 'mm':'inner_width',
 'mm/s':'peak_vibration',
 'day':'ppr_days',
 'cm3/kg':'k_space',
 'g/mm2':'c',
}.items():
    for k in keys.split():
        if k in FIELDS:raise AssertionError(k)
        FIELDS[k]=unit
OVERRIDE={
    ('L-FATIGUE-BASE','c'):'kN',
    ('Q-KLUBER-PURGE-VOLUME','dose'):'cm3',
    ('Q-KLUBER-CONTINUOUS','k'):'1/h',
    ('T-OEM-RELUBE','value'):'h',
}
SEMANTICS={
    'hours_day':'operating hours per calendar day (input is count of hours, 0..24)',
    'annual_hours':'operating hours per stated annual reference',
    'ppr_days':'calendar days, not operating hours',
    'peak_vibration':'peak velocity, not RMS',
    'initial_fraction':'ratio, not a percent',
    'fraction':'percentage points, not a ratio',
    'housing_temp':'absolute housing temperature, not bearing temperature or delta',
    'temperature_limit':'absolute temperature, not delta',
}
def quantity(v,unit):
    if type(v) not in (int,float) or not isfinite(v):raise ValueError('Non-finite or non-numeric quantity')
    return Q(v,ALIASES[unit])

def close(a,b,context,rel=1e-10,abs_=1e-9):
    if not isclose(a,b,rel_tol=rel,abs_tol=abs_):
        raise AssertionError(f'{context}: {a} != {b}')

def unit_contract(m):
    mid=m['method_id'];kind=m['result_kind'];unit=m['output_unit'];status=m['actual_status']
    if status=='blocked_source':
        if m['actual_value'] is not None:raise AssertionError(mid+' blocked has value')
        if unit and OUTPUT.get(kind)!=unit:raise AssertionError(mid+' invalid blocked unit')
    else:
        if status!='conditional' or OUTPUT.get(kind)!=unit or not unit:
            raise AssertionError(mid+' output kind/unit mismatch')
        q=quantity(m['actual_value'],unit)
        if q.magnitude<0:raise AssertionError(mid+' negative result')
    params=m['input']['methods'][0]['params'];fields=[]
    for f in m['field_specs']:
        if f['type']!='number':continue
        key=f['key'];expected=OVERRIDE.get((mid,key),FIELDS.get(key))
        if expected is None or f['unit']!=expected:raise AssertionError(mid+'/'+key+' unit contract mismatch: '+str(f['unit']))
        # Keep ranges and percentages as recorded; don't silently accept strings.
        lo,hi=quantity(f['min'],expected),quantity(f['max'],expected)
        if lo.magnitude>hi.magnitude:raise AssertionError(mid+'/'+key+' invalid bounds')
        if status!='blocked_source':
            x=quantity(params[key],expected)
            if not lo.magnitude<=x.magnitude<=hi.magnitude:raise AssertionError(mid+'/'+key+' outside recorded range')
        fields.append(dict(key=key,unit=expected,pint_unit=str(lo.units),dimension=str(lo.dimensionality),
                           semantics=SEMANTICS.get(key,'canonical numeric value')))
    return dict(method_id=mid,output_kind=kind,output_unit=unit,output_dimension=str(ureg.parse_units(ALIASES[unit]).dimensionality) if unit else None,
                status=status,numeric_fields=fields)

def conversions():
    checked=[]
    # Exhaustive same-dimension conversion pairs of the existing whitelist.
    # Kelvin as a differential interval is deliberately not merged with
    # absolute Kelvin; Pint dimensions alone cannot distinguish semantics.
    for src,(dim,_,_) in UNITS.items():
        for dst,(target,_,_) in UNITS.items():
            if dim!=target:
                try:Quantity(value=1.,unit=src).to(dst)
                except ValueError:continue
                raise AssertionError('Cross-domain conversion accepted: '+src+' -> '+dst)
            for x in ([0.,25.,100.] if dim=='temperature' else [0.,1.,15.,500.]):
                actual=Quantity(value=x,unit=src).to(dst).value
                expected=quantity(x,src).to(ALIASES[dst]).magnitude
                close(actual,expected,src+' -> '+dst)
                checked.append(dict(source=src,target=dst,value=x))
    close(quantity(500,'rpm').to('radian/second').magnitude,500*2*pi/60,'rpm')
    close(quantity(25,'degC').to('kelvin').magnitude,298.15,'absolute temperature')
    close(quantity(15,'delta_degC').to('kelvin').magnitude,15.,'temperature increment')
    close(quantity(30,'%').to('dimensionless').magnitude,.3,'percent')
    # Pint's own base units can't separate N*m energy vs torque, frequency
    # vs rpm, or calendar days vs operating hours; semantics stay explicit.
    return checked

def independent(m):
    """Dimensionful equations for selected non-blocked cards.
    All numbers come from the supplied fixture or explicit known arithmetic,
    not the previously calculated answer. No hidden OEM curves inferred.
    """
    if m['actual_status']!='conditional':return None
    mid=m['method_id'];inp=m['input'];p=inp['methods'][0]['params'];b=inp['bearing'];g=inp['grease']
    D,d,B=(quantity(b[k],'mm') for k in ('outer_mm','bore_mm','width_mm'))
    n=quantity(inp['rpm'],'rpm')
    def rho():return quantity(g['density'],'g/cm3')
    def f(k):return quantity(p[k],'%').to('dimensionless')
    def x(k,u):return quantity(p[k],u)
    v=None
    mass_coeff={'Q-SKF-SIDE':.005,'Q-SKF-RING':.002,'Q-SKF-SEALED-SRB':.0015,
                'Q-NKE-W':.002,'Q-NKE-M':.003,'Q-NKE-Y':.004,'Q-FAG-STANDSTILL':.01}
    if mid in mass_coeff:v=Q(mass_coeff[mid],'gram/millimeter**2')*D*B
    elif mid=='Q-NACHI-RELUB':v=Q(.005,'gram/millimeter**2')*D*x('inner_width','mm')
    elif mid=='Q-SKF-VOL':v=pi/4*B*(D**2-d**2)-x('mass_kg','kg')/Q(7.8,'gram/centimeter**3')
    elif mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING'):
        v=rho()*(x('bearing_volume','cm3')+(0.4 if mid.endswith('SIDE') else 0.2)*x('housing_volume','cm3'))
    elif mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
        v=rho()*(x('bearing_volume','cm3')*f('bearing_fraction')+x('housing_volume','cm3')*f('housing_fraction'))+x('additional_mass','g')
    elif mid in ('Q-SNCD-FILL','Q-SNV-FILL','Q-SNL-LOW'):
        v=rho()*(x('bearing_volume','cm3')+x('housing_volume','cm3')*f('housing_fraction'))+x('additional_mass','g')
    elif mid in ('Q-FILL','Q-RENEW'):v=rho()*x('capacity','cm3')*f('fraction')
    elif mid in ('Q-NACHI-FILL','Q-JTEKT-FILL','Q-JTEKT-FILL-LOW','Q-SNR-FILL','Q-SEAL-FILL','Q-KOYO-INSERT-FACTORY','Q-NSK-INIT'):
        v=rho()*x('volume','cm3')*f('fraction')
    elif mid=='Q-SNR-HOUSING-FILL':v=rho()*x('housing_volume','cm3')*f('housing_fraction')
    elif mid=='Q-GL1':v=x('initial_mass','g')*f('fraction')
    elif mid=='Q-NTN-VOL':v=x('k_space','cm3/kg')*x('mass_kg','kg')
    elif mid=='Q-NTN-INIT':v=x('k_space','cm3/kg')*x('mass_kg','kg')*rho()*f('fraction')
    elif mid=='Q-SNR':v=x('c','g/mm2')*D*B
    elif mid in ('PLAN-AUTO','PLAN-FEED-DAILY'):v=x('dose','g')/x('interval','h')
    elif mid=='PLAN-VOLUME-RATE':v=x('mass_rate','g/h')/rho()
    elif mid=='Q-ABB-DAILY':
        # The fixture specifies single-point system; no general OEM k inferred.
        if p['system']!='single':raise AssertionError('Update fixture-specific ABB audit')
        v=x('dose','g')/x('interval','h')
    elif mid=='PLAN-STROKE':v=x('dose','g')/((x('after','g')-x('before','g'))/p['strokes'])
    elif mid=='PLAN-EQUIVALENT-LOAD':v=p['x']*x('fr','kN')+p['y']*x('fa','kN')
    elif mid=='L-FATIGUE-BASE':
        power=3 if p['exponent']=='ball' else 10/3
        v=Q(1e6,'revolution')/n*(x('c','kN')/x('p','kN'))**power
    elif mid in ('T-NKE-LIFE','T-NKE-INITIAL'):
        # Independently transcribed table-9.5 spherical control row, not
        # inferred from output trace. Coefficients carry canonical units.
        if p['series']!='spherical:222':raise AssertionError('Update NKE control row audit')
        v=Q(20e6,'hour*revolution/minute*millimeter**0.5')/(n*d**.5)-Q(7,'hour/millimeter')*d
        if mid=='T-NKE-INITIAL':
            delta=max(0.,(quantity(inp['temperature_c'],'degC')-quantity(70,'degC')).to('delta_degC').magnitude)
            v=v*p['initial_fraction']*p['environment_factor']*2**(-delta/15)
    elif mid=='Q-KLUBER-CONTINUOUS':v=x('volume','cm3')*x('k','1/h')
    elif mid=='Q-SCHAEFFLER-HOT-FEED':v=x('volume','cm3')*f('fraction')/Q(1,'hour')
    elif mid=='Q-SKF-CONTINUOUS':v=Q(1e-4,'gram/millimeter**2/hour')*D*B*p['k']
    elif mid=='Q-SKF-PRECISION-MANUAL':v=x('v_ref','cm3')*p['k']
    elif mid=='Q-PURGE':v=x('dose','g')*p['multiplier']
    elif mid=='Q-KLUBER-PURGE-VOLUME':v=x('dose','cm3')*p['multiplier']
    elif mid=='T-DUTY':v=1/(f('share')/x('t1','h')+(1-f('share'))/x('t2','h'))
    elif mid=='T-DUTY-4':v=1/sum((f('a'+str(i))/x('t'+str(i),'h') for i in range(1,5)),Q(0,'1/hour'))
    elif mid=='PLAN-WORK':v=x('interval','h')
    elif mid in ('T-SNR','PLAN-SNR-PAIR'):v=x('fb','h')*p['te']*p['ta']*p['tt']
    elif mid in ('T-FAG-LEGACY','T-KOYO-INSERT','T-KLUBER-F10Q-INTERVAL'):v=x('life','h')*f('fraction')
    elif mid=='T-NSK-SELF-LUBE':v=x('life','h')/3
    elif mid=='T-JTEKT-MANUAL':v=x('base_interval','h')*p['a']
    elif mid=='L-SKF-GPF':v=x('base_interval','h')*p['load_factor']
    elif mid=='L-SKF-GPF-L1':v=x('l10','h')/2.7
    if v is None:return None
    value=v.to(ALIASES[m['output_unit']]).magnitude
    close(value,m['actual_value'],mid,rel=1e-9,abs_=1e-7)
    return dict(method_id=mid,unit=m['output_unit'],independent_value=value,engine_value=m['actual_value'],
                input_semantics='canonical fixture; algebraic dimensional check only')

def audit(evidence):
    methods=evidence['methods']
    if evidence['count']!=100 or len(methods)!=100 or len({m['method_id'] for m in methods})!=100:
        raise AssertionError('Unexpected method inventory')
    contracts=[unit_contract(m) for m in methods]
    dimensional=[r for m in methods if (r:=independent(m)) is not None]
    conv=conversions()
    return dict(schema='tribolab-unit-audit/1',pint_version=version('pint'),revision='p2-0.2.0-dev5',
                method_contracts=len(contracts),numeric_field_contracts=sum(len(c['numeric_fields']) for c in contracts),
                blocked=sum(c['status']=='blocked_source' for c in contracts),
                independent_formula_checks=len(dimensional),conversion_checks=len(conv),
                contracts=contracts,independent_formulas=dimensional,conversions=conv,
                scope='QA-only; unit metadata and selected independent dimensional algebra, not all empirical formulas or physical validation; no passport revision changes')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(json.loads(a.evidence.read_text(encoding='utf-8')))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Pint QA:',result['method_contracts'],'cards;',result['numeric_field_contracts'],'numeric fields;',result['independent_formula_checks'],'independent formulas;',result['conversion_checks'],'conversions')
