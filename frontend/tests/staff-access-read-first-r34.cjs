// Read-only normal staff access fixture, no principals created, edited, removed or invited.
// Requires preprovisioned standard synthetic admin and support fixture.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const u=new URL(process.env.QA_WEB_URL||process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',api=base+'api/v1';
 assert.ok(process.env.QA_STAFF_EMAIL&&process.env.QA_STAFF_PASSWORD&&process.env.QA_SUPPORT_EMAIL&&process.env.QA_SUPPORT_PASSWORD,'Requires standard existing synthetic principals, no provisioning in test.');
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[],writes=[],measures=[];page.setDefaultTimeout(20000);
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(r.url().includes('/api/v1/admin/staff-principals')&&r.method()!=='GET')writes.push(r.method());});
 const button=n=>page.getByRole('button',{name:n,exact:true}),heading=n=>page.getByRole('heading',{name:n,exact:true});
 async function login(p,email,password){await p.goto(base+'#/admin/access');await p.getByLabel('Email quản trị').fill(email);await p.getByLabel('Mật khẩu quản trị').fill(password);await p.getByRole('button',{name:'Đăng nhập',exact:true}).click();}
 await login(page,process.env.QA_STAFF_EMAIL,process.env.QA_STAFF_PASSWORD);await heading('Quyền truy cập quản trị').waitFor();
 const get=async(ctx,path,want=200)=>{const r=await ctx.request.get(api+path);assert.equal(r.status(),want,path);return await r.json();};
 const before=await get(staff,'/admin/staff-principals');assert.ok(before.some(x=>x.role==='admin')&&before.some(x=>x.role==='support'),'No synthetic fixture fabricated if absent.');
 const auditBefore=new Map();for(const r of before)auditBefore.set(r.id,await get(staff,'/admin/staff-principals/'+r.id+'/audit'));
 const roleName=r=>r==='admin'?'Quản trị viên':'Hỗ trợ khách hàng',status=r=>r.active?'Đang hoạt động':'Đã thu hồi';
 const geometry=async(state)=>{const g=await page.evaluate(()=>{const box=s=>{const el=document.querySelector(s),r=el?.getBoundingClientRect();return r?{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}:null};return{width:innerWidth,doc:document.documentElement.scrollWidth,title:box('.admin-page h1'),row:box('.access-row'),identity:box('.access-identity'),scope:box('.access-current'),actions:box('.access-actions')}});assert.equal(g.width,g.doc,state);measures.push({state,...g});};
 for(const width of [390,720,1440]){
  await page.setViewportSize({width,height:900});await page.goto(base+'#/admin/access');await page.reload();await page.locator('.access-row').first().waitFor();assert.equal(await page.locator('.access-row').count(),before.length);await page.getByText(before.length+' tài khoản Admin',{exact:true}).waitFor();
  for(const r of before){
   const row=page.locator('.access-row').filter({has:page.getByRole('link',{name:'Mở quyền truy cập của '+r.display_name,exact:true})});await row.getByText(r.email,{exact:true}).waitFor();await row.getByText(roleName(r.role),{exact:true}).waitFor();await row.getByText(status(r),{exact:true}).waitFor();assert.equal(await row.locator('.access-open').innerText(),'Mở');
  }
  await geometry('list');const target=before.find(x=>x.role==='admin');
  const open=page.getByRole('link',{name:'Mở quyền truy cập của '+target.display_name,exact:true});await open.focus();await page.keyboard.press('Enter');await heading('Tài khoản Admin').waitFor();
  const identity=page.locator('.access-identity'),current=page.locator('.access-current');await identity.getByText(target.display_name,{exact:true}).waitFor();await identity.getByText(target.email,{exact:true}).waitFor();await current.getByText(roleName(target.role),{exact:true}).waitFor();await current.getByText(status(target),{exact:true}).waitFor();assert.equal(await page.locator('.access-edit').count(),0);await heading('Lịch sử quyền truy cập').waitFor();await geometry('summary');
  await button('Thay đổi quyền truy cập').focus();await page.keyboard.press('Enter');await page.locator('.access-edit').waitFor();assert.equal(await page.getByLabel('Tên hiển thị').inputValue(),target.display_name);assert.equal(await page.getByLabel('Email',{exact:true}).inputValue(),target.email);assert.equal(await page.getByLabel('Email',{exact:true}).getAttribute('readonly'),'');assert.equal(await page.locator('.access-edit select').first().inputValue(),target.role);assert.ok(await page.locator('.access-edit').getByText(/Không thể thu hồi quyền quản trị cuối cùng/).isVisible());assert.equal(await button('Xác nhận').count(),0);
  await button('Hủy chỉnh sửa').click();await button('Thay đổi quyền truy cập').waitFor();assert.equal(await page.locator('.access-edit').count(),0);assert.equal(await page.locator('#access-edit-trigger').evaluate(e=>document.activeElement===e),true);
 }
 assert.deepEqual(await get(staff,'/admin/staff-principals'),before);for(const r of before)assert.deepEqual(await get(staff,'/admin/staff-principals/'+r.id+'/audit'),auditBefore.get(r.id));
 const support=await browser.newContext(),sp=await support.newPage();sp.setDefaultTimeout(20000);await login(sp,process.env.QA_SUPPORT_EMAIL,process.env.QA_SUPPORT_PASSWORD);
 await sp.waitForURL(/#\/admin\/customers/);const denial=await support.request.get(api+'/admin/staff-principals');assert.equal(denial.status(),403);assert.equal(await sp.locator('.access-edit').count(),0);
 assert.deepEqual(errors,[]);assert.deepEqual(writes,[]);console.log('PASS R34 real staff list role/status/explicit open and current access summary, existing edit open/cancel no write, audit unchanged, support guard 403, 390/720/1440 geometry '+JSON.stringify(measures));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
