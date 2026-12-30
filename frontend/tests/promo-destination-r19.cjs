// Synthetic normal staff browser test; no promotional activation, checkout or order.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const button=n=>page.getByRole('button',{name:n,exact:true}),heading=n=>page.getByRole('heading',{name:n,exact:true});
 await page.goto(base+'#/admin/promotions');await button('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await button('Đăng nhập').click();
 await heading('Khuyến mãi').waitFor();await page.locator('.promo-workflows').waitFor();const request=async(method,p,data)=>{const r=await staff.request.fetch(api+p,{method,...(data?{data}:{})});assert.ok(r.ok(),method+' '+p+':'+r.status());return await r.json();};
 const fixture={effect:'percent',value:10,apply_to:'all',target_ids:[],minimum_vnd:0,valid_from:null,valid_until:null,usage_limit:null};
 const coupon=await request('POST','/admin/promotions',{...fixture,kind:'coupon',name:'Synthetic coupon '+key,code:'R19-'+key}),automatic=await request('POST','/admin/promotions',{...fixture,kind:'automatic',name:'Synthetic auto '+key,code:null});
 const initial=await request('GET','/admin/promotions');
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:900});await page.reload();await page.locator('.promo-workflows').waitFor();
  const rows=page.locator('.promo-list'),card=page.locator('.promo-workflows');
  await rows.getByRole('link',{name:coupon.name,exact:true}).waitFor();await rows.getByRole('link',{name:automatic.name,exact:true}).waitFor();
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await card.getByRole('button',{name:'Mở mã khuyến mãi'}).click();await rows.getByRole('link',{name:coupon.name,exact:true}).waitFor();assert.equal(await rows.getByRole('link',{name:automatic.name,exact:true}).count(),0);assert.equal(await button('Mã khuyến mãi').getAttribute('aria-pressed'),'true');assert.equal(await page.locator('#promo-list-heading').evaluate(e=>document.activeElement===e),true);
  await card.getByRole('button',{name:'Mở giảm giá tự động'}).click();await rows.getByRole('link',{name:automatic.name,exact:true}).waitFor();assert.equal(await rows.getByRole('link',{name:coupon.name,exact:true}).count(),0);assert.equal(await button('Giảm giá tự động').getAttribute('aria-pressed'),'true');
  await button('Tất cả').click();await rows.getByRole('link',{name:coupon.name,exact:true}).waitFor();
  await rows.getByRole('link',{name:automatic.name,exact:true}).click();await heading(automatic.name).first().waitFor();await page.getByRole('button',{name:'Chỉnh sửa',exact:true}).waitFor();await page.locator('.back').click();
  await card.waitFor();await button('Giảm giá tự động').click();await page.getByRole('link',{name:'Tạo khuyến mãi',exact:true}).first().click();await heading('Tạo khuyến mãi').waitFor();
  await button('Giảm giá tự động').waitFor();assert.equal(await button('Giảm giá tự động').getAttribute('aria-pressed'),'true');await page.getByRole('link',{name:'Hủy',exact:true}).click();await card.waitFor();
 }
 assert.deepEqual(await request('GET','/admin/promotions'),initial);assert.deepEqual(errors,[]);console.log('PASS R19 promotion destination roles, actual counts, workflow/filter navigation, create-kind preselection and existing detail; no mutation after synthetic fixture, 390/1440.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
