// Ordinary staff authoring and anonymous public PDP warranty regression; local synthetic runtime only.
const {chromium}=require('playwright');const assert=require('node:assert/strict');const {randomUUID}=require('node:crypto');
(async()=>{
 const url=new URL(process.env.GRIP_TEST_WEB);assert.equal(url.hostname,'127.0.0.1');const base=url.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:900}}),shop=await browser.newContext(),page=await ctx.newPage(),pdp=await shop.newPage(),errors=[];
  for(const p of [page,pdp]){p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));}
  const call=async(method,path,data,want=200,c=ctx)=>{const r=await c.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const cat=(await call('GET','/admin/references')).find(x=>x.kind==='category'&&x.active);
  const id='warranty-ui-'+key,path='/admin/products/'+id,name='Typed warranty '+key;
  const model=await call('POST','/admin/products',{id,slug:id,name,category:cat.name,description:'Mô tả thử nghiệm',price_vnd:0,stock:0,status:'draft',image:'/assets/storefront/21a9cbcb40e42432.webp',variants:[]},201);
  assert.equal(model.warranty_summary,null);
  const dims=await call('PUT',path+'/dimensions',{revision:0,dimensions:[]});
  const pre=await call('POST',path+'/combinations/preview',{}),gen=await call('POST',path+'/combinations/generate',{revision:pre.revision,selected:[pre.rows[0].selection]});
  const vid=gen.results[0].variant_id,vpath=path+'/typed-variants/'+vid;
  await call('PUT',vpath,{revision:gen.revision,price_vnd:99000,stock:3,active:true,default_variant_id:vid});
  const adminUrl=base+'#/admin/products/'+id,shopUrl=base+'#/products/'+id;
  const first='Tóm tắt thử nghiệm: bảo hành 18 tháng.\nĐiều kiện theo nội dung sản phẩm.',second='Tóm tắt đã sửa: bảo hành 24 tháng.';
  await page.goto(adminUrl);await page.getByRole('heading',{name,exact:true}).waitFor();
  const field=page.getByLabel(/Tóm tắt bảo hành/);await field.waitFor();assert.equal(await field.inputValue(),'');
  async function save(text){
   await field.fill(text);const done=page.waitForResponse(r=>r.url().endsWith(path)&&r.request().method()==='PUT');
   await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();const res=await done;assert.equal(res.status(),200);
   assert.equal((await res.json()).warranty_summary,text||null);
   await page.getByText('Đã lưu '+name+'.',{exact:true}).waitFor();
  }
  await save(first);
  await page.getByRole('button',{name:'Xem trước',exact:true}).click();await page.getByRole('heading',{name:'Xem trước cửa hàng',exact:true}).waitFor();
  await page.getByText(first.replace('\n',' '),{exact:true}).waitFor();
  await page.getByRole('button',{name:'Đóng xem trước',exact:true}).first().click();
  await call('GET','/catalog/products/'+id,undefined,404,shop);
  await page.getByRole('button',{name:'Đăng bán',exact:true}).click();await page.getByRole('button',{name:'Xác nhận',exact:true}).click();await page.getByRole('button',{name:'Ngừng kinh doanh',exact:true}).waitFor();
  
  async function view(text,viewport){
   await pdp.setViewportSize({width:viewport,height:900});await pdp.goto(shopUrl);await pdp.reload();await pdp.getByRole('heading',{name,exact:true}).waitFor();
   const summary=pdp.getByText('Tóm tắt bảo hành',{exact:true});await summary.waitFor();assert.equal(await summary.count(),1);if(!(await summary.evaluate(e=>e.parentElement.open)))await summary.click();
   await pdp.locator('.warranty-summary').waitFor({state:'visible'});assert.equal(await pdp.locator('.warranty-summary').textContent(),text);assert.ok(await pdp.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await view(first,390);await pdp.reload();await pdp.getByText('Tóm tắt bảo hành',{exact:true}).waitFor();await view(first,1440);
  async function openPublishedEditor(){
   await page.reload();await page.getByRole('heading',{name:'Sản phẩm đang hiển thị trên cửa hàng.',exact:true}).waitFor();
   await page.getByRole('button',{name:'Chỉnh sửa sản phẩm',exact:true}).click();await field.waitFor();
  }
  await openPublishedEditor();assert.equal(await field.inputValue(),first);
  // Stock-only command updates commerce count and leaves authored text untouched.
  const row=await call('GET',path+'/typed-variants');await call('PUT',vpath,{revision:row.revision,price_vnd:99000,stock:5,active:true});
  await view(first,390);await openPublishedEditor();assert.equal(await field.inputValue(),first);
  await save(second);await view(second,390);
  await save('');await pdp.reload();await pdp.getByRole('heading',{name,exact:true}).waitFor();assert.equal(await pdp.getByText('Tóm tắt bảo hành',{exact:true}).count(),0);assert.equal(await pdp.getByText('Hỗ trợ sau mua và đổi trả',{exact:true}).count(),1);
  assert.deepEqual(errors,[]);console.log('PASS MODEL004 staff native save/reload/preview/publish/edit/clear, anonymous PDP warranty at 390/1440, stock-only preserves content and support link');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});

