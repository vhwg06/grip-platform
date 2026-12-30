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
  const bulk=page.locator('#product-variants .bulk');await bulk.getByLabel('Giá hàng loạt (₫)',{exact:true}).fill('0');
  const outcomes=[];page.on('response',r=>{if(r.request().method()==='PUT'&&[a,b].some(v=>r.url().endsWith('/typed-variants/'+v)))outcomes.push(r.status());});
  await bulk.getByRole('button',{name:'Áp dụng cho 2 phiên bản',exact:true}).click();
  const updated=page.getByRole('region',{name:'Đã cập nhật',exact:true}),skipped=page.getByRole('region',{name:'Bỏ qua',exact:true}),failed=page.getByRole('region',{name:'Thất bại',exact:true});
  await updated.getByRole('heading',{name:'Đã cập nhật (1)',exact:true}).waitFor();
  await skipped.getByRole('heading',{name:'Bỏ qua (0)',exact:true}).waitFor();assert.equal(await skipped.getByText('Không có mục.',{exact:true}).count(),1);
  await failed.getByRole('heading',{name:'Thất bại (1)',exact:true}).waitFor();assert.ok((await failed.innerText()).includes(skuA)&&(await failed.innerText()).includes('DEFAULT_VARIANT_NOT_SALE_READY'));assert.ok((await updated.innerText()).includes(skuB));
  assert.deepEqual(outcomes.sort(),[200,409]);const actual=(await call('GET',path+'/typed-variants')).variants;
  assert.equal(actual.find(x=>x.variant_id===a).price_vnd,90000);assert.equal(actual.find(x=>x.variant_id===b).price_vnd,0);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);
  console.log('PASS BULK002 explicit updated(1), skipped(0), failed(1) outcomes, actual semantic refusal and valid persistence, no invented skipped row');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});

