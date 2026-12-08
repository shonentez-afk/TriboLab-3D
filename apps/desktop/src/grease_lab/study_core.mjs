/* Portable, original, dependency-free Grease Engineering study API. No DOM.
   Dimensions in SI in the solver; exchange explicitly named units. */

'use strict';
import GP from './physics_solver.mjs';
const SCHEMA='tribolab.grease-study', VERSION=1, MODEL='attached-cylindrical-thin-layer/HB-0.4';
const number=(v,label,lo=-Infinity,hi=Infinity)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<lo||v>hi)throw Error(label);return v;};
const optional=(v,label,lo,hi)=>v==null?null:number(v,label,lo,hi);
const txt=(v,n=1000)=>typeof v==='string'?v.slice(0,n):'';
const grade=s=>['000','00','0','1','2','3','4','5','6','1-2','2-3'].includes(s)?s:null;
const copy=s=>JSON.parse(JSON.stringify(s));
function context(raw){
 if(!raw||raw.schema!==SCHEMA||raw.version!==VERSION||!raw.node||!raw.material||!raw.operating)throw Error('Unsupported grease study context.');
 const n=raw.node,m=raw.material,o=raw.operating;
 let node={designation:txt(n.designation),family:txt(n.family,150),bore_mm:optional(n.bore_mm,'bore_mm',.001,10000),outer_mm:optional(n.outer_mm,'outer_mm',.001,10000),width_mm:optional(n.width_mm,'width_mm',.001,10000),width_kind:txt(n.width_kind,50),reference:txt(n.reference),housing:txt(n.housing),housing_reference:txt(n.housing_reference),bearing_free_cm3:optional(n.bearing_free_cm3,'bearing_free_cm3',0,1e9),housing_left_cm3:optional(n.housing_left_cm3,'housing_left_cm3',0,1e9),housing_right_cm3:optional(n.housing_right_cm3,'housing_right_cm3',0,1e9)};
 if(node.bore_mm!=null&&node.outer_mm!=null&&node.outer_mm<=node.bore_mm)throw Error('Bearing outer diameter must exceed bore.');
 let material={name:txt(m.name),nlgi:grade(m.nlgi),penetration_01mm:optional(m.penetration_01mm,'penetration',0,1000),penetration_min_01mm:optional(m.penetration_min_01mm,'penetration min',0,1000),penetration_max_01mm:optional(m.penetration_max_01mm,'penetration max',0,1000),penetration_standard:txt(m.penetration_standard,150),density_kg_m3:optional(m.density_kg_m3,'density',10,10000),density_temperature_C:optional(m.density_temperature_C,'density temperature',-100,300),base_oil:txt(m.base_oil,150),thickener:txt(m.thickener,150),nu40_mm2_s:optional(m.nu40_mm2_s,'nu40',.01,1e7),nu100_mm2_s:optional(m.nu100_mm2_s,'nu100',.01,1e7),t_min_C:optional(m.t_min_C,'t_min',-150,350),t_max_C:optional(m.t_max_C,'t_max',-150,350),reference:txt(m.reference)};
 if(material.penetration_min_01mm!=null&&material.penetration_max_01mm!=null&&material.penetration_min_01mm>material.penetration_max_01mm)throw Error('Penetration range reversed.');
 if(material.t_min_C!=null&&material.t_max_C!=null&&material.t_min_C>=material.t_max_C)throw Error('Temperature range reversed.');
 return {schema:SCHEMA,version:VERSION,source:txt(raw.source,300),source_revision:txt(raw.source_revision,300),node,material,operating:{rpm:optional(o.rpm,'rpm',-1e6,1e6),temperature_C:optional(o.temperature_C,'temperature_C',-100,300),cold_start_C:optional(o.cold_start_C,'cold_start_C',-100,300),load_kN:optional(o.load_kN,'load_kN',0,1e7),capacity_kN:optional(o.capacity_kN,'capacity_kN',.000001,1e7)},approved:false};
}
function fromCalcInput(input,revision=''){
 if(!input||!input.bearing||!input.grease)throw Error('CalcInput must include bearing and grease.');
 const b=input.bearing,g=input.grease,a=input.assembly||{};
 return context({schema:SCHEMA,version:VERSION,source:'TriboLab 3D / CalcInput',source_revision:revision,node:{designation:b.designation,family:b.family,bore_mm:b.bore_mm,outer_mm:b.outer_mm,width_mm:b.width_mm,width_kind:b.width_kind,reference:b.reference,housing:a.designation,housing_reference:a.reference,bearing_free_cm3:a.bearing_volume,housing_left_cm3:a.housing_left_volume,housing_right_cm3:a.housing_right_volume},material:{name:g.name,nlgi:g.nlgi,penetration_01mm:g.penetration,penetration_min_01mm:g.penetration_min,penetration_max_01mm:g.penetration_max,penetration_standard:g.penetration_standard,density_kg_m3:g.density==null?null:number(g.density,'density g/cm3',.01,10)*1000,density_temperature_C:null,base_oil:g.base_oil,thickener:g.thickener,nu40_mm2_s:g.nu40,nu100_mm2_s:g.nu100,t_min_C:g.t_min,t_max_C:g.t_max,reference:g.reference},operating:{rpm:input.rpm,temperature_C:input.temperature_c}});
}
function settings(raw){
 if(!raw||!raw.geometry||!raw.conditions||!Array.isArray(raw.materials)||raw.materials.length!==2)throw Error('Pair requires geometry, conditions and two profiles.');
 let g=raw.geometry,c=raw.conditions;
 let geometry={R:number(g.R,'R: 5..1000 mm',.005,1),B:number(g.B,'B: 5..500 mm',.005,.5),h:number(g.h,'h',0,.1*g.R),nt:number(g.nt,'nt',8,128),nz:number(g.nz,'nz',2,32),pattern:g.pattern==='uniform'?'uniform':'patch'};
 if(!Number.isInteger(geometry.nt)||!Number.isInteger(geometry.nz)||geometry.nt*geometry.nz>1024)throw Error('Invalid grid.');
 let conditions={T:number(c.T,'T',-100,300),rpm:number(c.rpm,'rpm',-10000,10000),tilt:number(c.tilt,'tilt',-Math.PI/2,Math.PI/2),traction:number(c.traction,'traction',0,10),swirl:number(c.swirl,'swirl',0,1),feed:number(c.feed,'feed',0,.1),drain:number(c.drain,'drain',0,.1),feedAngle:number(c.feedAngle,'feedAngle',-2*Math.PI,2*Math.PI)};
 let materials=raw.materials.map((p,i)=>{if(!p||!p.a||!p.b||!txt(p.name).trim()||!txt(p.source).trim())throw Error('A/B: name, data source, two HB sets required.');const rho20=number(p.rho20,'rho20',300,2000),beta=number(p.beta,'beta',0,.003),density=rho20/(1+beta*(conditions.T-20));if(!(density>0&&Number.isFinite(density)))throw Error('Density outside model.');for(let x of [p.a,p.b]){number(x.T,'HB temperature',-100,300);number(x.tau,'HB yield stress',0,5000);number(x.K,'HB K',.01,5000);number(x.n,'HB exponent',.1,2);}let rheo=GP.rheoAt(p.a,p.b,conditions.T);if(!rheo)throw Error('A/B '+(i?'B':'A')+': temperature outside the two HB datasets or invalid parameters.');return {name:txt(p.name,150),source:txt(p.source),evidence:p.evidence==='user_data'?'user_data':'demonstration',a:{T:p.a.T,tau:p.a.tau,K:p.a.K,n:p.a.n},b:{T:p.b.T,tau:p.b.tau,K:p.b.K,n:p.b.n},rho20,beta,tRec:number(p.tRec,'tRec',.1,1e5),kBreak:number(p.kBreak,'kBreak',0,10),residual:number(p.residual,'residual',0,1)};});
 return {geometry,conditions,materials};
}
function runtime(p,c){return {...c,rho:p.rho20/(1+p.beta*(c.T-20)),rheo:GP.rheoAt(p.a,p.b,c.T),tRec:p.tRec,kBreak:p.kBreak,residual:p.residual};}
function createPair(raw){const spec=settings(raw),states=spec.materials.map(p=>GP.make({...spec.geometry,T:spec.conditions.T,rho:runtime(p,spec.conditions).rho}));return {model:MODEL,spec,states};}
const cloneState=s=>({...s,m:s.m.slice(),s:s.s.slice()});
function advancePair(pair,seconds=.025,maxSteps=100){number(seconds,'Comparison step',1e-6,.1);number(maxSteps,'Step budget',1,1000);if(!Number.isInteger(maxSteps))throw Error('Step budget must be integral.');let target=pair.states[0].t+seconds;const next=pair.states.map(cloneState);let counts=[];
 for(let i=0;i<2;i++){let s=next[i],p=runtime(pair.spec.materials[i],pair.spec.conditions),steps=0;while(target-s.t>1e-10){if(++steps>maxSteps)throw Error('Adaptive step budget exceeded. Reduce speed/traction or use lighter grid.');GP.step(s,p,Math.min(.025,target-s.t));if(GP.metrics(s).maxH/s.R>.100001)throw Error('Thin-layer limit exceeded.');}counts.push(steps);}
 pair.states=next;return {time_s:target,steps:counts};
}
function pairMetrics(pair){return pair.states.map((s,i)=>{let m=GP.metrics(s),p=pair.spec.materials[i],r=runtime(p,pair.spec.conditions);return {name:p.name,source:p.source,evidence:p.evidence,time_s:s.t,temperature_C:s.T,mass_kg:m.total,initial_kg:s.initial,feed_kg:s.feed,drain_kg:s.drain,balance_error_kg:m.error,max_thickness_mm:m.maxH*1000,mean_thickness_mm:m.meanH*1000,structure:m.structure,lower_mass_fraction:m.lower,first_half_mass_fraction:m.first,max_mean_shear_s_1:s.maxGamma,density_kg_m3:s.rho,yield_Pa:r.rheo.tau,thickness_mm:m.arr.map(x=>x*1000)};});}
function result(pair){return {schema:'tribolab.grease-pair-result',version:1,model:MODEL,approved:false,scope:'Attached thin layer on a cylinder; fixed uniform temperature; prescribed traction/feed/drain; not full bearing CFD.',spec:copy(pair.spec),results:pairMetrics(pair)};}
const api={SCHEMA,VERSION,MODEL,context,fromCalcInput,settings,createPair,advancePair,pairMetrics,result};
export default api;
