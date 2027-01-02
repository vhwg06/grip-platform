// Production-build-compatible Catalog summary regression. Local synthetic staff data only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8),id='scope-'+key,p='/admin/products/'+id,name='Scope '+key;
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext({viewport:{width:390,height:900}}),guest=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const button=n=>page.getByRole('button',{name:n,exact:true});const call=async(ctx,method,q,data,want=200)=>{const r=await ctx.request.fetch(api+q,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+q);return r.status()===204?null:await r.json();};
 await page.goto(base+'#/admin/products');await button('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await button('Đăng nhập').click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
 const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
 await call(staff,'POST','/admin/products',{id,slug:id,name,category:cat.name,description:'Synthetic scope model',warranty_summary:'Existing warranty',price_vnd:0,stock:0,status:'draft',variants:[]},201);
 const ref=(code,label,value_kind='text')=>call(staff,'POST','/admin/references',{kind:'definition',code:code+'-'+key,name:label+' '+key,value_kind,...(value_kind==='number'?{unit:'mm'}:{})});
 const color=await ref('scope-color','Color'),fixed=await ref('scope-material','Material'),tech=await ref('scope-depth','Depth','number');
 const pack=await call(staff,'POST','/admin/references',{kind:'pack',code:'scope-pack-'+key,name:'Scope Pack '+key,selling_unit:'Bộ',quantity:2,base_unit:'Chiếc'});
 const product=async()=>(await call(staff,'GET','/admin/products')).find(x=>x.id===id);
 await call(staff,'PUT',p+'/fixed-values/'+fixed.id,{revision:(await product()).revision,value:'Synthetic fabric'});
 let rev=(await call(staff,'PUT',p+'/dimensions',{revision:0,dimensions:[{definition_id:color.id,role:'finish',values:['Sage','Than']}]})).revision;
 const preview=await call(staff,'POST',p+'/combinations/preview',{}),generated=await call(staff,'POST',p+'/combinations/generate',{revision:rev,selected:preview.rows.map(r=>r.selection)});rev=generated.revision;
 const rows=(await call(staff,'GET',p+'/typed-variants')).variants,first=rows.find(v=>v.selection[color.id]==='Sage');
 await call(staff,'PUT',p+'/typed-variants/'+first.variant_id,{revision:rev,price_vnd:155000,stock:3,active:true,default_variant_id:first.variant_id});
 rev=(await call(staff,'GET',p+'/typed-variants')).revision;await call(staff,'PUT',p+'/technical-definitions',{revision:rev,definition_ids:[tech.id]});
 const photo='/assets/storefront/21a9cbcb40e42432.webp';await call(staff,'PUT',p+'/gallery',{revision:0,media:[{id:'scope-main-'+key,path:photo,alt:'Synthetic scope image',primary_image:true}]});
 await page.goto(base+'#/admin/products/'+id);await page.getByRole('heading',{name,exact:true}).waitFor();
 const scope=page.locator('.catalog-scope'),summary=scope.locator('summary');await summary.waitFor();assert.equal(await scope.evaluate(e=>e.open),false);
 await summary.focus();await page.keyboard.press('Enter');await scope.getByRole('heading',{name:'Thông tin nhanh',exact:true}).waitFor();
 const counts=async()=>scope.locator('.scope-counts').evaluate(e=>Object.fromEntries([...e.querySelectorAll('dt')].map(x=>[x.textContent,x.nextElementSibling.textContent])));
 assert.deepEqual(await counts(),{'Phiên bản':'2','Nhóm lựa chọn':'1','Ảnh thư viện':'1','Quy cách bán khác nhau':'0'});
 await scope.getByText(first.label,{exact:true}).waitFor();await scope.getByText('Synthetic fabric',{exact:true}).waitFor();await scope.getByText(color.name,{exact:true}).waitFor();await scope.getByText('Kỹ thuật: '+tech.name,{exact:true}).waitFor();assert.ok(await scope.getByText('Tồn kho · Khuyến mãi',{exact:true}).isVisible());
 // Bulk Pack uses existing normal SKU editor, summary updates from successful server save.
 const variant=page.locator('article.variant-record').filter({hasText:first.label});await variant.getByLabel('Chọn phiên bản',{exact:true}).check();await page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:/^(Đổi )?[Đđ]óng gói$/}).click();await bulk.getByLabel('Quy cách bán',{exact:true}).selectOption(pack.id);await bulk.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 1 phiên bản',exact:true}).click();
 await page.getByText('Kết quả từng phiên bản (1)',{exact:true}).waitFor();await page.waitForFunction(()=>[...document.querySelectorAll('.catalog-scope dt')].some(x=>x.textContent==='Quy cách bán khác nhau'&&x.nextElementSibling.textContent==='1'));
 const now=(await call(staff,'GET',p+'/typed-variants')).variants;assert.equal(now.find(r=>r.variant_id===first.variant_id).pack,pack.name);assert.equal(now.length,2);assert.equal(now.filter(v=>v.active).length,1);
 // True saved summary stays visible across widths and does not mutate anything.
 const before=await product();
 await page.setViewportSize({width:1440,height:900});await page.waitForFunction(()=>document.querySelector('.catalog-scope')?.open===true);
 // The responsive disclosure may already be open while its saved projection refreshes.
 // Await the actual heading, not just the details open state; keep the visibility assertion.
 const dataScopeHeading=scope.getByRole('heading',{name:'Phạm vi dữ liệu',exact:true});
 try{
  await dataScopeHeading.waitFor({state:'visible'});
  assert.ok(await scope.getByRole('heading',{name:'Phạm vi dữ liệu',exact:true}).isVisible());
  assert.equal(await page.evaluate(()=>matchMedia('(min-width:761px)').matches),true);
  assert.equal(await scope.evaluate(e=>e.open),true);
  assert.ok(await scope.getByRole('heading',{name:'Thông tin nhanh',exact:true}).isVisible());
  assert.deepEqual(await counts(),{'Phiên bản':'2','Nhóm lựa chọn':'1','Ảnh thư viện':'1','Quy cách bán khác nhau':'1'});
  assert.equal(await scope.getByRole('status').count(),0);assert.equal(await scope.getByRole('alert').count(),0);
 }catch(e){
  const readiness=await page.evaluate(()=>{const rail=document.querySelector('.catalog-scope');return {desktop:matchMedia('(min-width:761px)').matches,rail:!!rail,open:rail?.open===true,pending:!!rail?.querySelector('[role=status]'),alert:!!rail?.querySelector('[role=alert]'),counts:rail?.querySelectorAll('.scope-counts dt').length===4,headings:rail?.querySelectorAll('.scope-card h2').length===2};}).catch(()=>null);
  if(readiness)console.log('R27 desktop scope readiness (failure only)',readiness);
  throw e;
 }
 for(const width of [390,1440]){await page.setViewportSize({width,height:900});if(width===390){await page.waitForFunction(()=>!document.querySelector('.catalog-scope')?.open);await summary.click();}await scope.getByRole('heading',{name:'Thông tin nhanh',exact:true}).waitFor();assert.equal((await counts())['Quy cách bán khác nhau'],'1');assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);}
 assert.deepEqual(await product(),before);await call(guest,'GET','/catalog/products/'+id,undefined,404);assert.deepEqual(errors,[]);console.log('PASS R27 actual stored scope counts include inactive SKU, real fixed/dimensions/technical/default, Pack mutation refresh, keyboard mobile disclosure, desktop open, no overflow and unchanged private product 390/1440');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
