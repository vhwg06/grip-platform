// BULK002 truthful per-item outcomes through ordinary staff live UI/local synthetic API.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const ctx=await browser.newContext({viewport:{width:390,height:900}}),page=await ctx.newPage();page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));const call=async(method,path,data,want=200)=>{const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const cat=(await call('GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
  const id='bulk-outcomes-'+key,path='/admin/products/'+id;
  await call('POST','/admin/products',{id,slug:id,name:'Bulk outcomes '+key,category:cat.name,description:'',price_vnd:0,stock:0,status:'draft',variants:[]},201);
  const def=await call('POST','/admin/references',{kind:'definition',code:'bulk-outcomes-'+key,name:'Outcome '+key,value_kind:'text'});
  await call('PUT',path+'/dimensions',{revision:0,dimensions:[{definition_id:def.id,role:'other',values:['One','Two']}]});
  const pre=await call('POST',path+'/combinations/preview',{}),gen=await call('POST',path+'/combinations/generate',{revision:pre.revision,selected:pre.rows.map(r=>r.selection)});
  const [a,b]=gen.results.map(r=>r.variant_id);let rev=gen.revision;
  rev=(await call('PUT',path+'/typed-variants/'+a,{revision:rev,price_vnd:90000,stock:2,active:true,default_variant_id:a})).revision;
  await call('PUT',path+'/typed-variants/'+b,{revision:rev,price_vnd:90000,stock:2,active:true});
  const original=(await call('GET',path+'/typed-variants')).variants,skuA=original.find(r=>r.variant_id===a).sku,skuB=original.find(r=>r.variant_id===b).sku;
  await page.goto(base+'#/admin/products/'+id);const boxes=page.getByLabel('Chọn phiên bản',{exact:true});await boxes.first().waitFor();await boxes.nth(0).check();await boxes.nth(1).check();
  await page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:'Đổi giá',exact:true}).click();await bulk.getByLabel('Đang chỉnh giá bán (₫)',{exact:true}).fill('0');
  const outcomes=[];page.on('response',r=>{if(r.request().method()==='PUT'&&[a,b].some(v=>r.url().endsWith('/typed-variants/'+v)))outcomes.push(r.status());});
  await bulk.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();
  const updated=page.getByRole('region',{name:'Đã cập nhật',exact:true}),skipped=page.getByRole('region',{name:'Bỏ qua',exact:true}),failed=page.getByRole('region',{name:'Thất bại',exact:true});
  await updated.getByRole('heading',{name:'Đã cập nhật (1)',exact:true}).waitFor();
  await skipped.getByRole('heading',{name:'Bỏ qua (0)',exact:true}).waitFor();assert.equal(await skipped.getByText('Không có mục.',{exact:true}).count(),1);
  await failed.getByRole('heading',{name:'Thất bại (1)',exact:true}).waitFor();assert.ok((await failed.innerText()).includes(skuA)&&(await failed.innerText()).includes('DEFAULT_VARIANT_NOT_SALE_READY'));assert.ok((await updated.innerText()).includes(skuB));
  assert.deepEqual(outcomes.sort(),[200,409]);const actual=(await call('GET',path+'/typed-variants')).variants;
  assert.equal(actual.find(x=>x.variant_id===a).price_vnd,90000);assert.equal(actual.find(x=>x.variant_id===b).price_vnd,0);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);
  console.log('PASS BULK002 explicit updated(1), skipped(0), failed(1) outcomes, actual semantic refusal and valid persistence, no invented skipped row');
  // Separate disposable fixtures for the two native popup states. Selection opens only
  // the command chooser/editor; cancellation must not send even a single mutation.
  const evidence=process.env.GRIP_DEV_EVIDENCE;
  if(evidence)require('node:fs').mkdirSync(evidence,{recursive:true});
  for(const [width,height] of [[390,560],[640,760]]){
   const productId='bulk-dialog-'+key+'-'+width,root='/admin/products/'+productId;
   await call('POST','/admin/products',{id:productId,slug:productId,name:'KIVIK Sofa',category:cat.name,description:'Synthetic bulk popup fixture',price_vnd:0,stock:0,status:'draft',variants:[]},201);
   const color=await call('POST','/admin/references',{kind:'definition',code:productId+'-finish',name:'Finish '+key+' '+width,value_kind:'text'});
   const size=await call('POST','/admin/references',{kind:'definition',code:productId+'-size',name:'Size '+key+' '+width,value_kind:'text'});
   await call('PUT',root+'/dimensions',{revision:0,dimensions:[{definition_id:color.id,role:'finish',values:['Sage','Than']},{definition_id:size.id,role:'size',values:['2 chỗ','3 chỗ']}]});
   const preview=await call('POST',root+'/combinations/preview',{});
   const wanted=preview.rows.filter(row=>!(row.selection[color.id]==='Than'&&row.selection[size.id]==='3 chỗ'));
   assert.equal(wanted.length,3);
   let revision=preview.revision;
   for(const [i,row] of wanted.entries())revision=(await call('POST',root+'/variants/create',{revision,sku:productId+'-'+i,label:row.selection[color.id]+' / '+row.selection[size.id],selection:row.selection})).revision;
   const initial=await call('GET',root+'/typed-variants');assert.equal(initial.revision,revision);
   assert.equal(initial.variants.length,3);
   for(const [i,row] of initial.variants.entries())revision=(await call('PUT',root+'/typed-variants/'+row.variant_id,{revision,price_vnd:12000000+i*100000,stock:i+2,active:true,...(i===0?{default_variant_id:row.variant_id}:{})})).revision;
   const read=()=>call('GET',root+'/typed-variants');
   const before=await read(),chosen=before.variants.filter(row=>row.label.includes('Sage')),unselected=before.variants.find(row=>row.label.includes('Than'));
   assert.equal(chosen.length,2);assert.ok(unselected);assert.ok(chosen.some(row=>row.label==='Sage / 2 chỗ')&&chosen.some(row=>row.label==='Sage / 3 chỗ'));
   const mutations=[];
   page.on('request',req=>{if(req.url().includes(root+'/')&&!['GET','HEAD'].includes(req.method()))mutations.push({method:req.method(),url:req.url(),payload:req.postDataJSON()});});
   await page.setViewportSize({width,height});await page.goto(base+'#'+root);
   const chooseRows=async()=>{for(const row of chosen)await page.locator('article.variant-record').filter({has:page.getByText(row.label,{exact:true})}).getByLabel('Chọn phiên bản',{exact:true}).check();};
   await chooseRows();
   const opener=page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}),modal=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});
   const checkFocus=async locator=>assert.equal(await locator.evaluate(el=>el===document.activeElement),true);
   async function open(){await opener.focus();await page.keyboard.press('Enter');await modal.waitFor();await checkFocus(modal.getByRole('heading',{name:'Chỉnh sửa nhiều phiên bản',exact:true}));assert.equal(await modal.evaluate(el=>el.matches(':modal')),true);}
   async function price(){if(width===390)await modal.getByRole('button',{name:'Đổi giá',exact:true}).click();return modal.getByLabel('Đang chỉnh giá bán (₫)',{exact:true});}
   async function dismissed(){await modal.waitFor({state:'hidden'});await checkFocus(opener);assert.deepEqual(await read(),before);assert.equal(mutations.length,0);for(const row of chosen)assert.equal(await page.locator('article.variant-record').filter({has:page.getByText(row.label,{exact:true})}).getByLabel('Chọn phiên bản',{exact:true}).isChecked(),true);}
   await open();await page.keyboard.press('Tab');await checkFocus(modal.getByRole('button',{name:'Đóng',exact:true}));await page.keyboard.press('Tab');await checkFocus(modal.getByRole('button',{name:width===390?'Đổi giá':'Giá bán',exact:true}));
   if(width===390){
    assert.equal(await modal.getByRole('button',{name:/Lưu thay đổi/}).count(),0);
    assert.ok((await modal.innerText()).includes('Sage / 2 chỗ')&&(await modal.innerText()).includes('Sage / 3 chỗ'));
    if(evidence)await page.screenshot({path:require('node:path').join(evidence,'801-496-actual.png')});
    await modal.getByRole('button',{name:'Xong',exact:true}).click();await dismissed();await open();
   }
   let amount=await price();await amount.fill('-1');await modal.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();
   const validation=modal.getByRole('alert').filter({hasText:'Nhập giá bán là số nguyên hợp lệ.'});await validation.waitFor();
   assert.equal(await amount.getAttribute('aria-invalid'),'true');assert.equal(await amount.getAttribute('aria-describedby'),await validation.getAttribute('id'));await checkFocus(amount);
   assert.equal(mutations.length,0);assert.deepEqual(await read(),before);
   await amount.fill('13990000');await validation.waitFor({state:'hidden'});
   if(width===640&&evidence)await page.screenshot({path:require('node:path').join(evidence,'744-1654-actual.png')});
   const rect=await modal.evaluate(el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth};});
   assert.deepEqual(rect,{x:0,y:0,w:width,h:height,dpr:1,overflow:width});
   await page.keyboard.press('Escape');await dismissed();await open();amount=await price();assert.equal(await amount.inputValue(),'0');
   await amount.fill('13990000');await modal.getByRole('button',{name:'Hủy',exact:true}).click();await dismissed();
   await open();amount=await price();await amount.fill('13990000');
   await modal.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();
   await modal.waitFor({state:'hidden'});await page.getByRole('region',{name:'Đã cập nhật',exact:true}).getByRole('heading',{name:'Đã cập nhật (2)',exact:true}).waitFor();
   assert.equal(mutations.length,2);
   const newState=await read();
   for(const [i,m] of mutations.entries()){
    assert.equal(m.method,'PUT');assert.equal(m.payload.price_vnd,13990000);assert.deepEqual(Object.keys(m.payload).sort(),['price_vnd','revision']);assert.ok(chosen.some(row=>m.url.endsWith('/'+row.variant_id)));assert.ok(m.payload.revision>=before.revision);
   }
   for(const row of before.variants){const after=newState.variants.find(v=>v.variant_id===row.variant_id);assert.deepEqual(after,{...row,price_vnd:chosen.some(v=>v.variant_id===row.variant_id)?13990000:row.price_vnd});}
   // A separately authorized synthetic edit invalidates the revision held by the
   // popup. Both selected writes must be rejected, never retried with a new
   // revision; outcome groups and canonical readback remain truthful.
   await chooseRows();await open();amount=await price();await amount.fill('14500000');
   await call('PUT',root+'/typed-variants/'+unselected.variant_id,{revision:newState.revision,price_vnd:12500000});
   const advanced=await read();assert.ok(advanced.revision>newState.revision);
   const rejected=[];const capture=r=>{if(r.url().includes(root+'/typed-variants/')&&r.request().method()==='PUT')rejected.push(r.status());};page.on('response',capture);
   await modal.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();
   await modal.waitFor({state:'hidden'});await page.getByRole('region',{name:'Thất bại',exact:true}).getByRole('heading',{name:'Thất bại (2)',exact:true}).waitFor();
   page.off('response',capture);assert.deepEqual(rejected,[409,409]);assert.equal(mutations.length,4);
   assert.deepEqual(await read(),advanced);
   console.log('PASS contextual bulk popup '+width+'×'+height+' DPR1, exact selected Sage rows, keyboard focus, Xong/Escape/Hủy zero writes, 2 price-only PUTs, stale 409×2 canonical unchanged');
  }
  assert.deepEqual(errors,[]);

 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});

