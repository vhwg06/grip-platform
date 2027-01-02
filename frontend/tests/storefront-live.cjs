// Requires a fresh local test DB seeded by backend/tests/catalog_browser_seed.py, not a hosted store.
const assert=require('node:assert/strict'), {chromium}=require('playwright');
const path=require('node:path');const evidence=async(page,selector,name)=>{if(process.env.GRIP_EVIDENCE_DIR)await page.locator(selector).first().screenshot({path:path.join(process.env.GRIP_EVIDENCE_DIR,name+'.png')})};
const gate=()=>{let ok;const wait=new Promise(r=>ok=r);return {wait,ok}};
const base=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');assert.ok(['localhost','127.0.0.1'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const fs=require('node:fs'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const repo=path.resolve(__dirname,'../..');
const SOURCE={
 1440:{node:'952:1358',file:'State-Public-catalog-Product-detail-Add-to-cart-Error-Desktop-1440__952-1358.svg',blob:'a294b23ab0230fe571efbeb32d3cc2731295e348',size:6558662,canvas:[1440,1800],crop:{x:880,y:928,width:512,height:80}},
 390:{node:'952:1487',file:'State-Public-catalog-Product-detail-Add-to-cart-Error-Mobile-390__952-1487.svg',blob:'88fd77254cbedaa8aee3ad567cb9096b176fed9c',size:6460048,canvas:[390,2600],crop:{x:24,y:1322,width:342,height:80}},
};
const sha256=d=>crypto.createHash('sha256').update(d).digest('hex');
function pngEvidence(file){
 const d=fs.readFileSync(file);assert.ok(d.length>0&&d.length<=65536&&d.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&d.subarray(12,16).toString()==='IHDR');
 return {file,sha256:sha256(d),dimensions:[d.readUInt32BE(16),d.readUInt32BE(20)],bytes:d.length};
}
async function sourceCapture(browser,width){
 const s=SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});
  const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate((e,{canvas,crop})=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),count:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x&&Number(r.getAttribute('y'))===crop.y&&Number(r.getAttribute('width'))===crop.width&&Number(r.getAttribute('height'))===48&&r.getAttribute('rx')==='6'&&r.getAttribute('fill')==='#A63D32').length}),{canvas:s.canvas,crop:s.crop});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),count:1});
  const file='pdp-add-error-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Thử lại',source_helper:'Không thể thêm vào giỏ. Giữ lựa chọn để thử lại.',source_cta_height:48,source_background:'#A63D32',source_foreground:'#FFFDF9',source_radius:6};
 }finally{await ctx.close()}
}
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
const nativeGeo=loc=>loc.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,outline:s.outlineStyle}}});
const errorMessage='Không thể kết nối. Hãy thử lại.';
async function assertRetryable(p,retry,notice,before){
 assert.equal(await retry.count(),1);assert.equal(await retry.evaluate(e=>e.tagName==='BUTTON'&&e.classList.contains('purchase-cta')&&e.classList.contains('retry')&&!['pending','success','out-of-stock'].some(c=>e.classList.contains(c))),true);
 assert.ok(await retry.isEnabled());assert.equal(await retry.getAttribute('aria-busy'),'false');assert.equal(await retry.innerText(),'Thử lại');
 assert.equal(await notice.count(),1);assert.equal((await notice.innerText()).trim(),errorMessage);assert.ok(await notice.isVisible());
 assert.equal(await retry.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await notice.locator('a,img,svg,input,button,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(p.url(),before.route);assert.equal(await p.locator('.summary').locator('.selection-copy').innerText(),before.selection);
 assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');assert.ok(await p.getByRole('radio',{name:'Gỗ tự nhiên',exact:true}).isChecked());
 assert.equal(await p.getByText(/Mã sản phẩm: NOMA-NATURAL/i).count(),1);
 assert.deepEqual(await stored(p),before.cart);assert.equal(await p.locator('header a.cart .badge').innerText(),before.badge);
}
async function errorCapture(p,retry,notice,source,width,height,before){
 await p.setViewportSize({width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);assert.deepEqual(p.viewportSize(),{width,height});
 await assertRetryable(p,retry,notice,before);
 // Genuine tab order takes focus from the actual retry control into the next
 // enabled Save trigger outside the bounded source/actual control area.
 const save=p.locator('.contextual-save.pdp .trigger');assert.ok(await save.isEnabled());
 await retry.focus();assert.equal(await retry.evaluate(e=>e===document.activeElement),true);await p.keyboard.press('Tab');assert.equal(await save.evaluate(e=>e===document.activeElement),true);
 await p.evaluate(()=>document.fonts.ready);await retry.scrollIntoViewIfNeeded();await notice.scrollIntoViewIfNeeded();
 const cta=await nativeGeo(retry),msg=await nativeGeo(notice),r=cta.box,n=msg.box;
 assert.ok(Math.abs(r.width-source.source_crop.width)<.1&&r.height===48,cta);assert.equal(n.x,r.x);assert.equal(n.width,r.width);assert.equal(n.y-r.y-r.height,8);assert.equal(n.height,16);
 assert.deepEqual(cta.style,{bg:'rgb(166, 61, 50)',fg:'rgb(255, 253, 249)',radius:'6px',outline:'none'});assert.equal(msg.style.fg,'rgb(166, 61, 50)');
 assert.equal(await retry.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(n.y+n.height),clip={x,y,width:right-x,height:bottom-y};
 const padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-n.y-n.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height,clip);assert.ok(Object.values(padding).every(v=>v>=0&&v<1),padding);
 for(const locator of [p.locator('.mobile-sku'),p.locator('.contextual-save.pdp')])if(await locator.count()){const adjacent=await locator.boundingBox();if(adjacent)assert.ok(adjacent.y>=bottom,'Adjacent SKU/Save must be outside capture');}
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='pdp-add-error-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await nativeGeo(retry),cta);assert.deepEqual(await nativeGeo(notice),msg);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 assert.equal(await save.evaluate(e=>e===document.activeElement),true);assert.equal(await retry.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);await assertRetryable(p,retry,notice,before);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/products/noma',fixture:'isolated synthetic Noma natural default selection qty2, existing actual browser resolve aborted once; pre-existing unrelated cart line preserved',state:'native retryable Add error, enabled Thử lại CTA and actual visible network error helper; neutral focus on Save outside crop',viewport:[width,height],dpr:1,actual_cta:cta,actual_notice:msg,actual_helper:errorMessage,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded native retry CTA and complete visible error helper only; adjacent product/SKU/Save excluded, actual network error copy differs from generic source, integer pixel enclosure without resampling; no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
try {const sources={390:await sourceCapture(browser,390),1440:await sourceCapture(browser,1440)},nativeEvidence=[];const p=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1}),errors=[];p.on('pageerror',e=>errors.push(String(e)));
await p.goto(base+'/#/catalog');await p.locator('.catalog-card').first().waitFor();
const a=p.locator('.catalog-card').filter({hasText:'Ghế băng Mộc'});assert.equal(await a.getByText('Mới',{exact:true}).count(),1);const direct=a.getByRole('button',{name:'Thêm vào giỏ'});await direct.focus();await evidence(p,'.catalog-card','tile-direct-focus');
await p.route('**/catalog/products/moc/resolve',r=>r.abort(),{times:1});await direct.click();await a.locator('.tile-notice').waitFor();assert.equal(await a.getByRole('link',{name:'Xem giỏ hàng'}).count(),0);await evidence(p,'.catalog-card','tile-direct-error');
const g=gate();await p.route('**/catalog/products/moc/resolve',async r=>{await g.wait;await r.continue()},{times:1});await direct.click();
await a.getByRole('button',{name:'Đang thêm…'}).waitFor();assert.ok(await a.getByRole('button',{name:'Đang thêm…'}).isDisabled());await evidence(p,'.catalog-card','tile-direct-pending');g.ok();
await a.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
await evidence(p,'.catalog-card','tile-direct-success-discount');assert.match(await a.locator('.copy strong').innerText(),/2.871.000/);assert.match(await a.locator('s').innerText(),/3.190.000/);assert.equal(await p.getByText('Flash Sale',{exact:true}).count(),0);
await p.goto(base+'/#/products/noma');await p.getByRole('heading',{name:'Ghế băng Noma',level:1}).waitFor();await p.getByText('Gỗ tối',{exact:true}).click();
await p.getByRole('button',{name:'Hết hàng',exact:true}).waitFor();assert.equal(await p.getByRole('button',{name:'Hết hàng',exact:true}).isDisabled(),true);
await evidence(p,'.data','pdp-out-of-stock');await p.getByText('Gỗ tự nhiên',{exact:true}).click();
// The method disclosures mount the region selector only in the active panel.
const options=p.getByRole('region',{name:'Giao hàng và nhận tại điểm',exact:true});
const delivery=options.getByRole('button',{name:/^Giao hàng /}),pickup=options.getByRole('button',{name:/^Nhận tại cửa hàng /});
assert.equal(await delivery.getAttribute('aria-expanded'),'false');assert.equal(await pickup.getAttribute('aria-expanded'),'false');
await delivery.focus();await p.keyboard.press('Enter');assert.equal(await delivery.getAttribute('aria-expanded'),'true');
const deliveryPanel=options.locator('#destination-delivery');await deliveryPanel.waitFor();
const zone=deliveryPanel.getByLabel('Khu vực');assert.equal(await zone.count(),1);
const [lookup]=await Promise.all([p.waitForResponse(r=>r.request().method()==='GET'&&r.url().endsWith('/api/v1/checkout/options?zone=HCM')&&r.ok()),zone.selectOption('HCM')]);
assert.equal(await zone.inputValue(),'HCM');const optionRows=(await lookup.json()).options;
const realDelivery=optionRows.filter(o=>o.method==='delivery'&&o.slots.length);assert.ok(realDelivery.some(o=>o.label==='Giao tiêu chuẩn · TP. Hồ Chí Minh'));
for(const o of realDelivery)await deliveryPanel.getByText(o.label,{exact:true}).waitFor();
await evidence(p,'.delivery','pdp-delivery-hcm');
const [pickupLookup]=await Promise.all([p.waitForResponse(r=>r.request().method()==='GET'&&r.url().endsWith('/api/v1/checkout/options?zone=HCM')&&r.ok()),pickup.click()]);
assert.equal(await delivery.getAttribute('aria-expanded'),'false');assert.equal(await pickup.getAttribute('aria-expanded'),'true');
const pickupPanel=options.locator('#destination-pickup');const pickupZone=pickupPanel.getByLabel('Khu vực');
assert.equal(await pickupZone.count(),1);assert.equal(await pickupZone.inputValue(),'HCM');
const realPickup=(await pickupLookup.json()).options.filter(o=>o.method==='pickup'&&o.slots.length);
for(const o of realPickup)await pickupPanel.getByText(o.label,{exact:true}).waitFor();
if(!realPickup.length)await pickupPanel.getByText('Chưa có lịch phù hợp.',{exact:true}).waitFor();
await evidence(p,'.delivery','pdp-pickup-hcm');await pickup.click();assert.equal(await pickup.getAttribute('aria-expanded'),'false');
await p.getByLabel('Số lượng',{exact:true}).fill('100');await p.getByText(/Đã đạt giới hạn mua|Số lượng tối đa còn có thể thêm/).waitFor();assert.ok(await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).isDisabled());await evidence(p,'.data','pdp-limit');await p.getByLabel('Số lượng',{exact:true}).fill('1');await p.getByRole('button',{name:'Tăng số lượng'}).click();await p.getByRole('link',{name:'Cần mua số lượng?'}).waitFor();
const add=p.getByRole('button',{name:'Thêm vào giỏ',exact:true});await p.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);
const before={route:p.url(),selection:await p.locator('.summary .selection-copy').innerText(),cart:await stored(p),badge:await p.locator('header a.cart .badge').innerText()};
assert.equal(before.route,base+'/#/products/noma');assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');assert.equal(before.cart.length,1);assert.equal(before.cart[0].id,'moc');assert.equal(before.cart[0].quantity,1);
const resolvePath='/api/v1/catalog/products/noma/resolve',eligibilityPath='/api/v1/cart/eligibility',resolves=[],eligibility=[],mutations=[];
const observe=r=>{const pathname=new URL(r.url()).pathname;if(pathname===resolvePath)resolves.push(r);else if(pathname===eligibilityPath)eligibility.push(r);else if(!['GET','HEAD','OPTIONS'].includes(r.method())&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))mutations.push(r.method());};
p.on('request',observe);
try{
 const failed=p.waitForEvent('requestfailed',r=>new URL(r.url()).pathname===resolvePath);
 await p.route('**/catalog/products/noma/resolve',r=>r.abort(),{times:1});await add.click();const aborted=await failed;
 assert.equal(aborted.url(),base+resolvePath);assert.equal(aborted.method(),'POST');assert.deepEqual(aborted.postDataJSON(),{dimensions:{finish:'Gỗ tự nhiên'}});assert.ok(aborted.failure());
 const notice=p.locator('.notice.error');await p.locator('.notice.error').waitFor();await evidence(p,'.data','pdp-cart-error');
 const retry=p.getByRole('button',{name:'Thử lại',exact:true});await retry.waitFor();assert.ok(await retry.isEnabled());await assertRetryable(p,retry,notice,before);
 assert.equal(resolves.length,1);assert.equal(eligibility.length,0);assert.deepEqual(mutations,[]);
 // Both native viewport captures are the same one genuinely failed Add,
 // without a second failure, fixture, mutation or retry.
 for(const [width,height] of [[1440,1800],[390,2600]]){
  nativeEvidence.push(await errorCapture(p,retry,notice,sources[width],width,height,before));
  assert.equal(resolves.length,1);assert.equal(eligibility.length,0);assert.deepEqual(mutations,[]);
 }
 await p.setViewportSize({width:390,height:844});await assertRetryable(p,retry,notice,before);await retry.focus();
 assert.deepEqual(p.viewportSize(),{width:390,height:844});assert.equal(await retry.evaluate(e=>e===document.activeElement),true);
 assert.equal(resolves.length,1);assert.equal(eligibility.length,0);assert.deepEqual(mutations,[]);
 // Original single live retry on the original viewport; still no fake reply.
 const retryRead=p.waitForResponse(r=>new URL(r.url()).pathname===resolvePath&&r.request().method()==='POST');
 const eligibleRead=p.waitForResponse(r=>{const q=r.request();if(new URL(r.url()).pathname!==eligibilityPath||q.method()!=='POST')return false;const data=q.postDataJSON();return data.product_id==='noma'&&data.variant_id==='natural'&&data.requested_qty===2;});
 const h=gate();await p.route('**/catalog/products/noma/resolve',async r=>{await h.wait;await r.continue()},{times:1});
 try{await retry.click();const pending=p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true});await pending.waitFor();assert.ok(await pending.isDisabled());assert.equal(await pending.getAttribute('aria-busy'),'true');await evidence(p,'.data','pdp-cart-pending');}finally{h.ok();}
 const real=await retryRead;assert.equal(real.status(),200);assert.deepEqual(real.request().postDataJSON(),{dimensions:{finish:'Gỗ tự nhiên'}});assert.equal((await real.json()).variant.id,'natural');
 const eligible=await eligibleRead;assert.equal(eligible.status(),200);assert.deepEqual(eligible.request().postDataJSON(),{product_id:'noma',variant_id:'natural',requested_qty:2});assert.deepEqual(await eligible.json(),{eligible:true,reason:null});
 await p.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
 await evidence(p,'.data','pdp-cart-success');assert.ok(await p.getByRole('button',{name:'Đã thêm vào giỏ',exact:true}).isDisabled());const cart=await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart);assert.equal(cart.length,2);assert.equal(cart.find(l=>l.id==='noma').quantity,2);assert.equal(cart.find(l=>l.id==='noma').variantId,'natural');
 assert.deepEqual(cart.filter(l=>l.id!=='noma'),before.cart);assert.equal(resolves.length,2);assert.deepEqual(mutations,[]);
 assert.equal(eligibility.filter(r=>{const d=r.postDataJSON();return d?.product_id==='noma'&&d?.variant_id==='natural'&&d?.requested_qty===2}).length,1);
 for(const row of nativeEvidence)Object.assign(row,{actual_one_failed_resolve:true,actual_no_duplicate_or_mutation_during_capture:true,actual_retry_selection_quantity_and_prior_cart_preserved:true,actual_original_viewport_restored:true,actual_one_successful_retry_resolve_200:true,actual_eligibility_qty2_200:true,actual_one_natural_qty2_cart_commit:true});
}finally{p.off('request',observe);}
await p.goto(base+'/#/search?q=cella');await p.locator('.catalog-card').first().waitFor();assert.equal(await p.locator('.catalog-card').count(),1);await p.goto(base+'/#/catalog?category=sofa');await p.getByRole('heading',{level:1,name:'Ghế sofa'}).waitFor();
await p.getByRole('heading',{name:'Chưa có sản phẩm phù hợp'}).waitFor();assert.deepEqual(errors,[]);
assert.equal(nativeEvidence.length,2);fs.writeFileSync('pdp-add-error-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');
console.log('PASS live browser: real automatic projection; single-SKU direct add; real no-stock disabled; delivery/pickup lookup; semantic selection+quantity; saved cart; live search.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
