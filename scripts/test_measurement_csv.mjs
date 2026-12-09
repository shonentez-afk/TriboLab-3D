import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {inspectMeasurementCsv as inspect,CSV_FORMATS,CSV_LIMIT} from '../apps/desktop/src/grease_lab/measurement_csv.mjs';
import {fitHB} from '../apps/desktop/src/grease_lab/engineering.mjs';
import {preparePenetration,penetrationAt} from '../apps/desktop/src/grease_lab/penetrometer.mjs';
const fixture=name=>readFileSync(new URL('../docs/lab_demo_inputs/'+name,import.meta.url),'utf8');
for(const side of ['A','B'])for(const T of [20,80])test('HB '+side+' '+T+' original CSV',()=>{
 const raw=fixture('HB_'+side+'_T'+T+'.csv'),p=inspect(raw,'hb');
 assert.equal(p.raw,raw);assert.equal(p.count,6);assert.equal(p.firstRows.length,5);
 assert.equal(p.ranges[0].min,.1);assert.equal(p.ranges[0].max,500);
 assert.deepEqual(p.rows,raw.trim().split(/\r?\n/).map(l=>l.split(';').map(Number)));
 const f=fitHB(p.rows);assert.equal(f.points,6);assert.equal(f.approved,false);assert.ok(f.rmse_Pa<.01);
});
for(const [side,last] of [['A',[5,25,27,29]],['B',[5,18,20,22]]])test('PEN '+side+' original CSV',()=>{
 const raw=fixture('PEN_'+side+'.csv'),p=inspect(raw,'pen',{depth_mm:65});
 assert.equal(p.raw,raw);assert.equal(p.count,3);assert.deepEqual(p.rows.at(-1),last);assert.deepEqual(p.warnings,[]);
});
const hb=CSV_FORMATS.hb.template,pen=CSV_FORMATS.pen.template;
test('BOM CRLF and decimal comma preserve input',()=>{const raw='\uFEFF'+hb.replaceAll('.',',').replaceAll('\n','\r\n');assert.deepEqual(inspect(raw,'hb').rows,inspect(hb,'hb').rows);assert.equal(inspect(raw,'hb').raw,raw)});
test('HB tab or space separation',()=>{for(const sep of ['\t',' '])assert.deepEqual(inspect(hb.replaceAll(';',sep),'hb').rows,inspect(hb,'hb').rows)});
for(const [name,raw,kind,options,re] of [
 ['header','gamma;tau\n'+hb,'hb',{},/Строка 1/],
 ['interior blank',hb.replace('1;290',''),'hb',{},/Строка 2/],
 ['missing cell',hb.replace('1;290','1;'),'hb',{},/Строка 2/],
 ['extra cell',hb.replace('1;290','1;290;3'),'hb',{},/Строка 2/],
 ['nonfinite',hb.replace('1;290','1;1e309'),'hb',{},/Строка 2/],
 ['unit suffix',hb.replace('1;290','1;290 Па'),'hb',{},/Строка 2/],
 ['hex',hb.replace('1;290','1;0xff'),'hb',{},/Строка 2/],
 ['negative HB gamma',hb.replace('1;290','-1;290'),'hb',{},/Строка 2/],
 ['zero HB stress',hb.replace('1;290','1;0'),'hb',{},/Строка 2/],
 ['HB too few distinct','1;2\n1;3\n2;4\n2;5','hb',{},/4 разных/],
 ['PEN nonzero origin',pen.replace('0;0;0;0','0;0;0;1'),'pen',{},/Строка 1/],
 ['PEN duplicate time',pen.replace('5;25;27;29','2;25;27;29'),'pen',{depth_mm:65},/Строка 3: время не больше/],
 ['PEN reverse time',pen.replace('5;25;27;29','1;25;27;29'),'pen',{},/Строка 3/],
 ['PEN missing cell',pen.replace('2;10;12;14','2;10;;14'),'pen',{},/Строка 2/],
 ['PEN negative depth',pen.replace('2;10;12;14','2;10;-12;14'),'pen',{},/Строка 2/],
 ['PEN bottom',pen,'pen',{depth_mm:29},/Строка 3: конус/],
 ['PEN >600s',pen.replace('5;25;27;29','601;25;27;29'),'pen',{},/Строка 3/],
 ['PEN wrong separator',pen.replaceAll(';','\t'),'pen',{},/Строка 1/],
 ['byte limit','я'.repeat(CSV_LIMIT/2+1),'hb',{},/100 КБ/]
])test(name,()=>assert.throws(()=>inspect(raw,kind,options),re));
test('depth unknown is explicitly pending',()=>assert.equal(inspect(pen,'pen').warnings.length,1));
test('templates pass, no mutation on error',()=>{const original=inspect(pen,'pen',{depth_mm:65});assert.throws(()=>inspect('0;0;0;0\n0;1;2;3','pen'),/Строка 2/);assert.equal(original.raw,pen);assert.equal(inspect(hb,'hb').count,4)});
test('actual replay via unchanged core',()=>{
 const p={method:'QA',cone:'QA',mass_g:150,cup_mm:70,depth_mm:65,T_C:25,state:'worked60',strokes:60,instrument:'QA'};
 const sample=side=>({material:'QA '+side,material_reference:'QA',lot:side,source:'Synthetic QA',csv:fixture('PEN_'+side+'.csv')});
 const r=penetrationAt(preparePenetration(p,sample('A'),sample('B')),5);
 assert.deepEqual(r.map(x=>x.penetration_01mm),[270,200]);assert.ok(r.every(x=>x.exact&&x.sd_mm===2));
});
