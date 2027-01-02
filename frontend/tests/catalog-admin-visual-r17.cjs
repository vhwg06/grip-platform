// Developer structural Catalog admin list/context-action regression, synthetic localhost only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const errors=[],guest=await browser.newContext(),evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});
  const call=async(ctx,method,p,data,want=200)=>{const r=await ctx.request.fetch(api+p,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+p);return r.status()===204?null:await r.json();};

 // Native Catalog terminal reference-card audit. Only the generic aside is
 // captured; no surrounding product identity, credentials, or workspace data.
 const {createHash}=require('node:crypto'),{pathToFileURL}=require('node:url');
 const specs={
  390:{node:'790:96',file:'State-Product-lifecycle-Discontinued-Mobile-390__790-96.svg',blob:'e75da28b5f556655fb358be668da5ed50f816856',canvas:[390,1150],crop:{x:24,y:762,width:342,height:210}},
  1440:{node:'757:2162',file:'State-Product-lifecycle-Discontinued-Desktop-1440__757-2162.svg',blob:'ca7c7b6c3be30c5a9a059145249d5dd125e1fe21',canvas:[1440,880],crop:{x:1032,y:224,width:360,height:176}}
 },nativeEvidence=[];
 const sha256=b=>createHash('sha256').update(b).digest('hex');
 const pngEvidence=file=>{
  const b=fs.readFileSync(file);assert.equal(b.subarray(0,8).toString('hex'),'89504e470d0a1a0a');assert.equal(b.subarray(12,16).toString(),'IHDR');assert.ok(b.length>0&&b.length<=262144);
  return {file,sha256:sha256(b),dimensions:[b.readUInt32BE(16),b.readUInt32BE(20)],bytes:b.length};
 };
 const sourceCapture=async width=>{
  const spec=specs[width],relative='figma/01-module-catalog-admin/product-management/'+spec.file,source=path.resolve(__dirname,'../..',relative),bytes=fs.readFileSync(source);
  assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),spec.blob);
  const ctx=await browser.newContext({viewport:{width:spec.canvas[0],height:spec.canvas[1]},deviceScaleFactor:1,offline:true});
  try{
   const pg=await ctx.newPage();await pg.goto(pathToFileURL(source).href);const svg=pg.locator('svg').first();
   assert.equal(await svg.getAttribute('viewBox'),'0 0 '+spec.canvas.join(' '));assert.deepEqual(await svg.boundingBox(),{x:0,y:0,width:spec.canvas[0],height:spec.canvas[1]});assert.equal(await pg.evaluate(()=>devicePixelRatio),1);
   const output='catalog-archived-reference-'+width+'-source.png';await pg.screenshot({path:output,clip:spec.crop,animations:'disabled',omitBackground:true});
   const png=pngEvidence(output);assert.deepEqual(png.dimensions,[spec.crop.width,spec.crop.height]);
   return {node:spec.node,source_file:relative,source_blob:spec.blob,source_svg_sha256:sha256(bytes),source_canvas:spec.canvas,source_crop:spec.crop,source_png:png};
  }finally{await ctx.close();}
 };
 const actualCapture=async (page,card,cta,source,width)=>{
  const expected=[['H2','Tham chiếu'],['P','Bản ghi vẫn có thể đọc.'],['P','Sản phẩm không xuất hiện trong danh sách công khai.'],['A','Quay lại danh sách']];
  const children=await card.evaluate(e=>Array.from(e.children,c=>[c.tagName,c.innerText.trim()]));
  assert.deepEqual(children,expected);
  const visible=await card.locator(':scope > *').filter({visible:true}).all();assert.equal(visible.length,width===390?4:3);
  for(let i=0;i<visible.length;i++){assert.equal(await visible[i].isVisible(),true);assert.equal((await visible[i].innerText()).trim(),expected[i][1]);}
  assert.equal(await card.locator('img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button').count(),0);
  assert.equal(await card.locator('a').count(),1);assert.equal(await cta.getAttribute('href'),'#/admin/products');
  assert.equal(await cta.isVisible(),width===390);
  assert.equal(await card.getByRole('link',{name:'Quay lại danh sách',exact:true}).count(),width===390?1:0);
  if(width===1440){
   assert.equal(await cta.evaluate(e=>getComputedStyle(e).display),'none');
   assert.equal(await cta.evaluate(e=>{e.focus();return document.activeElement===e;}),false);
  }
  assert.equal(await cta.evaluate(e=>e.matches(':focus-visible')),false);
  await card.scrollIntoViewIfNeeded();await page.evaluate(()=>document.fonts.ready);
  const box=await card.boundingBox();assert.ok(box);
  const clip={x:Math.floor(box.x),y:Math.floor(box.y),width:Math.ceil(box.x+box.width)-Math.floor(box.x),height:Math.ceil(box.y+box.height)-Math.floor(box.y)};
  const viewport=page.viewportSize();assert.deepEqual(viewport,{width:specs[width].canvas[0],height:specs[width].canvas[1]});assert.equal(await page.evaluate(()=>devicePixelRatio),1);
  assert.ok(clip.x>=0&&clip.y>=0&&clip.x+clip.width<=viewport.width&&clip.y+clip.height<=viewport.height,JSON.stringify({box,clip,viewport}));
  const metrics=await card.evaluate(e=>{
   const obj=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,radius:s.borderRadius,padding:s.padding};};
   return {panel:obj(e),children:Array.from(e.children).filter(n=>getComputedStyle(n).display!=='none').map(obj)};
  });
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const output='catalog-archived-reference-'+width+'-actual.png';
  await page.screenshot({path:output,clip,animations:'disabled'});const png=pngEvidence(output);
  assert.deepEqual(png.dimensions,[clip.width,clip.height]);assert.deepEqual(await card.boundingBox(),box);
  const scroll=await page.evaluate(()=>({x:scrollX,y:scrollY}));
  return {node:source.node,source_evidence:source,actual_png:png,viewport:[viewport.width,viewport.height],dpr:1,route_template:'/admin/products/:id',fixture:'synthetic staff-owned disposable product, actual typed SKU and media, published then terminally archived',state:'archived terminal workspace; neutral native reference card, '+(width===390?'mobile aside Back visible':'desktop duplicate aside Back hidden; header Back retained')+', before keyboard Back',actual_panel:box,actual_pixel_clip:clip,scroll,metrics,scope:'generic reference aside only, no product identity or surrounding workspace; desktop source card has no Back link, actual visible header navigation retained outside crop; relative component comparison, no whole-frame or pixel claim',revision:process.env.GITHUB_SHA||'local'};
 };
  for(const width of [390,1440]){
   const key=randomUUID().slice(0,8),name='Catalog visual '+width+' '+key,staff=await browser.newContext({viewport:{width,height:900}}),page=await staff.newPage();page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
   const btn=n=>page.getByRole('button',{name:n,exact:true}),head=n=>page.getByRole('heading',{name:n,exact:true});
   const screenshot=async name=>{assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow at '+width);if(evidence)await page.screenshot({path:path.join(evidence,width+'-'+name+'.png'),fullPage:true});};
   await page.goto(base+'#/admin/products');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await head('Sản phẩm').waitFor();
   const initial=page.locator('.product-row');await initial.first().waitFor();await page.getByRole('link',{name:'Mở Business Solutions',exact:true}).waitFor();await screenshot('catalog-list');
   const geo=await page.locator('.product-row').first().evaluate(e=>{const box=s=>e.querySelector(s).getBoundingClientRect();return{row:e.getBoundingClientRect().toJSON(),name:box('.product-name').toJSON(),state:box('.product-badge').toJSON()};});
   assert.ok(geo.state.x>=geo.name.x&&geo.state.right<=width);if(width===390)assert.ok(Math.abs(geo.name.y-geo.state.y)<16);
   await page.getByText('Menu quản trị',{exact:true}).click();await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).waitFor({state:'visible'});assert.ok(await btn('Đăng xuất').isVisible());await page.getByText('Menu quản trị',{exact:true}).click();
   await page.getByRole('link',{name:'Thêm sản phẩm',exact:true}).click();await head('Thêm sản phẩm').waitFor();
   const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active);await page.getByLabel('Tên sản phẩm').fill(name);await page.locator('#product-overview select').selectOption(cat.name);await btn('Tạo bản nháp').click();await head(name).waitFor();
   const pid=page.url().split('/').at(-1),p='/admin/products/'+pid;
   await page.getByText('MISSING_PRIMARY_MEDIA',{exact:true}).waitFor();assert.equal(await btn('Đăng bán').isEnabled(),false);
   const actionGroup=page.locator('.workspace-actions');assert.equal(await actionGroup.getByRole('button',{name:'Lưu thay đổi',exact:true}).count(),1);assert.equal(await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).count(),1);
   assert.ok((await actionGroup.boundingBox()).y<440);await screenshot('catalog-draft-actions');
   await page.getByLabel('Mô tả',{exact:true}).fill('Synthetic edited description');await btn('Lưu thay đổi').click();await page.getByText('Đã lưu '+name+'.',{exact:true}).waitFor();
   const pre=await call(staff,'PUT',p+'/dimensions',{revision:0,dimensions:[]}),choices=await call(staff,'POST',p+'/combinations/preview',{}),made=await call(staff,'POST',p+'/combinations/generate',{revision:choices.revision,selected:[choices.rows[0].selection]});
   const vid=made.results[0].variant_id;await call(staff,'PUT',p+'/typed-variants/'+vid,{revision:made.revision,price_vnd:89000,stock:2,active:true,default_variant_id:vid});
   await call(staff,'PUT',p+'/gallery',{revision:0,media:[{id:'r17-'+key,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Synthetic fixture',primary_image:true}]});
   await page.reload();await head(name).waitFor();await page.getByText('Sẵn sàng đăng bán',{exact:true}).waitFor();
   await btn('Xem trước').click();await head('Xem trước cửa hàng').waitFor();assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);await btn('Đóng xem trước').first().click();
   await btn('Đăng bán').click();await page.getByRole('region',{name:'Xác nhận vòng đời'}).waitFor();await btn('Xác nhận').click();await btn('Ngừng kinh doanh').waitFor();assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),200);await screenshot('catalog-active-actions');

   const publishedSnapshot=await call(staff,'GET',p+'/storefront-preview'),publishedModel=publishedSnapshot.model;
   assert.equal(publishedModel.status,'published');assert.equal(publishedModel.default_variant_id,vid);assert.equal(publishedSnapshot.default_variant.id,vid);
   const slug=publishedModel.slug;assert.ok(slug);
   assert.equal((await call(guest,'GET','/catalog/products/'+encodeURIComponent(slug))).model.id,pid);
   const discovery='/catalog/products?q='+encodeURIComponent(key),beforeList=await call(guest,'GET',discovery);
   assert.deepEqual(beforeList.items.map(x=>x.id),[pid]);assert.equal(beforeList.total,1);
   await btn('Ngừng kinh doanh').click();await btn('Xác nhận').click();await page.locator('.workspace-state').getByText('Ngừng kinh doanh',{exact:true}).filter({visible:true}).first().waitFor();assert.equal((await call(staff,'GET','/admin/products')).find(x=>x.id===pid).status,'archived');
   assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);assert.equal(await btn('Ngừng kinh doanh').count(),0);await screenshot('catalog-terminal-actions');
   // Archived products land in the dedicated terminal workspace, not the hidden editor.
   const lifecycle=page.locator('.lifecycle-view');await lifecycle.getByRole('heading',{name:'Sản phẩm không còn hiển thị trên cửa hàng.',exact:true}).waitFor();

   // Real archive authority, and read-only keyboard Back from the native aside.
   const archived=await call(staff,'GET',p+'/storefront-preview'),am=archived.model;
   assert.equal(am.status,'archived');assert.equal(am.id,pid);assert.equal(am.name,publishedModel.name);assert.equal(am.slug,slug);assert.equal(am.default_variant_id,vid);
   assert.equal(archived.default_variant.id,vid);assert.equal(archived.default_variant.sku,publishedSnapshot.default_variant.sku);
   assert.equal(archived.default_variant.price_vnd,publishedSnapshot.default_variant.price_vnd);assert.deepEqual(archived.variants,publishedSnapshot.variants);
   assert.equal((await guest.request.get(api+'/catalog/products/'+encodeURIComponent(slug))).status(),404);
   const afterList=await call(guest,'GET',discovery);assert.equal(afterList.total,0);assert.deepEqual(afterList.items,[]);
   const primary=lifecycle.locator('.primary-panel');await primary.getByText('SKU: '+archived.default_variant.sku,{exact:true}).waitFor();
   assert.equal(await primary.getByText('Không thể chuyển lại sang Đang hiển thị.',{exact:true}).isVisible(),true);
   assert.equal(await primary.getByText(slug,{exact:true}).isVisible(),true);assert.equal(await btn('Đăng bán').count(),0);
   assert.equal(await lifecycle.getAttribute('data-design-reference'),'757:2162 790:96');
   const writes=[],observe=r=>{if(new URL(r.url()).pathname.startsWith('/api/v1/')&&!['GET','HEAD','OPTIONS'].includes(r.method()))writes.push(r.method());};
   page.on('request',observe);
   const original=page.viewportSize();await page.setViewportSize({width,height:specs[width].canvas[1]});
   const card=lifecycle.locator('.lifecycle-grid > aside'),cardBack=card.locator('.terminal-reference-back');
   const headerBack=lifecycle.locator('header').getByRole('link',{name:'← Quay lại danh sách',exact:true});
   await headerBack.waitFor({state:'visible'});assert.equal(await headerBack.getAttribute('href'),'#/admin/products');
   await card.waitFor();assert.equal(await card.count(),1);
   const previewTrigger=lifecycle.locator('#lifecycle-preview-trigger');await previewTrigger.focus();assert.equal(await previewTrigger.evaluate(e=>e===document.activeElement),true);
   const source=await sourceCapture(width),native=await actualCapture(page,card,cardBack,source,width);
   if(width===390){
    await page.keyboard.press('Tab');assert.equal(await cardBack.evaluate(e=>document.activeElement===e&&e.matches(':focus-visible')),true);
   }else{
    // The desktop card has no action in the reference. The real persistent header
    // Back stays keyboard reachable; Shift+Tab from its following heading.
    const title=lifecycle.locator('header h1');assert.equal(await title.getAttribute('tabindex'),'-1');
    await title.focus();assert.equal(await title.evaluate(e=>document.activeElement===e),true);
    await page.keyboard.press('Shift+Tab');assert.equal(await headerBack.evaluate(e=>document.activeElement===e&&e.matches(':focus-visible')),true);
   }
   await page.keyboard.press('Enter');await page.waitForURL(base+'#/admin/products');await head('Sản phẩm').waitFor();
   await page.getByLabel('Tìm sản phẩm').fill(name);
   const retained=page.locator('.product-row').filter({hasText:name});await retained.waitFor();assert.equal(await page.locator('.product-row').count(),1);
   assert.equal(await retained.locator('.product-badge').innerText(),'Ngừng kinh doanh');assert.equal(await retained.locator('.product-name small').innerText(),slug);
   await retained.locator('.product-name a').click();await lifecycle.getByRole('heading',{name:'Sản phẩm không còn hiển thị trên cửa hàng.',exact:true}).waitFor();
   await page.setViewportSize(original);await primary.getByText('SKU: '+archived.default_variant.sku,{exact:true}).waitFor();
   assert.deepEqual(await call(staff,'GET',p+'/storefront-preview'),archived);assert.deepEqual(writes,[]);
   assert.equal((await guest.request.get(api+'/catalog/products/'+encodeURIComponent(slug))).status(),404);
   const finalList=await call(guest,'GET',discovery);assert.equal(finalList.total,0);assert.deepEqual(finalList.items,[]);
   native.functional='PASS_SCOPED';native.assertions={terminal_archived:true,visible_reference_children:width===390?4:3,mobile_aside_back_visible:width===390,desktop_duplicate_back_hidden:width===1440,header_back_visible:true,keyboard_back_surface:width===390?'mobile aside':'desktop header',canonical_slug_and_last_default_preserved:true,guest_detail_404:true,public_discovery_excluded:true,keyboard_back_and_retained_archived_row:true,no_browser_mutation:true};nativeEvidence.push(native);
   console.log('PASS W27 Catalog archived reference card '+width+' native source '+source.node+' '+source.source_png.dimensions.join('x')+' actual '+native.actual_png.dimensions.join('x')+'; preserved last default/slug, guest 404/discovery excluded, keyboard Back '+(width===390?'mobile aside':'desktop header; duplicate aside hidden')+' retained archived row, no browser mutation');
   page.off('request',observe);
   const back=lifecycle.locator('header').getByRole('link',{name:'← Quay lại danh sách',exact:true});await back.waitFor();await back.focus();assert.equal(await back.evaluate(e=>document.activeElement===e),true);await page.keyboard.press('Enter');
   await page.waitForURL(base+'#/admin/products');await head('Sản phẩm').waitFor();await page.getByLabel('Tìm sản phẩm').fill(name);await page.locator('.product-row').filter({hasText:name}).waitFor();assert.equal(await page.locator('.product-row').count(),1);assert.equal(await page.locator('.filter-bar .count').textContent(),'1 sản phẩm');
   await staff.close();
  }
  assert.deepEqual(errors,[]);console.log('PASS R17 Catalog list and contextual top actions at 390/1440; actual create/edit/readiness/preview/publish/archive, guest gating and retained identity, authorized menu, no overflow or duplicate save');
  assert.equal(nativeEvidence.length,2);fs.writeFileSync('catalog-archived-reference-native-evidence.json',JSON.stringify(nativeEvidence,null,2)+'\n');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

