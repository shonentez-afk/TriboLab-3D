// A lock refresh is permitted only for the explicit Tauri family update.
// This is a transition gate, not a general unlocked dependency resolver.
import fs from 'node:fs';
const read = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const before = read(process.argv[2]).packages;
const after = read(process.argv[3]).packages;
const manifest = read(new URL('../apps/desktop/package.json', import.meta.url));
const normalize = x => Array.isArray(x) ? x.map(normalize) : (x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k => [k,normalize(x[k])])) : x);
const stable = x => JSON.stringify(normalize(x));
const keyset = new Set([...Object.keys(before), ...Object.keys(after)]);
for (const k of keyset) {
  if (!k || k.startsWith('node_modules/@tauri-apps/')) continue;
  if (stable(before[k]) !== stable(after[k])) {
    throw Error(`Unrelated dependency lock changed: ${k}`);
  }
}
for (const [k,v] of Object.entries({...manifest.dependencies,...manifest.devDependencies})) {
  if(after[`node_modules/${k}`]?.version !== v) throw Error(`Unexpected pinned version: ${k}`);
}
for (const [k,v] of Object.entries(after)) {
  if (!k.startsWith('node_modules/@tauri-apps/')) continue;
  if (v.version !== '2.13.0' || !v.integrity || !v.resolved?.startsWith('https://registry.npmjs.org/')) throw Error(`Invalid Tauri package: ${k}`);
}
console.log('Pinned versions and unrelated dependencies verified');
