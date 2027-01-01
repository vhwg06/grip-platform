// R18 private preview structural/semantic regression; synthetic localhost only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const url=new URL(process.env.GRIP_TEST_WEB);assert.equal(url.hostname,'127.0.0.1');const base=url.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8),name='Preview model '+key,pid='preview-r18-'+key,p='/admin/products/'+pid;
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),guest=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const call=async(ctx,method,q,data,want=200)=>{const r=await ctx.request.fetch(api+q,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+q);return r.status()===204?null:await r.json();};
 await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
 const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
 await call(staff,'POST','/admin/products',{id:pid,slug:pid,name,category:cat.name,description:'Saved preview description',warranty_summary:'Synthetic warranty 12 months',price_vnd:0,stock:0,status:'draft',variants:[]},201);
 const ref=async(code,label,kind='text')=>call(staff,'POST','/admin/references',{kind:'definition',code:code+'-'+key,name:label+' '+key,value_kind:kind,...(kind==='number'?{unit:'mm'}:{})});
 const color=await ref('finish','Finish'),size=await ref('size','Size'),fixed=await ref('fixed','Material'),tech=await ref('technical','Depth','number');
 const product=async()=> (await call(staff,'GET','/admin/products')).find(x=>x.id===pid);
 await call(staff,'PUT',p+'/fixed-values/'+fixed.id,{revision:(await product()).revision,value:'Synthetic fabric'});
 let r=(await call(staff,'PUT',p+'/dimensions',{revision:0,dimensions:[{definition_id:color.id,role:'finish',values:['Sage','Than']},{definition_id:size.id,role:'size',values:['2 chỗ','3 chỗ']}]})).revision;
 const choices=(await call(staff,'POST',p+'/combinations/preview',{})).rows;
 const picked=choices.filter(x=>!(x.selection[color.id]==='Than'&&x.selection[size.id]==='2 chỗ'));
 const made=await call(staff,'POST',p+'/combinations/generate',{revision:r,selected:picked.map(x=>x.selection)});r=made.revision;
 const rows=(await call(staff,'GET',p+'/typed-variants')).variants;
 const def=rows.find(x=>x.selection[color.id]==='Sage'&&x.selection[size.id]==='3 chỗ'),other=rows.find(x=>x.selection[color.id]==='Than'&&x.selection[size.id]==='3 chỗ');
 for(const row of rows){r=(await call(staff,'PUT',p+'/typed-variants/'+row.variant_id,{revision:r,price_vnd:row.variant_id===other.variant_id?120000:100000,stock:2,active:true,...(row.variant_id===def.variant_id?{default_variant_id:def.variant_id}:{})})).revision;}
 r=(await call(staff,'PUT',p+'/technical-definitions',{revision:r,definition_ids:[tech.id]})).revision;
 r=(await call(staff,'PUT',p+'/typed-variants/'+other.variant_id+'/technical',{revision:r,values:{[tech.id]:{amount:20,unit:'cm'}}})).revision;
 const main='/assets/storefront/21a9cbcb40e42432.webp',alt='/assets/storefront/d17bb3947f042c85.webp';
 const gallery=await call(staff,'PUT',p+'/gallery',{revision:0,media:[{id:'main-'+key,path:main,alt:'Synthetic main',primary_image:true},{id:'alternate-'+key,path:alt,alt:'Synthetic alternate',primary_image:false}]});
 await call(staff,'PUT',p+'/typed-variants/'+other.variant_id+'/gallery',{revision:gallery.revision,images:[{media_id:'alternate-'+key,primary_image:true}]});
 const snapshot=await product(),projection=await call(staff,'GET',p+'/storefront-preview');assert.equal(projection.default_variant.id,def.variant_id);assert.equal(projection.variants.length,3);
 assert.equal(projection.variants.some(v=>v.typed_selection[color.id]==='Than'&&v.typed_selection[size.id]==='2 chỗ'),false);
 const sageTwo=rows.find(x=>x.selection[color.id]==='Sage'&&x.selection[size.id]==='2 chỗ');assert.ok(sageTwo);
 const evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});const measures=[];
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:900});await page.goto(base+'#/admin/products/'+pid);await page.getByRole('heading',{name,exact:true}).waitFor();
  await page.getByLabel('Mô tả',{exact:true}).fill('Unsaved local editor text');
  await page.getByRole('button',{name:'Xem trước',exact:true}).click();await page.getByRole('heading',{name:'Xem trước cửa hàng',exact:true}).waitFor();
  await page.locator('.shop-info').getByText('Saved preview description',{exact:true}).waitFor();assert.equal(await page.getByText('Unsaved local editor text',{exact:true}).count(),0);
  assert.equal(await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).count(),0);assert.equal(await page.getByRole('button',{name:'Đăng bán',exact:true}).count(),0);
  const layout=page.locator('.preview-layout'),shop=layout.locator('.shop-info'),rail=layout.locator('.current-data');
  await shop.getByText('SKU: '+def.sku,{exact:true}).waitFor();
  assert.match(await shop.locator('.preview-price').innerText(),/100\.000/);await rail.getByText(def.sku,{exact:true}).waitFor();assert.equal(await layout.locator('.hero').getAttribute('src'),main);
  await shop.getByText('Synthetic warranty 12 months',{exact:true}).waitFor();await rail.getByText('Synthetic fabric',{exact:true}).waitFor();
  const geometry=await layout.evaluate(e=>{const a=e.querySelector('.shopper-preview').getBoundingClientRect(),b=e.querySelector('.current-data').getBoundingClientRect();return {a:a.toJSON(),b:b.toJSON(),height:document.documentElement.scrollHeight,width:document.documentElement.scrollWidth};});
  assert.equal(geometry.width,width);assert.ok(geometry.height<(width===390?2600:1800));if(width===390)assert.ok(geometry.b.y>=geometry.a.bottom-1);else assert.ok(geometry.b.x>=geometry.a.right-1);
  measures.push({width,height:geometry.height});if(evidence)await page.screenshot({path:path.join(evidence,width+'-preview-default.png'),fullPage:true});
  await shop.getByRole('button',{name:'Than',exact:true}).click();await shop.getByText('SKU: '+other.sku,{exact:true}).waitFor();assert.match(await shop.locator('.preview-price').innerText(),/120\.000/);assert.equal(await layout.locator('.hero').getAttribute('src'),alt);await rail.getByText('200 mm',{exact:true}).waitFor();if(evidence)await page.screenshot({path:path.join(evidence,width+'-preview-other.png'),fullPage:true});
  // The absent Than/2 chỗ combination must not be selectable. Change a
  // valid Sage/2 chỗ prefix to Than so incompatible downstream selection
  // clears explicitly, without silently selecting Than/3 chỗ or retaining stale price/SKU.
  const two=shop.getByRole('button',{name:'2 chỗ',exact:true}),three=shop.getByRole('button',{name:'3 chỗ',exact:true});
  assert.equal(await two.isDisabled(),true);assert.equal(await two.getAttribute('aria-pressed'),'false');
  await shop.getByRole('button',{name:'Sage',exact:true}).click();assert.equal(await two.isEnabled(),true);
  await two.click();await shop.getByText('SKU: '+sageTwo.sku,{exact:true}).waitFor();assert.equal(await two.getAttribute('aria-pressed'),'true');
  await shop.getByRole('button',{name:'Than',exact:true}).click();
  await shop.getByText('Chọn đầy đủ các tùy chọn để xem phiên bản.',{exact:true}).waitFor();
  assert.equal(await two.isDisabled(),true);assert.equal(await two.getAttribute('aria-pressed'),'false');assert.equal(await three.isEnabled(),true);assert.equal(await three.getAttribute('aria-pressed'),'false');
  await shop.getByText('Chưa có giá',{exact:true}).waitFor();await rail.getByText('Chưa có SKU',{exact:true}).waitFor();assert.equal(await layout.locator('.hero').getAttribute('src'),main);assert.equal(await shop.getByText('SKU: '+other.sku,{exact:true}).count(),0);assert.equal(await shop.getByText('SKU: '+sageTwo.sku,{exact:true}).count(),0);if(evidence)await page.screenshot({path:path.join(evidence,width+'-preview-incomplete.png'),fullPage:true});
  await three.click();await shop.getByText('SKU: '+other.sku,{exact:true}).waitFor();assert.match(await shop.locator('.preview-price').innerText(),/120\.000/);
  await page.getByRole('button',{name:'Đóng xem trước',exact:true}).click();await page.getByLabel('Mô tả',{exact:true}).waitFor();assert.equal(await page.getByLabel('Mô tả',{exact:true}).inputValue(),'Unsaved local editor text');
  assert.deepEqual(await product(),snapshot);assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);
 }
 assert.deepEqual(errors,[]);console.log('PASS R18 focused private preview actual default/resolved/disabled combination and incomplete prefix recovery, saved metadata/technical/media and no implicit price/SKU, unsaved editor retained, immutable Draft/private at 390/1440 '+JSON.stringify(measures));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

