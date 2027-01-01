// R18 rich ProductModel editor structure and actual scoped writes, local synthetic only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const url=new URL(process.env.GRIP_TEST_WEB);assert.equal(url.hostname,'127.0.0.1');const base=url.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8),name='Rich editor '+key,pid='editor-r18-'+key,p='/admin/products/'+pid;
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const staff=await browser.newContext(),guest=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
  const call=async(ctx,method,q,data,want=200)=>{const r=await ctx.request.fetch(api+q,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+q);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
  await call(staff,'POST','/admin/products',{id:pid,slug:pid,name,category:cat.name,description:'Synthetic rich content',warranty_summary:'Synthetic warranty',price_vnd:0,stock:0,status:'draft',variants:[]},201);
  const def=async(code,label,kind='text')=>call(staff,'POST','/admin/references',{kind:'definition',code:code+'-'+key,name:label+' '+key,value_kind:kind,...(kind==='number'?{unit:'mm'}:{})});
  const color=await def('finish','Finish'),size=await def('size','Size'),material=await def('material','Material'),tech=await def('depth','Depth','number');
  const pack=await call(staff,'POST','/admin/references',{kind:'pack',code:'pack-'+key,name:'Local pack '+key,selling_unit:'Bộ',quantity:2,base_unit:'Chiếc'});
  let rev=(await call(staff,'PUT',p+'/dimensions',{revision:0,dimensions:[{definition_id:color.id,role:'finish',values:['Sage','Than']},{definition_id:size.id,role:'size',values:['2 chỗ','3 chỗ']}]})).revision;
  const pre=await call(staff,'POST',p+'/combinations/preview',{}),gen=await call(staff,'POST',p+'/combinations/generate',{revision:rev,selected:pre.rows.map(x=>x.selection)});rev=gen.revision;
  const ids=gen.results.map(x=>x.variant_id);for(const [i,vid] of ids.entries()){rev=(await call(staff,'PUT',p+'/typed-variants/'+vid,{revision:rev,price_vnd:90000+i*1000,stock:3,active:true,...(i===0?{default_variant_id:vid}:{})})).revision;}
  const photos=['A','B','C'].map((v,i)=>({id:'img-'+key+'-'+v,path:i===1?'/assets/storefront/d17bb3947f042c85.webp':'/assets/storefront/21a9cbcb40e42432.webp',alt:'Synthetic image '+v,primary_image:i===0}));
  await call(staff,'PUT',p+'/gallery',{revision:0,media:photos});
  const product=async()=> (await call(staff,'GET','/admin/products')).find(x=>x.id===pid);
  const editor=base+'#/admin/products/'+pid;await page.goto(editor);await page.getByRole('heading',{name,exact:true}).waitFor();
  const gallery=page.locator('#product-media .media-editor');await gallery.locator('.media-card').first().waitFor();assert.equal(await gallery.locator('.media-card').count(),3);
  const row=gallery.locator('.media-card').filter({hasText:'Synthetic image B'});await row.getByRole('button',{name:'Sửa ảnh',exact:true}).click();await row.getByLabel('Chú thích',{exact:true}).fill('Synthetic image B updated');await row.getByRole('button',{name:'Đặt ảnh chính',exact:true}).click();await row.getByRole('button',{name:'Di chuyển ảnh 2 lên',exact:true}).click();await gallery.getByRole('button',{name:'Lưu thư viện ảnh',exact:true}).click();await gallery.getByText('Đã lưu ảnh.',{exact:true}).waitFor();let g=await call(staff,'GET',p+'/gallery');assert.equal(g.media[0].id,photos[1].id);assert.equal(g.media[0].primary_image,true);assert.equal(g.media[0].alt,'Synthetic image B updated');
  const catalog=page.locator('#product-variants'),variantRows=catalog.locator('article.variant-record');await variantRows.first().waitFor();assert.equal(await variantRows.count(),4);
  const skuRows=(await call(staff,'GET',p+'/typed-variants')).variants;const row1=skuRows[0],row2=skuRows[1];const variantBySKU=sku=>variantRows.filter({hasText:sku});
   const v2=variantBySKU(row2.sku),variantPath=api+p+'/typed-variants/'+row2.variant_id,parentURL=api+'/admin/products',readyURL=api+p+'/readiness';
   // Finish the preceding variant's real parent refresh before arming the
   // bulk race. The readiness GET is initiated only after the parent revision
   // is applied; an earlier onSchema readiness GET is not this witness.
   let variantAcked=false,priorParentResponse;const priorParents=new Set();
   const priorRequest=r=>{if(variantAcked&&r.method()==='GET'&&r.url()===parentURL)priorParents.add(r);};
   const priorResponse=r=>{if(r.request().method()==='PUT'&&r.url()===variantPath&&r.status()===200)variantAcked=true;if(priorParents.has(r.request())&&r.ok())priorParentResponse=r;};
   page.on('request',priorRequest);page.on('response',priorResponse);
   const [priorReady]=await Promise.all([page.waitForRequest(r=>!!priorParentResponse&&r.method()==='GET'&&r.url()===readyURL),(async()=>{
    await v2.getByRole('button',{name:'Chỉnh sửa phiên bản',exact:true}).click();await v2.getByLabel('Giá bán (₫)',{exact:true}).fill('123000');await v2.getByLabel('Tồn kho từ dịch vụ thương mại',{exact:true}).fill('4');await v2.getByRole('button',{name:'Lưu phiên bản',exact:true}).click();await v2.getByText(/123\.000/).waitFor();
   })()]);
   assert.ok((await priorReady.response()).ok());const beforeBulk=await product();
   assert.deepEqual((await priorParentResponse.json()).find(x=>x.id===pid),beforeBulk);
   page.off('request',priorRequest);page.off('response',priorResponse);
   await variantBySKU(row1.sku).getByLabel('Chọn phiên bản',{exact:true}).check();await v2.getByLabel('Chọn phiên bản',{exact:true}).check();
   await catalog.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:/^(Đổi )?[Đđ]óng gói$/}).click();await bulk.getByLabel('Quy cách bán',{exact:true}).selectOption(pack.id);
   const fixed=page.locator('#product-fixed-values'),definition=fixed.getByRole('combobox',{name:/^Định nghĩa thuộc tính/}),fixedURL=api+p+'/fixed-values',materialURL=fixedURL+'/'+material.id;
   // Deterministically exercise the late parent-revision race with real GETs.
   // Fetch the genuine responses, withhold only their browser delivery, then
   // release parent before fixed-values. Do not fabricate or modify data.
   const stale=fixed.getByText('Cần tải lại thuộc tính để tiếp tục.',{exact:true}),loadingFixed=fixed.getByText('Đang tải thuộc tính…',{exact:true});
   const expectedPackURLs=new Set([row1,row2].map(r=>api+p+'/typed-variants/'+r.variant_id+'/pack')),packAcks=new Map(),fixedWrites=[];
   const observePack=r=>{if(r.request().method()==='PUT'&&expectedPackURLs.has(r.url()))packAcks.set(r.url(),r.status());};
   const observeFixed=r=>{if(r.method()==='PUT'&&r.url().startsWith(fixedURL+'/'))fixedWrites.push(r.postDataJSON());};
   const parents=[],fixedReads=[],tickets=[];let holdParents=true,holdFixed=true,resolveParent,resolveFixed;
   const parentCaptured=new Promise(resolve=>{resolveParent=resolve;}),fixedCaptured=new Promise(resolve=>{resolveFixed=resolve;});
   const within=(promise,label)=>{let timer;return Promise.race([promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('Timed out waiting for '+label)),20000);})]).finally(()=>clearTimeout(timer));};
   const hold=route=>{const ticket={route,actual:route.fetch({timeout:20000}).then(response=>({response}),error=>({error})),delivered:false};tickets.push(ticket);return ticket;};
   const genuine=async ticket=>{const result=await ticket.actual;assert.ifError(result.error);assert.equal(result.response.status(),200);return result.response;};
   const deliver=async ticket=>{await ticket.route.fulfill({response:await genuine(ticket)});ticket.delivered=true;};
   const parentHandler=route=>{if(holdParents&&route.request().method()==='GET'&&packAcks.size===2){const t=hold(route);parents.push(t);resolveParent(t);return;}return route.continue();};
   const fixedHandler=route=>{if(holdFixed&&route.request().method()==='GET'){const t=hold(route);fixedReads.push(t);resolveFixed(t);return;}return route.continue();};
   page.on('response',observePack);page.on('request',observeFixed);await page.route(parentURL,parentHandler);
   let afterBulk;try{
    await bulk.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();await catalog.getByText('Kết quả từng phiên bản (2)',{exact:true}).waitFor();
    const rows=(await call(staff,'GET',p+'/typed-variants')).variants;assert.equal(rows.find(x=>x.variant_id===row2.variant_id).price_vnd,123000);assert.equal(rows.find(x=>x.variant_id===row2.variant_id).stock,4);assert.equal(rows.find(x=>x.variant_id===row1.variant_id).pack,pack.name);assert.equal(rows.find(x=>x.variant_id===row2.variant_id).pack,pack.name);
    await bulk.waitFor({state:'hidden'});const heldParent=await within(parentCaptured,'bulk parent GET');
    assert.equal(packAcks.size,2);assert.ok([...packAcks.values()].every(status=>status===200));assert.equal(parents.length,1);
    afterBulk=await product();assert.ok(afterBulk.revision>beforeBulk.revision);
    assert.deepEqual((await (await genuine(heldParent)).json()).find(x=>x.id===pid),afterBulk);
    // Existing stale warning/disabled control still applies. The first
    // explicit reread captures the old parent revision while the genuine
    // bulk-owned parent response is held.
    await stale.waitFor();assert.equal(await definition.isDisabled(),true);
    await page.route(fixedURL,fixedHandler);await fixed.getByRole('button',{name:'Tải lại thuộc tính',exact:true}).click();await loadingFixed.waitFor();
    const heldFixed=await within(fixedCaptured,'fixed-values GET');await genuine(heldFixed);
    // Observe exact parent response delivery, then the newly initiated
    // readiness GET (not an old response). Products.refreshTyped assigns
    // the authoritative revision immediately before requesting readiness.
    let parentDelivered=false;const observeParent=r=>{if(r.request()===heldParent.route.request()&&r.ok())parentDelivered=true;};
    page.on('response',observeParent);
    const [ready]=await Promise.all([page.waitForRequest(r=>parentDelivered&&r.method()==='GET'&&r.url()===readyURL),deliver(heldParent)]);
    assert.ok((await ready.response()).ok());page.off('response',observeParent);assert.equal(parents.length,1);
    holdFixed=false;await Promise.all(fixedReads.map(deliver));
    await stale.waitFor();assert.equal(await definition.isDisabled(),true);assert.deepEqual(fixedWrites,[]);assert.deepEqual(await product(),afterBulk);
    console.log('PASS R18 stale fixed-value reread after held actual parent revision, zero fixed writes');
   }finally{
    holdParents=false;holdFixed=false;page.off('response',observePack);
    // Release any genuinely fetched GET still outstanding even on assertion
    // failure; browser/context cleanup remains owned by the original wrapper.
    for(const ticket of tickets.filter(x=>!x.delivered)){try{await deliver(ticket);}catch{await ticket.route.abort().catch(()=>{});}}
    await page.unroute(parentURL,parentHandler);await page.unroute(fixedURL,fixedHandler);
   }
   // Only a deliberate fresh operator reread after the authoritative parent
   // gate may enable the original Material edit. This is not a blind retry.
   await fixed.getByRole('button',{name:'Tải lại thuộc tính',exact:true}).click();
   await definition.selectOption(material.id);await fixed.getByLabel('Giá trị',{exact:true}).fill('Synthetic woven fabric');
   const fixedAck=page.waitForResponse(r=>r.url()===materialURL&&r.request().method()==='PUT');await fixed.getByRole('button',{name:'Lưu thuộc tính',exact:true}).click();const savedFixed=await fixedAck;assert.equal(savedFixed.status(),200);
   assert.deepEqual(fixedWrites,[{value:'Synthetic woven fabric',revision:afterBulk.revision}]);const savedValue=await savedFixed.json();assert.equal(savedValue.definition_id,material.id);assert.equal(savedValue.revision,afterBulk.revision+1);
   await fixed.getByText(/Synthetic woven fabric/).waitFor();assert.equal((await product()).revision,savedValue.revision);assert.equal((await call(staff,'GET',p+'/fixed-values')).find(x=>x.definition_id===material.id).value,'Synthetic woven fabric');page.off('request',observeFixed);
   console.log('PASS R18 explicit fresh fixed-value reread, exact parent revision PUT and canonical readback');
  const scope=catalog.locator('.technical-scope');await scope.locator('summary').click();await scope.getByLabel(tech.name,{exact:true}).check();const scopeAck=page.waitForResponse(r=>r.url().endsWith(p+'/technical-definitions')&&r.request().method()==='PUT');await scope.getByRole('button',{name:'Lưu thuộc tính kỹ thuật',exact:true}).click();assert.equal((await scopeAck).status(),200);assert.ok((await call(staff,'GET',p+'/technical-definitions')).definitions.some(d=>d.definition_id===tech.id));await scope.getByLabel(tech.name,{exact:true}).waitFor();assert.equal(await scope.getByLabel(tech.name,{exact:true}).isChecked(),true);await scope.locator('summary').click();
  await v2.getByRole('button',{name:'Thuộc tính kỹ thuật & ảnh',exact:true}).click();const inline=v2.locator('.variant-inline');await inline.getByLabel('Độ dài '+tech.name,{exact:true}).fill('200');const techPath=p+'/typed-variants/'+row2.variant_id+'/technical';const techAck=page.waitForResponse(r=>r.url().endsWith(techPath)&&r.request().method()==='PUT');await inline.getByRole('button',{name:'Lưu thuộc tính kỹ thuật',exact:true}).click();assert.equal((await techAck).status(),200);const technical=(await call(staff,'GET',techPath)).values.find(v=>v.definition_id===tech.id);assert.deepEqual(technical?.value,{millimetres_scaled:200000000,scale:1000000});await v2.getByRole('button',{name:'Thu gọn',exact:true}).click();
  await page.reload();await page.getByRole('heading',{name,exact:true}).waitFor();await variantRows.first().waitFor();await page.getByText('Sẵn sàng đăng bán',{exact:true}).waitFor();assert.equal(await page.getByLabel('Tóm tắt bảo hành',{exact:false}).inputValue(),'Synthetic warranty');
  assert.equal((await call(staff,'GET',p+'/readiness')).ready,true);assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);
  const evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});const measures=[];
  for(const width of [390,1440]){
   await page.setViewportSize({width,height:900});await variantBySKU(row1.sku).getByLabel('Chọn phiên bản',{exact:true}).check();await variantBySKU(row2.sku).getByLabel('Chọn phiên bản',{exact:true}).check();const d=await page.evaluate(()=>({w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,media:document.querySelector('#product-media').getBoundingClientRect().top,variants:document.querySelector('#product-variants').getBoundingClientRect().top}));assert.equal(d.w,width);assert.ok(d.media<d.variants);if(evidence)await page.screenshot({path:path.join(evidence,width+'-rich-editor.png'),fullPage:true});console.log('layout',width,d,await page.locator('.panels > *, .rail > *').evaluateAll(es=>es.map(e=>({title:e.querySelector('h2,h3,summary')?.textContent,height:Math.round(e.getBoundingClientRect().height)}))));assert.ok(d.h<(width===390?4400:3500),'rich editor height '+d.h);measures.push({width,height:d.h});await variantBySKU(row1.sku).getByLabel('Chọn phiên bản',{exact:true}).uncheck();await variantBySKU(row2.sku).getByLabel('Chọn phiên bản',{exact:true}).uncheck();
  }
  const final=await product();assert.equal(final.status,'draft');assert.equal(final.warranty_summary,'Synthetic warranty');assert.deepEqual(errors,[]);console.log('PASS R18 compact rich editor actual gallery order/primary/alt, variant price/stock, selected Pack, fixed/technical values, real readiness, 390/1440 '+JSON.stringify(measures));
  // The exact canonical V1 measurement is overallLength only. The reference
  // combined product-info popup includes W/D/H + warranty/fixed values, which
  // are NOT a single supported write. Only this actual measurement branch is
  // staged in the modal; existing parent/fixed fields remain independent.
  const actor=await browser.newContext();await call(actor,'POST','/admin/session',{token:process.env.ADMIN_TOKEN},204);
  const surface=await def('measurement-surface','Surface');
  for(const [width,height] of [[390,720],[720,820]]){
   const modelId='measurement-'+key+'-'+width,root='/admin/products/'+modelId,measurePath=root+'/measurements';
   const name='KIVIK Sofa',route=base+'#/admin/products/'+modelId;
   await call(staff,'POST','/admin/products',{id:modelId,slug:modelId,name,category:cat.name,description:'Synthetic measurement fixture',warranty_summary:'',price_vnd:0,stock:0,status:'draft',variants:[]},201);
   const parent=async()=> (await call(staff,'GET','/admin/products')).find(x=>x.id===modelId);
   const stored=()=>call(staff,'GET',measurePath);
   await call(staff,'PUT',root+'/fixed-values/'+material.id,{revision:(await parent()).revision,value:'Vải dệt'});
   await call(staff,'PUT',root+'/fixed-values/'+surface.id,{revision:(await parent()).revision,value:'Mờ'});
   const d=await call(staff,'PUT',root+'/dimensions',{revision:0,dimensions:[{definition_id:color.id,role:'finish',values:['Sage','Than']}]});
   const preview=await call(staff,'POST',root+'/combinations/preview',{}),generated=await call(staff,'POST',root+'/combinations/generate',{revision:d.revision,selected:preview.rows.map(x=>x.selection)});
   const vid=generated.results[0].variant_id;await call(staff,'PUT',root+'/typed-variants/'+vid,{revision:generated.revision,price_vnd:13990000,stock:3,active:true,default_variant_id:vid});
   await call(staff,'PUT',root+'/gallery',{revision:0,media:[{id:'measurement-img-'+key+'-'+width,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Synthetic KIVIK image',primary_image:true}]});
   await call(staff,'PUT',measurePath,{revision:(await parent()).revision,overallLength:{value:2000,unit:'mm'}});
   const initial=await stored(),fixedBefore=await call(staff,'GET',root+'/fixed-values'),variantsBefore=(await call(staff,'GET',root+'/typed-variants')).variants,parentBefore=await parent();
   assert.deepEqual(initial.measurements,{overallLength:{value:2000,unit:'mm'}});
   const rejected=await call(actor,'PUT',measurePath,{revision:initial.revision,overallLength:{value:20,unit:'kg'}},422);assert.equal(rejected.error,'INVALID_LENGTH_UNIT');assert.deepEqual(await stored(),initial);
   await page.setViewportSize({width,height});await page.goto(route);await page.getByRole('heading',{name,exact:true}).waitFor();
   const summary=page.getByRole('region',{name:'Kích thước sản phẩm',exact:true}),opener=summary.getByRole('button',{name:'Chỉnh sửa kích thước',exact:true}),modal=page.getByRole('dialog',{name:'Chỉnh sửa kích thước',exact:true});
   await summary.getByText('2000 mm',{exact:false}).waitFor();
   const requests=[],parentRequests=[],reads=[];
   const collect=r=>{if(r.url()===api+measurePath){if(r.method()==='PUT')requests.push(r.postDataJSON());if(r.method()==='GET')reads.push(r.url());}if(r.url()===api+root&&r.method()==='PUT')parentRequests.push(r.postDataJSON());};page.on('request',collect);
   const focused=async node=>assert.equal(await node.evaluate(e=>e===document.activeElement),true);
   const amount=modal.getByLabel('Chiều dài tổng thể',{exact:true}),unit=modal.getByRole('combobox',{name:/^Đơn vị/}),apply=modal.getByRole('button',{name:'Lưu kích thước',exact:true}),cancel=modal.getByRole('button',{name:'Hủy',exact:true});
   async function open(){const read=page.waitForResponse(r=>r.url()===api+measurePath&&r.request().method()==='GET');await opener.focus();await page.keyboard.press('Enter');await modal.waitFor();await focused(modal.getByRole('heading',{name:'Chỉnh sửa kích thước',exact:true}));assert.equal(await modal.evaluate(e=>e.matches(':modal')),true);assert.equal((await read).status(),200);await amount.waitFor();}
   async function closed(){await modal.waitFor({state:'detached'});await focused(opener);}
   async function saveLength(expected,payload){
    const n=requests.length,readCount=reads.length;
    const ack=page.waitForResponse(r=>r.url()===api+measurePath&&r.request().method()==='PUT');
    await apply.click();assert.equal((await ack).status(),200);
    await closed();await summary.getByRole('status').filter({hasText:'Đã lưu kích thước sản phẩm.'}).waitFor();
    assert.equal(requests.length,n+1);assert.deepEqual(requests[n].overallLength,payload);assert.ok(reads.length>readCount);
    const current=await stored();assert.deepEqual(current.measurements,{overallLength:expected});assert.equal(current.revision,requests[n].revision+1);
    assert.deepEqual(await call(staff,'GET',root+'/fixed-values'),fixedBefore);assert.deepEqual((await call(staff,'GET',root+'/typed-variants')).variants,variantsBefore);
   }
   await open();assert.equal(await amount.inputValue(),'2000');assert.deepEqual(await unit.locator('option').evaluateAll(es=>es.map(e=>e.value)),['mm','cm']);
   assert.equal(await modal.getByLabel(/Tóm tắt bảo hành|Chiều rộng|Chiều sâu|Chiều cao|Định nghĩa thuộc tính/).count(),0);
   const bounds=await modal.evaluate(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth};});assert.deepEqual(bounds,{x:0,y:0,w:width,h:height,dpr:1,overflow:width});
   if(evidence)await page.screenshot({path:path.join(evidence,width===390?'803-612-measurement-actual.png':'761-2233-measurement-actual.png')});
   await amount.fill('2222');await page.keyboard.press('Enter');assert.equal(parentRequests.length,0);assert.equal(requests.length,0);await cancel.click();await closed();
   const stagedName='KIVIK Sofa · staged '+width,stagedWarranty='Unsaved warranty '+width;
   await page.getByLabel('Tên sản phẩm',{exact:true}).fill(stagedName);await page.getByLabel(/Tóm tắt bảo hành/).fill(stagedWarranty);
   const fixedScope=page.locator('#product-fixed-values'),fixedForm=fixedScope.locator('details'),fixedRaw=fixedScope.getByLabel('Giá trị',{exact:true});
   await fixedScope.getByText('Vải dệt',{exact:false}).waitFor();if(!(await fixedForm.evaluate(e=>e.open)))await fixedForm.locator('summary').click();await fixedScope.getByRole('combobox',{name:/^Định nghĩa thuộc tính/}).selectOption(material.id);await fixedRaw.fill('Unsaved fixed value');
   await open();assert.equal(await amount.inputValue(),'2000');await amount.fill('2300');await page.keyboard.press('Escape');await closed();
   assert.deepEqual(await stored(),initial);assert.deepEqual(await parent(),parentBefore);assert.equal(requests.length,0);assert.equal(parentRequests.length,0);assert.equal(await fixedRaw.inputValue(),'Unsaved fixed value');
   await open();await amount.fill('');assert.equal(await apply.isDisabled(),true);await amount.fill('-1');await apply.click();const invalid=modal.getByRole('alert');await invalid.waitFor();assert.equal(await amount.getAttribute('aria-invalid'),'true');assert.equal(await amount.getAttribute('aria-describedby'),await invalid.getAttribute('id'));await focused(amount);assert.equal(requests.length,0);
   await unit.selectOption('cm');await amount.fill('210');await saveLength({value:2100,unit:'mm'},{value:210,unit:'cm'});
   assert.equal(await page.getByLabel('Tên sản phẩm',{exact:true}).inputValue(),stagedName);assert.equal(await page.getByLabel(/Tóm tắt bảo hành/).inputValue(),stagedWarranty);
   assert.equal(await fixedRaw.inputValue(),'Unsaved fixed value');assert.equal(await fixedScope.getByRole('button',{name:'Lưu thuộc tính',exact:true}).isDisabled(),true);
   await open();assert.equal(await amount.inputValue(),'2100');assert.equal(await unit.inputValue(),'mm');await amount.fill('0');await saveLength({value:0,unit:'mm'},{value:0,unit:'mm'});
   await open();assert.equal(await amount.inputValue(),'0');await modal.getByLabel('Bỏ chiều dài tổng thể đã lưu khi lưu thay đổi',{exact:true}).check();await saveLength(null,null);
   const beforeExternal=await stored();
   await open();await amount.fill('2200');
   const external=await call(actor,'PUT',measurePath,{revision:beforeExternal.revision,overallLength:{value:205,unit:'cm'}});assert.deepEqual(external.measurements,{overallLength:{value:2050,unit:'mm'}});
   const stale=page.waitForResponse(r=>r.url()===api+measurePath&&r.request().method()==='PUT');await apply.click();assert.equal((await stale).status(),409);
   await modal.getByRole('alert').filter({hasText:'STALE_PRODUCT_MODEL'}).waitFor();assert.equal(await apply.isDisabled(),true);assert.equal(requests.length,4);assert.deepEqual(await stored(),external);
   const retry=page.waitForResponse(r=>r.url()===api+measurePath&&r.request().method()==='GET');await modal.getByRole('button',{name:'Tải lại kích thước',exact:true}).click();assert.equal((await retry).status(),200);
   await amount.waitFor();await page.waitForFunction(()=>[...document.querySelectorAll('dialog button')].some(e=>e.textContent.trim()==='Lưu kích thước'&&!e.disabled));assert.equal(await amount.inputValue(),'2050');assert.equal(await unit.inputValue(),'mm');await cancel.click();await closed();assert.equal(requests.length,4);assert.deepEqual(await stored(),external);
   // The explicit parent save uses the authoritative refreshed product revision
   // without losing staged name/warranty or silently saving the fixed field.
   assert.equal(await fixedRaw.inputValue(),'Unsaved fixed value');assert.equal(await fixedScope.getByRole('button',{name:'Lưu thuộc tính',exact:true}).isDisabled(),true);
   const parentAck=page.waitForResponse(r=>r.url()===api+root&&r.request().method()==='PUT');
   await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();assert.equal((await parentAck).status(),200);await page.getByRole('heading',{name:stagedName,exact:true}).waitFor();
   assert.equal(parentRequests.length,1);assert.equal(parentRequests[0].revision,external.revision);assert.equal(parentRequests[0].preserve_variants,true);
   const saved=await parent();assert.equal(saved.name,stagedName);assert.equal(saved.warranty_summary,stagedWarranty);assert.deepEqual((await stored()).measurements,external.measurements);assert.deepEqual(await call(staff,'GET',root+'/fixed-values'),fixedBefore);assert.deepEqual((await call(staff,'GET',root+'/typed-variants')).variants,variantsBefore);
   await open();await amount.fill('9999');await page.evaluate(()=>{location.hash='#/admin/products';});await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();assert.equal(requests.length,4);assert.equal(parentRequests.length,1);assert.deepEqual((await stored()).measurements,external.measurements);
   // A held real successful response may arrive after navigation. An explicit
   // PUT was sent once, but the departed editor must not steal newer focus.
   if(width===720){
    await page.goto(route);await page.getByRole('heading',{name:stagedName,exact:true}).waitFor();await open();assert.equal(await amount.inputValue(),'2050');await amount.fill('2060');
    let release,seen;const gate=new Promise(r=>release=r),received=new Promise(r=>seen=r);
    const held=async r=>{if(r.request().method()!=='PUT'){await r.continue();return;}try{const response=await r.fetch({timeout:15000});seen(response.status());await gate;await r.fulfill({response});}catch(e){seen(String(e));await r.abort().catch(()=>{});}};
    await page.route(api+measurePath,held);
    try{
     await apply.click();assert.equal(await received,200);await page.keyboard.press('Escape');assert.equal(await modal.isVisible(),true);
     await page.evaluate(()=>{location.hash='#/admin/products';});await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
     const next=page.getByRole('link',{name:'Thêm sản phẩm',exact:true});await next.focus();await focused(next);
     const response=page.waitForResponse(r=>r.url()===api+measurePath&&r.request().method()==='PUT');release();assert.equal((await response).status(),200);await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));await focused(next);assert.equal(await modal.count(),0);assert.equal(requests.length,5);assert.deepEqual((await stored()).measurements,{overallLength:{value:2060,unit:'mm'}});
    }finally{release();await page.unroute(api+measurePath,held);}
   }
   // Terminal products retain their canonical measurement but no edit opener.
   await page.goto(route);await page.getByRole('heading',{name:stagedName,exact:true}).waitFor();
   await page.getByText('Sẵn sàng đăng bán',{exact:true}).waitFor();await page.getByRole('button',{name:'Đăng bán',exact:true}).click();await page.getByRole('region',{name:'Xác nhận vòng đời'}).getByRole('button',{name:'Xác nhận',exact:true}).click();
   await page.getByRole('button',{name:'Ngừng kinh doanh',exact:true}).waitFor();await page.getByRole('button',{name:'Ngừng kinh doanh',exact:true}).click();await page.getByRole('region',{name:'Xác nhận vòng đời'}).getByRole('button',{name:'Xác nhận',exact:true}).click();
   await page.getByRole('button',{name:'Xem dữ liệu sản phẩm',exact:true}).click();await summary.waitFor();assert.equal(await opener.count(),0);
   const archived=await stored();assert.deepEqual(archived.measurements,{overallLength:{value:width===720?2060:2050,unit:'mm'}});
   await call(actor,'PUT',measurePath,{revision:archived.revision,overallLength:{value:1,unit:'mm'}},409);assert.deepEqual(await stored(),archived);
   page.off('request',collect);console.log('PASS MODEL004 measurement modal '+width+'×'+height+' DPR1, zero writes on open/Hủy/Escape/route, cm/mm/zero/clear, stale rollback/readback, parent draft and fixed/variant isolation, archived guard'+(width===720?', late response focus preserved':''));
  }

  // A stale reread must not silently rebase unsaved parent fields across an
  // unrelated actor's real metadata write, even if measurement data is intact.
  const conflictId='measurement-parent-conflict-'+key,conflictRoot='/admin/products/'+conflictId,conflictMeasure=conflictRoot+'/measurements';
  await call(staff,'POST','/admin/products',{id:conflictId,slug:conflictId,name:'Synthetic original model',category:cat.name,description:'Synthetic preserved draft',warranty_summary:'Original warranty',price_vnd:0,stock:0,status:'draft',variants:[]},201);
  const conflictParent=async()=> (await call(staff,'GET','/admin/products')).find(x=>x.id===conflictId);
  await call(staff,'PUT',conflictMeasure,{revision:(await conflictParent()).revision,overallLength:{value:2000,unit:'mm'}});
  const originalConflict=await conflictParent();
  await page.setViewportSize({width:390,height:720});await page.goto(base+'#/admin/products/'+conflictId);await page.getByRole('heading',{name:'Synthetic original model',exact:true}).waitFor();
  const localName=page.getByLabel('Tên sản phẩm',{exact:true}),localWarranty=page.getByLabel(/Tóm tắt bảo hành/);
  await localName.fill('Unsaved local name');await localWarranty.fill('Unsaved local warranty');
  await page.getByRole('button',{name:'Chỉnh sửa kích thước',exact:true}).click();
  const conflictModal=page.getByRole('dialog',{name:'Chỉnh sửa kích thước',exact:true}),conflictAmount=conflictModal.getByLabel('Chiều dài tổng thể',{exact:true});
  await conflictAmount.fill('2200');
  await call(actor,'PUT',conflictRoot,{id:conflictId,slug:conflictId,name:'Actor changed name',category:cat.name,description:originalConflict.description,warranty_summary:'Actor changed warranty',price_vnd:0,stock:0,status:'draft',variants:[],revision:originalConflict.revision});
  const actorCurrent=await conflictParent(),actorMeasure=await call(staff,'GET',conflictMeasure);
  assert.equal(actorCurrent.name,'Actor changed name');assert.equal(actorCurrent.warranty_summary,'Actor changed warranty');
  const conflictWrites=[];const trackConflict=r=>{if(r.method()==='PUT'&&(r.url()===api+conflictRoot||r.url()===api+conflictMeasure))conflictWrites.push(r.postDataJSON());};page.on('request',trackConflict);
  const conflictDenied=page.waitForResponse(r=>r.url()===api+conflictMeasure&&r.request().method()==='PUT');await conflictModal.getByRole('button',{name:'Lưu kích thước',exact:true}).click();assert.equal((await conflictDenied).status(),409);
  await conflictModal.getByRole('alert').filter({hasText:'STALE_PRODUCT_MODEL'}).waitFor();
  await conflictModal.getByRole('button',{name:'Tải lại kích thước',exact:true}).click();await conflictModal.getByRole('alert').filter({hasText:'chưa xác nhận được phiên bản thông tin sản phẩm'}).waitFor();
  assert.equal(await conflictAmount.inputValue(),'2000');assert.equal(await conflictModal.getByRole('button',{name:'Lưu kích thước',exact:true}).isDisabled(),true);assert.equal(conflictWrites.length,1);
  await conflictModal.getByRole('button',{name:'Hủy',exact:true}).click();await conflictModal.waitFor({state:'detached'});
  assert.equal(await localName.inputValue(),'Unsaved local name');assert.equal(await localWarranty.inputValue(),'Unsaved local warranty');
  const blockedSave=page.getByRole('button',{name:'Lưu thay đổi',exact:true});assert.equal(await blockedSave.isDisabled(),true);
  await page.getByRole('button',{name:'Tải lại sản phẩm và bỏ chỉnh sửa chưa lưu',exact:true}).waitFor();
  assert.equal(conflictWrites.length,1); // No UI parent PUT when known stale.
  const staleParent=await call(actor,'PUT',conflictRoot,{id:conflictId,slug:conflictId,name:'Unsaved local name',category:cat.name,description:originalConflict.description,warranty_summary:'Unsaved local warranty',price_vnd:0,stock:0,status:'draft',variants:[],revision:originalConflict.revision},409);assert.equal(staleParent.error,'STALE_PRODUCT_MODEL');
  assert.deepEqual(await conflictParent(),actorCurrent);assert.deepEqual(await call(staff,'GET',conflictMeasure),actorMeasure);
  assert.equal(await localName.inputValue(),'Unsaved local name');assert.equal(await localWarranty.inputValue(),'Unsaved local warranty');
  // A failed explicit reload cannot clear the known parent block or discard
  // staged fields. Only the subsequent successful user-chosen reload may.
  const productList=api+'/admin/products';
  const failRead=async r=>{if(r.request().method()==='GET')await r.abort('failed');else await r.continue();};
  await page.route(productList,failRead);
  try{
   const failed=page.waitForEvent('requestfailed',r=>r.url()===productList&&r.method()==='GET');
   await page.getByRole('button',{name:'Tải lại sản phẩm và bỏ chỉnh sửa chưa lưu',exact:true}).click();await failed;
   await localName.waitFor();assert.equal(await localName.inputValue(),'Unsaved local name');assert.equal(await localWarranty.inputValue(),'Unsaved local warranty');assert.equal(await blockedSave.isDisabled(),true);
  }finally{await page.unroute(productList,failRead);}
  await page.getByRole('button',{name:'Tải lại sản phẩm và bỏ chỉnh sửa chưa lưu',exact:true}).click();
  await page.getByRole('heading',{name:'Actor changed name',exact:true}).waitFor();assert.equal(await localName.inputValue(),'Actor changed name');assert.equal(await localWarranty.inputValue(),'Actor changed warranty');
  await page.waitForFunction(()=>[...document.querySelectorAll('.workspace-actions button')].some(e=>e.textContent.trim()==='Lưu thay đổi'&&!e.disabled));
  assert.deepEqual(await conflictParent(),actorCurrent);assert.equal(conflictWrites.length,1);page.off('request',trackConflict);
  console.log('PASS MODEL004 stale measurement reread never rebases unsaved parent fields over real actor metadata change; parent Save blocked with zero UI writes, stale API 409 unchanged');
  await actor.close();assert.deepEqual(errors,[]);

 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

