// R30 real read-only native/short viewport Browse regression. Uses the existing
// public fixture; no created catalog/direct-add items or Cart/Order mutations.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const baseline=process.env.GRIP_BROWSE_BASELINE==='1';
const sameColumns=(a,b)=>{assert.equal(a.length,b.length);a.forEach((n,i)=>assert.ok(Math.abs(n-b[i])<1,{a,b}));};
const geom=async p=>p.evaluate(()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y+scrollY,w:r.width,h:r.height}};const grid=document.querySelector('.catalog-results .grid');return {scroll:document.documentElement.scrollWidth,grid:rect(grid),columns:getComputedStyle(grid).gridTemplateColumns.split(' ').map(parseFloat),cards:[...grid.querySelectorAll('article.catalog-card')].map(c=>({name:c.querySelector('h3').innerText,box:rect(c),photo:rect(c.querySelector('.photo img')||c.querySelector('.no-photo')),heading:rect(c.querySelector('h3'))}))}});
const count=async(p,n)=>{await p.locator('.toolbar p').filter({hasText:new RegExp('^'+n+' sản phẩm$')}).waitFor();await p.waitForFunction(n=>document.querySelectorAll('.catalog-results .catalog-card').length===n,n)};
async function snapshot(p,name,g){console.log(name,JSON.stringify(g));if(process.env.GRIP_EVIDENCE_DIR)await p.screenshot({path:process.env.GRIP_EVIDENCE_DIR+'/'+(baseline?'baseline':'after')+'-'+name+'.png',fullPage:true})}

const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{pathToFileURL}=require('node:url');
const repo=path.resolve(__dirname,'../..'),sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const REQUIRES_SOURCE={
 1440:{node:'952:1803',file:'State-Public-catalog-Browse-Product-tile-Requires-options-Desktop-1440__952-1803.svg',blob:'53880c1cede37c1a23844e8c872653fc51cb368e',size:19193458,canvas:[1440,2360],crop:{x:304,y:1210,width:128,height:40}},
 390:{node:'952:1936',file:'State-Public-catalog-Browse-Product-tile-Requires-options-Mobile-390__952-1936.svg',blob:'a9d91f798e85bedd220a8e518f48514a89e83f09',size:12841622,canvas:[390,2220],crop:{x:222,y:1022,width:128,height:40}},
};
function requirePng(file){
 const b=fs.readFileSync(file);assert.ok(b.length>0&&b.length<=65536&&b.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&b.subarray(12,16).toString()==='IHDR');
 return {file,sha256:sha256(b),dimensions:[b.readUInt32BE(16),b.readUInt32BE(20)],bytes:b.length};
}
async function requireSourceCapture(browser,width){
 const s=REQUIRES_SOURCE[width],filename=path.join(repo,'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant',s.file),data=fs.readFileSync(filename);
 assert.equal(data.length,s.size);assert.equal(crypto.createHash('sha1').update(Buffer.from('blob '+data.length+'\0')).update(data).digest('hex'),s.blob);
 const ctx=await browser.newContext({viewport:{width:s.canvas[0],height:s.canvas[1]},deviceScaleFactor:1,offline:true});
 try{
  const p=await ctx.newPage();await p.goto(pathToFileURL(filename).href,{timeout:60000});const svg=p.locator('svg');
  assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:s.canvas[0],height:s.canvas[1]});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
  assert.deepEqual(await svg.evaluate(e=>({canvas:[Number(e.getAttribute('width')),Number(e.getAttribute('height'))],viewBox:e.getAttribute('viewBox')})),{canvas:s.canvas,viewBox:'0 0 '+s.canvas.join(' ')});
  const file='catalog-requires-options-'+width+'-source.png';await p.screenshot({path:file,clip:s.crop,animations:'disabled',omitBackground:true});const png=requirePng(file);
  assert.deepEqual(png.dimensions,[128,40]);
  return {node:s.node,source_file:s.file,source_blob:s.blob,source_svg_sha256:sha256(data),source_canvas:s.canvas,source_crop:s.crop,source_png:png,source_action:'Chọn tùy chọn',source_foreground:'#805F24',source_control_scope:'gold text-only requires-options action in tile CTA slot, no button rectangle'};
 }finally{await ctx.close()}
}
const cartSnapshot=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
function observeRequiredOptions(p){
 const watch={resolves:[],eligibility:[],mutations:[],errors:[]};
 watch.onRequest=req=>{const pathname=new URL(req.url()).pathname,method=req.method();
  if(pathname==='/api/v1/catalog/products/moc/resolve'&&method==='POST')watch.resolves.push(true);
  else if(pathname==='/api/v1/cart/eligibility'&&method==='POST'){if(req.postDataJSON()?.product_id==='moc')watch.eligibility.push(true);}
  else if(!['GET','HEAD','OPTIONS'].includes(method)&&['/cart','/orders','/engagement/lists'].some(seg=>pathname.includes(seg)))watch.mutations.push(true);
 };
 watch.onError=()=>watch.errors.push(true);p.on('request',watch.onRequest);p.on('pageerror',watch.onError);
 watch.listing=p.waitForResponse(res=>new URL(res.url()).pathname==='/api/v1/catalog/products'&&res.request().method()==='GET');
 return watch;
}
async function requireListingAuthority(watch){
 const res=await watch.listing;assert.equal(res.status(),200);const payload=await res.json();assert.ok(Array.isArray(payload.items));
 const models=payload.items.filter(row=>row.id==='moc');assert.equal(models.length,1);const row=models[0];
 assert.equal(row.slug,'moc');assert.equal(row.default_variant_id,'natural');assert.ok(Number.isInteger(row.variant_count)&&row.variant_count>1);
 watch.authority={model:'moc',slug:row.slug,defaultVariant:row.default_variant_id,variantCount:row.variant_count};
}
const requireGeo=loc=>loc.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {box:{x:r.x,y:r.y,width:r.width,height:r.height},style:{color:s.color,bg:s.backgroundColor,border:s.borderColor,borderWidth:s.borderWidth,radius:s.borderRadius,font:s.fontSize,line:s.lineHeight,padding:[s.paddingTop,s.paddingRight,s.paddingBottom,s.paddingLeft],decoration:s.textDecorationLine},focused:e===document.activeElement,focusVisible:e.matches(':focus-visible'),hover:e.matches(':hover')}});
async function assertRequiredListing(p,card,link,watch){
 assert.equal(p.url(),base+'/#/catalog');assert.equal(await card.count(),1);
 assert.equal(await card.getByRole('button',{name:'Thêm vào giỏ',exact:true}).count(),0);assert.equal(await card.locator('.bottom button.direct').count(),0);
 assert.equal(await link.count(),1);assert.ok(await link.isVisible());
 assert.equal(await link.evaluate(e=>e.tagName==='A'&&e.classList.contains('detail')&&e.parentElement.classList.contains('bottom')&&e.children.length===1&&e.children[0].tagName==='SPAN'&&e.getAttribute('href')==='#/products/moc'&&e.getAttribute('aria-disabled')===null),true);
 assert.equal(await link.innerText(),'Xem chi tiết');assert.equal(await link.locator('a,button,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count(),0);
 assert.equal(await card.locator('.tile-notice').count(),0);assert.deepEqual(await cartSnapshot(p),[]);
 assert.deepEqual(watch.resolves,[]);assert.deepEqual(watch.eligibility,[]);assert.deepEqual(watch.mutations,[]);assert.deepEqual(watch.errors,[]);
}
async function captureRequiredOptions(p,watch,source,width,height){
 assert.deepEqual(p.viewportSize(),{width,height});assert.equal(await p.evaluate(()=>devicePixelRatio),1);
 const card=p.locator('.catalog-card').filter({has:p.getByRole('heading',{name:'Ghế băng Mộc',exact:true})});
 // The role query is scoped to the actual card; the target is the native anchor.
 const target=card.locator('.bottom a.detail');
 assert.equal(await target.count(),1);await assertRequiredListing(p,card,target,watch);await p.evaluate(()=>document.fonts.ready);await target.scrollIntoViewIfNeeded();
 const geo=await requireGeo(target),r=geo.box;assert.ok(r.width>0&&r.width<=342&&!geo.focused&&!geo.focusVisible&&!geo.hover);
 assert.equal(r.height,width===390?44:32);assert.deepEqual(geo.style,{color:'rgb(128, 95, 36)',bg:'rgba(0, 0, 0, 0)',border:'rgba(0, 0, 0, 0)',borderWidth:'1px',radius:'6px',font:'12px',line:'18px',padding:['4px','10px','4px','10px'],decoration:'none'});
 const x=Math.floor(r.x),y=Math.floor(r.y),right=Math.ceil(r.x+r.width),bottom=Math.ceil(r.y+r.height),clip={x,y,width:right-x,height:bottom-y},padding={left:r.x-x,top:r.y-y,right:right-r.x-r.width,bottom:bottom-r.y-r.height};
 assert.ok(x>=0&&y>=0&&right<=width&&bottom<=height&&Object.values(padding).every(v=>v>=0&&v<1),clip);
 const checks=await target.evaluate((e,c)=>{const card=e.closest('.catalog-card'),bottom=e.parentElement,copy=bottom.parentElement,b=e.getBoundingClientRect();
  const intersects=r=>r.width>0&&r.height>0&&c.x<r.right&&c.x+c.width>r.left&&c.y<r.bottom&&c.y+c.height>r.top;
  const neighbor=[...bottom.children,...copy.children,...card.children].filter(k=>k!==e&&!k.contains(e)).some(k=>intersects(k.getBoundingClientRect()));
  const otherCard=[...document.querySelectorAll('.catalog-card')].some(k=>k!==card&&intersects(k.getBoundingClientRect()));
  const hits=[[b.x+b.width/2,b.y+b.height/2],[b.x+7,b.y+7],[b.right-7,b.y+7],[b.x+7,b.bottom-7],[b.right-7,b.bottom-7]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)));
  return {neighbor,otherCard,hits};
 },clip);
 assert.deepEqual(checks,{neighbor:false,otherCard:false,hits:true},'Native generic requires-options target is obstructed or overlaps unrelated content');
 const scroll=await p.evaluate(()=>({x:scrollX,y:scrollY})),file='catalog-requires-options-'+width+'-actual.png';
 await p.screenshot({path:file,clip,animations:'disabled'});const png=requirePng(file);assert.deepEqual(png.dimensions,[clip.width,clip.height]);
 assert.deepEqual(await requireGeo(target),geo);assert.deepEqual(await p.evaluate(()=>({x:scrollX,y:scrollY})),scroll);await assertRequiredListing(p,card,target,watch);
 return {node:source.node,source_evidence:source,actual_png:png,route_template:'/catalog',fixture:'existing isolated synthetic published Mộc multi-variant default natural listing, guest cart empty',state:'neutral actual canonical Xem chi tiết requires-options link, no direct Add, before genuine keyboard navigation',viewport:[width,height],dpr:1,actual_action:geo,actual_action_text:'Xem chi tiết',actual_listing_authority:watch.authority,actual_pixel_clip:clip,actual_edge_padding_css_px:padding,actual_viewport_scroll:scroll,scope:'generic native requires-options link only; source gold Chọn tùy chọn text-only versus actual gold Xem chi tiết canonical anchor with larger native target and responsive geometry, same semantic move to options; exclude other product data/options/Save/neighbor and full-frame/pixel parity',revision:process.env.GITHUB_SHA||'local'};
}
function waitRequiredDetail(p){return p.waitForResponse(res=>new URL(res.url()).pathname==='/api/v1/catalog/products/moc'&&res.request().method()==='GET');}
async function finishRequiredDetail(p,watch,detailPromise,row){
 const response=await detailPromise;assert.equal(response.status(),200);assert.equal(p.url(),base+'/#/products/moc');const data=await response.json();
 assert.equal(data.model.id,watch.authority.model);assert.equal(data.model.slug,watch.authority.slug);assert.equal(data.model.default_variant_id,watch.authority.defaultVariant);
 assert.equal(data.model.variant_count,watch.authority.variantCount);assert.equal(data.variants.length,watch.authority.variantCount);assert.equal(new Set(data.variants.map(v=>v.id)).size,data.variants.length);
 assert.ok(data.variants.some(v=>v.id==='natural')&&data.variants.some(v=>v.id==='dark'));assert.ok(data.dimensions.some(d=>d.key==='finish'));
 assert.ok(await p.getByRole('radio',{name:'Gỗ tự nhiên',exact:true}).isChecked());assert.equal(await p.getByRole('radio',{name:'Gỗ tối',exact:true}).count(),1);
 assert.deepEqual(await cartSnapshot(p),[]);assert.deepEqual(watch.mutations,[]);assert.deepEqual(watch.errors,[]);
 Object.assign(row,{functional:'PASS_SCOPED',assertions:{actual_listing_multi_variant_default_natural:true,actual_requires_options_no_direct_add:true,native_generic_action_capture_unobstructed:true,no_premature_target_resolve_eligibility_or_cart_mutation:true,genuine_keyboard_canonical_detail_200_and_actual_choices:true,cart_and_mutations_unchanged:true}});
}
function closeRequiredWatch(p,watch){if(watch){p.off('request',watch.onRequest);p.off('pageerror',watch.onError)}}
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{
 const nativeEvidence=[],nativeSources=baseline?null:{1440:await requireSourceCapture(b,1440),390:await requireSourceCapture(b,390)};
 for(const width of [768,1024,1440]){
  const p=await b.newPage({viewport:{width,height:width===1440?2360:900}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));const native=!baseline&&width===1440?observeRequiredOptions(p):null;let nativeRow;
  try{
   await p.goto(base+'/#/catalog');await count(p,3);await p.evaluate(()=>document.fonts.ready);const before=await geom(p);await snapshot(p,width+'-many',before);
   if(native){await requireListingAuthority(native);nativeRow=await captureRequiredOptions(p,native,nativeSources[1440],1440,2360);}
   const side=p.getByRole('complementary',{name:'Bộ lọc máy tính'});await side.getByText('Giá',{exact:true}).click();await side.getByLabel('Đến 2.500.000₫',{exact:true}).check();await count(p,1);const single=await geom(p);await snapshot(p,width+'-one',single);
   if(!baseline){assert.equal(before.scroll,width);assert.equal(single.scroll,width);assert.equal(single.cards.length,1);assert.equal(single.cards[0].name,'Ghế băng Noma');assert.ok(Math.abs(single.cards[0].photo.w-before.cards[0].photo.w)<1);assert.ok(Math.abs(single.cards[0].photo.h-before.cards[0].photo.h)<1);sameColumns(single.columns,before.columns);if(width===1440){assert.equal(single.columns.length,4);assert.ok(Math.abs(single.cards[0].photo.w-256)<1);assert.ok(Math.abs(single.cards[0].photo.h-260)<1);assert.ok(single.cards[0].heading.y<1250)}}
   // Clear is a real filter reset, not client-side fake slots.
   await side.getByRole('button',{name:'Xóa bộ lọc',exact:true}).click();await count(p,3);
   // Real read-only search candidate for exactly two records; never insert fixture.
   let query;for(const q of ['a','gỗ','vải dệt','Ghế băng n','chân gỗ','băng','sofa']){const r=await p.request.get(base+'/api/v1/catalog/products?limit=12&page=1&q='+encodeURIComponent(q));if(r.ok()&&(await r.json()).total===2){query=q;break}}
   if(query){console.log('REAL TWO-RESULT SEARCH',query);await p.goto(base+'/#/search?q='+encodeURIComponent(query));await count(p,2);const two=await geom(p);await snapshot(p,width+'-two',two);
    if(!baseline){assert.equal(two.cards.length,2);sameColumns(two.columns,before.columns);assert.ok(two.cards.every(c=>Math.abs(c.photo.w-before.cards[0].photo.w)<1));}
   }else console.log('TWO-RESULT FIXTURE NOT AVAILABLE',width);
   if(!baseline){await p.goto(base+'/#/catalog');await count(p,3);const moc=p.locator('.catalog-card').filter({has:p.getByRole('heading',{name:'Ghế băng Mộc',exact:true})});assert.equal(await moc.getByRole('button',{name:'Thêm vào giỏ',exact:true}).count(),0);const detail=moc.getByRole('link',{name:'Xem chi tiết',exact:true});let detailResponse;if(native){await assertRequiredListing(p,moc,detail,native);detailResponse=waitRequiredDetail(p);}await detail.focus();await p.keyboard.press('Enter');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);assert.deepEqual(errors,[]);if(native){await finishRequiredDetail(p,native,detailResponse,nativeRow);nativeEvidence.push(nativeRow);}console.log('PASS R30 stable desktop grid',width)}
  }finally{closeRequiredWatch(p,native);await p.close()}
 }
 for(const height of [844,2220]){
  const p=await b.newPage({viewport:{width:390,height}});p.setDefaultTimeout(15000);const native=!baseline&&height===2220?observeRequiredOptions(p):null;let nativeRow;
  try{await p.goto(base+'/#/catalog');await count(p,3);const old=await geom(p);await snapshot(p,'390x'+height+'-many',old);
   if(native){await requireListingAuthority(native);nativeRow=await captureRequiredOptions(p,native,nativeSources[390],390,2220);}
   const trigger=p.getByRole('button',{name:'Lọc sản phẩm',exact:true});await trigger.focus();await p.keyboard.press('Enter');const dialog=p.getByRole('dialog',{name:'Lọc sản phẩm',exact:true});await dialog.waitFor();
   if(!baseline){
    assert.ok(await dialog.getByRole('button',{name:'Đóng bộ lọc'}).evaluate(e=>e===document.activeElement));
    await dialog.getByRole('heading',{name:'Lọc sản phẩm',exact:true}).waitFor();
    const cat=dialog.getByText('Danh mục',{exact:true});await cat.focus();await p.keyboard.press('Enter');
    await dialog.getByLabel('Ghế sofa',{exact:true}).focus();await p.keyboard.press('Space');await dialog.getByRole('button',{name:'Xem 0 sản phẩm',exact:true}).waitFor();await p.locator('.toolbar p').filter({hasText:/^0 sản phẩm$/}).waitFor();
    await dialog.getByLabel('Ghế băng',{exact:true}).focus();await p.keyboard.press('Space');await dialog.getByRole('button',{name:'Xem 3 sản phẩm',exact:true}).waitFor();
    const material=dialog.getByText('Chất liệu',{exact:true});await material.focus();await p.keyboard.press('Enter');
   }
   await dialog.getByText('Giá',{exact:true}).click();await dialog.getByLabel('Đến 2.500.000₫',{exact:true}).check();await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).waitFor();
   const d=await dialog.evaluate(e=>{const r=e.getBoundingClientRect(),a=e.querySelector('.apply').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,apply:[a.x,a.y,a.width,a.height],active:document.activeElement?.tagName}});
   console.log('DIALOG',height,JSON.stringify(d));if(process.env.GRIP_EVIDENCE_DIR)await p.screenshot({path:process.env.GRIP_EVIDENCE_DIR+'/'+(baseline?'baseline':'after')+'-dialog-'+height+'.png',fullPage:true});
   if(!baseline){
    assert.ok(Math.abs(d.x-24)<1&&Math.abs(d.y-96)<1&&Math.abs(d.w-342)<1,d);assert.ok(d.h<=height-112+1,d);
    const view=dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true});await view.scrollIntoViewIfNeeded();const r=await view.boundingBox();assert.ok(r.x>=24&&r.x+r.width<=366&&r.y>=96&&r.y+r.height<=height,r);
    assert.ok(await view.isEnabled());await view.focus();assert.ok(await view.evaluate(e=>e===document.activeElement));
    await p.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});assert.ok(await trigger.evaluate(e=>e===document.activeElement));await count(p,1); // Instant selection survives close; no invented Apply semantics.
    await trigger.click();await dialog.waitFor();await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).waitFor();
   }
   await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).click();await dialog.waitFor({state:'hidden'});await count(p,1);const one=await geom(p);await snapshot(p,'390x'+height+'-one',one);
   if(!baseline){assert.equal(one.scroll,390);assert.ok(Math.abs(one.cards[0].photo.w-342)<1);assert.ok(Math.abs(one.cards[0].photo.h-170)<1);assert.ok(Math.abs(one.cards[0].photo.w-old.cards[0].photo.w)<1);
    await trigger.click();await dialog.waitFor();await dialog.getByRole('button',{name:'Xóa bộ lọc',exact:true}).click();await dialog.getByRole('button',{name:'Xem 3 sản phẩm',exact:true}).waitFor();await dialog.getByRole('button',{name:'Đóng bộ lọc'}).click();await dialog.waitFor({state:'hidden'});await count(p,3);
    assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);console.log('PASS R30 inset mobile filter keyboard/instant count/close/clear',height);
    if(native){const moc=p.locator('.catalog-card').filter({has:p.getByRole('heading',{name:'Ghế băng Mộc',exact:true})}),detail=moc.getByRole('link',{name:'Xem chi tiết',exact:true});await assertRequiredListing(p,moc,detail,native);const outcome=waitRequiredDetail(p);await detail.focus();await p.keyboard.press('Enter');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await finishRequiredDetail(p,native,outcome,nativeRow);nativeEvidence.push(nativeRow);}
   }
  }finally{closeRequiredWatch(p,native);await p.close()}
 }
 if(!baseline){assert.equal(nativeEvidence.length,2);fs.writeFileSync('catalog-requires-options-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');}
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
