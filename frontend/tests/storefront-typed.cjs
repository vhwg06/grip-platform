// Prereq: fresh local stack after backend/tests/catalog_dimensions_acceptance.py; real HTTP, no stubs.
const {chromium}=require('playwright'), assert=require('node:assert/strict');const {expect}=require('@playwright/test');const url=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(url).hostname));
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});try{
 const p=await b.newPage({viewport:{width:390,height:844}}),errors=[];p.on('pageerror',e=>errors.push(String(e)));
 // The real prerequisite creates model ID typed-table, but explicitly asserts
 // its public canonical slug is ban-kich-thuoc. Route by that identity and
 // bind the exact public default before checking the browser's selected SKU.
 const slug='ban-kich-thuoc',r=await p.request.get(url+'/api/v1/catalog/products/'+slug);
 assert.ok(r.ok(),await r.text());
 const detail=await r.json();
 assert.equal(detail.model.id,'typed-table');assert.equal(detail.model.slug,slug);assert.equal(detail.model.name,'Bàn kích thước');
 assert.deepEqual(detail.typed_dimensions.map(d=>d.role),['finish','size','pack']);
 assert.equal(detail.variants.length,1);
 const variant=detail.variants[0];assert.equal(variant.id,detail.model.default_variant_id);assert.equal(variant.sku,'typed-2');assert.equal(variant.price_vnd,2190000);
 assert.equal(variant.pack,'Bộ 4 chiếc');assert.equal(variant.pack_details.quantity,4);assert.equal(variant.pack_details.selling_unit,'bộ');assert.equal(variant.pack_details.base_unit,'chiếc');assert.ok(variant.pack_details.reference_id);
 await p.goto(url+'/#/products/'+slug);await p.waitForURL(u=>u.hash==='#/products/'+slug);
 await p.getByRole('heading',{name:'Bàn kích thước',level:1,exact:true}).waitFor();
 await p.getByText('Mã sản phẩm: '+variant.sku,{exact:true}).waitFor();
 for(const label of ['Than','1200 mm','Bộ 4 chiếc'])await expect(p.getByRole('radio',{name:label,exact:true})).toBeChecked();
 await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).waitFor();await p.getByRole('button',{name:'Tăng số lượng'}).click();await p.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2');await expect(p.getByRole('button',{name:'Thêm vào giỏ',exact:true})).toBeEnabled();await expect(p.locator('.pack-note')).toContainText('2 bộ × Bộ 4 chiếc (4 chiếc/bộ)');await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await p.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
 const line=await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]);assert.equal(line.pack,'Bộ 4 chiếc');assert.equal(line.quantity,2);assert.equal(line.id,'typed-table');assert.equal(line.variantId,variant.id);assert.deepEqual(line.packDetails,variant.pack_details);assert.equal(line.configuration,'Than · 1200 mm · Bộ 4 chiếc');assert.equal(line.price,2190000);assert.deepEqual(errors,[]);
 console.log('PASS typed SKU in real browser: explicit default + ordered semantic radio groups + typed resolver, four-piece pack × qty two retained.');
 }finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
