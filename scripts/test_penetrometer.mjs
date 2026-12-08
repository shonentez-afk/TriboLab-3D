import test from 'node:test';
import assert from 'node:assert/strict';
import {decimal,preparePenetration,penetrationAt} from '../apps/desktop/src/grease_lab/penetrometer.mjs';
const p={method:'QA',cone:'QA drawing',mass_g:150,cup_mm:70,depth_mm:65,T_C:25,state:'worked60',strokes:60,instrument:'QA calibrated'};
const a={material:'QA A',material_reference:'',lot:'lot A',source:'synthetic QA',csv:'0;0;0;0\n2;10;12;14\n5;25;27;29'};
const b={...a,material:'QA B',csv:'0;0;0;0\n2;8;10;12\n4;18;20;22'};
test('three measured traces, exact and interpolated values, unbiased sample spread',()=>{
 const s=preparePenetration(p,a);assert.equal(s.approved,false);
 const [x]=penetrationAt(s,2);assert.equal(x.mean_mm,12);assert.equal(x.penetration_01mm,120);assert.equal(x.sd_mm,2);assert.equal(x.exact,true);
 const [y]=penetrationAt(s,1);assert.deepEqual(y.h,[5,6,7]);assert.equal(y.mean_mm,6);assert.equal(y.exact,false);
 assert.equal(penetrationAt(s,5)[0].penetration_01mm,270);
});
test('A/B common measurement window; no extrapolation or invented data',()=>{
 const s=preparePenetration(p,a,b);assert.equal(s.maxTime,4);assert.equal(penetrationAt(s,4).length,2);
 assert.throws(()=>penetrationAt(s,5));assert.throws(()=>penetrationAt(s,-1));assert.throws(()=>penetrationAt(s,NaN));
 assert.throws(()=>preparePenetration(p,{...a,csv:''}));assert.throws(()=>preparePenetration(p,{...a,source:''}));assert.throws(()=>preparePenetration(p,{...a,lot:''}));
});
test('missing apparatus, invalid preparation, blank and invalid CSV fail closed',()=>{
 for(const patch of [{mass_g:0},{cone:''},{depth_mm:0},{instrument:''},{T_C:NaN},{state:'worked60',strokes:59},{state:'unworked',strokes:60},{state:'prolonged',strokes:60},{strokes:60.5}])assert.throws(()=>preparePenetration({...p,...patch},a));
 for(const csv of ['0;0;0;0\n2;1;2;65','0;0;0;0\n2;1;2;3\n1;1;2;3','0;0;0;0\n2;1;;3','0;0;1;0\n2;1;2;3','0;0;0;0\n2;1;2;3;4','0;0;0;0\n2;1;-2;3'])assert.throws(()=>preparePenetration(p,{...a,csv}));
 assert.equal(decimal('2,5'),2.5);assert.throws(()=>decimal(''));assert.throws(()=>decimal('0x10'));
});
