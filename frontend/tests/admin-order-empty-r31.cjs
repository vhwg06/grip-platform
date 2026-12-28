// Read-only actual staff Order queue zero-data/search regression. No order fixtures or mutations.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB);assert.equal(u.hostname,'127.0.0.1');const base=u.origin+'/',browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
 const staff=await browser.newContext(),page=await staff.newPage(),errors=[],writes=[];page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(r.url().includes('/api/v1/admin/orders')&&r.method()!=='GET')writes.push(r.method())});
 const b=n=>page.getByRole('button',{name:n,exact:true}),h=n=>page.getByRole('heading',{name:n,exact:true});
 await page.goto(base+'#/admin/orders');await b('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await b('Đăng nhập').click();await h('Đơn hàng').waitFor();await h('Không có đơn hàng để hiển thị.').waitFor();
 const readOrders=async()=>{const r=await staff.request.get(base+'api/v1/admin/orders');assert.equal(r.status(),200);return r.json()};
 const initial=await readOrders();assert.deepEqual(initial,[],'This scope requires existing zero-order fixture; do not create or delete orders.');
 const filter=page.locator('.filter-bar select'),search=page.getByRole('searchbox'),reset=b('Xóa tìm kiếm và bộ lọc'),stats=[];
 const measure=async state=>{const result=await page.evaluate(()=>{const box=s=>{const e=document.querySelector(s),r=e?.getBoundingClientRect();return r?{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}:null};return {width:innerWidth,doc:document.documentElement.scrollWidth,title:box('.admin-page h1'),filter:box('.filter-bar'),card:box('.admin-page .empty'),header:box('header')}});assert.equal(result.doc,result.width);assert.ok(result.card.x>=0&&result.card.x+result.card.w<=result.width+1);stats.push({state,...result})};
 for(const width of [390,720,1440]){
  await page.setViewportSize({width,height:900});await page.reload();await h('Không có đơn hàng để hiển thị.').waitFor();assert.equal(await search.inputValue(),'');assert.equal(await filter.inputValue(),'queue-first');
  await page.getByText('Cửa hàng chưa có đơn hàng.',{exact:true}).waitFor();assert.equal(await page.locator('.zero-count').textContent(),'0');assert.equal(await reset.count(),0);await measure('true-empty');
  const query='synthetic-unmatched@example.test';await search.fill(query);await h('Không tìm thấy đơn hàng').waitFor();await page.getByText('Không có kết quả cho “'+query+'”.',{exact:true}).waitFor();assert.equal(await page.locator('.zero-count').count(),0);assert.ok(await reset.isVisible());assert.equal(await filter.inputValue(),'queue-first');await measure('query');
  await reset.focus();await page.keyboard.press('Enter');await h('Không có đơn hàng để hiển thị.').waitFor();assert.equal(await search.inputValue(),'');assert.equal(await filter.inputValue(),'queue-first');
  await filter.selectOption('active-only');await h('Không tìm thấy đơn hàng').waitFor();await page.getByText('Không có kết quả với bộ lọc hiện tại.',{exact:true}).waitFor();assert.equal(await search.inputValue(),'');assert.equal(await page.locator('.zero-count').count(),0);await measure('filtered');
  await reset.click();await h('Không có đơn hàng để hiển thị.').waitFor();await filter.selectOption('');await h('Không có đơn hàng để hiển thị.').waitFor();assert.equal(await filter.inputValue(),'');assert.equal(await reset.count(),0);
 }
 assert.deepEqual(await readOrders(),initial);assert.deepEqual(writes,[]);assert.deepEqual(errors,[]);console.log('PASS R31 real zero API, different truthful unfiltered/search/filter UI, keyboard reset to queue-first, no writes/overflow 390/720/1440 '+JSON.stringify(stats));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
