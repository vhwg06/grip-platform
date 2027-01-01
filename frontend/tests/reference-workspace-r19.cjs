// Local fake reusable Catalog reference group and Pack editing UI regression.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const btn=n=>page.getByRole('button',{name:n,exact:true});
 await page.goto(base+'#/admin/references');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await page.locator('.reference-workspace').waitFor();
 const req=async(method,p,data)=>{const r=await staff.request.fetch(api+p,{method,...(data?{data}:{})});assert.ok(r.ok(),method+' '+p+' '+r.status());return await r.json();};
 const pack=await req('POST','/admin/references',{kind:'pack',name:'Pack '+key,code:'pack-'+key,selling_unit:'bộ',base_unit:'chiếc',quantity:2});
 const def=await req('POST','/admin/references',{kind:'definition',name:'Color '+key,code:'color-'+key,value_kind:'enum'});
 const opt=await req('POST','/admin/references',{kind:'option',name:'Sage '+key,code:'sage-'+key,parent_id:def.id});
 const group=name=>page.locator('.reference-group').filter({hasText:name});
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:900});await page.goto(base+'#/admin/references');await page.reload();await page.locator('.reference-workspace').waitFor();
  await group('Quy cách bán').click();const packLink=page.getByRole('link',{name:pack.name,exact:true});await packLink.waitFor();await packLink.click();await page.getByRole('heading',{name:pack.name,exact:true}).waitFor();
  await page.getByLabel('Số lượng mỗi đơn vị').waitFor();assert.equal(await page.getByLabel('Đơn vị bán',{exact:true}).inputValue(),'bộ');assert.equal(await page.getByLabel('Đơn vị cơ sở',{exact:true}).inputValue(),'chiếc');
  const before=(await req('GET','/admin/references')).find(x=>x.id===pack.id),qty=before.quantity+1;
  assert.equal(Number(await page.getByLabel('Số lượng mỗi đơn vị').inputValue()),before.quantity);
  await page.getByLabel('Số lượng mỗi đơn vị').fill(String(qty));await btn('Lưu thay đổi').click();await page.getByText('Đã lưu '+pack.name+'.',{exact:true}).waitFor();
  const after=(await req('GET','/admin/references')).find(x=>x.id===pack.id);assert.equal(after.quantity,qty);assert.equal(after.code,pack.code);assert.equal(after.revision,before.revision+1);
  const geo=await page.locator('.reference-workspace').evaluate(e=>({a:e.querySelector('.reference-groups').getBoundingClientRect().toJSON(),b:e.querySelector('.reference-main').getBoundingClientRect().toJSON(),w:document.documentElement.scrollWidth}));assert.equal(geo.w,width);if(width===390)assert.ok(geo.b.y>=geo.a.bottom-1);else assert.ok(geo.b.x>=geo.a.right-1);
  await group('Định nghĩa thuộc tính').click();await page.getByRole('link',{name:def.name,exact:true}).waitFor();
  const link=page.locator('.option-summary').getByRole('link',{name:opt.name,exact:true});await link.waitFor();await link.click();await page.getByRole('heading',{name:opt.name,exact:true}).waitFor();assert.equal(await page.locator('.reference-form label').filter({hasText:'Định nghĩa thuộc tính'}).filter({has:page.locator('select')}).locator('select').last().inputValue(),def.id);assert.equal(await page.getByLabel('Mã ổn định').inputValue(),opt.code);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 // Existing category hierarchy edit is a focused route-bound popup. The
 // real category vocabulary remains versioned, including stable code/kind
 // and all fields omitted by the two visual reference examples.
 const category=await req('POST','/admin/references',{kind:'category',code:'category-popup-'+key,name:'Nội thất',position:1,parent_id:null,active:true,description:''});
 const otherParent=await req('POST','/admin/references',{kind:'category',code:'category-parent-'+key,name:'Category parent '+key});
 const child=await req('POST','/admin/references',{kind:'category',code:'category-child-'+key,name:'Category child '+key,parent_id:category.id});
 await req('POST','/admin/products',{id:'category-popup-product-'+key,slug:'category-popup-product-'+key,name:'Category popup draft '+key,category:category.name,description:'Synthetic reference use',price_vnd:0,stock:0,status:'draft',variants:[]});
 const route='/admin/references/'+category.id,categoryUrl=api+route,readCategory=async()=>(await req('GET','/admin/references')).find(x=>x.id===category.id);
 const initial=await readCategory();assert.ok(initial.ever_used&&initial.active);
 const writes=[];page.on('request',r=>{if(r.url()===categoryUrl&&!['GET','HEAD','OPTIONS'].includes(r.method()))writes.push({method:r.method(),body:r.postDataJSON()});});
 const modal=page.getByRole('dialog',{name:'Danh mục: Nội thất',exact:true}),title=modal.getByRole('heading',{name:'Danh mục: Nội thất',exact:true}),save=modal.getByRole('button',{name:'Lưu thay đổi',exact:true}),cancel=modal.getByRole('button',{name:'Hủy',exact:true});
 const categoryName=modal.getByLabel('Tên hiển thị',{exact:true}),description=modal.getByLabel('Mô tả',{exact:true}),position=modal.getByLabel('Vị trí hiển thị',{exact:true}),active=modal.getByRole('checkbox',{name:'Đang dùng cho phép gán mới',exact:true}),parent=modal.locator('label').filter({hasText:'Danh mục cha'}).locator('select');
 const categoryLink=page.getByRole('link',{name:category.name,exact:true});
 const editLink=page.locator('.queue-row').filter({has:categoryLink}).getByRole('link',{name:'Chỉnh sửa',exact:true});
 const openCategory=async(opener=categoryLink)=>{await opener.focus();await page.keyboard.press('Enter');await modal.waitFor();assert.equal(await modal.evaluate(e=>e.matches(':modal')),true);await title.waitFor();await page.waitForFunction(()=>document.activeElement?.id==='category-title');};
 const closed=async(action='name')=>{await modal.waitFor({state:'hidden'});await categoryLink.waitFor();await page.waitForFunction(({id,action})=>document.activeElement?.getAttribute('data-reference-row')===id&&document.activeElement?.getAttribute('data-reference-action')===action,{id:category.id,action});};
 const evidence=process.env.GRIP_DEV_EVIDENCE;
 for(const [width,height] of [[390,700],[720,760]]){
  await page.setViewportSize({width,height});await page.goto(base+'#/admin/references');await page.locator('.reference-workspace').waitFor();await page.locator('.reference-group').filter({has:page.getByText('Danh mục',{exact:true})}).click();
  await openCategory();
  assert.equal(await categoryName.inputValue(),category.name);assert.equal(await position.inputValue(),'1');assert.equal(await parent.locator('option:checked').innerText(),'Không có');
  assert.equal(await active.isChecked(),true);assert.equal(await modal.getByLabel('Mã ổn định',{exact:true}).inputValue(),category.code);assert.equal(await modal.getByLabel('Mã ổn định',{exact:true}).evaluate(e=>e.readOnly),true);
  assert.equal(await modal.locator('label').filter({hasText:'Loại bản ghi'}).locator('select').isDisabled(),true);
  const geo=await modal.evaluate(e=>({rect:e.getBoundingClientRect().toJSON(),footer:e.querySelector('.category-footer').getBoundingClientRect().toJSON(),viewport:[innerWidth,innerHeight],dpr:devicePixelRatio,scrollWidth:document.documentElement.scrollWidth}));
  assert.equal(geo.rect.width,width);assert.equal(geo.rect.height,height);assert.ok(geo.footer.bottom<=height&&geo.footer.top>=0&&geo.scrollWidth===width);
  if(evidence){require('node:fs').mkdirSync(evidence,{recursive:true});await page.screenshot({path:evidence+'/category-'+width+'.png',animations:'disabled'});}
  await categoryName.fill('Local discarded category');await categoryName.press('Enter');assert.equal(await modal.isVisible(),true);assert.equal(writes.length,0);
  await modal.getByRole('button',{name:'Tạm ngưng danh mục',exact:true}).click();assert.equal(await active.isChecked(),false);
  if(width===390)await page.keyboard.press('Escape');else await cancel.click();
  await closed();assert.equal(writes.length,0);assert.deepEqual(await readCategory(),initial);
  await openCategory(editLink);assert.equal(await categoryName.inputValue(),category.name);assert.equal(await active.isChecked(),true);
  await page.goBack();await closed('edit');assert.equal(writes.length,0);
 }
 // Deep-link and real backend descendant cycle guard. Correction must remain
 // editable and a single explicit successful save reports fresh canonical state.
 await page.goto(base+'#'+route);await modal.waitFor();await parent.selectOption(child.id);
 let response=page.waitForResponse(r=>r.url()===categoryUrl&&r.request().method()==='PUT');await save.click();assert.equal((await response).status(),422);
 await modal.getByRole('alert').filter({hasText:'CATEGORY_HIERARCHY_CYCLE'}).waitFor();assert.equal(await save.isEnabled(),true);assert.deepEqual(await readCategory(),initial);
 await parent.selectOption(otherParent.id);await position.fill('2');await description.fill('Saved category description');
 response=page.waitForResponse(r=>r.url()===categoryUrl&&r.request().method()==='PUT');await save.focus();await page.keyboard.press('Enter');assert.equal((await response).status(),200);
 await modal.getByRole('status').filter({hasText:'Đã lưu Nội thất.'}).waitFor();
 const saved=await readCategory();assert.equal(saved.revision,initial.revision+1);assert.equal(saved.parent_id,otherParent.id);assert.equal(saved.position,2);assert.equal(saved.description,'Saved category description');assert.equal(saved.code,initial.code);assert.equal(saved.ever_used,true);
 assert.equal(writes.length,2);assert.equal(writes[0].body.revision,initial.revision);assert.equal(writes[1].body.revision,initial.revision);
 // Actual distinct synthetic admin principal updates while our old revision
 // is staged; no automatic overwrite/retry, explicit fresh read only.
 const actor=await browser.newContext();
 try{
  assert.ok(process.env.QA_STAFF_EMAIL&&process.env.QA_STAFF_PASSWORD,'Requires normal disposable second admin fixture');
  assert.equal((await actor.request.post(api+'/admin/session',{data:{email:process.env.QA_STAFF_EMAIL,password:process.env.QA_STAFF_PASSWORD}})).status(),204);
  await categoryName.fill('Stale local category name');
  const external=await actor.request.put(categoryUrl,{data:{...saved,description:'External actor description'}});assert.equal(external.status(),200);const authoritative=await external.json();
  response=page.waitForResponse(r=>r.url()===categoryUrl&&r.request().method()==='PUT');await save.click();assert.equal((await response).status(),409);
  const stale=modal.getByRole('alert').filter({hasText:'STALE_REFERENCE'});await stale.waitFor();assert.equal(await save.isDisabled(),true);assert.equal(await categoryName.inputValue(),'Stale local category name');assert.deepEqual(await readCategory(),authoritative);
  await modal.getByRole('button',{name:'Đọc lại và bỏ chỉnh sửa đang nhập',exact:true}).click();await modal.getByRole('status').filter({hasText:'Đã đọc lại danh mục hiện tại.'}).waitFor();
  assert.equal(await categoryName.inputValue(),category.name);assert.equal(await description.inputValue(),'External actor description');assert.equal(await save.isEnabled(),true);assert.equal(writes.length,3);assert.equal(writes[2].body.revision,saved.revision);
  await modal.getByRole('button',{name:'Tạm ngưng danh mục',exact:true}).click();assert.equal(await active.isChecked(),false);assert.equal(writes.length,3);
  await cancel.click();await closed();assert.deepEqual(await readCategory(),authoritative);
 }finally{await actor.close();}
 console.log('PASS category existing native edit 390x700/720x760 DPR1, stable used code/kind, no implicit/cancel/Back writes, real hierarchy cycle422, authorized reparent/order readback, distinct actor stale409 no retry/overwrite and explicit fresh read.');
 assert.deepEqual(errors,[]);console.log('PASS R19 reusable reference groups, true selected Pack editor, versioned quantity save preserving code, nested enum option actual parent and responsive split/stack 390/1440.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
