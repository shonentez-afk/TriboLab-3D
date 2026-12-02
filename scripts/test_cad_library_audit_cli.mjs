import assert from 'node:assert/strict';
import {mkdtempSync,cpSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
const runner=resolve(process.argv[2]),fixtures=resolve(process.argv[3]),dir=mkdtempSync(join(tmpdir(),'tribolab-cad-qa-'));
const invoke=(path,out,...flags)=>spawnSync(process.execPath,[runner,path,out,...flags],{encoding:'utf8'});
try{
 const models=join(dir,'models');cpSync(fixtures,models,{recursive:true});
 let p=invoke(models,join(dir,'no-rights.json'));assert.notEqual(p.status,0);
 const good=join(dir,'good.json');p=invoke(models,good,'--confirm-local-rights');assert.equal(p.status,0,p.stderr+p.stdout);
 const a=JSON.parse(readFileSync(good,'utf8'));
 assert.equal(a.filesets,2);assert.equal(a.geometry_pass,2);assert.equal(a.render_pass,0);assert.equal(a.render_requested,false);assert.equal(a.registered_geometry_pass,0);assert.equal(a.missing_or_failed_registered_ids.length,23);assert.equal(a.full_registry_geometry_pass,false);assert.equal(a.legal_approval,false);
 assert.equal(a.rows.every(x=>x.geometry_status==='pass'&&x.render_status==='not_run'),true);
 p=invoke(models,join(dir,'full-required.json'),'--confirm-local-rights','--require-full-registry');assert.notEqual(p.status,0);
 const raw=readFileSync(join(models,'synthetic-inch.glb'));raw[raw.length-1]^=1;writeFileSync(join(models,'synthetic-inch.glb'),raw);
 const bad=join(dir,'bad.json');p=invoke(models,bad,'--confirm-local-rights');assert.notEqual(p.status,0);
 const report=JSON.parse(readFileSync(bad,'utf8'));assert.equal(report.geometry_pass,1);assert.equal(report.rows.find(x=>x.manifest==='synthetic-inch.cad.json').geometry_status,'fail');
 p=invoke(models,good,'--confirm-local-rights');assert.notEqual(p.status,0);assert.deepEqual(JSON.parse(readFileSync(good,'utf8')),a);
 console.log('CAD shared parser CLI: rights, 2 genuine STEP conversions, full-registry gate, corrupted GLB, exclusive export PASS');
}finally{rmSync(dir,{recursive:true,force:true});}
