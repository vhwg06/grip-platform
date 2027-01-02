// Regression for release4 defects SF-01, SF-02, SF-03, VIS-01. Run on a fresh disposable local live stack.
const { chromium,request }=require('playwright');
const assert=require('node:assert/strict');
const url=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(url).hostname),'Local disposable app only');
assert.ok(process.env.ADMIN_TOKEN,'Local development admin token required');
const waitEnabled=async(page,selector)=>page.waitForFunction(s=>{const e=document.querySelector(s);return !!e&&!e.disabled},selector);
const waitDisabled=async(page,selector)=>page.waitForFunction(s=>{const e=document.querySelector(s);return !!e&&e.disabled},selector);
// Native disabled out-of-stock purchase controls: original Figma source crop
// and actual live disabled CTA only (no product frame, account or staff data).
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const repo=path.resolve(__dirname,'../..');
const SOURCE={
 1440:{node:'954:3168',file:'State-Public-catalog-Product-detail-Out-of-Stock-Desktop-1440__954-3168.svg',blob:'9683d3e33f1de7347d556ef6b2840597ebb7f6c4',size:6547190,canvas:[1440,1800],crop:{x:880,y:928,width:512,height:48}},
 390:{node:'954:3311',file:'State-Public-catalog-Product-detail-Out-of-Stock-Mobile-390__954-3311.svg',blob:'2d2f79a8f076473df3ac35fa7aabcae00620c5a4',size:6448514,canvas:[390,2600],crop:{x:24,y:1322,width:342,height:48}},
};
const sha256=d=>crypto.createHash('sha256').update(d).digest('hex');
function pngEvidence(file){
 const d=fs.readFileSync(file);assert.ok(d.length>0&&d.length<=65536&&d.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&d.subarray(12,16).toString()==='IHDR');
 return {file,sha256:sha256(d),dimensions:[d.readUInt32BE(16),d.readUInt32BE(20)],bytes:d.length};
}
async function sourceCapture(browser,width){
 const s=SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});
  const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate((e,{canvas,crop})=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),count:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x&&Number(r.getAttribute('y'))===crop.y&&Number(r.getAttribute('width'))===crop.width&&Number(r.getAttribute('height'))===crop.height&&r.getAttribute('rx')==='6'&&r.getAttribute('fill')==='#D9D0C5').length}),{canvas:s.canvas,crop:s.crop});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),count:1});
  const file='pdp-out-of-stock-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Hết hàng',source_background:'#D9D0C5',source_radius:6};
 }finally{await ctx.close()}
}
const stored=page=>page.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
const geometry=async cta=>cta.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,outline:s.outlineStyle}}});
// Stock-only source background with deliberately readable foreground. Keep
// contrast at least as strong as the prior subtle/ink-muted treatment.
function luminance(rgb){
 const m=/^rgb\((\d+), (\d+), (\d+)\)$/.exec(rgb);assert.ok(m,'Expected opaque computed RGB');
 const linear=m.slice(1).map(n=>Number(n)/255).map(n=>n<=0.04045?n/12.92:((n+0.055)/1.055)**2.4);
 return linear[0]*0.2126+linear[1]*0.7152+linear[2]*0.0722;
}
function contrast(style){const a=luminance(style.bg),b=luminance(style.fg);return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);}
async function assertStockCta(cta){
 assert.ok(await cta.isDisabled());assert.equal(await cta.innerText(),'Hết hàng');
 assert.equal(await cta.evaluate(e=>e.classList.contains('out-of-stock')&&!['pending','success','retry'].some(c=>e.classList.contains(c))),true);
 const style=(await geometry(cta)).style;
 assert.equal(style.bg,'rgb(217, 208, 197)');assert.equal(style.fg,'rgb(94, 86, 77)');
 assert.ok(contrast(style)>=4.7,'Readable stock-only CTA contrast');
}
async function assertAvailableCta(page){
 const cta=page.getByRole('button',{name:'Thêm vào giỏ',exact:true});assert.ok(await cta.isEnabled());
 assert.equal(await cta.evaluate(e=>e.classList.contains('out-of-stock')),false);
 const style=(await geometry(cta)).style;assert.equal(style.bg,'rgb(36, 33, 29)');assert.equal(style.fg,'rgb(255, 253, 249)');
}
async function disabledCapture(page,cta,source,width){
 assert.deepEqual(page.viewportSize(),{width,height:900});assert.equal(await page.evaluate(()=>devicePixelRatio),1);
 assert.equal(await cta.count(),1);assert.ok(await cta.isDisabled());assert.equal(await cta.getAttribute('aria-busy'),'false');
 assert.equal(await cta.evaluate(e=>e.tagName),'BUTTON');assert.equal(await cta.innerText(),'Hết hàng');
 assert.equal(await cta.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await cta.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 await page.evaluate(()=>document.fonts.ready);await cta.scrollIntoViewIfNeeded();
 const current=await geometry(cta),r=current.box;
 assert.ok(Math.abs(r.width-source.source_crop.width)<.1&&r.height===source.source_crop.height,current);
 await assertStockCta(cta);assert.equal(current.style.bg,'rgb(217, 208, 197)');assert.equal(current.style.fg,'rgb(94, 86, 77)');assert.equal(current.style.radius,'6px');assert.equal(current.style.outline,'none');
 const readableContrast=contrast(current.style);assert.ok(readableContrast>=4.7);
 // Source exact background; use the slightly darker foreground for preserved
 // readability, never disguise the intentional relative foreground difference.
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height);
 const clip={x,y,width:right-x,height:bottom-y};
 const padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=900,clip);assert.ok(Object.values(padding).every(v=>v>=0&&v<1),padding);
 const scroll=await page.evaluate(()=>({x:scrollX,y:scrollY}));
 const file='pdp-out-of-stock-'+width+'-actual.png';await page.screenshot({path:file,clip,animations:'disabled'});
 const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await geometry(cta),current);assert.deepEqual(await page.evaluate(()=>({x:scrollX,y:scrollY})),scroll);assert.ok(await cta.isDisabled());
 assert.equal(await cta.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/products/<synthetic-published-product>',fixture:'isolated synthetic published product, default natural variant, real stock depleted to zero after initially available, quantity2',state:'out-of-stock native disabled purchase CTA, neutral focus',viewport:[width,900],dpr:1,actual_css_box:r,actual_style:current.style,actual_disabled_contrast:readableContrast,source_background_exact:true,foreground_readability_residual:'actual #5E564D maintains 4.7:1 contrast; source muted foreground #6F675E yields 3.65:1 on identical background',actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded generic disabled Hết hàng CTA only, exact native integer pixel enclosure; illustrative source product and underlying page excluded, source disabled background exact; intentional darker foreground preserves readable contrast, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
 const staff=await request.newContext({baseURL:url,extraHTTPHeaders:{Accept:'application/json'}});
 const id='sf-repair-fixture';
 const product=async()=>{const r=await staff.get('/api/v1/admin/products');assert.ok(r.ok());return (await r.json()).find(p=>p.id===id)};
 const changeStock=async(n)=>{const p=await product();assert.ok(p&&p.status==='published'&&p.default_variant_id&&p.variants.some(v=>v.id===p.default_variant_id),'Expected fresh QA product');
  const response=await staff.put('/api/v1/admin/products/'+id,{data:{...p,preserve_variants:false,variants:p.variants.map(v=>v.id===p.default_variant_id?{...v,stock:n}:v)}});
  assert.ok(response.ok(),await response.text());
 };
  try{
  const signed=await staff.post('/api/v1/admin/session',{data:{token:process.env.ADMIN_TOKEN}});assert.ok(signed.ok(),await signed.text());
  let created=false;
  const sources={1440:await sourceCapture(browser,1440),390:await sourceCapture(browser,390)},nativeEvidence=[];
  for(const width of [390,1440]){
    const page=await browser.newPage({viewport:{width,height:900},deviceScaleFactor:1}); const errors=[],writes=[],eligibilityReads=[];page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',req=>{const p=new URL(req.url()).pathname;if(req.method()==='POST'&&p==='/api/v1/cart/eligibility')eligibilityReads.push(1);else if(!['GET','HEAD','OPTIONS'].includes(req.method())&&['/cart','/orders','/engagement/lists'].some(seg=>p.includes(seg)))writes.push([req.method(),p]);});
    await page.goto(url+'/#/catalog');await page.getByRole('heading',{name:'Ghế băng',exact:true,level:1}).waitFor();
    await page.locator('.rec .tiles a').first().waitFor();assert.match(await page.locator('.helper').innerText(),/ghế băng/i);
    if(width===390){
      await page.evaluate(()=>document.fonts.ready);
      const geo=await page.locator('.rec').evaluate(r=>({section:r.getBoundingClientRect().top+scrollY,reason:parseFloat(getComputedStyle(r.querySelector('p')).lineHeight),rows:Array.from(r.querySelectorAll('.tiles a')).map(e=>({y:e.getBoundingClientRect().top+scrollY,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height}))}));
      assert.equal(geo.reason,16);assert.ok(Math.abs(geo.rows[0].y-1908)<=2,JSON.stringify(geo));assert.ok(Math.abs(geo.rows[1].y-2036)<=2,JSON.stringify(geo));assert.ok(Math.abs(geo.section-1808)<=2,JSON.stringify(geo));
      assert.equal(geo.rows[0].width,342);assert.equal(geo.rows[0].height,112);console.log('VIS-01:',JSON.stringify(geo));
    }
    await page.locator('.category-rail').getByRole('button',{name:'Ghế sofa',exact:true}).click();
    await page.getByRole('heading',{name:'Ghế sofa',level:1,exact:true}).waitFor();assert.match(await page.locator('.helper').innerText(),/ghế sofa/i);
    if(!created){
      // The source seeds lack legacy product.image metadata needed by core writes; create a private disposable QA SKU via the real admin lifecycle.
      const draft={id,slug:id,name:'Ghế băng QA',category:'Ghế băng',description:'Local test fixture only',price_vnd:3190000,stock:10,status:'draft',image:'/assets/storefront/21a9cbcb40e42432.webp',default_variant_id:'natural',variants:[{id:'natural',sku:'sf-qa-natural',label:'Gỗ tự nhiên',finish:'Gỗ tự nhiên',size:'',pack:'',stock:5,price_vnd:3190000},{id:'dark',sku:'sf-qa-dark',label:'Gỗ tối',finish:'Gỗ tối',size:'',pack:'',stock:5,price_vnd:3190000}]};
      const create=await staff.post('/api/v1/admin/products',{data:draft});assert.ok(create.ok(),await create.text());
      const persisted=await product();const published=await staff.put('/api/v1/admin/products/'+id,{data:{...persisted,status:'published',preserve_variants:false}});assert.ok(published.ok(),await published.text());created=true;
    }
    await page.goto(url+'/#/products/'+id);await page.locator('.product-detail h1').waitFor();await waitEnabled(page,'.actions button');
    await assertAvailableCta(page);
    const summary=await page.locator('.summary').innerText();
    await page.getByRole('button',{name:'Tăng số lượng'}).click();await page.waitForFunction(()=>document.querySelector('#purchase-quantity').value==='2');await waitEnabled(page,'.actions button');
    await assertAvailableCta(page);
    // Stock changes after the PDP's successful availability read; no route reload.
    await changeStock(0);
    const depleted=await product();assert.equal(depleted.default_variant_id,'natural');assert.equal(depleted.variants.find(v=>v.id==='natural').stock,0);
    const unavailable=page.waitForResponse(r=>{const req=r.request();if(req.method()!=='POST'||new URL(r.url()).pathname!=='/api/v1/cart/eligibility')return false;try{const body=req.postDataJSON();return body.product_id===id&&body.variant_id==='natural'&&body.requested_qty===2;}catch{return false;}});
    await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();
    const rejected=await unavailable;assert.ok(rejected.ok());assert.deepEqual(rejected.request().postDataJSON(),{product_id:id,variant_id:'natural',requested_qty:2});assert.deepEqual(await rejected.json(),{eligible:false,reason:'out_of_stock'});
    await page.getByRole('button',{name:'Hết hàng',exact:true}).waitFor();
    await page.waitForFunction(()=>document.querySelector('.pack-note')?.textContent.includes('Tạm hết hàng'));
    await waitDisabled(page,'#purchase-quantity');assert.ok(await page.getByRole('button',{name:'Giảm số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Tăng số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Hết hàng',exact:true}).isDisabled());
    assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');assert.equal(await page.locator('.summary').innerText(),summary);assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);
    const disabled=page.getByRole('button',{name:'Hết hàng',exact:true}),beforeCart=await stored(page);assert.deepEqual(beforeCart,[]);assert.deepEqual(writes,[]);
    const beforeReadCount=eligibilityReads.length,routeBefore=page.url();
    // Trusted pointer hit: native disabled button must not activate or initiate a new advisory.
    await disabled.scrollIntoViewIfNeeded();const hit=await disabled.boundingBox();assert.ok(hit);
    const center={x:hit.x+hit.width/2,y:hit.y+hit.height/2};
    assert.ok(await disabled.evaluate((e,pt)=>e.contains(document.elementFromPoint(pt.x,pt.y)),center));
    await page.mouse.click(center.x,center.y);assert.ok(await disabled.isDisabled());
    // Genuine keyboard order skips the disabled purchase control. Qty2 makes
    // the business link immediately preceding it (the notice has no button).
    const anchor=page.locator('.business-link'),save=page.locator('.contextual-save.pdp .trigger');
    assert.equal(await anchor.innerText(),'Cần mua số lượng?');assert.equal(await page.locator('.actions .notice button').count(),0);assert.ok(await save.isEnabled());
    await anchor.focus();assert.equal(await anchor.evaluate(e=>e===document.activeElement),true);
    await page.keyboard.press('Tab');assert.equal(await save.evaluate(e=>e===document.activeElement),true);
    assert.equal(await disabled.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
    const native=await disabledCapture(page,disabled,sources[width],width);
    assert.equal(await save.evaluate(e=>e===document.activeElement),true);
    assert.equal(eligibilityReads.length,beforeReadCount);assert.deepEqual(writes,[]);assert.deepEqual(await stored(page),beforeCart);
    assert.equal(page.url(),routeBefore);assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');assert.equal(await page.locator('.summary').innerText(),summary);
    assert.equal((await product()).variants.find(v=>v.id==='natural').stock,0);
    nativeEvidence.push({...native,actual_authoritative_stock_zero:true,actual_advisory_out_of_stock:true,quantity2_preserved:true,trusted_disabled_pointer_no_effect:true,keyboard_tab_skipped_disabled:true,no_extra_eligibility_or_mutation:true,cart_and_summary_unchanged:true});
    await changeStock(5);await page.getByRole('button',{name:'Kiểm tra lại',exact:true}).click();await waitEnabled(page,'#purchase-quantity');await waitEnabled(page,'.actions button');assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');
    await assertAvailableCta(page);
    // A page first opened with stock zero must also disable every quantity control.
    await changeStock(0);await page.reload();await page.getByRole('button',{name:'Hết hàng',exact:true}).waitFor();await waitDisabled(page,'#purchase-quantity');
    assert.ok(await page.getByRole('button',{name:'Giảm số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Tăng số lượng'}).isDisabled());
    await assertStockCta(page.getByRole('button',{name:'Hết hàng',exact:true}));
    await changeStock(5);await page.getByRole('button',{name:'Kiểm tra lại',exact:true}).click();await waitEnabled(page,'.actions button');await assertAvailableCta(page);await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await page.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
    assert.deepEqual(errors,[]);nativeEvidence[nativeEvidence.length-1].original_retry_fresh_zero_and_actual_add_pass=true;nativeEvidence[nativeEvidence.length-1].fresh_zero_same_stock_only_color=true;nativeEvidence[nativeEvidence.length-1].available_recovery_original_ink_color=true;await page.close();console.log('SF-01/02/03 PASS viewport',width);
  }
  assert.deepEqual(new Set(nativeEvidence.map(n=>n.node)),new Set(['954:3168','954:3311']));assert.equal(nativeEvidence.length,2);
  fs.writeFileSync('pdp-out-of-stock-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');
 }finally{await staff.dispose();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
