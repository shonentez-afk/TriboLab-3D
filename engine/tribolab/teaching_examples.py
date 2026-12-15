"""Read-only synthetic teaching cases, projected from the existing P2
arithmetic regression fixtures (test_handbook_methods and
test_thermal_material_dependencies). Chart readings in these examples are
illustrative numbers, not new digitized manufacturer diagrams or norms.
No proof/approval, no automatic loading into a production draft.
"""
from copy import deepcopy
from .multicalc import BEARINGS

REF='Handbook fixture; manual source reading/synthetic input, not a production norm'
ASSEMBLY={'bearing_volume':193.89,'bearing_fraction':100,'housing_volume':600,'housing_fraction':40,'additional_mass':10.8,'distinct_zones':'yes'}
HOUSING={'bearing_volume':193.89,'housing_volume':600,'additional_mass':10.8,'specific_housing':'yes'}
CALENDAR={'period':'month','interval_approved':'yes','escape_confirmed':'yes'}
SCH={'base_interval':8000,'kf':8,'c0_p':20,'kt':.5,'kp':.8,'kr':1,'ku':.8,'ks':.6,'scope_confirmed':'yes'}
GFT={'f10':10000,'f1':.8,'f2':.6,'f5':1,'f6':1,'other_factors_accounted':'yes'}
FULL={'f10':10000,'kn':2,'kb':.5,'f1':.8,'f2':.6,'f3':.9,'f4':1,'f5':1,'f6':1,'scope_confirmed':'yes'}
STLE={'housing_temp':60,'dust':'light_nonabrasive','moisture':'below80','peak_vibration':1,'orientation':'horizontal'}
SKF={'row':'srb_213_222_238_239','c_p':15,'nmax':3000,'base_interval':1000,'ring_rotation':'inner','orientation':'horizontal','cold_extension':'no','cage_reduction':'no','environment_factor':1,'row_confirmed':'yes'}
OEM={'value':24,'equipment':'fixture exact unit','scope_confirmed':'yes'}
SEALED={'bearing_index':2,'bearing_changes':{'construction':'sealed','serviceable':False,'single_row_deep_groove':True},'rpm':3600,'temperature':90}
HANDBOOK_CASES={
    'Q-NSK-INIT': ({'volume':200,'fraction':60,'nmax':2000}, {}),
    'Q-SNR-FILL': ({'volume':200,'fraction':25}, {}),
    'Q-NACHI-FILL': ({'volume':200,'fraction':40}, {}),
    'Q-JTEKT-FILL': ({'volume':200,'fraction':40}, {}),
    'Q-JTEKT-FILL-LOW': ({'volume':200,'fraction':75,'low_speed':'yes'}, {}),
    'Q-KOYO-INSERT-FACTORY': ({'volume':20,'fraction':35,'insert':'yes'}, SEALED),
    'Q-ASSEMBLY-FILL': (ASSEMBLY, {}),
    'Q-SNL-LOW': ({**HOUSING,'housing_fraction':75}, {}),
    'Q-SNV-FILL': ({**HOUSING,'housing_fraction':60}, {}),
    'Q-SNCD-FILL': ({**HOUSING,'housing_fraction':60}, {}),
    'Q-SNR-HOUSING-FILL': ({'housing_volume':600,'housing_fraction':50,'specific_housing':'yes'}, {}),
    'Q-SEAL-FILL': ({'volume':12,'fraction':100,'distinct_zone':'yes'}, {}),
    'Q-SNR-INIT': ({'increase':'plus20','unit_confirmed':'yes','escape_confirmed':'yes'}, {'bearing_index':1}),
    'Q-SNR-INIT-VOLUME': ({'increase':'base','unit_confirmed':'yes','escape_confirmed':'no'}, {'bearing_index':1}),
    'Q-FAG': (CALENDAR, {}),
    'Q-KLUBER': ({'period':'month','interval_approved':'yes'}, {}),
    'Q-NSK-SAF': ({**CALENDAR,'period':'special','saf':'yes'}, {}),
    'Q-RENEW-ASSEMBLY': ({**ASSEMBLY,'old_removed':'yes'}, {}),
    'Q-PURGE': ({'dose':16,'multiplier':2.5,'escape_confirmed':'yes','procedure_confirmed':'yes'}, {}),
    'Q-GL1': ({'initial_mass':200,'fraction':60,'exact_gl1':'yes'}, {}),
    'Q-FAG-STANDSTILL': ({'standstill_confirmed':'yes','escape_confirmed':'yes','procedure_confirmed':'yes'}, {}),
    'Q-KLUBER-STANDSTILL': ({'standstill_confirmed':'yes','escape_confirmed':'yes','procedure_confirmed':'yes'}, {}),
    'PLAN-FEED-DAILY': ({'dose':12,'interval':600,'hours_day':16,'cartridge':120,'operating_hours':8000,'basis_ref':REF}, {}),
    'Q-SKF-CONTINUOUS': ({'k':.3,'continuous_confirmed':'yes','escape_confirmed':'yes'}, {}),
    'Q-KLUBER-CONTINUOUS': ({'volume':200,'k':.5,'continuous_confirmed':'yes','escape_confirmed':'yes'}, {}),
    'Q-SCHAEFFLER-HOT-FEED': ({'volume':200,'fraction':1.5,'continuous_confirmed':'yes','escape_confirmed':'yes'}, {}),
    'T-SCHAEFFLER-LIFE': (SCH, {}),
    'T-SCHAEFFLER': (SCH, {}),
    'T-FAG-LEGACY': ({'life':4800,'fraction':60}, {}),
    'T-NSK': ({'base_interval':6000,'load_ratio':.08,'kp':1}, {'bearing_index':3,'temperature':85,'rpm':1500}),
    'T-NSK-SELF-LUBE': ({'life':4800,'insert_confirmed':'yes'}, {}),
    'T-KOYO-INSERT': ({'life':4800,'fraction':25,'insert_confirmed':'yes'}, {}),
    'T-NACHI': ({'base_interval':5000,'scope_confirmed':'yes'}, {}),
    'T-GFT-KLUBER': (GFT, {}),
    'T-GFT-INTERVAL': ({**GFT,'fraction':70}, {}),
    'T-KLUBER-F10Q': (FULL, {}),
    'T-KLUBER-F10Q-INTERVAL': ({'life':4320,'fraction':50}, {}),
    'L-SKF-GPF': ({'gpf':1,'base_interval':5400,'load_factor':.5,'scope_confirmed':'yes'}, SEALED),
    'L-SKF-GPF-L1': ({'l10':5400,'scope_confirmed':'yes'}, SEALED),
    'L-NACHI': ({'nmax':10000,'r_limit':1,'temperature_limit':100,'mineral_lithium':'yes'}, SEALED),
    'T-SKF-PRECISION-MANUAL': ({'base_interval':1000,**{'c'+str(i):(.5 if i==1 else 1) for i in range(1,9)}}, {'bearing_index':3}),
    'Q-OEM-RELUBE': (OEM, {}),
    'T-OEM-RELUBE': (OEM, {}),
    'Q-OEM-INITIAL': (OEM, {}),
    'Q-OEM-SEAL': (OEM, {}),
    'Q-TIMKEN-RESULT': (OEM, {}),
    'Q-ABB-DAILY': ({'dose':55,'interval':7600,'system':'single','equipment':'M3_P315_ 4p DE 50Hz','system_confirmed':'yes'}, {}),
    'PLAN-WORK': ({'interval':1600,'hours_day':24,'annual_hours':8000,'dose':16,'supports':4,'ppr_days':14,'basis_ref':REF}, {}),
    'PLAN-STROKE': ({'before':42,'after':58,'strokes':10,'dose':16.56,'tolerance':.6}, {}),
    'T-STLE-CATEGORIES': (STLE, {}),
    'PLAN-VOLUME-RATE': ({'mass_rate':.9,'basis_ref':REF}, {}),
    'T-DUTY-4': ({'a1':60,'t1':2000,'a2':40,'t2':500,'a3':0,'t3':1,'a4':0,'t4':1,'scope_confirmed':'yes'}, {}),
    'PLAN-SNR-PAIR': ({'fb':2300,'te':.5,'ta':.8,'tt':.3,'c':.0028,'pair_confirmed':'yes'}, {'bearing_index':1,'rpm':1500,'temperature':90}),
    'Q-NACHI-INIT-CONVERT': ({'same_volume':'yes'}, {'density':.99}),
    'PLAN-EQUIVALENT-LOAD': ({'fr':2,'fa':1,'x':.5,'y':1.5,'basis_ref':REF}, {}),
    'L-FATIGUE-BASE': ({'c':21.6,'p':2,'exponent':'ball','basis_ref':REF}, {'bearing_index':2,'rpm':3600}),
    'T-SKF-CHECKED': (SKF, {}),
    'Q-FAG-LIMITED': (OEM, {}),
    'Q-KLUBER-PURGE-VOLUME': ({'dose':20,'multiplier':2.5,'escape_confirmed':'yes','procedure_confirmed':'yes'}, {}),
    'PLAN-SKF-RENEW': ({'limit':5,'done':3,'scope_confirmed':'yes'}, {}),
}
LEGACY_CASES={
 'Q-SKF-SIDE':({},{}),
 'Q-SKF-RING':({},{}),
 'Q-SKF-SEALED-SRB':({}, {'bearing_changes':{'construction':'sealed'}}),
 'Q-SKF-VOL':({'mass_kg':1},{}),
 'Q-FILL':({'capacity':200,'fraction':30},{}),
 'Q-HOUSING-SIDE':({'bearing_volume':200,'housing_volume':100},{}),
 'Q-HOUSING-RING':({'bearing_volume':200,'housing_volume':100},{}),
 **{'Q-NKE-'+k:({'displacement':'outlet','displacement_ref':REF},{}) for k in ('W','M','Y')},
 'Q-SNR':({'c':.0028,'reading_ref':REF},{'bearing_index':1}),
 'Q-RENEW':({'capacity':200,'fraction':30,'old_removed':'yes'},{}),
 'PLAN-AUTO':({'dose':12,'interval':400,'operating_hours':8000,'cartridge':120,'stroke':1.2,'reading_ref':REF},{}),
 'T-DUTY':({'share':60,'t1':2000,'t2':500,'reading_ref':REF},{}),
 'Q-NACHI-INIT':({'reading_ref':REF},{}),
 'Q-NACHI-RELUB':({'inner_width':30,'reading_ref':REF},{}),
 'Q-NTN-VOL':({'mass_kg':1,'k_space':35,'reading_ref':REF},{}),
 'Q-NTN-INIT':({'mass_kg':1,'k_space':35,'fraction':30,'reading_ref':REF},{}),
 'T-NKE-LIFE':({'series':'spherical:222'},{}),
 'T-NKE-INITIAL':({'series':'spherical:222','initial_fraction':.5,'environment_factor':1,'reading_ref':REF},{}),
 'T-STLE':({**dict.fromkeys(('f_temp','f_dust','f_moisture','f_vibration','f_position'),1),'reading_ref':REF},{}),
 'L-NSK-GENERAL':({'nmax':10000,'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'L-NSK-WIDE':({'nmax':10000,'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'L-JTEKT':({'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'T-SKF':({'base_interval':1000,'bf':2,'environment_factor':1,'allow_cold_extension':'no','reading_ref':REF},{}),
 'Q-SKF-PRECISION-MANUAL':({'v_ref':2,'k':.5,'reading_ref':REF},{'bearing_index':3}),
 'T-SNR':({'fb':2300,'te':.5,'ta':.8,'tt':.3,'reading_ref':REF},{}),
 'T-JTEKT-MANUAL':({'base_interval':5000,'a':1,'reading_ref':REF},{}),
 'T-NTN-MANUAL':({'n_limit':11000,'f_load':.96,'f_contact':1,'base_interval':5500,'ultage':'no','reading_ref':REF},{'bearing_index':2,'rpm':3600}),
}
EXAMPLES={**HANDBOOK_CASES,**LEGACY_CASES}

def example_request(spec):
    mid=spec['id']
    if not spec['enabled']:return None
    local,kw=deepcopy(EXAMPLES[mid])
    if mid in ('Q-KOYO-INSERT-FACTORY','T-KOYO-INSERT','T-NSK-SELF-LUBE'):
        b=dict(bore_mm=25,outer_mm=52,width_mm=34.1,family='ball')
    else:
        b=deepcopy(BEARINGS[kw.get('bearing_index',0)])
    shared={**b,'rpm':kw.get('rpm',500),'temperature_c':70,'density':.9,'base_oil':'Минеральное'}
    return dict(id=mid,shared={f['key']:shared[f['key']] for f in spec['shared'] if f.get('when')!='hot'},
                params={f['key']:local[f['key']] for f in spec['local'] if f['key'] in local})
