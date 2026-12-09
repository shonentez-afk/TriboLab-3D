import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
const base=new URL('../apps/desktop/src/grease_lab/help_assets/',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',base),'utf8'));
const hash=(data,algo)=>createHash(algo).update(data).digest('hex');
test('offline help asset provenance: actual accepted CI188 frames',()=>{
 assert.equal(manifest.source_code_sha,'297f43d49a1ecf7b04058cd4e056459c78abb8d1');
 assert.equal(manifest.source_ci_run,48207995576);
 assert.equal(manifest.files.length,54);
 assert.deepEqual(readdirSync(base).filter(x=>x.endsWith('.png')).sort(),manifest.files.map(x=>x.path).sort());
 for(const e of manifest.files){
  const b=readFileSync(new URL(e.path,base));
  assert.equal(b.length,e.bytes,e.path);
  assert.equal(hash(b,'sha256'),e.sha256,e.path);
  assert.equal(hash(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]),'sha1'),e.git_blob,e.path);
  assert.equal(b.subarray(0,8).toString('hex'),'89504e470d0a1a0a',e.path);
  assert.deepEqual([b.readUInt32BE(16),b.readUInt32BE(20)],e.dimensions,e.path);
 }
});
test('every help figure has both bundled sizes; no orphan frames',()=>{
 const src=readFileSync(new URL('../ab_help.tsx',base),'utf8');
 const images=[...src.matchAll(/(?:image|"image"):\s*['"]([a-zA-Z0-9_-]+)['"]/g)].map(x=>x[1]);
 assert.equal(new Set(images).size,27);
 const names=new Set(manifest.files.map(x=>x.path));
 for(const image of images)for(const width of [1366,390])assert.ok(names.has(image+'-'+width+'.png'),image);
 assert.ok(src.includes("query:'?inline'"));
});
