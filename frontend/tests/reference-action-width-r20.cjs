// Narrow reusable reference action layout, real local synthetic data only.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1',key=randomUUID().slice(0,8);
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
 const btn=n=>page.getByRole('button',{name:n,exact:true});
 await page.goto(base+'#/admin/references');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await page.locator('.reference-workspace').waitFor();
 const req=async(method,p,data)=>{const r=await staff.request.fetch(api+p,{method,...(data?{data}:{})});assert.ok(r.ok(),method+' '+p+' '+r.status());return await r.json();};
 const name='Định nghĩa thuộc tính sản phẩm '+('Chi tiết '.repeat(4))+key;
 const def=await req('POST','/admin/references',{kind:'definition',name,code:'width-'+key,value_kind:'enum'});
 const opt=await req('POST','/admin/references',{kind:'option',name:'Sage '+key,code:'sage-'+key,parent_id:def.id});
 const before=await req('GET','/admin/references'),measure=[];
 for(const width of [320,390,1440]){
  await page.setViewportSize({width,height:900});await page.goto(base+'#/admin/references');await page.reload();await page.locator('.reference-workspace').waitFor();await page.evaluate(()=>document.fonts.ready);
  const groups=page.locator('.reference-group');assert.equal(await groups.count(),6);
  const g=await groups.evaluateAll(es=>es.map(e=>{const a=e.querySelector('.group-action'),r=document.createRange();r.selectNodeContents(a);const rects=[...r.getClientRects()].filter(x=>x.width>0),b=e.getBoundingClientRect(),t=a.getBoundingClientRect(),n=e.querySelector('span:first-child').getBoundingClientRect();return {text:a.textContent,lines:rects.length,contained:t.left>=b.left-1&&t.right<=b.right+1&&n.right<=t.left+1,actionWidth:t.width};}));
  assert.ok(g.every(x=>x.text==='Mở'&&x.lines===1&&x.contained&&x.actionWidth>8),JSON.stringify(g));assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));measure.push({width,actions:g.length,singleLine:g.every(x=>x.lines===1)});
  await page.getByRole('button',{name:/Định nghĩa thuộc tính/}).click();await page.getByRole('link',{name,exact:true}).waitFor();
  const link=page.locator('.option-summary').getByRole('link',{name:opt.name,exact:true});await link.waitFor();assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await link.click();await page.getByRole('heading',{name:opt.name,exact:true}).waitFor();
  const select=page.locator('.reference-form label').filter({hasText:'Định nghĩa thuộc tính'}).filter({has:page.locator('select')}).locator('select').last();
  assert.equal(await select.inputValue(),def.id);assert.equal(await page.getByLabel('Mã ổn định').inputValue(),opt.code);
 }
 assert.deepEqual(await req('GET','/admin/references'),before);assert.deepEqual(errors,[]);console.log('PASS R20 six action labels one line and inside row, long enum linked option correct parent/identity and no overflow at '+JSON.stringify(measure));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
