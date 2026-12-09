import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
const base=new URL('../apps/desktop/src/grease_lab/help_assets/',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',base),'utf8'));
const hash=(data,algo)=>createHash(algo).update(data).digest('hex');
test('offline help asset provenance: actual accepted CI188, CI191 and CI193 frames',()=>{
 assert.equal(manifest.source_code_sha,'297f43d49a1ecf7b04058cd4e056459c78abb8d1');
 assert.equal(manifest.source_ci_run,48207995576);
 assert.equal(manifest.files.length,112);
 assert.equal(manifest.sources['193'].source_code_sha,'6120d49ec26b9a5fa3353b225822b158a2b008e1');
 assert.equal(manifest.sources['193'].source_ci_run,48248394017);
 assert.equal(manifest.sources['193'].source_linux_artifact,16257228305);
 assert.equal(manifest.sources['193'].source_linux_artifact_sha256,'77761c12828f47396c250d7ef2529360ea6ceaa5bc9082066251fd81dfa9f2c0');
 assert.equal(manifest.files.filter(x=>x.source_ci===193).length,28);
 assert.equal(manifest.sources['191'].source_code_sha,'d6e21d23a3342d0daed3de70fb231b87d6046364');
 assert.equal(manifest.sources['191'].source_ci_run,48223070160);
 assert.equal(manifest.sources['191'].source_linux_artifact,16245914063);
 assert.equal(manifest.sources['191'].source_linux_artifact_sha256,'59e698a646a1ca87d1e8e8ffdffe53e408150a68d518750a4eebac8ecd8eeee0');
 assert.equal(manifest.files.filter(x=>x.source_ci===191).length,34);
 assert.equal(manifest.files.filter(x=>x.source_ci===188).length,50);
 assert.deepEqual(readdirSync(base).filter(x=>x.endsWith('.png')).sort(),manifest.files.map(x=>x.path).sort());
 for(const e of manifest.files){
  const b=readFileSync(new URL(e.path,base));
  assert.equal(b.length,e.bytes,e.path);
  assert.equal(hash(b,'sha256'),e.sha256,e.path);
  assert.equal(hash(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]),'sha1'),e.git_blob,e.path);
  assert.equal(b.subarray(0,8).toString('hex'),'89504e470d0a1a0a',e.path);
  assert.deepEqual([b.readUInt32BE(16),b.readUInt32BE(20)],e.dimensions,e.path);
  assert.ok([188,191,193].includes(e.source_ci),e.path);
  if(e.source_ci===191||e.source_ci===193){
   const [w,h]=e.viewport,[l,t,r,d]=e.crop;
   assert.ok(l>=0&&t>=0&&r<=w&&d<=h&&l<r&&t<d,e.path);
   assert.deepEqual(e.dimensions,[r-l,d-t],e.path);
   assert.match(e.source_sha256,/^[a-f0-9]{64}$/);
   assert.ok(e.source_path.startsWith('artifacts/p2-browser/lab-ab-pass1/'+w+'x'+h+'/'),e.path);
  }
 }
});
test('every help figure has both bundled sizes; no orphan frames',()=>{
 const src=readFileSync(new URL('../ab_help.tsx',base),'utf8');
 const images=[...src.matchAll(/(?:image|"image"):\s*['"]([a-zA-Z0-9_-]+)['"]/g)].map(x=>x[1]);
 assert.equal(new Set(images).size,56);
 const names=new Map(manifest.files.map(x=>[x.path,x]));
 for(const image of new Set(images)){
  const desktop=names.get(image+'-1366.png'),mobile=names.get(image+'-390.png');
  assert.ok(desktop&&mobile,image);
  assert.equal(desktop.source_ci,mobile.source_ci,image);
 }
 assert.ok(src.includes("query:'?inline'"));
});
