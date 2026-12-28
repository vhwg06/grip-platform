// Local fake reusable Catalog reference group and Pack editing UI regression.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const btn=n=>page.getByRole('button',{name:n,exact:true});
 await page.goto(base+'#/admin/references');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await page.locator('.reference-workspace').waitFor();
 const req=async(method,p,data)=>{const r=await staff.request.fetch(api+p,{method,...(data?{data}:{})});assert.ok(r.ok(),method+' '+p+' '+r.status());return await r.json();};
 const pack=await req('POST','/admin/references',{kind:'pack',name:'Pack '+key,code:'pack-'+key,selling_unit:'bộ',base_unit:'chiếc',quantity:2});
 const def=await req('POST','/admin/references',{kind:'definition',name:'Color '+key,code:'color-'+key,value_kind:'enum'});
 const opt=await req('POST','/admin/references',{kind:'option',name:'Sage '+key,code:'sage-'+key,parent_id:def.id});
 const group=name=>page.locator('.reference-group').filter({hasText:name});
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:900});await page.goto(base+'#/admin/references');await page.reload();await page.locator('.reference-workspace').waitFor();
  await group('Quy cách bán').click();const packLink=page.getByRole('link',{name:pack.name,exact:true});await packLink.waitFor();await packLink.click();await page.getByRole('heading',{name:pack.name,exact:true}).waitFor();
  await page.getByLabel('Số lượng mỗi đơn vị').waitFor();assert.equal(await page.getByLabel('Đơn vị bán',{exact:true}).inputValue(),'bộ');assert.equal(await page.getByLabel('Đơn vị cơ sở',{exact:true}).inputValue(),'chiếc');
  const before=(await req('GET','/admin/references')).find(x=>x.id===pack.id),qty=before.quantity+1;
  assert.equal(Number(await page.getByLabel('Số lượng mỗi đơn vị').inputValue()),before.quantity);
  await page.getByLabel('Số lượng mỗi đơn vị').fill(String(qty));await btn('Lưu thay đổi').click();await page.getByText('Đã lưu '+pack.name+'.',{exact:true}).waitFor();
  const after=(await req('GET','/admin/references')).find(x=>x.id===pack.id);assert.equal(after.quantity,qty);assert.equal(after.code,pack.code);assert.equal(after.revision,before.revision+1);
  const geo=await page.locator('.reference-workspace').evaluate(e=>({a:e.querySelector('.reference-groups').getBoundingClientRect().toJSON(),b:e.querySelector('.reference-main').getBoundingClientRect().toJSON(),w:document.documentElement.scrollWidth}));assert.equal(geo.w,width);if(width===390)assert.ok(geo.b.y>=geo.a.bottom-1);else assert.ok(geo.b.x>=geo.a.right-1);
  await group('Định nghĩa thuộc tính').click();await page.getByRole('link',{name:def.name,exact:true}).waitFor();
  const link=page.locator('.option-summary').getByRole('link',{name:opt.name,exact:true});await link.waitFor();await link.click();await page.getByRole('heading',{name:opt.name,exact:true}).waitFor();assert.equal(await page.locator('.reference-form label').filter({hasText:'Định nghĩa thuộc tính'}).filter({has:page.locator('select')}).locator('select').last().inputValue(),def.id);assert.equal(await page.getByLabel('Mã ổn định').inputValue(),opt.code);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 assert.deepEqual(errors,[]);console.log('PASS R19 reusable reference groups, true selected Pack editor, versioned quantity save preserving code, nested enum option actual parent and responsive split/stack 390/1440.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
