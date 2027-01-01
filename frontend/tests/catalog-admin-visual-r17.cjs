// Developer structural Catalog admin list/context-action regression, synthetic localhost only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const errors=[],guest=await browser.newContext(),evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});
  const call=async(ctx,method,p,data,want=200)=>{const r=await ctx.request.fetch(api+p,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+p);return r.status()===204?null:await r.json();};
  for(const width of [390,1440]){
   const key=randomUUID().slice(0,8),name='Catalog visual '+width+' '+key,staff=await browser.newContext({viewport:{width,height:900}}),page=await staff.newPage();page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
   const btn=n=>page.getByRole('button',{name:n,exact:true}),head=n=>page.getByRole('heading',{name:n,exact:true});
   const screenshot=async name=>{assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow at '+width);if(evidence)await page.screenshot({path:path.join(evidence,width+'-'+name+'.png'),fullPage:true});};
   await page.goto(base+'#/admin/products');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await head('Sản phẩm').waitFor();
   const initial=page.locator('.product-row');await initial.first().waitFor();await page.getByRole('link',{name:'Mở Business Solutions',exact:true}).waitFor();await screenshot('catalog-list');
   const geo=await page.locator('.product-row').first().evaluate(e=>{const box=s=>e.querySelector(s).getBoundingClientRect();return{row:e.getBoundingClientRect().toJSON(),name:box('.product-name').toJSON(),state:box('.product-badge').toJSON()};});
   assert.ok(geo.state.x>=geo.name.x&&geo.state.right<=width);if(width===390)assert.ok(Math.abs(geo.name.y-geo.state.y)<16);
   await page.getByText('Menu quản trị',{exact:true}).click();await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).waitFor({state:'visible'});assert.ok(await btn('Đăng xuất').isVisible());await page.getByText('Menu quản trị',{exact:true}).click();
   await page.getByRole('link',{name:'Thêm sản phẩm',exact:true}).click();await head('Thêm sản phẩm').waitFor();
   const cat=(await call(staff,'GET','/admin/references')).find(x=>x.kind==='category'&&x.active);await page.getByLabel('Tên sản phẩm').fill(name);await page.locator('#product-overview select').selectOption(cat.name);await btn('Tạo bản nháp').click();await head(name).waitFor();
   const pid=page.url().split('/').at(-1),p='/admin/products/'+pid;
   await page.getByText('MISSING_PRIMARY_MEDIA',{exact:true}).waitFor();assert.equal(await btn('Đăng bán').isEnabled(),false);
   const actionGroup=page.locator('.workspace-actions');assert.equal(await actionGroup.getByRole('button',{name:'Lưu thay đổi',exact:true}).count(),1);assert.equal(await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).count(),1);
   assert.ok((await actionGroup.boundingBox()).y<440);await screenshot('catalog-draft-actions');
   await page.getByLabel('Mô tả',{exact:true}).fill('Synthetic edited description');await btn('Lưu thay đổi').click();await page.getByText('Đã lưu '+name+'.',{exact:true}).waitFor();
   const pre=await call(staff,'PUT',p+'/dimensions',{revision:0,dimensions:[]}),choices=await call(staff,'POST',p+'/combinations/preview',{}),made=await call(staff,'POST',p+'/combinations/generate',{revision:choices.revision,selected:[choices.rows[0].selection]});
   const vid=made.results[0].variant_id;await call(staff,'PUT',p+'/typed-variants/'+vid,{revision:made.revision,price_vnd:89000,stock:2,active:true,default_variant_id:vid});
   await call(staff,'PUT',p+'/gallery',{revision:0,media:[{id:'r17-'+key,path:'/assets/storefront/21a9cbcb40e42432.webp',alt:'Synthetic fixture',primary_image:true}]});
   await page.reload();await head(name).waitFor();await page.getByText('Sẵn sàng đăng bán',{exact:true}).waitFor();
   await btn('Xem trước').click();await head('Xem trước cửa hàng').waitFor();assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);await btn('Đóng xem trước').first().click();
   await btn('Đăng bán').click();await page.getByRole('region',{name:'Xác nhận vòng đời'}).waitFor();await btn('Xác nhận').click();await btn('Ngừng kinh doanh').waitFor();assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),200);await screenshot('catalog-active-actions');
   await btn('Ngừng kinh doanh').click();await btn('Xác nhận').click();await page.locator('.workspace-state').getByText('Ngừng kinh doanh',{exact:true}).filter({visible:true}).first().waitFor();assert.equal((await call(staff,'GET','/admin/products')).find(x=>x.id===pid).status,'archived');
   assert.equal((await guest.request.get(api+'/catalog/products/'+pid)).status(),404);assert.equal(await btn('Ngừng kinh doanh').count(),0);await screenshot('catalog-terminal-actions');
   // Archived products land in the dedicated terminal workspace, not the hidden editor.
   const lifecycle=page.locator('.lifecycle-view');await lifecycle.getByRole('heading',{name:'Sản phẩm không còn hiển thị trên cửa hàng.',exact:true}).waitFor();
   const back=lifecycle.locator('header').getByRole('link',{name:'← Quay lại danh sách',exact:true});await back.waitFor();await back.focus();assert.equal(await back.evaluate(e=>document.activeElement===e),true);await page.keyboard.press('Enter');
   await page.waitForURL(base+'#/admin/products');await head('Sản phẩm').waitFor();await page.getByLabel('Tìm sản phẩm').fill(name);await page.locator('.product-row').filter({hasText:name}).waitFor();assert.equal(await page.locator('.product-row').count(),1);assert.equal(await page.locator('.filter-bar .count').textContent(),'1 sản phẩm');
   await staff.close();
  }
  assert.deepEqual(errors,[]);console.log('PASS R17 Catalog list and contextual top actions at 390/1440; actual create/edit/readiness/preview/publish/archive, guest gating and retained identity, authorized menu, no overflow or duplicate save');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

