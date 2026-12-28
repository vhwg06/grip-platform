// Ordinary synthetic staff Catalog lifecycle/readiness browser regression, local services only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const errors=[],guest=await browser.newContext(),measures=[];
 const call=async(ctx,method,p,data,want=200)=>{const r=await ctx.request.fetch(api+p,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+p);return r.status()===204?null:await r.json();};
 for(const width of [390,1440]){
  const key=randomUUID().slice(0,8),name='Lifecycle '+key,staff=await browser.newContext({viewport:{width,height:900}}),page=await staff.newPage();page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
  const btn=n=>page.getByRole('button',{name:n,exact:true}),head=n=>page.getByRole('heading',{name:n,exact:true});
  const geometry=async(state)=>{const g=await page.evaluate(()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight}));assert.equal(g.width,width,state);measures.push({width,state,height:g.height});};
  await page.goto(base+'#/admin/products');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await head('Sản phẩm').waitFor();
  const cat=await call(staff,'POST','/admin/references',{kind:'category',code:'catalog-life-'+key,name:'Lifecycle category '+key});
  const active=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active&&x.id!==cat.id);
  const pid='lifecycle-'+key,path='/admin/products/'+pid,blank='blank-'+key,bpath='/admin/products/'+blank;
  const current=async id=>(await call(staff,'GET','/admin/products')).find(x=>x.id===id);
  const model=(id,name,category)=>({id,slug:id,name,category,description:'Synthetic original',stock:0,price_vnd:0,status:'draft',variants:[]});
  await call(staff,'POST','/admin/products',model(blank,'',cat.name),201);
  await call(staff,'PUT','/admin/references/'+cat.id,{...cat,active:false});
  const rd=await call(staff,'GET',bpath+'/readiness');const codes=rd.blockers.map(x=>x.code);
  for(const code of ['MISSING_NAME','INVALID_CATEGORY','MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT'])assert.ok(codes.includes(code),code);
  const snapshot=await current(blank);
  await page.goto(base+'#/admin/products/'+blank);await btn('Xem điều kiện đăng bán').click();await head('Chưa thể hiển thị sản phẩm').waitFor();
  const readiness=page.locator('.focused-readiness');for(const code of codes)await readiness.getByText(code,{exact:true}).waitFor();
  await readiness.getByText(rd.passed_count+'/'+rd.total_count+' điều kiện đạt',{exact:true}).waitFor();
  assert.equal(await btn('Đăng bán').count(),1);assert.equal(await btn('Đăng bán').isEnabled(),false);assert.equal(await btn('Lưu thay đổi').count(),0);await geometry('blocked');
  await readiness.getByRole('button',{name:'Sửa Tên sản phẩm',exact:true}).click();await page.getByLabel('Tên sản phẩm',{exact:true}).waitFor();assert.equal(await page.getByLabel('Tên sản phẩm',{exact:true}).inputValue(),'');
  assert.deepEqual(await current(blank),snapshot);await call(guest,'GET','/catalog/products/'+blank,undefined,404);
  await call(staff,'POST','/admin/products',model(pid,name,active.name),201);
  const def=await call(staff,'POST','/admin/references',{kind:'definition',code:'life-finish-'+key,name:'Hoàn thiện '+key,value_kind:'text'});
  const ds=await call(staff,'PUT',path+'/dimensions',{revision:0,dimensions:[{definition_id:def.id,role:'finish',values:['Natural','Dark']}]});
  const choices=await call(staff,'POST',path+'/combinations/preview',{}),made=await call(staff,'POST',path+'/combinations/generate',{revision:choices.revision,selected:choices.rows.map(x=>x.selection)});let rev=made.revision;
  const rows=(await call(staff,'GET',path+'/typed-variants')).variants;assert.equal(rows.length,2);
  const first=rows.find(row=>row.selection[def.id]==='Natural');
  for(const row of rows){rev=(await call(staff,'PUT',path+'/typed-variants/'+row.variant_id,{revision:rev,price_vnd:row.variant_id===first.variant_id?89000:99000,stock:2,active:true,...(row.variant_id===first.variant_id?{default_variant_id:first.variant_id}:{})})).revision;}
  await call(staff,'PUT',path+'/gallery',{revision:0,media:[{id:'life-'+key,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Synthetic fixture',primary_image:true}]});
  const ready=await call(staff,'GET',path+'/readiness');assert.equal(ready.ready,true);
  await page.goto(base+'#/admin/products/'+pid);await head(name).waitFor();await btn('Xem điều kiện đăng bán').click();await head('Sẵn sàng đăng bán').waitFor();await btn('Đăng bán').waitFor();
  await page.waitForFunction(()=>[...document.querySelectorAll('.focused-readiness button')].some(x=>x.textContent.trim()==='Đăng bán'&&!x.disabled));
  assert.equal(await btn('Đăng bán').count(),1);await geometry('ready');await call(guest,'GET','/catalog/products/'+pid,undefined,404);
  await btn('Đăng bán').click();await page.getByRole('region',{name:'Xác nhận vòng đời'}).waitFor();await btn('Xác nhận').click();
  const life=page.locator('.lifecycle-view');await life.getByText('SKU: '+first.sku,{exact:true}).waitFor();await life.getByText(/89\.000/).waitFor();await life.getByText(/Natural.*Dark|Dark.*Natural/).waitFor();
  assert.equal((await current(pid)).status,'published');await call(guest,'GET','/catalog/products/'+pid);assert.equal(await btn('Ngừng kinh doanh').count(),1);assert.equal(await btn('Lưu thay đổi').count(),0);await geometry('active');
  await btn('Chỉnh sửa sản phẩm').click();await page.getByLabel('Mô tả',{exact:true}).fill('Synthetic revised');await btn('Lưu thay đổi').click();await page.getByText('Đã lưu '+name+'.',{exact:true}).waitFor();assert.equal((await current(pid)).description,'Synthetic revised');
  await page.reload();await life.getByText('SKU: '+first.sku,{exact:true}).waitFor();await btn('Xem trước').click();await head('Xem trước cửa hàng').waitFor();await page.locator('.shop-info').getByText('Synthetic revised',{exact:true}).waitFor();await btn('Đóng xem trước').first().click();
  await btn('Ngừng kinh doanh').click();await btn('Xác nhận').click();await life.getByText('Đã ngừng hiển thị',{exact:true}).waitFor();await life.getByText('SKU: '+first.sku,{exact:true}).waitFor();await life.getByText(pid,{exact:true}).waitFor();
  const retained=await current(pid);assert.equal(retained.status,'archived');assert.equal(retained.slug,pid);assert.equal(retained.description,'Synthetic revised');await call(guest,'GET','/catalog/products/'+pid,undefined,404);
  assert.equal(await btn('Đăng bán').count(),0);assert.equal(await btn('Ngừng kinh doanh').count(),0);assert.equal(await btn('Lưu thay đổi').count(),0);await geometry('terminal');
  await btn('Xem dữ liệu sản phẩm').click();await page.getByLabel('Tên sản phẩm',{exact:true}).waitFor();assert.equal(await page.getByLabel('Tên sản phẩm',{exact:true}).isEnabled(),false);assert.equal(await btn('Lưu thay đổi').isEnabled(),false);assert.equal(await btn('Đăng bán').count(),0);
  await staff.close();
 }
 assert.deepEqual(errors,[]);console.log('PASS R18 focused readiness real blockers/actions counts, active saved SKU/price/options, explicit edit and actual publication, terminal archived retained/read-only guest404 '+JSON.stringify(measures));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
