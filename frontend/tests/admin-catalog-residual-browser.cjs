// Developer normal staff UI + live API regression; synthetic localhost only.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_URL||process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');
 const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:900}}), page=await ctx.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));page.setDefaultTimeout(18000);
  const call=async(method,path,data,want=200)=>{const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  let cat=await call('POST','/admin/references',{kind:'category',code:'ui-res-'+key,name:'UI residual '+key});
  const blank='ui-blank-'+key;await page.goto(base+'#/admin/products/new');await page.getByLabel('Đường dẫn',{exact:true}).fill(blank);await page.locator('#product-overview select').selectOption(cat.name);
  await page.getByRole('button',{name:'Tạo bản nháp',exact:true}).click();await page.getByRole('heading',{name:'Bản nháp chưa có tên',exact:true}).waitFor();
  cat=await call('PUT','/admin/references/'+cat.id,{...cat,active:false});
  await page.reload();await page.getByText('MISSING_NAME',{exact:true}).waitFor();await page.getByText('INVALID_CATEGORY',{exact:true}).waitFor();await page.getByText('MISSING_PRIMARY_MEDIA',{exact:true}).waitFor();await page.getByText('NO_SALE_READY_VARIANT',{exact:true}).waitFor();assert.equal(await page.getByRole('button',{name:'Đăng bán',exact:true}).isEnabled(),false);
  await page.setViewportSize({width:390,height:900});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await call('PUT','/admin/references/'+cat.id,{...cat,active:true});
  const pid='ui-media-'+key,p='/admin/products/'+pid;
  await call('POST','/admin/products',{id:pid,slug:pid,name:'UI Media '+key,category:cat.name,description:'',price_vnd:0,stock:0,status:'draft',variants:[]},201);
  const def=await call('POST','/admin/references',{kind:'definition',code:'ui-dim-'+key,name:'UI dimension '+key,value_kind:'text'});
  await call('PUT',p+'/dimensions',{revision:0,dimensions:[{definition_id:def.id,role:'other',values:['One','Two']}]});
  const pre=await call('POST',p+'/combinations/preview',{});const gen=await call('POST',p+'/combinations/generate',{revision:pre.revision,selected:pre.rows.map(r=>r.selection)});
  const vids=gen.results.map(r=>r.variant_id);const variants=(await call('GET',p+'/typed-variants')).variants;
  const photos=['A','B'].map((letter,i)=>({id:'ui-'+letter.toLowerCase()+'-'+key,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Image '+letter+' '+key,primary_image:i===0}));
  await call('PUT',p+'/gallery',{revision:0,media:photos});
  await page.setViewportSize({width:1440,height:900});await page.goto(base+'#/admin/products/'+pid);
  await page.getByRole('heading',{name:'UI Media '+key,exact:true}).waitFor();
  const boxes=page.getByLabel('Chọn phiên bản',{exact:true});await boxes.first().waitFor();await boxes.nth(0).check();await boxes.nth(1).check();
  await page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:'Ảnh',exact:true}).click();
  const common=bulk.getByLabel(photos[0].alt,{exact:true}).first();await common.check();await bulk.locator('.bulk-media-editor > label').filter({hasText:/^Ảnh chính/}).getByRole('combobox').selectOption(photos[0].id);
  const v2=variants.find(x=>x.variant_id===vids[1]);const override=bulk.getByRole('group',{name:v2.sku,exact:true});
  await override.getByLabel('Gán ảnh riêng cho phiên bản').check();await override.getByLabel(photos[1].alt,{exact:true}).check();
  await override.getByRole('button',{name:'↑',exact:true}).last().click();await override.locator('select').selectOption(photos[1].id);
  const incoming=page.waitForResponse(r=>r.url().endsWith('/typed-variants/bulk-media')&&r.request().method()==='POST');
  await bulk.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 2 phiên bản',exact:true}).click();const reply=await incoming;assert.equal(reply.status(),200);
  const result=await reply.json();assert.equal(result.results.filter(r=>r.status==='updated').length,2);
  await page.getByText('Kết quả từng phiên bản (2)',{exact:true}).waitFor();
  const otherVid=vids.find(v=>v!==vids[1]);const commonSaved=(await call('GET',p+'/typed-variants/'+otherVid+'/gallery')).images,overrideSaved=(await call('GET',p+'/typed-variants/'+vids[1]+'/gallery')).images;
  assert.deepEqual(commonSaved,[{media_id:photos[0].id,primary_image:true}]);assert.deepEqual(overrideSaved,[{media_id:photos[1].id,primary_image:true},{media_id:photos[0].id,primary_image:false}]);
  await page.setViewportSize({width:390,height:900});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);
  console.log('PASS ordinary UI nameless private Draft with explicit slug/category, actionable full readiness, safe per-row ordered media batch with independent assignments, 1440/390');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});

