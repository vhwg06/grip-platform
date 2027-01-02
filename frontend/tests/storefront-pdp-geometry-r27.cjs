// R27 direct native (952:1116/1245/1358/1487 etc) and corroborated composite
// PDP default/resolved geometry. Local read-only synthetic catalog only.
// No reference pixels, fake ratings/gallery, purchases, or user data.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
const baseline=process.env.GRIP_PDP_BASELINE==='1';
assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const near=(a,b,t=1)=>assert.ok(Math.abs(a-b)<=t,{a,b});
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const repo=path.resolve(__dirname,'../..');
const SOURCE={
 1440:{node:'864:4563',file:'Screen-Public-catalog-Product-detail-Default-Variant-Desktop-1440__864-4563.svg',blob:'a2017bfd10b879052001279c704af9cc45ff3bca',size:6603755,canvas:[1440,1800],crop:{x:880,y:872,width:512,height:48},stepper:{x:1232.5,y:872.5,width:159,height:47}},
 390:{node:'864:4564',file:'Screen-Public-catalog-Product-detail-Default-Variant-Mobile-390__864-4564.svg',blob:'727f6850ccfadd13c87947a82981291b4360b1b1',size:6505347,canvas:[390,2600],crop:{x:24,y:1266,width:342,height:48},stepper:{x:220.5,y:1266.5,width:145,height:47}},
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
  const native=await svg.evaluate((e,{stepper})=>{const matching=[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===stepper.x&&Number(r.getAttribute('y'))===stepper.y&&Number(r.getAttribute('width'))===stepper.width&&Number(r.getAttribute('height'))===stepper.height&&r.getAttribute('rx')==='5.5');return {canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),fill:matching.filter(r=>r.getAttribute('fill')==='#FFFDF9').length,stroke:matching.filter(r=>r.getAttribute('stroke')==='#D9D0C5').length};},{stepper:s.stepper});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),fill:1,stroke:1});
  const file='pdp-quantity-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Số lượng',source_quantity:2,source_stepper_width:s.stepper.width+1,source_stepper_height:s.stepper.height+1,source_stepper_radius:6,source_stepper_background:'#FFFDF9',source_stepper_border:'#D9D0C5'};
 }finally{await ctx.close()}
}
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
const boxAndStyle=async locator=>locator.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{background:s.backgroundColor,border:s.borderColor,radius:s.borderRadius,foreground:s.color}}});
const eligibilityPath='/api/v1/cart/eligibility';
function exactEligibilityResponse(p,quantity){
 return p.waitForResponse(r=>{const req=r.request();if(req.method()!=='POST'||new URL(req.url()).pathname!==eligibilityPath)return false;const body=req.postDataJSON();return body.product_id==='moc'&&body.variant_id==='natural'&&body.requested_qty===quantity});
}
async function verifyEligibility(response,quantity){
 assert.equal(response.url(),base+eligibilityPath);assert.equal(response.status(),200);assert.deepEqual(response.request().postDataJSON(),{product_id:'moc',variant_id:'natural',requested_qty:quantity});assert.deepEqual(await response.json(),{eligible:true,reason:null});
}
async function quantityCapture(p,source,width,height){
 const row=p.locator('.quantity'),stepper=row.locator(':scope > div'),input=row.locator('#purchase-quantity'),minus=row.getByRole('button',{name:'Giảm số lượng'}),plus=row.getByRole('button',{name:'Tăng số lượng'}),business=p.locator('.business-link');
 assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 assert.equal(await row.count(),1);assert.equal(await row.locator(':scope > label').innerText(),'Số lượng');assert.equal(await row.locator('input').count(),1);assert.equal(await row.locator('button').count(),2);assert.equal(await row.locator('a,img,svg,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await input.getAttribute('type'),'number');assert.equal(await input.inputValue(),'2');assert.equal(await input.getAttribute('min'),'1');assert.equal(await input.getAttribute('max'),'99');assert.equal(await input.getAttribute('step'),'1');assert.equal(await input.getAttribute('aria-invalid'),'false');
 assert.equal(await minus.innerText(),'−');assert.equal(await plus.innerText(),'+');assert.ok(await input.isEnabled());assert.ok(await minus.isEnabled());assert.ok(await plus.isEnabled());
 assert.equal(await business.evaluate(e=>e===document.activeElement),true);assert.equal(await row.evaluate(e=>e.contains(document.activeElement)||!!e.querySelector(':focus-visible')),false);
 await row.scrollIntoViewIfNeeded();
 const current=await boxAndStyle(row),r=current.box,step=await boxAndStyle(stepper);
 assert.ok(Math.abs(r.width-source.source_crop.width)<.1&&r.height===48,current);assert.equal(step.box.width,146);assert.equal(step.box.height,48);assert.equal(step.style.radius,'6px');assert.equal(step.style.border,'rgb(217, 208, 197)');
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height),clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height,clip);assert.ok(Object.values(padding).every(v=>v>=0&&v<1),padding);
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY}));const controls={label:await boxAndStyle(row.locator('label')),minus:await boxAndStyle(minus),input:await boxAndStyle(input),plus:await boxAndStyle(plus)};
 const file='pdp-quantity-'+width+'-actual.png';await p.screenshot({path:file,clip,animations:'disabled'});
 const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await boxAndStyle(row),current);assert.deepEqual(await boxAndStyle(stepper),step);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 assert.equal(await input.inputValue(),'2');assert.equal(await business.evaluate(e=>e===document.activeElement),true);assert.equal(await row.evaluate(e=>e.contains(document.activeElement)||!!e.querySelector(':focus-visible')),false);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/products/moc',fixture:'isolated synthetic guest Mộc natural default selection, genuine keyboard quantity1 to2; cart empty, eligibility accepted',state:'native quantity row, both step buttons enabled, numeric2, neutral focus on next business link outside crop',viewport:[width,height],dpr:1,actual_css_box:r,actual_style:current.style,actual_stepper:step,actual_controls:controls,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded native Số lượng label and quantity stepper only; source illustrative product/underlying page excluded, actual source width/icon residual to review, native integer pixel enclosure without resampling, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}
async function defaultQuantityEvidence(p,source,width,height){
 const cta=p.locator('.purchase-cta'),input=p.locator('#purchase-quantity'),minus=p.getByRole('button',{name:'Giảm số lượng'}),plus=p.getByRole('button',{name:'Tăng số lượng'}),business=p.locator('.business-link'),summary=await p.locator('.summary').innerText(),route=p.url();
 assert.equal(await input.inputValue(),'1');assert.ok(await minus.isDisabled());assert.ok(await plus.isEnabled());assert.equal(await business.count(),0);assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);
 const reads=[],writes=[],observer=r=>{const pathname=new URL(r.url()).pathname;if(pathname===eligibilityPath)reads.push(r);else if(!['GET','HEAD','OPTIONS'].includes(r.method())&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))writes.push(r.method());};
 p.on('request',observer);
 try{
  await plus.focus();assert.equal(await plus.evaluate(e=>e===document.activeElement),true);
  const increased=exactEligibilityResponse(p,2);await p.keyboard.press('Enter');await verifyEligibility(await increased,2);
  await p.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);
  assert.equal(await input.inputValue(),'2');assert.ok(await cta.isEnabled());assert.equal(await business.innerText(),'Cần mua số lượng?');
  assert.equal(await p.locator('.pack-note button').count(),0);assert.equal(await plus.evaluate(e=>e===document.activeElement),true);
  await p.keyboard.press('Tab');assert.equal(await business.evaluate(e=>e===document.activeElement),true);
  assert.equal(await p.locator('.summary').innerText(),summary);assert.equal(p.url(),route);assert.ok(await p.getByRole('radio',{name:'Gỗ tự nhiên',exact:true}).isChecked());assert.equal(await p.getByText(/Mã sản phẩm: MOC-NATURAL/i).count(),1);
  assert.equal(reads.length,1);assert.deepEqual(writes,[]);assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);
  const native=await quantityCapture(p,source,width,height);
  assert.equal(reads.length,1);assert.deepEqual(writes,[]);assert.deepEqual(await stored(p),[]);
  await minus.focus();assert.equal(await minus.evaluate(e=>e===document.activeElement),true);
  const decreased=exactEligibilityResponse(p,1);await p.keyboard.press('Enter');await verifyEligibility(await decreased,1);
  await p.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);
  assert.equal(await input.inputValue(),'1');assert.ok(await minus.isDisabled());assert.ok(await plus.isEnabled());assert.equal(await business.count(),0);assert.ok(await cta.isEnabled());
  assert.equal(await p.locator('.summary').innerText(),summary);assert.equal(p.url(),route);assert.ok(await p.getByRole('radio',{name:'Gỗ tự nhiên',exact:true}).isChecked());assert.equal(await p.getByText(/Mã sản phẩm: MOC-NATURAL/i).count(),1);
  assert.equal(reads.length,2);assert.deepEqual(writes,[]);assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);
  return {...native,actual_keyboard_increase_qty2:true,actual_eligibility_qty2_200:true,actual_tab_to_business_neutral:true,actual_keyboard_decrease_qty1:true,actual_eligibility_qty1_200:true,actual_default_sku_summary_route_unchanged:true,actual_empty_cart_no_badge_no_mutation:true};
 }finally{p.off('request',observer);}
}

(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{const sources=baseline?null:{390:await sourceCapture(b,390),1440:await sourceCapture(b,1440)},nativeEvidence=[];for(const [width,height] of [[390,2600],[1440,1800]]){
 const p=await b.newPage({viewport:{width,height},deviceScaleFactor:1});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 try{await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await p.locator('.similar .strip a').first().waitFor();await p.evaluate(()=>document.fonts.ready);
 for(const state of ['default','selected']){
  if(state==='selected'){await p.getByText('Gỗ tối',{exact:true}).click();await p.getByText(/Mã sản phẩm: MOC-DARK/i).waitFor();await p.locator('#purchase-quantity').fill('2');}
  await p.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);
  // R33 adds a distinct no-published-reviews surface (1002:9844/9845).
  // Resolve the actual public read before applying its state-specific typography
  // oracle; the compact published review line retains the R27 18px contract.
  const realReviews=await(await p.request.get(base+'/api/v1/engagement/products/moc/reviews')).json();
  if(!realReviews.count)await p.locator('.review.review-empty .review-empty-message').waitFor();
  else await p.waitForFunction(count=>!document.querySelector('.review')?.classList.contains('review-empty')&&document.querySelector('.review p')?.textContent.includes(count+' đánh giá'),realReviews.count);
  const g=await p.evaluate(()=>{const rect=e=>{if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return {x:r.x,y:r.y+scrollY,w:r.width,h:r.height,bg:c.backgroundColor,font:c.fontSize,line:c.lineHeight,txt:e.innerText?.slice(0,150)}};const one=s=>rect(document.querySelector(s)),all=s=>[...document.querySelectorAll(s)].map(rect);return {scroll:document.documentElement.scrollWidth,brand:one('.bar .brand'),nav:all('.bar .primary a'),search:one('.bar .search'),hero:one('.hero-photo'),thumb:one('.thumbs button'),title:one('.intro h1'),price:one('.price-proof'),groups:all('.data fieldset'),summary:one('.summary'),delivery:all('.destination'),quantity:one('.quantity'),cta:one('.purchase-cta'),business:one('.business-link'),sku:one('.mobile-sku'),spec:one('.spec'),specTitle:one('.spec h2'),detail:all('.spec-grid details'),detailSummary:all('.spec-grid summary'),detailText:all('.spec-grid details p'),review:one('.review'),reviewTitle:one('.review h2'),reviewText:one('.review p'),reviewLink:one('.review a'),similar:one('.similar'),similarTitle:one('.similar h2'),similarHelp:one('.similar>p'),related:all('.strip a'),relatedImage:all('.strip img'),relatedName:all('.strip strong'),relatedReason:all('.strip small'),relatedPrice:all('.strip b')}})
  if(!baseline){
   assert.equal(g.scroll,width);
   assert.equal(g.cta.bg,'rgb(36, 33, 29)');near(g.cta.w,width===390?342:512);near(g.cta.h,48);
   assert.equal(g.summary.bg,state==='default'?'rgb(241, 236, 228)':'rgb(223, 231, 222)');
   near(g.hero.x,width===390?24:48);near(g.hero.y,width===390?222:152);near(g.hero.w,width===390?342:760);near(g.thumb.w,width===390?96:112);near(g.thumb.h,width===390?72:88);
   near(g.specTitle.x,width===390?40:96);near(g.detailSummary[0].x,width===390?40:96);if(width===1440){near(g.detailSummary[1].x,528);near(g.detail[0].x+g.detail[0].w,480);near(g.brand.x,32);g.nav.forEach((n,i)=>near(n.x,[180,280,410][i]));near(g.search.x,690);near(g.search.w,360);}
   assert.equal(g.detailSummary[0].line,'20px');assert.equal(g.specTitle.line,'28px');
   assert.equal(g.relatedName[0].line,width===390?'18px':'20px');assert.equal(g.relatedReason[0].line,width===390?'16px':'18px');
   near(g.relatedImage[0].w,width===390?156:432);near(g.relatedImage[0].h,width===390?120:170);
   near(g.related[0].y-g.similarTitle.y,width===390?40:70);
   assert.equal(g.similarHelp.w,width===390?0:g.similar.w);assert.equal(g.reviewText.line,realReviews.count?'18px':'22px');assert.equal(g.reviewText.font,realReviews.count?'13px':'16px');
   const projection=await(await p.request.get(base+'/api/v1/catalog/products/moc')).json();
   assert.equal(await p.locator('.thumbs button').count(),projection.gallery.length);
   if(!realReviews.count){assert.match(g.reviewText.txt,/Chưa có đánh giá được hiển thị/);assert.equal(await p.locator('.review.review-empty').count(),1);}else assert.match(g.reviewText.txt,new RegExp(realReviews.count+' đánh giá'));
   const related=await(await p.request.get(base+'/api/v1/catalog/products/moc/recommendations')).json();assert.equal(g.related.length,related.length);for(const item of related)assert.equal(await p.locator('.strip a').filter({hasText:item.model.name}).getAttribute('href'),'#/products/'+item.model.slug);
   assert.ok(await p.getByRole('radio',{name:state==='default'?'Gỗ tự nhiên':'Gỗ tối',exact:true}).isChecked());
   const exactSku=p.getByText(state==='default'?/Mã sản phẩm: MOC-NATURAL/i:/Mã sản phẩm: MOC-DARK/i);assert.equal(await exactSku.count(),1);
  }
  console.log(width,state,JSON.stringify(g));if(process.env.GRIP_EVIDENCE_DIR)await p.screenshot({path:process.env.GRIP_EVIDENCE_DIR+'/'+(baseline?'baseline':'after')+'-'+width+'-'+state+'.png',fullPage:true});
  if(!baseline&&state==='default')nativeEvidence.push(await defaultQuantityEvidence(p,sources[width],width,height));
 }
 if(!baseline){
  if(width===390){const menu=p.getByRole('button',{name:'Mở menu',exact:true});await menu.focus();await p.keyboard.press('Enter');const nav=p.getByRole('navigation',{name:'Điều hướng di động'});assert.equal(await nav.getByRole('link',{name:'Khám phá',exact:true}).getAttribute('aria-current'),'location');await p.keyboard.press('Escape');await nav.waitFor({state:'hidden'});}else {const nav=p.getByRole('navigation',{name:'Điều hướng chính'}),explore=nav.getByRole('link',{name:'Khám phá',exact:true});assert.equal(await explore.getAttribute('aria-current'),'location');assert.equal(await explore.evaluate(e=>getComputedStyle(e).color),'rgb(128, 95, 36)');}
  await p.getByText('Gỗ tự nhiên',{exact:true}).click();await p.getByText(/Mã sản phẩm: MOC-NATURAL/i).waitFor();
  assert.equal(await p.locator('.summary').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(241, 236, 228)');
  assert.equal(await p.locator('#purchase-quantity').inputValue(),'1');assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);
  const detail=p.locator('.spec details').first(),summary=detail.locator('summary');await summary.focus();const open=await detail.evaluate(e=>e.open);await p.keyboard.press('Enter');assert.equal(await detail.evaluate(e=>e.open),!open);await p.keyboard.press('Enter');assert.equal(await detail.evaluate(e=>e.open),open);
  const link=p.locator('.similar .strip a').first(),href=await link.getAttribute('href');await link.focus();await p.keyboard.press('Enter');await p.waitForURL(u=>u.hash===href);
  assert.deepEqual(errors,[]);console.log('PASS R27 native relative PDP geometry and exact read-only selection/navigation',width);
 }
 }finally{await p.close()}
}if(!baseline)fs.writeFileSync('pdp-quantity-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
