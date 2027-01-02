// Real R18 local API, R19 native geometry residual and remove-last focus.
// Exact record projection, no fabricated ratings/assets or order placement.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const close=(a,b,tol=1)=>assert.ok(Math.abs(a-b)<=tol,{a,b});
const rect=async l=>l.evaluate(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}});
const stored=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const repo=path.resolve(__dirname,'../..');
const SOURCE={
 1440:{node:'952:874',file:'State-Public-catalog-Product-detail-Add-to-cart-Pending-Desktop-1440__952-874.svg',blob:'d0de9a60324757075771008f23d894337930a60d',size:6551751,canvas:[1440,1800],crop:{x:880,y:928,width:512,height:48}},
 390:{node:'952:1003',file:'State-Public-catalog-Product-detail-Add-to-cart-Pending-Mobile-390__952-1003.svg',blob:'19fff82537f83379df271b72d2c48de7504dd202',size:6452988,canvas:[390,2600],crop:{x:24,y:1322,width:342,height:48}},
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
  const native=await svg.evaluate((e,{canvas,crop})=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),count:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x&&Number(r.getAttribute('y'))===crop.y&&Number(r.getAttribute('width'))===crop.width&&Number(r.getAttribute('height'))===crop.height&&r.getAttribute('rx')==='6'&&r.getAttribute('fill')==='#6F675E').length}),{canvas:s.canvas,crop:s.crop});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),count:1});
  const file='pdp-add-pending-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Đang thêm vào giỏ',source_background:'#6F675E',source_foreground:'#FFFDF9',source_radius:6};
 }finally{await ctx.close()}
}
const geometry=async cta=>cta.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,outline:s.outlineStyle}}});
async function assertPending(p,cta){
 assert.equal(await cta.count(),1);assert.ok(await cta.isDisabled());assert.equal(await cta.getAttribute('aria-busy'),'true');
 assert.equal(await cta.evaluate(e=>e.tagName==='BUTTON'&&e.classList.contains('pending')&&!['success','retry','out-of-stock'].some(c=>e.classList.contains(c))),true);
 assert.equal(await cta.innerText(),'Đang thêm vào giỏ');
 assert.equal(await cta.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await cta.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');assert.ok(await p.locator('#purchase-quantity').isDisabled());
 assert.ok(await p.getByRole('button',{name:'Giảm số lượng'}).isDisabled());assert.ok(await p.getByRole('button',{name:'Tăng số lượng'}).isDisabled());
 assert.ok(await p.getByText(/Mã sản phẩm: MOC-DARK/i).isVisible());
 assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);
}
async function pendingCapture(p,cta,source,width,height){
 assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 await assertPending(p,cta);await cta.scrollIntoViewIfNeeded();
 const current=await geometry(cta),r=current.box;
 assert.ok(Math.abs(r.width-source.source_crop.width)<.1&&r.height===source.source_crop.height,current);
 assert.deepEqual(current.style,{bg:'rgb(111, 103, 94)',fg:'rgb(255, 253, 249)',radius:'6px',outline:'none'});
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height);
 const clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height,clip);assert.ok(Object.values(padding).every(v=>v>=0&&v<1),padding);
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY}));
 const file='pdp-add-pending-'+width+'-actual.png';await p.screenshot({path:file,clip,animations:'disabled'});
 const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await geometry(cta),current);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);await assertPending(p,cta);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/products/moc',fixture:'isolated synthetic Mộc dark selection, quantity2, guest cart empty; real second resolve held before forwarding',state:'native pending Add disabled, aria-busy true, neutral CTA',viewport:[width,height],dpr:1,actual_css_box:r,actual_style:current.style,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded generic Đang thêm vào giỏ CTA only, exact native integer pixel enclosure; source illustrative product and underlying page excluded, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{const sources={390:await sourceCapture(b,390),1440:await sourceCapture(b,1440)},nativeEvidence=[];for(const [width,height] of [[390,2600],[1440,1800]]){
 const p=await b.newPage({viewport:{width,height},deviceScaleFactor:1});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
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
 const routeBefore=p.url(),selectionBefore=await p.locator('.summary').innerText(),eligibilitySeen=[],resolveSeen=[],mutationSeen=[];
 assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');
 const resolvePath='/api/v1/catalog/products/moc/resolve',pattern='**'+resolvePath,requestObserver=r=>{
  const pathname=new URL(r.url()).pathname,method=r.method();
  if(pathname===resolvePath)resolveSeen.push(r);
  else if(pathname==='/api/v1/cart/eligibility')eligibilitySeen.push(r);
  else if(!['GET','HEAD','OPTIONS'].includes(method)&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))mutationSeen.push(method);
 };
 p.on('request',requestObserver);
 let release,seen,finishForward,failForward,held=false,native;const hold=new Promise(r=>release=r),hit=new Promise(r=>seen=r),forwarded=new Promise((r,j)=>{finishForward=r;failForward=j;});
 void forwarded.catch(()=>{}); // Always await the actual forwarding result in finally if intercepted.
 const holdResolve=async r=>{held=true;seen();await hold;try{await r.continue();finishForward();}catch(e){failForward(e);}};
 await p.route(pattern,holdResolve,{times:1});
 try{
  const actualResolve=p.waitForRequest(r=>new URL(r.url()).pathname===resolvePath);
  await add.click();const request=await actualResolve;await hit;
  assert.equal(request.url(),base+resolvePath);assert.equal(request.method(),'POST');assert.deepEqual(request.postDataJSON(),{dimensions:{finish:'Gỗ tối'}});
  await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).waitFor();await assertPending(p,add);
  assert.equal(resolveSeen.length,1);assert.equal(eligibilitySeen.length,0);assert.deepEqual(mutationSeen,[]);
  // Trusted real pointer hit must not trigger a second pending operation.
  await add.scrollIntoViewIfNeeded();const bounds=await add.boundingBox();assert.ok(bounds);
  const center={x:bounds.x+bounds.width/2,y:bounds.y+bounds.height/2};
  assert.ok(await add.evaluate((e,pt)=>e.contains(document.elementFromPoint(pt.x,pt.y)),center));
  await p.mouse.click(center.x,center.y);
  await assertPending(p,add);assert.equal(resolveSeen.length,1);assert.equal(eligibilitySeen.length,0);assert.deepEqual(mutationSeen,[]);
  native=await pendingCapture(p,add,sources[width],width,height);
  assert.equal(p.url(),routeBefore);assert.equal(await p.locator('.summary').innerText(),selectionBefore);
  assert.equal(resolveSeen.length,1);assert.equal(eligibilitySeen.length,0);assert.deepEqual(mutationSeen,[]);
  // Genuine detach while the original request is still held; never mock a response.
  await p.getByRole('link',{name:'GRIP, trang chủ',exact:true}).click();await p.waitForURL(/#\/catalog/);
  assert.deepEqual(await stored(p),[]);assert.equal(await p.locator('header a.cart .badge').count(),0);assert.equal(await dialog.count(),0);
 }finally{release();try{if(held)await forwarded;}finally{await p.unroute(pattern,holdResolve);}}
 const success=p.getByRole('complementary',{name:'Thông báo thêm sản phẩm'}).getByRole('status');await success.waitFor();assert.match(await success.innerText(),/Gỗ tối.*Số lượng 2/s);assert.equal(await dialog.count(),0);assert.equal((await stored(p))[0].quantity,2);assert.equal(await p.locator('header a.cart .badge').innerText(),'2');
 const committed=await stored(p);assert.equal(committed.length,1);assert.equal(committed[0].id,'moc');assert.equal(committed[0].variantId,'dark');assert.equal(committed[0].quantity,2);
 assert.equal(resolveSeen.length,1);assert.equal(eligibilitySeen.length,1);assert.equal(eligibilitySeen[0].method(),'POST');assert.deepEqual(eligibilitySeen[0].postDataJSON(),{product_id:'moc',variant_id:'dark',requested_qty:2});assert.deepEqual(mutationSeen,[]);p.off('request',requestObserver);
 nativeEvidence.push({...native,actual_resolve_post_exact_dark:true,actual_cart_empty_before_forward:true,trusted_disabled_pointer_no_duplicate:true,quantity2_and_selection_preserved:true,actual_logo_detached_while_pending:true,actual_single_dark_qty2_commit:true,actual_eligibility_post_exact:true,no_unsolicited_preview:true});
 assert.deepEqual(errors,[]);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);console.log('PASS R19 PDP residual',width,JSON.stringify({hero,thumb,summary,relatedCard:card,reviewCount:publicReview.count,galleryCount:gallery.length,relatedCount:related.length,focus:'View Cart then Escape restores Add',detached:true}));
 }finally{await p.close()}
}fs.writeFileSync('pdp-add-pending-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
