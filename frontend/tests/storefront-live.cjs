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

const SUCCESS_SOURCE={
 1440:{node:'952:1116',file:'State-Public-catalog-Product-detail-Add-to-cart-Success-Desktop-1440__952-1116.svg',blob:'780cd06d0b889bea55c5e745d3a57384709f0694',size:6680882,canvas:[1440,1800],crop:{x:880,y:928,width:512,height:80}},
 390:{node:'952:1245',file:'State-Public-catalog-Product-detail-Add-to-cart-Success-Mobile-390__952-1245.svg',blob:'b4a0ffa6d20e4ecca157253f6d0fbda95c4dc725',size:6582065,canvas:[390,2600],crop:{x:24,y:1322,width:342,height:80}},
};
async function successSourceCapture(browser,width){
 const s=SUCCESS_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});
  const svg=p.locator('svg');assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate((e,{canvas,crop})=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),count:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x&&Number(r.getAttribute('y'))===crop.y&&Number(r.getAttribute('width'))===crop.width&&Number(r.getAttribute('height'))===48&&r.getAttribute('rx')==='6'&&r.getAttribute('fill')==='#2F6B50').length}),{canvas:s.canvas,crop:s.crop});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),count:1});
  const file='pdp-add-success-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Đã thêm vào giỏ',source_helper:'Đã thêm 2 bộ · Than · 3 chỗ · Bộ 4 chiếc',source_cta_height:48,source_background:'#2F6B50',source_foreground:'#FFFDF9',source_radius:6};
 }finally{await ctx.close()}
}
async function assertSuccessful(p,cta,notice,preview,before,cart,expectedHelper){
 assert.equal(await cta.count(),1);assert.equal(await cta.evaluate(e=>e.tagName==='BUTTON'&&e.classList.contains('purchase-cta')&&e.classList.contains('success')&&!['pending','retry','out-of-stock'].some(c=>e.classList.contains(c))),true);
 assert.ok(await cta.isDisabled());assert.equal(await cta.getAttribute('aria-busy'),'false');assert.equal(await cta.innerText(),'Đã thêm vào giỏ');
 assert.equal(await notice.count(),1);assert.ok(await notice.isVisible());assert.equal((await notice.innerText()).replace(/\s+/g,' ').trim(),expectedHelper);
 assert.equal(await cta.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await notice.locator('a,img,svg,input,button,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await preview.count(),1);assert.ok(await preview.isVisible());
 assert.equal(p.url(),before.route);assert.equal(await p.locator('.summary .selection-copy').innerText(),before.selection);
 assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');assert.ok(await p.getByRole('radio',{name:'Gỗ tự nhiên',exact:true}).isChecked());
 assert.equal(await p.getByText(/Mã sản phẩm: NOMA-NATURAL/i).count(),1);
 assert.deepEqual(await stored(p),cart);assert.equal(await p.locator('header a.cart .badge').innerText(),String(cart.reduce((sum,line)=>sum+line.quantity,0)));
}
async function successCapture(p,cta,notice,preview,source,width,height,before,cart,expectedHelper){
 await p.setViewportSize({width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);assert.deepEqual(p.viewportSize(),{width,height});
 await assertSuccessful(p,cta,notice,preview,before,cart,expectedHelper);
 // Preserve the actual opened cart preview: no closing, hiding, changing styles,
 // artificial time or programmatic focus. Real scroll to the top of native view.
 const close=preview.getByRole('button',{name:'Đóng giỏ hàng xem trước',exact:true});assert.equal(await close.count(),1);
 await p.waitForFunction(()=>document.activeElement?.getAttribute('aria-label')==='Đóng giỏ hàng xem trước');
 await p.evaluate(()=>document.fonts.ready);await p.evaluate(()=>window.scrollTo({top:0,left:0,behavior:'instant'}));
 const ctaGeo=await nativeGeo(cta),msg=await nativeGeo(notice),r=ctaGeo.box,n=msg.box;
 assert.ok(Math.abs(r.width-source.source_crop.width)<.1&&r.height===48,ctaGeo);assert.equal(n.x,r.x);assert.equal(n.width,r.width);assert.equal(n.y-r.y-r.height,8);
 assert.equal(await notice.evaluate(e=>getComputedStyle(e).lineHeight),'16px');assert.ok(n.height>=16&&n.height%16===0);
 assert.deepEqual(ctaGeo.style,{bg:'rgb(47, 107, 80)',fg:'rgb(255, 253, 249)',radius:'6px',outline:'none'});assert.equal(msg.style.fg,'rgb(47, 107, 80)');
 assert.equal(await cta.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(n.y+n.height),clip={x,y,width:right-x,height:bottom-y};
 const padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-n.y-n.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height,clip);assert.ok(Object.values(padding).every(v=>v>=0&&v<1),padding);
 const previewBox=await preview.boundingBox();assert.ok(previewBox);
 assert.ok(right<=previewBox.x||x>=previewBox.x+previewBox.width||bottom<=previewBox.y||y>=previewBox.y+previewBox.height,'Live preview overlaps native success crop');
 for(const loc of [cta,notice]){
  assert.equal(await loc.evaluate(e=>{const b=e.getBoundingClientRect();return [[b.x+b.width/2,b.y+b.height/2],[b.x+3,b.y+3],[b.x+b.width-3,b.y+3],[b.x+3,b.y+b.height-3],[b.x+b.width-3,b.y+b.height-3]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}),true,'Native success crop obstructed');
 }
 for(const locator of [p.locator('.mobile-sku'),p.locator('.contextual-save.pdp')])if(await locator.count()){const adjacent=await locator.boundingBox();if(adjacent)assert.ok(adjacent.y>=bottom,'Adjacent SKU/Save must be outside capture');}
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='pdp-add-success-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await nativeGeo(cta),ctaGeo);assert.deepEqual(await nativeGeo(notice),msg);assert.deepEqual(await preview.boundingBox(),previewBox);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 assert.equal(await close.evaluate(e=>e===document.activeElement),true);assert.equal(await cta.evaluate(e=>e===document.activeElement||e.matches(':focus-visible')),false);
 await assertSuccessful(p,cta,notice,preview,before,cart,expectedHelper);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/products/noma',fixture:'isolated synthetic Noma natural default selection quantity2, genuine one failed resolve then one successful retry, prior unrelated Mộc cart line unchanged',state:'native successful Add disabled neutral CTA with truthful quantity and selection helper, genuine cart preview remains open outside crop',viewport:[width,height],dpr:1,actual_cta:ctaGeo,actual_notice:msg,actual_helper:expectedHelper,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,actual_preview_box:previewBox,scope:'bounded native success CTA and complete visible success helper; source illustrative pack details differ from real synthetic selection/unit; live cart preview and adjacent SKU/Save/product excluded, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

const DIRECT_FOCUS_SOURCE={
 1440:{node:'957:4463',file:'State-Public-catalog-Browse-Product-tile-Direct-add-Focus-Desktop-1440__957-4463.svg',blob:'b3943d7f851214e4ec2a1148ff1cb997adb1caaf',size:19199899,canvas:[1440,2360],crop:{x:304,y:1210,width:128,height:40}},
 390:{node:'957:4621',file:'State-Public-catalog-Browse-Product-tile-Direct-add-Focus-Mobile-390__957-4621.svg',blob:'df2a0b9479283896d4b1c7e6e44181d77f736a20',size:12848105,canvas:[390,2220],crop:{x:222,y:1022,width:128,height:40}},
};
async function directFocusSourceCapture(browser,width){
 const s=DIRECT_FOCUS_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});
  const svg=p.locator('svg');assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate((e,{canvas,crop})=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox'),count:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x+1&&Number(r.getAttribute('y'))===crop.y+1&&Number(r.getAttribute('width'))===126&&Number(r.getAttribute('height'))===38&&r.getAttribute('rx')==='5'&&r.getAttribute('stroke')==='#C9A75B'&&r.getAttribute('stroke-width')==='2').length,fill:[...e.querySelectorAll('rect')].filter(r=>Number(r.getAttribute('x'))===crop.x+1&&Number(r.getAttribute('y'))===crop.y+1&&Number(r.getAttribute('width'))===126&&Number(r.getAttribute('height'))===38&&r.getAttribute('rx')==='5'&&r.getAttribute('fill')==='#FFFDF9').length}),{canvas:s.canvas,crop:s.crop});
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' '),count:1,fill:1});
  const file='catalog-direct-focus-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[128,40]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Thêm vào giỏ',source_control_css:{width:126,height:38,radius:5,fill:'#FFFDF9',stroke:'#C9A75B',stroke_width:2}};
 }finally{await ctx.close()}
}
const focusBadge=async p=>{const badge=p.locator('header a.cart .badge');return await badge.count()===0?null:await badge.innerText()};
async function assertDirectFocusAuthority(p,card,direct,before){
 assert.equal(p.url(),before.route);assert.equal(await card.count(),1);
 assert.equal(await direct.count(),1);assert.equal(await direct.evaluate(e=>e.tagName==='BUTTON'&&e.classList.contains('direct')&&!e.disabled&&e.getAttribute('aria-busy')==='false'),true);
 assert.equal(await direct.innerText(),'Thêm vào giỏ');assert.equal(await direct.locator(':scope > span').count(),1);
 assert.equal(await direct.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await card.locator('.tile-notice').count(),0);
 assert.equal(await card.getByRole('link',{name:'Xem giỏ hàng',exact:true}).count(),0);
 assert.deepEqual(await stored(p),before.cart);assert.equal(await focusBadge(p),before.badge);
}
// Decode only this small, genuine native PNG in memory. Chromium emits
// noninterlaced 8-bit RGB/RGBA; preserve every native pixel, no resampling.
function nativeOpaquePixelReader(filename,expected){
 const png=fs.readFileSync(filename);assert.ok(png.length<=65536&&png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])));
 let pos=8,width,height,bpp,idat=[],ended=false;
 while(pos+12<=png.length){
  const length=png.readUInt32BE(pos),kind=png.subarray(pos+4,pos+8).toString('ascii'),end=pos+12+length;
  assert.ok(end<=png.length,'Invalid native PNG chunk bounds');
  const d=png.subarray(pos+8,pos+8+length);
  if(kind==='IHDR'){
   assert.equal(pos,8);assert.equal(length,13);
   width=d.readUInt32BE(0);height=d.readUInt32BE(4);
   assert.deepEqual([width,height],expected);assert.ok(width>0&&height>0&&width*height<=65536);
   assert.equal(d[8],8);assert.ok(d[9]===2||d[9]===6,'Unexpected native PNG color type');
   bpp=d[9]===2?3:4;assert.deepEqual([...d.subarray(10,13)],[0,0,0]);
  }else if(kind==='IDAT')idat.push(d);
  else if(kind==='IEND'){assert.equal(length,0);ended=true;pos=end;break;}
  pos=end;
 }
 assert.ok(ended&&pos===png.length&&idat.length&&bpp);
 const stride=width*bpp,rawLength=(stride+1)*height;
 const raw=require('node:zlib').inflateSync(Buffer.concat(idat),{maxOutputLength:rawLength});assert.equal(raw.length,rawLength);
 const pixels=Buffer.alloc(stride*height);
 const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c;};
 for(let row=0;row<height;row++){
  const input=row*(stride+1),output=row*stride,filter=raw[input];assert.ok(filter<=4);
  for(let i=0;i<stride;i++){
   const l=i>=bpp?pixels[output+i-bpp]:0,u=row?pixels[output+i-stride]:0,ul=row&&i>=bpp?pixels[output+i-stride-bpp]:0;
   const add=filter===0?0:filter===1?l:filter===2?u:filter===3?Math.floor((l+u)/2):paeth(l,u,ul);
   pixels[output+i]=(raw[input+1+i]+add)&255;
  }
 }
 return (x,y)=>{
  assert.ok(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&y>=0&&x<width&&y<height);
  const i=y*stride+x*bpp;if(bpp===4)assert.equal(pixels[i+3],255,'Native focus outline pixel is not opaque');
  return [...pixels.subarray(i,i+3)];
 };
}
const directFocusGeo=loc=>loc.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{bg:s.backgroundColor,fg:s.color,border:s.borderColor,borderWidth:s.borderWidth,radius:s.borderRadius,font:s.fontSize,outline:s.outlineStyle,outlineWidth:s.outlineWidth,outlineOffset:s.outlineOffset,outlineColor:s.outlineColor},focused:e===document.activeElement,focusVisible:e.matches(':focus-visible'),hover:e.matches(':hover')}});
async function directFocusCapture(p,card,direct,source,width,height,before){
 await p.setViewportSize({width,height});assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 await assertDirectFocusAuthority(p,card,direct,before);
 // Actual keyboard traversal from the immediately preceding visible product title,
 // not a fake class or CSS mutation. Capture both button and actual outline.
 const title=card.locator('.copy h3 a');assert.equal(await title.count(),1);assert.equal(await title.innerText(),'Ghế băng Mộc');
 await title.focus();assert.equal(await title.evaluate(e=>e===document.activeElement),true);await p.keyboard.press('Tab');
 assert.equal(await direct.evaluate(e=>e===document.activeElement&&e.matches(':focus-visible')),true);
 await p.evaluate(()=>document.fonts.ready);await direct.scrollIntoViewIfNeeded();
 const geo=await directFocusGeo(direct),r=geo.box;
 assert.ok(geo.focused&&geo.focusVisible&&!geo.hover);
 assert.deepEqual(geo.style,{bg:'rgb(255, 253, 249)',fg:'rgb(128, 95, 36)',border:'rgb(128, 95, 36)',borderWidth:'1px',radius:'6px',font:'12px',outline:'solid',outlineWidth:'2px',outlineOffset:'2px',outlineColor:'rgb(128, 95, 36)'});
 assert.equal(r.height,width===390?44:32);assert.ok(r.width>0);
 const outlineExtent=Number.parseFloat(geo.style.outlineWidth)+Number.parseFloat(geo.style.outlineOffset);assert.equal(outlineExtent,4);
 const l=r.x-outlineExtent,t=r.y-outlineExtent,rr=r.x+r.width+outlineExtent,bb=r.y+r.height+outlineExtent;
 const x=Math.floor(l),y=Math.floor(t),right=Math.ceil(rr),bottom=Math.ceil(bb),clip={x,y,width:right-x,height:bottom-y};
 const padding={left:l-x,top:t-y,right:right-rr,bottom:bottom-bb};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height&&Object.values(padding).every(v=>v>=0&&v<1),clip);
 for(const neighbor of [card.locator('.bottom small'),card.locator('.bottom .contextual-save')]){
  assert.equal(await neighbor.count(),1);const b=await neighbor.boundingBox();assert.ok(b);
  assert.ok(right<=b.x||x>=b.x+b.width||bottom<=b.y||y>=b.y+b.height,'Neighboring catalog option or Save overlaps native focus crop');
 }
 // The ring itself is CSS hit-test transparent. Check CTA interior and the
 // ring exterior are unobstructed and remain inside the same public card.
 assert.equal(await direct.evaluate(e=>{const b=e.getBoundingClientRect();return [[b.x+b.width/2,b.y+b.height/2],[b.x+3,b.y+3],[b.x+b.width-3,b.y+b.height-3]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}),true);
 // Outside the actual button, a CSS outline is painted but is not a
 // hit-test box. A neutral ancestor surface can legitimately own its pixels
 // (notably the zero-bottom-padding mobile card's surrounding grid).
 const ringSafety=await card.evaluate((e,{x,y,right,bottom})=>{
  const direct=e.querySelector('button.direct');if(!direct)return {missing:true};
  const interactive='a,button,input,textarea,select,[role=button],[role=link],[contenteditable=true],img,.contextual-save,.bottom small';
  const hitPoints=[['left',x+1,(y+bottom)/2],['right',right-1,(y+bottom)/2],['top',(x+right)/2,y+1],['bottom',(x+right)/2,bottom-1]];
  const hits=hitPoints.map(([side,px,py])=>{
   const t=document.elementFromPoint(px,py);
   const blocked=!t||!!t.closest(interactive)&&!direct.contains(t);
   const sameCard=!!t&&e.contains(t);
   const neutralAncestor=!!t&&t!==e&&t.contains(e)&&['DIV','ARTICLE','SECTION','MAIN','BODY','HTML'].includes(t.tagName)&&!t.closest(interactive);
   return {side,px,py,kind:blocked?'blocked':sameCard?'same-card':neutralAncestor?'neutral-ancestor':'unrelated',ok:!blocked&&(sameCard||neutralAncestor)};
  });
  const clipping=[],clips=v=>['hidden','clip','auto','scroll','overlay'].includes(v);
  for(let a=direct.parentElement;a;a=a.parentElement){
   const s=getComputedStyle(a),clipX=clips(s.overflowX),clipY=clips(s.overflowY);if(!clipX&&!clipY)continue;
   const rec=a.getBoundingClientRect(),root=a===document.scrollingElement||a===document.documentElement;
   const left=root?0:rec.left+a.clientLeft,top=root?0:rec.top+a.clientTop;
   const r=root?innerWidth:left+a.clientWidth,b=root?innerHeight:top+a.clientHeight;
   const okX=!clipX||x>=left&&right<=r,okY=!clipY||y>=top&&bottom<=b;
   if(!okX||!okY)clipping.push({clipX,clipY,okX,okY,left,top,right:r,bottom:b});
  }
  const intersects=b=>b.width>0&&b.height>0&&x<b.right&&right>b.left&&y<b.bottom&&bottom>b.top;
  let otherInteractive=0,otherCards=0;
  for(const t of document.querySelectorAll(interactive)){
   if(direct.contains(t)||t.contains(direct))continue;
   const s=getComputedStyle(t);if(s.display==='none'||s.visibility==='hidden')continue;
   if(intersects(t.getBoundingClientRect()))otherInteractive++;
  }
  for(const t of document.querySelectorAll('.catalog-card'))if(t!==e&&intersects(t.getBoundingClientRect()))otherCards++;
  return {missing:false,hits,clipping,otherInteractive,otherCards};
 },{x,y,right,bottom});
 assert.ok(!ringSafety.missing&&ringSafety.hits.every(hit=>hit.ok)&&ringSafety.clipping.length===0&&ringSafety.otherInteractive===0&&ringSafety.otherCards===0,'Native focus outline is obstructed: '+JSON.stringify({viewport:[width,height],clip,...ringSafety}));
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='catalog-direct-focus-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 // Test the *painted* ring, not merely computed CSS or the transparent
 // hit-test region. Each sample is centered strictly within a 2px side.
 const pixel=nativeOpaquePixelReader(file,actual.dimensions);
 const expectedRGB=geo.style.outlineColor.match(/\d+/g).map(Number);assert.deepEqual(expectedRGB,[128,95,36]);
 const sidePixels=[['left',r.x-3,r.y+r.height/2],['right',r.x+r.width+3,r.y+r.height/2],['top',r.x+r.width/2,r.y-3],['bottom',r.x+r.width/2,r.y+r.height+3]].map(([side,px,py])=>{
  const sampleX=Math.floor(px-x),sampleY=Math.floor(py-y),rgb=pixel(sampleX,sampleY);
  assert.deepEqual(rgb,expectedRGB,'Native painted focus ring missing at '+side+' '+JSON.stringify({viewport:[width,height],clip,sampleX,sampleY}));
  return {side,x:sampleX,y:sampleY,rgb};
 });
 assert.deepEqual(await directFocusGeo(direct),geo);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 await assertDirectFocusAuthority(p,card,direct,before);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/catalog',fixture:'isolated synthetic Mộc card single sale-ready natural variant, actual quantity1 eligibility200, guest empty cart',state:'actual enabled direct Add button genuine keyboard focus-visible, no pointer hover; complete native outline and offset',viewport:[width,height],dpr:1,actual_control:geo,actual_outline_extent:4,actual_painted_ring_pixels:sidePixels,actual_outline_hit_enums:ringSafety.hits.map(({side,kind})=>({side,kind})),actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded direct Add native control and full real focus outline only; adjacent product/options/Save excluded, source integrated gold stroke versus actual separate accent outline/offset and label/geometry residual, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

const DIRECT_PENDING_SOURCE={
 1440:{node:'952:2006',file:'State-Public-catalog-Browse-Product-tile-Pending-Desktop-1440__952-2006.svg',blob:'60b1b7c619e53d5676843438bd6cb00c77251260',size:19197330,canvas:[1440,2360],crop:{x:304,y:1210,width:128,height:40}},
 390:{node:'952:2139',file:'State-Public-catalog-Browse-Product-tile-Pending-Mobile-390__952-2139.svg',blob:'44e7704989ad2ff05d78f9d9b328d98b8510ed4c',size:12845480,canvas:[390,2220],crop:{x:222,y:1022,width:128,height:40}},
};
async function directPendingSourceCapture(browser,width){
 const s=DIRECT_PENDING_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate(e=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox')}));
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' ')});
  const file='catalog-direct-pending-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[128,40]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_label:'Đang xử lý',source_control_scope:'muted text-only pending state on warm white, no outlined button in source'};
 }finally{await ctx.close()}
}
const pendingTileGeo=loc=>loc.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{bg:s.backgroundColor,fg:s.color,border:s.borderColor,borderWidth:s.borderWidth,radius:s.borderRadius,font:s.fontSize,opacity:s.opacity,outline:s.outlineStyle},focusVisible:e.matches(':focus-visible')}});
async function assertDirectPending(p,card,pending,before){
 assert.equal(p.url(),before.route);assert.equal(await card.count(),1);assert.equal(await pending.count(),1);
 assert.equal(await pending.evaluate(e=>e.tagName==='BUTTON'&&e.classList.contains('direct')&&e.disabled===true&&e.getAttribute('aria-busy')==='true'),true);
 assert.ok(await pending.isDisabled());assert.equal(await pending.innerText(),'Đang thêm…');
 assert.equal(await pending.locator(':scope > span').count(),1);assert.equal(await pending.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await card.locator('.tile-notice').count(),0);assert.equal(await card.getByRole('link',{name:'Xem giỏ hàng',exact:true}).count(),0);
 assert.deepEqual(await stored(p),before.cart);assert.equal(await focusBadge(p),before.badge);
}
async function directPendingCapture(p,card,pending,source,width,height,before){
 await p.setViewportSize({width,height});assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 await assertDirectPending(p,card,pending,before);await p.evaluate(()=>document.fonts.ready);await pending.scrollIntoViewIfNeeded();
 const geo=await pendingTileGeo(pending),r=geo.box;
 assert.equal(r.height,width===390?44:32);assert.ok(r.width>0&&!geo.focusVisible);
 assert.deepEqual(geo.style,{bg:'rgb(255, 253, 249)',fg:'rgb(128, 95, 36)',border:'rgb(128, 95, 36)',borderWidth:'1px',radius:'6px',font:'12px',opacity:'0.65',outline:'none'});
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height),clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height&&Object.values(padding).every(v=>v>=0&&v<1),clip);
 for(const neighbor of [card.locator('.bottom small'),card.locator('.bottom .contextual-save')]){
  assert.equal(await neighbor.count(),1);const b=await neighbor.boundingBox();assert.ok(b);
  assert.ok(right<=b.x||x>=b.x+b.width||bottom<=b.y||y>=b.y+b.height,'Neighboring catalog option or Save overlaps pending crop');
 }
 const hits=await pending.evaluate(e=>{const b=e.getBoundingClientRect();return [[b.x+b.width/2,b.y+b.height/2],[b.x+3,b.y+3],[b.x+b.width-3,b.y+3],[b.x+3,b.y+b.height-3],[b.x+b.width-3,b.y+b.height-3]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))});
 assert.equal(hits,true,'Native disabled pending CTA is obstructed');
 // A genuine trusted mouse hit on the disabled native button, while the real
 // resolver request is still held by the existing route, must not add again.
 await p.mouse.click(r.x+r.width/2,r.y+r.height/2);await assertDirectPending(p,card,pending,before);
 assert.deepEqual(await pendingTileGeo(pending),geo);
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='catalog-direct-pending-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await pendingTileGeo(pending),geo);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 await assertDirectPending(p,card,pending,before);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/catalog',fixture:'isolated synthetic Mộc card single sale-ready natural variant, existing first direct resolve aborted then same real second resolver held before forwarding, guest cart empty',state:'actual disabled direct Add pending aria-busy true, genuine held resolver, visible neutral CTA',viewport:[width,height],dpr:1,actual_control:geo,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'bounded actual native disabled pending CTA only; source muted text-only Đang xử lý versus actual outlined disabled Đang thêm…, truthful semantic pending/geometry residual; adjacent product/options/Save excluded, no whole-frame or pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

const DIRECT_ERROR_SOURCE={
 1440:{node:'952:2209',file:'State-Public-catalog-Browse-Product-tile-Error-Desktop-1440__952-2209.svg',blob:'e11865c7b65de0fe2c7fb2e9302bd8e05398e8d9',size:19215197,canvas:[1440,2360],crop:{x:312,y:1256,width:244,height:24}},
 390:{node:'952:2342',file:'State-Public-catalog-Browse-Product-tile-Error-Mobile-390__952-2342.svg',blob:'5c7df39343c44a02e28e398e67ec0f801b6c3a2a',size:12863174,canvas:[390,2220],crop:{x:40,y:1048,width:310,height:24}},
};
async function directErrorSourceCapture(browser,width){
 const s=DIRECT_ERROR_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate(e=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox')}));
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' ')});
  const file='catalog-direct-error-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[s.crop.width,s.crop.height]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_helper:'Không thể thêm vào giỏ. Thử lại.',source_foreground:'#A63D32'};
 }finally{await ctx.close()}
}
const directErrorGeo=loc=>loc.evaluate(e=>{
 const r=e.getBoundingClientRect(),s=getComputedStyle(e);
 // Measure contrast against the actual nearest opaque rendered ancestor, not a
 // guessed design swatch. Reject translucent/blended backgrounds and effects.
 const rgba=value=>{const m=value.match(/^rgba?\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)(?:\s*,\s*(\d+(?:\.\d+)?))?\s*\)$/);if(!m)return null;const v=[Number(m[1]),Number(m[2]),Number(m[3]),m[4]===undefined?1:Number(m[4])];return v.slice(0,3).every(n=>n>=0&&n<=255)&&v[3]>=0&&v[3]<=1?v:null};
 const fg=rgba(s.color);let bg=null,safe=!!fg&&fg[3]===1;
 for(let k=e;k;k=k.parentElement){const c=getComputedStyle(k);
  if(c.opacity!=='1'||c.mixBlendMode!=='normal'||c.filter!=='none'||c.backdropFilter!=='none')safe=false;
  if(!bg){const color=rgba(c.backgroundColor);if(c.backgroundImage!=='none'||!color||color[3]!==0&&color[3]!==1)safe=false;
   if(color?.[3]===1)bg=color;}
 }
 const luminance=v=>v.slice(0,3).map(n=>n/255).map(n=>n<=0.04045?n/12.92:((n+0.055)/1.055)**2.4).reduce((sum,n,i)=>sum+n*[0.2126,0.7152,0.0722][i],0);
 let contrast=null;if(safe&&fg&&bg){const f=luminance(fg),b=luminance(bg);contrast=(Math.max(f,b)+0.05)/(Math.min(f,b)+0.05);}
 return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{color:s.color,font:s.fontSize,line:s.lineHeight,marginTop:s.marginTop},focused:e===document.activeElement,focusVisible:e.matches(':focus-visible'),effectiveBackground:bg?bg.slice(0,3):null,contrast,safeOpaqueBackground:safe&&!!bg};
});
async function assertDirectError(p,card,direct,notice,before){
 assert.equal(p.url(),before.route);assert.equal(await card.count(),1);assert.equal(await notice.count(),1);assert.ok(await notice.isVisible());
 assert.equal(await notice.evaluate(e=>e.tagName==='DIV'&&e.classList.contains('tile-notice')&&e.getAttribute('role')==='status'&&e.children.length===0&&e.tabIndex===-1),true);
 assert.equal((await notice.innerText()).trim(),errorMessage);
 assert.equal(await notice.evaluate(e=>e.classList.contains('failed')),true);assert.equal(await notice.evaluate(e=>getComputedStyle(e).color),'rgb(166, 61, 50)');
 assert.equal(await notice.locator('a,button,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await card.getByRole('link',{name:'Xem giỏ hàng',exact:true}).count(),0);
 assert.equal(await direct.count(),1);assert.ok(await direct.isEnabled());assert.equal(await direct.getAttribute('aria-busy'),'false');assert.equal(await direct.innerText(),'Thêm vào giỏ');
 assert.deepEqual(await stored(p),before.cart);assert.equal(await focusBadge(p),before.badge);
}
async function directErrorCapture(p,card,direct,notice,source,width,height,before){
 await p.setViewportSize({width,height});assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 await assertDirectError(p,card,direct,notice,before);await p.evaluate(()=>document.fonts.ready);await notice.scrollIntoViewIfNeeded();
 const geo=await directErrorGeo(notice),r=geo.box;
 assert.ok(r.width>0&&r.width<=342&&r.height>0&&r.height<=72&&!geo.focused&&!geo.focusVisible);
 assert.equal(geo.style.color,'rgb(166, 61, 50)');assert.equal(geo.style.font,'12px');assert.equal(geo.style.marginTop,'4px');
 assert.equal(geo.safeOpaqueBackground,true);assert.ok(Array.isArray(geo.effectiveBackground)&&geo.effectiveBackground.length===3&&geo.effectiveBackground.every(n=>Number.isInteger(n)&&n>=0&&n<=255));
 assert.ok(Number.isFinite(geo.contrast)&&geo.contrast>=4.5,'Actual error text contrast below 4.5');
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height),clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height&&Object.values(padding).every(v=>v>=0&&v<1),clip);
 // Include the entire actual generic leaf and only its subpixel enclosure;
 // no sibling CTA, Save, option, image, product copy or different card.
 const bounds=await notice.evaluate((e,c)=>{const card=e.closest('.catalog-card'),copy=e.parentElement;
  const b=e.getBoundingClientRect(),intersects=r=>r.width>0&&r.height>0&&c.x<r.right&&c.x+c.width>r.left&&c.y<r.bottom&&c.y+c.height>r.top;
  const otherCard=[...document.querySelectorAll('.catalog-card')].some(k=>k!==card&&intersects(k.getBoundingClientRect()));
  const siblings=[...copy.children,...card.children].filter(k=>k!==e&&!k.contains(e));
  const neighbor=siblings.some(k=>intersects(k.getBoundingClientRect()));
  const hits=[[b.x+b.width/2,b.y+b.height/2],[b.x+1,b.y+1],[b.right-1,b.y+1],[b.x+1,b.bottom-1],[b.right-1,b.bottom-1]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)));
  return {otherCard,neighbor,hits};
 },clip);
 assert.deepEqual(bounds,{otherCard:false,neighbor:false,hits:true},'Native error helper crop overlaps non-target content or is obstructed');
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='catalog-direct-error-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await directErrorGeo(notice),geo);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 await assertDirectError(p,card,direct,notice,before);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/catalog',fixture:'isolated synthetic Mộc listing card single sale-ready natural variant, existing first actual resolver network abort, guest cart empty',state:'actual visible error status leaf after genuine failed first resolver, direct Add enabled and no cart link',viewport:[width,height],dpr:1,actual_helper:geo,actual_helper_text:errorMessage,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'complete generic status leaf only; terminal failed Add uses same red danger semantic emphasis as source with measured readable contrast, source generic add failure versus actual truthful specific network failure and placement/width residual, no product/options/Save/adjacent link or whole-frame/pixel parity',revision:process.env.GITHUB_SHA||'local'};
}

const DIRECT_SUCCESS_SOURCE={
 1440:{node:'952:1600',file:'State-Public-catalog-Browse-Product-tile-Direct-add-Success-Desktop-1440__952-1600.svg',blob:'8c20a9243ac00179a28391bf3482345c078eeb46',size:19323373,canvas:[1440,2360],crop:{x:304,y:1210,width:128,height:40}},
 390:{node:'952:1733',file:'State-Public-catalog-Browse-Product-tile-Direct-add-Success-Mobile-390__952-1733.svg',blob:'3f9d9f00a255842d9a2d788e4bf20290d2883f53',size:12971570,canvas:[390,2220],crop:{x:222,y:1022,width:128,height:40}},
};
async function directSuccessSourceCapture(browser,width){
 const s=DIRECT_SUCCESS_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  const native=await svg.evaluate(e=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox')}));
  assert.deepEqual(native,{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' ')});
  const file='catalog-direct-success-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});
  const png=pngEvidence(file);assert.deepEqual(png.dimensions,[128,40]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_acknowledgement:'Đã thêm vào giỏ',source_foreground:'#2F6B50',source_control_scope:'green text-only success acknowledgement in former CTA slot, not a button'};
 }finally{await ctx.close()}
}
const directSuccessGeo=loc=>loc.evaluate(e=>{const box=k=>{const r=k.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}},style=k=>{const s=getComputedStyle(k);return {color:s.color,font:s.fontSize,line:s.lineHeight,marginTop:s.marginTop}},a=e.querySelector('a');return {box:box(e),linkBox:box(a),style:style(e),linkStyle:style(a),focused:e===document.activeElement,focusVisible:e.matches(':focus-visible'),linkFocusVisible:a.matches(':focus-visible')}});
async function assertDirectSuccess(p,card,direct,notice,link,preview,before){
 assert.equal(p.url(),before.route);assert.equal(await card.count(),1);assert.equal(await notice.count(),1);assert.ok(await notice.isVisible());
 assert.equal(await notice.evaluate(e=>e.tagName==='DIV'&&e.classList.contains('tile-notice')&&e.getAttribute('role')==='status'&&e.children.length===1&&e.children[0].tagName==='A'&&e.tabIndex===-1),true);
 const text=await notice.evaluate(e=>({message:[...e.childNodes].filter(n=>n.nodeType===Node.TEXT_NODE).map(n=>n.textContent).join('').trim(),whole:e.innerText.replace(/\s+/g,' ').trim()}));
 assert.deepEqual(text,{message:'Đã thêm vào giỏ hàng.',whole:'Đã thêm vào giỏ hàng. Xem giỏ hàng'});
 assert.equal(await notice.evaluate(e=>e.classList.contains('failed')),false);assert.equal(await notice.evaluate(e=>getComputedStyle(e).color),'rgb(111, 103, 94)');
 assert.equal(await notice.locator('button,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await link.count(),1);assert.ok(await link.isVisible());assert.equal(await link.innerText(),'Xem giỏ hàng');assert.equal(await link.getAttribute('href'),'#/cart');
 assert.equal(await direct.count(),1);assert.ok(await direct.isEnabled());assert.equal(await direct.getAttribute('aria-busy'),'false');assert.equal(await direct.innerText(),'Thêm vào giỏ');
 assert.equal(await preview.count(),1);assert.ok(await preview.isVisible());assert.equal(await preview.locator('.preview-line').count(),1);
 assert.equal(await preview.locator('.preview-line').getAttribute('data-variant-id'),'natural');
 assert.deepEqual(await stored(p),before.cart);assert.equal(await focusBadge(p),before.badge);
}
async function directSuccessCapture(p,card,direct,notice,link,preview,source,width,height,before){
 await p.setViewportSize({width,height});assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 await assertDirectSuccess(p,card,direct,notice,link,preview,before);await p.evaluate(()=>document.fonts.ready);await notice.scrollIntoViewIfNeeded();
 const geo=await directSuccessGeo(notice),r=geo.box;
 assert.ok(r.width>0&&r.width<=342&&r.height>0&&r.height<=72&&!geo.focused&&!geo.focusVisible&&!geo.linkFocusVisible);
 assert.equal(geo.style.color,'rgb(111, 103, 94)');assert.equal(geo.style.font,'12px');assert.equal(geo.style.marginTop,'4px');assert.equal(geo.linkStyle.color,geo.style.color);
 const lb=geo.linkBox;assert.ok(lb.width>0&&lb.height>0&&lb.x>=r.x&&lb.y>=r.y&&lb.x+lb.width<=r.x+r.width&&lb.y+lb.height<=r.y+r.height);
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height),clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height&&Object.values(padding).every(v=>v>=0&&v<1),clip);
 // Keep the genuine cart preview open. The full real acknowledgement and its
 // link must be geometrically disjoint from any overlay or unrelated content.
 const bounds=await notice.evaluate((e,c)=>{const card=e.closest('.catalog-card'),copy=e.parentElement,a=e.querySelector('a'),b=e.getBoundingClientRect(),l=a.getBoundingClientRect();
  const intersects=r=>r.width>0&&r.height>0&&c.x<r.right&&c.x+c.width>r.left&&c.y<r.bottom&&c.y+c.height>r.top;
  const otherCard=[...document.querySelectorAll('.catalog-card')].some(k=>k!==card&&intersects(k.getBoundingClientRect()));
  const neighbor=[...copy.children,...card.children].filter(k=>k!==e&&!k.contains(e)).some(k=>intersects(k.getBoundingClientRect()));
  const previewOverlap=[...document.querySelectorAll('.preview[role=dialog]')].some(k=>intersects(k.getBoundingClientRect()));
  const hits=[[b.x+b.width/2,b.y+b.height/2],[b.x+1,b.y+1],[b.right-1,b.y+1],[b.x+1,b.bottom-1],[b.right-1,b.bottom-1]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)));
  // Check the real link interior, not a transparent rounded corner or overlay.
  const linkHit=a.contains(document.elementFromPoint(l.x+l.width/2,l.y+l.height/2));
  return {otherCard,neighbor,previewOverlap,hits,linkHit};
 },clip);
 assert.deepEqual(bounds,{otherCard:false,neighbor:false,previewOverlap:false,hits:true,linkHit:true},'Native complete success acknowledgement or link overlaps non-target content or is obstructed');
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='catalog-direct-success-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const actual=pngEvidence(file);assert.deepEqual(actual.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await directSuccessGeo(notice),geo);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);
 await assertDirectSuccess(p,card,direct,notice,link,preview,before);
 return {node:source.node,source_evidence:source,actual_png:actual,route_template:'/catalog',fixture:'isolated synthetic Mộc listing card single sale-ready natural variant, original first actual resolver network abort then same genuine held retry released and one qty1 natural commit',state:'actual complete success status leaf and canonical cart link after successful retry, still-enabled Add and real live preview open without obstruction',viewport:[width,height],dpr:1,actual_acknowledgement:geo,actual_status_text:'Đã thêm vào giỏ hàng.',actual_link_text:'Xem giỏ hàng',actual_preview_open_unobstructed:true,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'complete generic success status leaf plus real Xem giỏ hàng link only; source green text-only former CTA-slot acknowledgement versus actual muted separate status below still-enabled Add; semantic successful feedback only, no product/options/Save/preview/full frame or button parity',revision:process.env.GITHUB_SHA||'local'};
}

(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
try {const sources={390:await sourceCapture(browser,390),1440:await sourceCapture(browser,1440)},nativeEvidence=[],successSources={390:await successSourceCapture(browser,390),1440:await successSourceCapture(browser,1440)},successEvidence=[],focusSources={390:await directFocusSourceCapture(browser,390),1440:await directFocusSourceCapture(browser,1440)},focusEvidence=[],pendingSources={390:await directPendingSourceCapture(browser,390),1440:await directPendingSourceCapture(browser,1440)},pendingEvidence=[],directErrorSources={390:await directErrorSourceCapture(browser,390),1440:await directErrorSourceCapture(browser,1440)},directErrorEvidence=[],directSuccessSources={390:await directSuccessSourceCapture(browser,390),1440:await directSuccessSourceCapture(browser,1440)},directSuccessEvidence=[];const p=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1}),errors=[];p.on('pageerror',e=>errors.push(String(e)));
const focusResolves=[],focusEligibility=[],focusMutations=[];
const observeFocus=request=>{const pathname=new URL(request.url()).pathname;if(pathname==='/api/v1/catalog/products/moc/resolve')focusResolves.push(true);else if(pathname==='/api/v1/cart/eligibility'&&request.method()==='POST'){const q=request.postDataJSON();if(q?.product_id==='moc'&&q?.variant_id==='natural'&&q?.requested_qty===1)focusEligibility.push(true);}else if(!['GET','HEAD','OPTIONS'].includes(request.method())&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))focusMutations.push(true);};
p.on('request',observeFocus);
const initialListing=p.waitForResponse(response=>new URL(response.url()).pathname==='/api/v1/catalog/products'&&response.request().method()==='GET');
const initialEligibility=p.waitForResponse(response=>{const r=response.request();if(new URL(response.url()).pathname!=='/api/v1/cart/eligibility'||r.method()!=='POST')return false;const q=r.postDataJSON();return q?.product_id==='moc'&&q?.variant_id==='natural'&&q?.requested_qty===1;});
await p.goto(base+'/#/catalog');await p.locator('.catalog-card').first().waitFor();
const listingResponse=await initialListing;assert.equal(listingResponse.status(),200);const modelRows=(await listingResponse.json()).items.filter(row=>row.id==='moc');assert.equal(modelRows.length,1);assert.equal(modelRows[0].default_variant_id,'natural');assert.equal(modelRows[0].variant_count,1);
const directEligibility=await initialEligibility;assert.equal(directEligibility.status(),200);assert.deepEqual(directEligibility.request().postDataJSON(),{product_id:'moc',variant_id:'natural',requested_qty:1});assert.deepEqual(await directEligibility.json(),{eligible:true,reason:null});
const a=p.locator('.catalog-card').filter({hasText:'Ghế băng Mộc'});assert.equal(await a.getByText('Mới',{exact:true}).count(),1);const direct=a.getByRole('button',{name:'Thêm vào giỏ'});await direct.focus();await evidence(p,'.catalog-card','tile-direct-focus');
const focusBefore={route:p.url(),cart:await stored(p),badge:await focusBadge(p)};
assert.equal(focusBefore.route,base+'/#/catalog');assert.deepEqual(focusBefore.cart,[]);const initialFocusEligibilityCount=focusEligibility.length;assert.ok(initialFocusEligibilityCount>=1);
try{
 for(const [width,height] of [[1440,2360],[390,2220]]){
  focusEvidence.push(await directFocusCapture(p,a,direct,focusSources[width],width,height,focusBefore));
  assert.deepEqual(focusResolves,[]);assert.equal(focusEligibility.length,initialFocusEligibilityCount);assert.deepEqual(focusMutations,[]);
 }
 await p.setViewportSize({width:390,height:844});assert.deepEqual(p.viewportSize(),{width:390,height:844});await assertDirectFocusAuthority(p,a,direct,focusBefore);
 assert.deepEqual(focusResolves,[]);assert.equal(focusEligibility.length,initialFocusEligibilityCount);assert.deepEqual(focusMutations,[]);
 for(const row of focusEvidence)Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_moc_model_single_natural_default:true,actual_moc_natural_qty1_eligible_200:true,real_title_tab_focus_visible:true,complete_actual_outline_and_offset_unobstructed:true,no_add_resolve_or_engagement_cart_order_mutations:true,actual_cart_unchanged_and_original_viewport_restored:true}});
}finally{p.off('request',observeFocus);}
// Capture the original first genuine network-aborted direct Add before its
// already-existing held retry. Observe exact network authority, no new request.
const errorBefore={route:p.url(),cart:await stored(p),badge:await focusBadge(p)};
assert.deepEqual(errorBefore,focusBefore);
const errorResolves=[],errorEligibilities=[],errorMutations=[];
const observeError=request=>{const pathname=new URL(request.url()).pathname;if(pathname==='/api/v1/catalog/products/moc/resolve')errorResolves.push(request);else if(pathname==='/api/v1/cart/eligibility'&&request.method()==='POST'){const d=request.postDataJSON();if(d?.product_id==='moc'&&d?.variant_id==='natural'&&d?.requested_qty===1)errorEligibilities.push(request);}else if(!['GET','HEAD','OPTIONS'].includes(request.method())&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))errorMutations.push(true);};
p.on('request',observeError);
try{
 const detailResponsePromise=p.waitForResponse(res=>new URL(res.url()).pathname==='/api/v1/catalog/products/moc'&&res.request().method()==='GET');
 const failedRequestPromise=p.waitForEvent('requestfailed',{predicate:req=>new URL(req.url()).pathname==='/api/v1/catalog/products/moc/resolve'&&req.method()==='POST'});
 let abortedRequest;
 await p.route('**/catalog/products/moc/resolve',r=>{abortedRequest=r.request();return r.abort()},{times:1});await direct.click();await a.locator('.tile-notice').waitFor();assert.equal(await a.getByRole('link',{name:'Xem giỏ hàng'}).count(),0);await evidence(p,'.catalog-card','tile-direct-error');
 const detailResponse=await detailResponsePromise;assert.equal(detailResponse.status(),200);
 const detail=await detailResponse.json();assert.equal(detail.model.id,'moc');assert.equal(detail.model.default_variant_id,'natural');assert.equal(detail.model.variant_count,1);assert.equal(detail.variants.length,1);
 const selected=detail.variants[0];assert.equal(selected.id,'natural');assert.ok(selected.sku);
 const dimensions=selected.typed_selection??Object.fromEntries(Object.entries({finish:selected.finish,size:selected.size,pack:selected.pack}).filter(([,value])=>value));
 const failed=await failedRequestPromise;assert.equal(failed,abortedRequest);assert.equal(failed.method(),'POST');assert.equal(failed.url(),base+'/api/v1/catalog/products/moc/resolve');assert.deepEqual(failed.postDataJSON(),{dimensions});
 assert.equal(failed.failure()?.errorText,'net::ERR_FAILED');
 const notice=a.locator('.tile-notice[role=status]');
 for(const [width,height] of [[1440,2360],[390,2220]]){
  directErrorEvidence.push(await directErrorCapture(p,a,direct,notice,directErrorSources[width],width,height,errorBefore));
  assert.equal(errorResolves.length,1);assert.equal(errorResolves[0],failed);assert.equal(errorEligibilities.length,0);assert.deepEqual(errorMutations,[]);
 }
 await p.setViewportSize({width:390,height:844});assert.deepEqual(p.viewportSize(),{width:390,height:844});
 await assertDirectError(p,a,direct,notice,errorBefore);
 assert.equal(errorResolves.length,1);assert.equal(errorResolves[0],failed);assert.equal(errorEligibilities.length,0);assert.deepEqual(errorMutations,[]);
 for(const row of directErrorEvidence)Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_current_moc_single_natural_detail:true,actual_exact_resolver_post_and_network_abort:true,actual_specific_status_no_cart_link_and_retry_enabled:true,actual_terminal_failure_danger_contrast_at_least_4_5:true,actual_cart_unchanged_no_extra_resolve_eligibility_or_mutation:true,native_original_viewport_restored_before_existing_retry:true}});
}finally{p.off('request',observeError);}

const tileBefore={route:p.url(),cart:await stored(p),badge:await focusBadge(p)};assert.equal(tileBefore.route,base+'/#/catalog');assert.deepEqual(tileBefore.cart,[]);
const tileResolverPath='/api/v1/catalog/products/moc/resolve',tileDetailPath='/api/v1/catalog/products/moc',tileEligibilityPath='/api/v1/cart/eligibility';
const tileResolves=[],tileEligibilities=[],tileMutations=[];
const observeTile=request=>{const pathname=new URL(request.url()).pathname;if(pathname===tileResolverPath)tileResolves.push(request);else if(pathname===tileEligibilityPath&&request.method()==='POST'){const payload=request.postDataJSON();if(payload?.product_id==='moc'&&payload?.variant_id==='natural'&&payload?.requested_qty===1)tileEligibilities.push(request);}else if(!['GET','HEAD','OPTIONS'].includes(request.method())&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))tileMutations.push(true);};
p.on('request',observeTile);
const g=gate(),held=gate();let heldRequest;
try{
 const realDetail=p.waitForResponse(response=>new URL(response.url()).pathname===tileDetailPath&&response.request().method()==='GET');
 const realResolve=p.waitForResponse(response=>new URL(response.url()).pathname===tileResolverPath&&response.request().method()==='POST');
 const realEligibility=p.waitForResponse(response=>{const req=response.request();if(new URL(response.url()).pathname!==tileEligibilityPath||req.method()!=='POST')return false;const d=req.postDataJSON();return d?.product_id==='moc'&&d?.variant_id==='natural'&&d?.requested_qty===1;});
 await p.route('**/catalog/products/moc/resolve',async r=>{heldRequest=r.request();held.ok();await g.wait;await r.continue()},{times:1});await direct.click();
 try{
  const detailResponse=await realDetail;assert.equal(detailResponse.status(),200);
  const detail=await detailResponse.json();assert.equal(detail.model.id,'moc');assert.equal(detail.model.default_variant_id,'natural');assert.equal(detail.model.variant_count,1);assert.equal(detail.variants.length,1);
  const selected=detail.variants[0];assert.equal(selected.id,'natural');assert.ok(selected.sku);
  const dimensions=selected.typed_selection??Object.fromEntries(Object.entries({finish:selected.finish,size:selected.size,pack:selected.pack}).filter(([,value])=>value));
  // Bound the test's wait for a real intercepted request; no request delay/retry
  // beyond the pre-existing hold, and the application's own timeout is unchanged.
  let holdTimer;try{await Promise.race([held.wait,new Promise((_,reject)=>{holdTimer=setTimeout(()=>reject(Error('Actual direct retry resolver not held')),5000)})]);}finally{clearTimeout(holdTimer);}
  assert.ok(heldRequest);assert.equal(heldRequest.method(),'POST');assert.equal(heldRequest.url(),base+tileResolverPath);assert.deepEqual(heldRequest.postDataJSON(),{dimensions});
  assert.equal(tileResolves.length,1);assert.equal(tileResolves[0],heldRequest);assert.equal(tileEligibilities.length,0);assert.deepEqual(tileMutations,[]);
  await a.getByRole('button',{name:'Đang thêm…'}).waitFor();assert.ok(await a.getByRole('button',{name:'Đang thêm…'}).isDisabled());await evidence(p,'.catalog-card','tile-direct-pending');
  const pending=a.getByRole('button',{name:'Đang thêm…',exact:true});
  for(const [width,height] of [[1440,2360],[390,2220]]){
   pendingEvidence.push(await directPendingCapture(p,a,pending,pendingSources[width],width,height,tileBefore));
   assert.equal(tileResolves.length,1);assert.equal(tileResolves[0],heldRequest);assert.equal(tileEligibilities.length,0);assert.deepEqual(tileMutations,[]);assert.deepEqual(await stored(p),tileBefore.cart);
  }
  await p.setViewportSize({width:390,height:844});assert.deepEqual(p.viewportSize(),{width:390,height:844});await assertDirectPending(p,a,pending,tileBefore);
  assert.equal(tileResolves.length,1);assert.equal(tileEligibilities.length,0);assert.deepEqual(tileMutations,[]);
 }finally{g.ok();}
 const liveResolve=await realResolve;assert.equal(liveResolve.status(),200);assert.equal(liveResolve.request(),heldRequest);assert.equal((await liveResolve.json()).variant.id,'natural');
 const liveEligibility=await realEligibility;assert.equal(liveEligibility.status(),200);assert.deepEqual(liveEligibility.request().postDataJSON(),{product_id:'moc',variant_id:'natural',requested_qty:1});assert.deepEqual(await liveEligibility.json(),{eligible:true,reason:null});
 await a.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
 const tileCart=await stored(p);assert.equal(tileCart.length,1);assert.equal(tileCart[0].id,'moc');assert.equal(tileCart[0].variantId,'natural');assert.equal(tileCart[0].quantity,1);assert.equal(await focusBadge(p),'1');
 assert.equal(tileResolves.length,1);assert.equal(tileEligibilities.length,1);assert.deepEqual(tileMutations,[]);
 for(const row of pendingEvidence)Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_current_moc_single_natural_detail:true,actual_exact_held_resolver_post:true,disabled_aria_busy_trusted_hit_no_duplicate:true,actual_cart_unchanged_during_native_capture:true,no_extra_resolve_eligibility_or_mutation_during_hold:true,original_viewport_restored_finally_released:true,actual_one_successful_moc_natural_qty1_commit:true}});
 // Existing real successful retry: the committed selection and the complete
 // status/link stay authoritative while both native screenshots are captured.
 const successBefore={route:p.url(),cart:tileCart,badge:await focusBadge(p)};
 assert.equal(successBefore.route,tileBefore.route);assert.equal(successBefore.badge,'1');
 const successNotice=a.locator('.tile-notice[role=status]'),successLink=successNotice.getByRole('link',{name:'Xem giỏ hàng',exact:true}),successPreview=p.locator('.preview[role=dialog]');
 await successPreview.waitFor();
 for(const [width,height] of [[1440,2360],[390,2220]]){
  directSuccessEvidence.push(await directSuccessCapture(p,a,direct,successNotice,successLink,successPreview,directSuccessSources[width],width,height,successBefore));
  assert.equal(tileResolves.length,1);assert.equal(tileResolves[0],heldRequest);assert.equal(tileEligibilities.length,1);assert.deepEqual(tileMutations,[]);
 }
 await p.setViewportSize({width:390,height:844});assert.deepEqual(p.viewportSize(),{width:390,height:844});
 await assertDirectSuccess(p,a,direct,successNotice,successLink,successPreview,successBefore);
 assert.equal(tileResolves.length,1);assert.equal(tileResolves[0],heldRequest);assert.equal(tileEligibilities.length,1);assert.deepEqual(tileMutations,[]);
 for(const row of directSuccessEvidence)Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_one_resolved_eligible_qty1_commit:true,actual_full_success_status_and_canonical_cart_link:true,actual_live_preview_open_unobstructed:true,actual_cart_same_and_no_extra_resolve_or_mutation:true,original_viewport_and_route_restored_before_existing_navigation:true}});

}finally{g.ok();p.off('request',observeTile);}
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
 // Both native success pairs use this same confirmed successful retry and
 // maintain the real cart preview state. Any obstruction is a failed evidence gate.
 const success=p.getByRole('button',{name:'Đã thêm vào giỏ',exact:true}),successNotice=p.locator('.notice:not(.error):not(.pending)'),preview=p.getByRole('dialog',{name:'Giỏ hàng',exact:true});
 await preview.waitFor();const selectionLabel=await p.locator('.summary .selection-copy strong').innerText();assert.equal(selectionLabel,'Gỗ tự nhiên');
 const selectedVariant=(await real.json()).variant;assert.equal(selectedVariant.id,'natural');
 const actualUnit=selectedVariant.pack_details?.selling_unit||'sản phẩm';
 assert.ok(['sản phẩm','chiếc','bộ'].includes(actualUnit),'Unexpected synthetic public selling unit');
 const expectedHelper='Đã thêm vào giỏ hàng. Đã thêm 2 '+actualUnit+' · '+selectionLabel;
 await assertSuccessful(p,success,successNotice,preview,before,cart,expectedHelper);
 const eligibilityCount=eligibility.length;
 for(const [width,height] of [[1440,1800],[390,2600]]){
  successEvidence.push(await successCapture(p,success,successNotice,preview,successSources[width],width,height,before,cart,expectedHelper));
  assert.equal(resolves.length,2);assert.equal(eligibility.length,eligibilityCount);assert.deepEqual(mutations,[]);assert.deepEqual(await stored(p),cart);
 }
 await p.setViewportSize({width:390,height:844});assert.deepEqual(p.viewportSize(),{width:390,height:844});
 await assertSuccessful(p,success,successNotice,preview,before,cart,expectedHelper);assert.equal(resolves.length,2);assert.equal(eligibility.length,eligibilityCount);assert.deepEqual(mutations,[]);
 for(const row of successEvidence)Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_single_successful_retry_200:true,actual_quantity2_natural_cart_commit_once:true,prior_cart_line_unchanged:true,preview_open_unobstructed_neutral_capture:true,actual_no_extra_resolve_eligibility_or_mutations:true,original_viewport_restored:true}});
 for(const row of nativeEvidence)Object.assign(row,{actual_one_failed_resolve:true,actual_no_duplicate_or_mutation_during_capture:true,actual_retry_selection_quantity_and_prior_cart_preserved:true,actual_original_viewport_restored:true,actual_one_successful_retry_resolve_200:true,actual_eligibility_qty2_200:true,actual_one_natural_qty2_cart_commit:true});
}finally{p.off('request',observe);}
await p.goto(base+'/#/search?q=cella');await p.locator('.catalog-card').first().waitFor();assert.equal(await p.locator('.catalog-card').count(),1);await p.goto(base+'/#/catalog?category=sofa');await p.getByRole('heading',{level:1,name:'Ghế sofa'}).waitFor();
await p.getByRole('heading',{name:'Chưa có sản phẩm phù hợp'}).waitFor();assert.deepEqual(errors,[]);
assert.equal(nativeEvidence.length,2);fs.writeFileSync('pdp-add-error-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');
assert.equal(successEvidence.length,2);fs.writeFileSync('pdp-add-success-native-evidence.json',JSON.stringify(successEvidence,null,2)+'\n');
assert.equal(focusEvidence.length,2);fs.writeFileSync('catalog-direct-focus-native-evidence.json',JSON.stringify(focusEvidence,null,2)+'\n');
assert.equal(pendingEvidence.length,2);fs.writeFileSync('catalog-direct-pending-native-evidence.json',JSON.stringify(pendingEvidence,null,2)+'\n');
assert.equal(directErrorEvidence.length,2);fs.writeFileSync('catalog-direct-error-native-evidence.json',JSON.stringify(directErrorEvidence,null,2)+'\n');
assert.equal(directSuccessEvidence.length,2);fs.writeFileSync('catalog-direct-success-native-evidence.json',JSON.stringify(directSuccessEvidence,null,2)+'\n');
console.log('PASS live browser: real automatic projection; single-SKU direct add; real no-stock disabled; delivery/pickup lookup; semantic selection+quantity; saved cart; live search.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
