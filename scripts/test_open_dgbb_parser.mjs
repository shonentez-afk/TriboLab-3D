// Execute the same bounded parser used by the calculator, against every real GLB.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {build} from '../apps/desktop/node_modules/esbuild/lib/main.js';
const app=resolve(import.meta.dirname,'../apps/desktop');
const index=JSON.parse(readFileSync(resolve(app,'src/CATALOG_OPEN_DGBB.json')));
async function bundled(path){
 const {outputFiles}=await build({entryPoints:[resolve(app,'src',path)],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
 return import('data:text/javascript;base64,'+Buffer.from(outputFiles[0].text).toString('base64'));
}
const {parseReferenceGlb}=await bundled('cad_reference.ts');
const {openDgbbModels,dgbbReferenceRow,resolveQuickDgbb,blankManualDgbb}=await bundled('open_dgbb_catalog.ts');
const matcher=await import('../apps/desktop/src/open_dgbb_match.ts');
for(const m of index.models){
 const b=readFileSync(resolve(app,'public',matcher.localDgbbPath(m)));
 const g=parseReferenceGlb(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
 matcher.validateDgbbParts(m,g.parts.map(p=>p.name),g.sizeMm);assert.ok(g.triangles>0,m.id);
 const row=dgbbReferenceRow(m);
 const q={node:'bare',row,manual:blankManualDgbb,designation:m.reference_designation,family:'ball',construction:'open',widthKind:'B',d:m.d_mm,D:m.D_mm,B:m.B_mm};
 assert.equal(resolveQuickDgbb(q)?.id,m.id);
 assert.equal(resolveQuickDgbb({...q,node:'split'}),null);
 assert.equal(resolveQuickDgbb({...q,construction:'sealed'}),null);
 assert.equal(resolveQuickDgbb({...q,B:m.B_mm+.01}),null);
 assert.equal(resolveQuickDgbb({...q,row:{...row,source_url:'different'}}),null);
 assert.equal(resolveQuickDgbb({...q,row:null,manual:{confirmed:false,brand:m.reference_brand??''}}),null);
 assert.equal(resolveQuickDgbb({...q,row:null,manual:{confirmed:true,brand:m.reference_brand??''}})?.id,m.id);
 if(m.reference_brand)assert.equal(resolveQuickDgbb({...q,row:null,manual:{confirmed:true,brand:'wrong'}}),null);
}
assert.equal(openDgbbModels.length,116);
assert.throws(()=>parseReferenceGlb(new ArrayBuffer(16)));
console.log('Open DGBB actual application parser and quick identity: 116/116 original GLB PASS');
