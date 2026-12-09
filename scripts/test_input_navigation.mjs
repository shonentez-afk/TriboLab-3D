import {test} from 'node:test';
import assert from 'node:assert/strict';
import {FieldInputError,asProblem,csvLine,lineRange,fromCsv,checked,physicalProblem,checkRheometer,checkPenProtocol,checkCycle,checkL2} from '../apps/desktop/src/grease_lab/input_navigation.mjs';
import {inspectMeasurementCsv} from '../apps/desktop/src/grease_lab/measurement_csv.mjs';
import {decimal,preparePenetration} from '../apps/desktop/src/grease_lab/penetrometer.mjs';
import * as E from '../apps/desktop/src/grease_lab/engineering.mjs';
import {runCycle} from '../apps/desktop/src/grease_lab/cycle.mjs';
import study from '../apps/desktop/src/grease_lab/study_core.mjs';
const issue=(fn,field,row)=>assert.throws(fn,e=>e instanceof FieldInputError&&e.field===field&&(row===undefined||e.row===row));
test('exact row ranges including CRLF and empty rows',()=>{
 const raw='a\r\nbb\n\r\nccc\r';
 for(const [row,expected] of [[1,'a'],[2,'bb'],[3,''],[4,'ccc'],[5,'']])assert.equal(raw.slice(...lineRange(raw,row)),expected);
 assert.equal(lineRange(raw,0),null);assert.equal(lineRange(raw,6),null);
 assert.equal(csvLine('B · Строка 2: depth'),2);assert.equal(csvLine('Ошибка кодировки'),undefined);
});
test('rejected file and manual row share exact parser row but retain their own text',()=>{
 const original='0;0;0;0\n2;10;12;14\n5;25;27;29',bad='0;0;0;0\r\n2;10;bad;14\r\n5;25;27;29';
 try{inspectMeasurementCsv(bad,'pen',{depth_mm:65});assert.fail('expected error')}catch(e){
  const p=asProblem(fromCsv(e,'csv-B'));
  assert.equal(p.field,'csv-B');assert.equal(p.row,2);
  assert.equal(bad.slice(...lineRange(bad,p.row)),'2;10;bad;14');
 }
 assert.equal(inspectMeasurementCsv(original,'pen',{depth_mm:65}).raw,original);
});
test('missing numbers and finite format, preserve decimal notation',()=>{
 issue(()=>checked('','T','T'),'T');issue(()=>checked('bad','R','R'),'R');
 assert.equal(checked('0,55','n','n'),.55);assert.equal(checked('1e-10','U','U'),1e-10);
 assert.equal(checked('0','rpm','rpm'),0);
 assert.equal(asProblem(''),null);
});
for(const [id,field,call] of [
 ['density','T',()=>E.densityAt({rho:900,Tref:20,beta:.0006,T:81,Tmin:20,Tmax:80,source:'QA'})],
 ['penetration','after',()=>E.penetrationChange({before:280,after:1001,source:'QA'})],
 ['pipe','R',()=>E.pipeHB({radius_m:0,length_m:1,delta_p_Pa:1e5,tau:250,K:40,n:.55})],
 ['heat','C',()=>E.thermalBalance({T0:40,Ta:25,rpm:900,torque_Nm:.3,other_W:0,H_W_K:1,C_J_K:0,seconds:600})],
 ['ehl','k',()=>E.ehlReference({U:1e-10,G:1000,W:1e-5,k:9,Rx_m:.01,rq1_m:1e-7,rq2_m:2e-7})]
])test('route exact core rejection: '+id,()=>assert.throws(call,e=>{const p=physicalProblem(id,e);return p.field===field&&p.message===e.message}));
test('do not invent target for runtime or archive failures',()=>assert.deepEqual(physicalProblem('pipe',Error('Расход вне численного диапазона')),{message:'Расход вне численного диапазона',field:undefined,row:undefined}));
const rheo={model:'HB',T:'25',tau:'100',K:'40',n:'0.55',lo:'1',hi:'100'};
test('rheometer model-dependent fields and bounds',()=>{
 checkRheometer(rheo,false);checkRheometer({...rheo,model:'Bingham',n:''},false);
 checkRheometer({...rheo,model:'PowerLaw',tau:''},false);
 checkRheometer({...rheo,n:'',tau:'',K:'',lo:'',hi:''},true);
 issue(()=>checkRheometer({...rheo,T:''},true),'T');
 issue(()=>checkRheometer({...rheo,n:'2.1'},false),'n');
 issue(()=>checkRheometer({...rheo,hi:'1'},false),'hi');
});
const pen={method:'QA',cone:'QA',mass_g:'150',cup_mm:'70',depth_mm:'65',T_C:'25',strokes:'60',instrument:'QA'};
test('Pen protocol validated before A/B rows, retains numeric rules',()=>{
 checkPenProtocol(pen,'worked60',decimal);
 issue(()=>checkPenProtocol({...pen,depth_mm:'0x10'},'worked60',decimal),'depth_mm');
 issue(()=>checkPenProtocol({...pen,method:''},'worked60',decimal),'method');
 issue(()=>checkPenProtocol(pen,'',decimal),'state');
 issue(()=>checkPenProtocol({...pen,strokes:'59'},'worked60',decimal),'strokes');
 issue(()=>checkPenProtocol({...pen,strokes:'60.5'},'worked60',decimal),'strokes');
 assert.equal(preparePenetration({...pen,mass_g:150,cup_mm:70,depth_mm:65,T_C:25,state:'worked60',strokes:60},{material:'QA',lot:'A',source:'QA',csv:'0;0;0;0\n5;25;27;29'}).maxTime,5);
});
const phase={name:'QA',seconds:'600',rpm:'900',Ta:'25',M:'0.3',other:'0',H:'1',bleed:'1',supply:'2',loss:'0.8',rateSource:'QA'};
const cycle={T0:'40',C:'400',oil:true,mass:'10',fraction:'80',reservoir:'1',contact:'0.1',phases:[phase,{...phase,rpm:'0'}]};
test('cycle rejects exact second stage and preserves all other values',()=>{
 const d=structuredClone(cycle);checkCycle(d);d.phases[1].Ta='301';
 const before=JSON.stringify(d);issue(()=>checkCycle(d),'phase-1-Ta');assert.equal(JSON.stringify(d),before);
 d.phases[1].Ta='25';d.phases[1].loss='36001';issue(()=>checkCycle(d),'phase-1-loss');
 d.phases[1].loss='0';d.contact='8';issue(()=>checkCycle(d),'contact');
 checkCycle({...cycle,oil:false,mass:'',fraction:'',reservoir:'',contact:''});
});
test('cycle preflight and unchanged core agree at inclusive bounds',()=>{
 const p={...phase,seconds:'0.001',rpm:'-100000',Ta:'-100',M:'0',other:'0',H:'0',bleed:'36000',supply:'0',loss:'0'};
 const d={...cycle,T0:'-100',C:'0.001',mass:'0',fraction:'0',reservoir:'0',contact:'0',phases:[p]};
 checkCycle(d);
 const res=runCycle({source:'QA',T0:-100,C_J_K:.001,oil:{grease_kg:0,oil_fraction:0,reservoir_kg:0,contact_kg:0,source:'QA'},phases:[{name:'QA',seconds:.001,rpm:-100000,Ta:-100,torque_Nm:0,other_W:0,H_W_K:0,oilRates:[10,0,0],rateSource:'QA'}]});
 assert.equal(res.final.T_C,-100);
});
const l2={R:'50',B:'25',h:'2',T:'70',rpm:'900',tilt:'0',traction:'0.25',swirl:'0.25',feed:'0',drain:'0',feedAngle:'0',nameA:'QA-A',nameB:'QA-B'};
for(const side of ['A','B'])for(const [k,v] of Object.entries({aT:'20',atau:'250',aK:'40',an:'0.55',bT:'80',btau:'80',bK:'15',bn:'0.65',rho20:'900',beta:'0.0006',tRec:'60',kBreak:'0.002',residual:'0.5'}))l2[side+k]=v;
test('L2 common geometry, side B and temperature range are routed separately',()=>{
 checkL2(l2);issue(()=>checkL2({...l2,h:'6'}),'h');issue(()=>checkL2({...l2,B:''}),'B');
 issue(()=>checkL2({...l2,BbT:'20'}),'BbT');issue(()=>checkL2({...l2,BaK:'0'}),'BaK');
 issue(()=>checkL2({...l2,T:'81'}),'T');
 const d={...l2,h:'5'};checkL2(d);const p={name:'QA',source:'QA',evidence:'demonstration',a:{T:20,tau:250,K:40,n:.55},b:{T:80,tau:80,K:15,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5};
 const s=study.settings({geometry:{R:.05,B:.025,h:.005,nt:24,nz:6,pattern:'patch'},conditions:{T:70,rpm:900,tilt:0,traction:.25,swirl:.25,feed:0,drain:0,feedAngle:0},materials:[p,p]});
 assert.equal(s.geometry.h,.005);
});
