// R27 direct native (952:1116/1245/1358/1487 etc) and corroborated composite
// PDP default/resolved geometry. Local read-only synthetic catalog only.
// No reference pixels, fake ratings/gallery, purchases, or user data.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
const baseline=process.env.GRIP_PDP_BASELINE==='1';
assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const near=(a,b,t=1)=>assert.ok(Math.abs(a-b)<=t,{a,b});
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const [width,height] of [[390,2600],[1440,1800]]){
 const p=await b.newPage({viewport:{width,height}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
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
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
