// Real R18 local API, R19 native geometry residual and remove-last focus.
// Exact record projection, no fabricated ratings/assets or order placement.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const close=(a,b,tol=1)=>assert.ok(Math.abs(a-b)<=tol,{a,b});
const rect=async l=>l.evaluate(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}});
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const [width,height] of [[390,2600],[1440,1800]]){
 const p=await b.newPage({viewport:{width,height}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 try{
 await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await p.evaluate(()=>document.fonts.ready);await p.getByText('Gỗ tối',{exact:true}).click();await p.getByText(/Mã sản phẩm: MOC-DARK/i).waitFor();
 const hero=await rect(p.locator('.hero-photo'));close(hero.x,width===390?24:48);close(hero.y,width===390?222:152);close(hero.w,width===390?342:760);close(hero.h,width===390?320:650);
 const thumb=await rect(p.locator('.thumbs button').first());close(thumb.x,hero.x);close(thumb.y-(hero.y+hero.h),width===390?18:32);close(thumb.w,width===390?96:112);close(thumb.h,width===390?72:88);
 const gallery=(await(await p.request.get(base+'/api/v1/catalog/products/moc')).json()).gallery;assert.equal(await p.locator('.thumbs button').count(),gallery.length);
 const galleryButton=p.locator('.thumbs button').first();await galleryButton.focus();await p.keyboard.press('Enter');assert.equal(await galleryButton.getAttribute('aria-pressed'),'true');
 const sku=p.getByText(/Mã sản phẩm: MOC-DARK/i);assert.equal(await sku.count(),1);assert.equal(await p.locator('.summary .sku').count(),width===390?0:1);assert.equal(await p.locator('.mobile-sku').count(),width===390?1:0);
 const summary=await rect(p.locator('.summary'));close(summary.w,width===390?342:512);close(summary.h,78);
 const publicReview=(await(await p.request.get(base+'/api/v1/engagement/products/moc/reviews')).json());const review=p.locator('.review');if(publicReview.count===0)await review.getByText('Chưa có đánh giá được hiển thị.',{exact:true}).waitFor();else assert.match(await review.innerText(),new RegExp(String(publicReview.count)));
 assert.equal(await review.getByRole('link',{name:'Xem tất cả đánh giá',exact:true}).getAttribute('href'),'#/engagement/reviews?product=moc');
 const related=(await(await p.request.get(base+'/api/v1/catalog/products/moc/recommendations')).json());const strip=p.locator('.similar .strip');await strip.waitFor();assert.equal(await strip.locator('a').count(),related.length);
 const card=await rect(strip.locator('a').first());close(card.w,width===390?156:432);const image=await rect(strip.locator('img').first());close(image.h,width===390?120:170);
 for(const item of related)assert.equal(await strip.getByRole('link').filter({hasText:item.model.name}).getAttribute('href'),'#/products/'+item.model.slug);
 await p.locator('.spec details summary').first().focus();const opened=await p.locator('.spec details').first().evaluate(e=>e.open);await p.keyboard.press('Enter');assert.equal(await p.locator('.spec details').first().evaluate(e=>e.open),!opened);
 await p.locator('#purchase-quantity').fill('2');const add=p.locator('.purchase-cta');await p.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);await add.click();const dialog=p.getByRole('dialog',{name:'Giỏ hàng',exact:true});await dialog.waitFor();
 const line=dialog.locator('.preview-line');assert.equal(await line.getAttribute('data-variant-id'),'dark');assert.equal(await line.locator('output').innerText(),'2');const rows=await stored(p);assert.equal(rows[0].variantId,'dark');assert.equal(rows[0].quantity,2);
 // Hold the actual quantity recheck while closing the empty preview. This
 // reproduces the disabled Add race without fabricating an API response.
 let releaseRecheck;const pendingRecheck=new Promise(r=>releaseRecheck=r);
 const matchesRecheck=r=>r.url().endsWith('/api/v1/cart/eligibility')&&r.postDataJSON()?.product_id==='moc'&&r.postDataJSON()?.variant_id==='dark'&&r.postDataJSON()?.requested_qty===2;
 const holdRecheck=async r=>{if(matchesRecheck(r.request()))await pendingRecheck;await r.continue()};
 await p.route('**/api/v1/cart/eligibility',holdRecheck);
 try{
  const rechecking=p.waitForRequest(matchesRecheck);
  const remove=line.getByRole('button',{name:/Xóa /});await remove.focus();await p.keyboard.press('Enter');await dialog.getByText('Giỏ hàng của bạn đang trống.',{exact:true}).waitFor();assert.deepEqual(await stored(p),[]);
  await rechecking;const view=dialog.getByRole('link',{name:'Xem giỏ hàng',exact:true});await p.waitForFunction(()=>document.activeElement?.classList.contains('view'));assert.ok(await view.evaluate(e=>e===document.activeElement));
  await p.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});assert.ok(await add.isDisabled());await p.waitForFunction(()=>document.activeElement?.id==='purchase-quantity');
 }finally{releaseRecheck();await p.unrouteAll({behavior:'wait'});}
 await p.waitForFunction(()=>document.activeElement?.classList.contains('purchase-cta'));assert.ok(p.url().endsWith('/products/moc'));
 // Real detached Add → logo, no unsolicited preview or stale focus.
 await p.waitForFunction(()=>!document.querySelector('.purchase-cta')?.disabled);
 let release,seen;const hold=new Promise(r=>release=r),hit=new Promise(r=>seen=r);
 await p.route('**/api/v1/catalog/products/moc/resolve',async r=>{seen();await hold;await r.continue()},{times:1});await add.click();await hit;await p.getByRole('link',{name:'GRIP, trang chủ',exact:true}).click();await p.waitForURL(/#\/catalog/);release();
 const success=p.getByRole('complementary',{name:'Thông báo thêm sản phẩm'}).getByRole('status');await success.waitFor();assert.match(await success.innerText(),/Gỗ tối.*Số lượng 2/s);assert.equal(await dialog.count(),0);assert.equal((await stored(p))[0].quantity,2);assert.equal(await p.locator('header a.cart .badge').innerText(),'2');
 assert.deepEqual(errors,[]);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);console.log('PASS R19 PDP residual',width,JSON.stringify({hero,thumb,summary,relatedCard:card,reviewCount:publicReview.count,galleryCount:gallery.length,relatedCount:related.length,focus:'View Cart then Escape restores Add',detached:true}));
 }finally{await p.close()}
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
