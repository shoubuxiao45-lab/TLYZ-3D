// From the project root: npm install --no-save gltf-validator@2.0.0-dev.3.10
// node scripts/validate_glb.cjs
const validator = require('gltf-validator');
const path = require('node:path'), fs = require('node:fs');
const root = path.resolve(__dirname, '..');
async function run() {
  const results = {};
  const names = JSON.parse(fs.readFileSync(path.join(root,'review','build.json'),'utf8')).files.map(x=>x.file).sort();
  if (!names.length) throw Error('Empty GLB manifest');
  for (const name of names) {
    const buffer = fs.readFileSync(path.join(root, 'export', name));
    const r = await validator.validateBytes(new Uint8Array(buffer),{uri:name,maxIssues:500});
    results[name] = {version:r.validatorVersion, errors:r.issues.numErrors, warnings:r.issues.numWarnings,
      infos:r.issues.numInfos, types:[...new Set(r.issues.messages.map(m=>m.code))],examples:r.issues.messages.slice(0,3)};
    console.log(name,results[name].errors,results[name].warnings);
    if(r.issues.numErrors || r.issues.numWarnings)process.exitCode=1;
  }
  fs.writeFileSync(path.join(root,'review','validator.json'),JSON.stringify(results,null,2));
}
run().catch(e=>{console.error(e);process.exitCode=1});
