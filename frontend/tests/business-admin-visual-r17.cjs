// Actual B2B visual-stage and role regression; disposable synthetic local service only. No order.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const url=new URL(process.env.GRIP_TEST_WEB);assert.equal(url.hostname,'127.0.0.1');const base=url.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const buyer=await browser.newContext(),errors=[];
  const call=async(ctx,method,p,data,want=200)=>{const r=await ctx.request.fetch(api+p,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+p);return r.status()===204?null:await r.json();};
  await call(buyer,'POST','/auth/login',{email:process.env.GRIP_TEST_EMAIL,password:process.env.GRIP_TEST_PASSWORD});
  const evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});
  for(const width of [390,1440]){
   const key=randomUUID().slice(0,8),name='Local B2B '+width+' '+key,staff=await browser.newContext({viewport:{width,height:900}}),page=await staff.newPage();page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
   const org=await call(buyer,'POST','/membership/businesses',{name},201),summary='Planning '+width+' '+key;
   const r=await call(buyer,'POST','/business/requests',{business_id:org.id,request_type:'planning_help',summary,requirements:'Synthetic workspace seats'},201),rid=r.id,detailPath='/business/requests/'+rid;
   const customer=()=>call(buyer,'GET',detailPath),staffDetail=()=>call(staff,'GET','/admin'+detailPath);
   const btn=n=>page.getByRole('button',{name:n,exact:true}),heading=n=>page.getByRole('heading',{name:n,exact:true});
   async function view(label){assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),label+' overflow '+width);if(evidence)await page.screenshot({path:path.join(evidence,width+'-'+label+'.png'),fullPage:true});}
   async function panelLayout(selector){const boxes=await page.locator(selector).evaluateAll(es=>es.map(e=>{const b=e.getBoundingClientRect();return{x:b.x,y:b.y,right:b.right,bottom:b.bottom}}));assert.equal(boxes.length,2);if(width===390)assert.ok(boxes[1].y>=boxes[0].bottom);else assert.ok(boxes[1].x>=boxes[0].right-1);}
   await page.goto(base+'#/admin/business');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await heading('Yêu cầu doanh nghiệp').waitFor();
   assert.equal(await page.locator('.admin-bar').getByText('GRIP Admin',{exact:true}).count(),1);assert.equal(await page.locator('.business-tools').getAttribute('open'),null);
   await page.getByText('Menu quản trị',{exact:true}).click();await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).waitFor({state:'visible'});assert.ok(await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).getByRole('link').count()>=10);assert.ok(await btn('Đăng xuất').isVisible());await page.getByText('Menu quản trị',{exact:true}).click();
   await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Đang làm').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByRole('heading',{name:summary,exact:true}).waitFor();await view('queue-working');
   await page.locator('.biz-row').getByRole('link',{name:'Mở phương án',exact:true}).click();
   await heading('Phương án v1: Bản nháp').waitFor();await heading(name).waitFor();await panelLayout('.builder>.work-panel');await view('builder-empty');
   const option=page.locator('label').filter({hasText:'Phiên bản đang bán'}).locator('select');
   await option.selectOption('moc/natural');await page.getByLabel('Tìm sản phẩm hoặc SKU').fill('MOC-NATURAL');await page.locator('.catalog-choice').getByText('Ghế băng Mộc',{exact:true}).waitFor();assert.equal(await page.locator('.catalog-choice').count(),1);
   await page.getByLabel('Tóm tắt đề xuất').fill('Synthetic proposal '+key);await page.getByLabel('Ghi chú phương án').fill('Synthetic working note');await page.getByLabel('Số lượng',{exact:true}).fill('2');await btn('Thêm vào đề xuất').click();
   await view('builder-selected');await btn('Lưu đề xuất nháp').click();await heading('Phương án v1: Đã lưu').waitFor();await page.getByText('Nháp riêng tư',{exact:true}).waitFor();assert.deepEqual((await customer()).proposals,[]);let d=await staffDetail();assert.equal(d.proposals[0].status,'draft');assert.equal(d.proposals[0].lines[0].quantity,2);
   await view('proposal-saved');await btn('Sửa bản nháp').click();await heading('Phương án v1: Bản nháp').waitFor();assert.equal(await page.getByLabel('Tóm tắt đề xuất').inputValue(),'Synthetic proposal '+key);await btn('Quay lại bản đã lưu').click();await heading('Phương án v1: Đã lưu').waitFor();
   await btn('Chia sẻ đề xuất').click();await btn('Xác nhận').click();await heading('Báo giá: Bản nháp').waitFor();assert.equal((await customer()).proposals[0].status,'shared');
   await btn('Lưu báo giá nháp').click();await heading('Báo giá: Đã lưu').waitFor();d=await staffDetail();assert.equal(d.quotations[0].status,'draft');assert.deepEqual((await customer()).quotations,[]);await view('quote-saved');
   await btn('Phát hành báo giá').click();await btn('Xác nhận').click();await heading('Báo giá: Đã phát hành').waitFor();d=await customer();assert.equal(d.quotations[0].status,'issued');assert.equal(d.handoff,null);assert.equal(d.quotations[0].lines[0].quantity,2);await panelLayout('.quote-grid>.work-panel');await view('issued');
   await btn('Theo dõi phản hồi khách').click();await heading('Lịch sử đề xuất và báo giá').waitFor();await btn('Quay lại phương án / báo giá').click();await heading('Báo giá: Đã phát hành').waitFor();
   await page.getByRole('link',{name:'Quay lại yêu cầu doanh nghiệp',exact:true}).click();await heading('Yêu cầu doanh nghiệp').waitFor();await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Chờ khách').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByText('Đã phát hành báo giá',{exact:true}).waitFor();await view('queue-waiting');
   await call(buyer,'POST',detailPath+'/decline',{quotation_id:d.quotations[0].id});await page.reload();await heading('Yêu cầu doanh nghiệp').waitFor();await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Hoàn tất').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByText('Đã từ chối',{exact:true}).waitFor();await view('queue-done');assert.equal((await customer()).handoff,null);await staff.close();
  }
  const support=await browser.newContext();await call(support,'POST','/admin/session',{token:process.env.ADMIN_SUPPORT_TOKEN},204);await call(support,'GET','/admin/business/requests',undefined,403);const sp=await support.newPage();sp.setDefaultTimeout(15000);await sp.goto(base+'#/admin/business');await sp.waitForURL('**/#/admin/customers');assert.equal(await sp.getByRole('heading',{name:'Yêu cầu doanh nghiệp',exact:true}).count(),0);await support.close();
  assert.deepEqual(errors,[]);console.log('PASS R17 B2B actual queue working/waiting/done, search/counts, compact accessible menu, two-panel builder and issued layout at 390/1440, private draft/save/edit/share/issue and actual decline, role denied, no order');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

