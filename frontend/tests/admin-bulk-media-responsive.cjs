// Developer responsive regression: ordinary staff routes and live Chromium only.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_URL||process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');
 const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:900}}),page=await ctx.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));page.setDefaultTimeout(20000);
  const call=async(method,path,data,want=200)=>{const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const cat=(await call('GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
  const pid='responsive-media-'+key,p='/admin/products/'+pid;
  await call('POST','/admin/products',{id:pid,slug:pid,name:'Responsive media '+key,category:cat.name,description:'',price_vnd:0,stock:0,status:'draft',variants:[]},201);
  const def=await call('POST','/admin/references',{kind:'definition',code:'responsive-media-'+key,name:'Responsive '+key,value_kind:'text'});
  const dim=await call('PUT',p+'/dimensions',{revision:0,dimensions:[{definition_id:def.id,role:'other',values:['One','Two']}]});
  const pre=await call('POST',p+'/combinations/preview',{});let revision=dim.revision;
  for(let i=0;i<2;i++){const created=await call('POST',p+'/variants/create',{revision,sku:'responsive-'+key+'-'+i+'-'.concat('x'.repeat(75)),label:'Variant '+(i+1),selection:pre.rows[i].selection});revision=created.revision;}
  const rows=(await call('GET',p+'/typed-variants')).variants;assert.ok(rows.every(r=>r.sku.length>80));
  const photos=['A','B'].map((letter,i)=>({id:'responsive-'+letter.toLowerCase()+'-'+key,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Ảnh '+letter+' '+key+' '+letter.repeat(30),primary_image:i===0}));
  await call('PUT',p+'/gallery',{revision:0,media:photos});
  await page.goto(base+'#/admin/products/'+pid);await page.getByRole('heading',{name:'Responsive media '+key,exact:true}).waitFor();
  const boxes=page.getByLabel('Chọn phiên bản',{exact:true});await boxes.first().waitFor();await boxes.nth(0).check();await boxes.nth(1).check();
  await page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:'Ảnh',exact:true}).click();
  const groups=rows.map(row=>bulk.getByRole('group',{name:row.sku,exact:true}));
  for(const group of groups){
   assert.equal(await group.count(),1);await group.getByLabel('Gán ảnh riêng cho phiên bản',{exact:true}).check();
   for(const photo of photos){const box=group.getByLabel(photo.alt,{exact:true});assert.equal(await box.count(),1);await box.check();}
   assert.equal(await group.locator('select').count(),1);
   assert.equal(await group.getByRole('button',{name:'↑',exact:true}).count(),2);assert.equal(await group.getByRole('button',{name:'↓',exact:true}).count(),2);
  }
  const report=[];
  for(const width of [390,320,768,1440]){
   await page.setViewportSize({width,height:900});await page.evaluate(()=>new Promise(requestAnimationFrame));
   const measure=await bulk.evaluate(root=>({inner:innerWidth,scroll:document.documentElement.scrollWidth,groups:[...root.querySelectorAll('fieldset.bulk-media-row')].map(f=>({left:f.getBoundingClientRect().left,right:f.getBoundingClientRect().right,width:f.getBoundingClientRect().width,scroll:f.scrollWidth,client:f.clientWidth,controls:[...f.querySelectorAll('input,select,button')].map(c=>({left:c.getBoundingClientRect().left,right:c.getBoundingClientRect().right,width:c.getBoundingClientRect().width}))}))}));
   report.push({width,scroll:measure.scroll});assert.equal(measure.scroll,width,'document overflow '+JSON.stringify(measure));
   assert.equal(measure.groups.length,2);
   for(const group of measure.groups){assert.ok(group.left>=0&&group.right<=width+1&&group.scroll<=group.client+1,'fieldset overflow '+JSON.stringify(group));for(const c of group.controls)assert.ok(c.left>=group.left-1&&c.right<=group.right+1&&c.width>0,'clipped control '+JSON.stringify(c));}
   // Start at beginning of bulk section, tab through named unique image controls.
   await bulk.getByRole('button',{name:'Ảnh',exact:true}).focus();const seen=new Set();
   for(let k=0;k<40&&seen.size<4;k++){await page.keyboard.press('Tab');const info=await page.evaluate(()=>{const e=document.activeElement,f=e?.closest('fieldset');return f&&e instanceof HTMLInputElement&&e.type==='checkbox'&&e.value!=='on'?f.querySelector('legend')?.textContent+'|'+e.value:null;});if(info)seen.add(info);}
   assert.equal(seen.size,4,'all four per-row named image inputs must be keyboard reachable at '+width);
  }
  // Two distinct ordered assignments survive one normal persisted batch.
  await groups[0].getByRole('button',{name:'↑',exact:true}).last().click();
  await groups[0].locator('select').selectOption(photos[1].id);await groups[1].locator('select').selectOption(photos[0].id);
  const resp=page.waitForResponse(r=>r.url().endsWith('/typed-variants/bulk-media')&&r.request().method()==='POST');
  await bulk.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();const result=await resp;assert.equal(result.status(),200);assert.equal((await result.json()).results.filter(r=>r.status==='updated').length,2);
  const first=(await call('GET',p+'/typed-variants/'+rows[0].variant_id+'/gallery')).images,second=(await call('GET',p+'/typed-variants/'+rows[1].variant_id+'/gallery')).images;
  assert.deepEqual(first,[{media_id:photos[1].id,primary_image:true},{media_id:photos[0].id,primary_image:false}]);
  assert.deepEqual(second,[{media_id:photos[0].id,primary_image:true},{media_id:photos[1].id,primary_image:false}]);
  assert.deepEqual(errors,[]);console.log('PASS VIS-R9-01 responsive bulk media 2 long-SKU groups with all named focusable controls; correct persisted independent ordering '+JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});

