import assert from 'node:assert/strict';
import {test} from 'node:test';
import {validCadIdentity,sameCadIdentity,uniqueCadMatch,identityFromKnownKit} from '../apps/desktop/src/cad_exact_identity.ts';
const uc={manufacturer:'JTEKT',housing:'P205',bearing:'UC205',family:'ball',construction:'sealed',width_kind:'B',bore_mm:25,outer_mm:52,width_mm:34.1,adapter:null,shaft_mm:25};
const uk={...uc,bearing:'UK205',width_mm:24,adapter:'H2305X',shaft_mm:20};
const direct={manufacturer:'SKF',housing:'SNL 520-617',bearing:'22220 E',family:'spherical',construction:'open',width_kind:'B',bore_mm:100,outer_mm:180,width_mm:46,adapter:null,shaft_mm:100};
const sleeve={...direct,bearing:'22220 EK',adapter:'H 320',shaft_mm:90};
test('explicit exact UC, UK, SNL direct and sleeve identities',()=>{
 for(const r of [uc,uk,direct,sleeve]){assert.ok(validCadIdentity(r));assert.equal(uniqueCadMatch([uc,uk,direct,sleeve],r),r);}
 assert.equal(uniqueCadMatch([direct,sleeve],{...sleeve,shaft_mm:100}),null);
 assert.equal(uniqueCadMatch([uc,uk],{...uk,adapter:null,shaft_mm:25}),null);
 assert.equal(uniqueCadMatch([uc,uk],{...uc,manufacturer:'SKF'}),null);
 assert.equal(uniqueCadMatch([uk],{...uk,manufacturer:'BRM'}),null);
});
test('reject unsupported, missing and nearby dimensions rather than guess',()=>{
 for(const patch of [{shaft_mm:null},{shaft_mm:24.999},{width_mm:34},{outer_mm:52.01},{bore_mm:25.01},{width_kind:'T'},{bearing:'UC205-2RS'},{housing:'P206'},{manufacturer:''},{construction:'unknown'}]){
  assert.equal(uniqueCadMatch([uc],{...uc,...patch}),null);
 }
 assert.equal(uniqueCadMatch([uc,uc],uc),null);
 assert.equal(uniqueCadMatch([uc],null),null);
 assert.equal(uniqueCadMatch([sleeve],{...sleeve,adapter:'H 321'}),null);
});
test('bare SKF reference has no shaft, mount, housing or adapter',()=>{
 const bare={...sleeve,housing:null,adapter:null,shaft_mm:null};
 assert.ok(validCadIdentity(bare));
 assert.ok(!validCadIdentity({...bare,shaft_mm:90}));
 assert.ok(!validCadIdentity({...bare,adapter:'H 320'}));
 assert.ok(!validCadIdentity({...bare,manufacturer:'FAG'}));
 assert.equal(uniqueCadMatch([sleeve],bare),null);
});
test('only exact OEM kit context resolves automatically',()=>{
 const b={designation:sleeve.bearing,family:sleeve.family,construction:sleeve.construction,bore_mm:100,outer_mm:180,width_mm:46,width_kind:'B',reference:'SKF exact bearing provenance'};
 const a={designation:sleeve.housing,family:'split',reference:'OEM:skf-520-22220ek-h320 | exact provenance',bearing_ref:null};
 const kit={id:'skf-520-22220ek-h320',manufacturer:'SKF',housing:a.designation,family:a.family,bearing:b,adapter:'H 320',shaft_mm:90,draft:a};
 const input={bearing:b,assembly:a};
 assert.ok(sameCadIdentity(identityFromKnownKit(input,[kit]),sleeve));
 assert.equal(identityFromKnownKit({...input,assembly:null},[kit]),null);
 assert.equal(identityFromKnownKit({...input,assembly:{...a,reference:'SKF SNL 520-617'}},[kit]),null);
 assert.equal(identityFromKnownKit({...input,bearing:{...b,reference:'manual SKF'}},[kit]),null);
 assert.equal(identityFromKnownKit({...input,bearing:{...b,width_mm:45.99}},[kit]),null);
 assert.equal(identityFromKnownKit({...input,assembly:{...a,bearing_ref:{...b,width_mm:47}}},[kit]),null);
 assert.equal(identityFromKnownKit(input,[kit,kit]),null);
});
