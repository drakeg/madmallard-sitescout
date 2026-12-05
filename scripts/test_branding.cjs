const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync('index.html','utf8');
const source=html.split('<script>')[1].split("  document.getElementById('capture-live')")[0];
const elements=new Map();
const document={getElementById(id){if(!elements.has(id))elements.set(id,{addEventListener(){}});return elements.get(id);}};
const context=vm.createContext({document});
vm.runInContext(source,context);
assert.equal(vm.runInContext("applyBrand('Agency Audit','Example Agency','#123456')",context),true);
assert.equal(document.title,'Example Agency — Agency Audit');
assert.equal(document.getElementById('brand-product').textContent,'Agency Audit');
assert.equal(vm.runInContext("applyBrand('Bad','Agency','red;display:none')",context),false);
assert.equal(vm.runInContext("activeBrand.accent",context),'#123456');
assert.ok(html.includes('esc(activeBrand.company)'));
assert.ok(html.includes('esc(activeBrand.name)'));
console.log('Branding checks passed');

assert.equal(vm.runInContext("readableBrandInk('#ffffff')",context),'#000000');
assert.equal(vm.runInContext("readableBrandInk('#000000')",context),'#ffffff');
assert.equal(vm.runInContext("reportBrandAccent('#ffffff')",context),'#173a51');
assert.equal(vm.runInContext("reportBrandAccent('#123456')",context),'#123456');

assert.equal(vm.runInContext("validBrandLogo('data:image/svg+xml;base64,AAAA')",context),false);
assert.equal(vm.runInContext("validBrandLogo('https://example.org/logo.png')",context),false);
assert.ok(html.includes('esc(activeBrand.logo)'));
