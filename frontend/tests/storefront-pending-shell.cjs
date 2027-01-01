// SF-04 supplemental: global shell feedback follows a detached Add to normal content/account routes.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
const key='grip.commerce.v1';
function gate(){let release,seen;return {hold:new Promise(r=>release=r),entered:new Promise(r=>seen=r),release,seen}}
const lines=(p)=>p.evaluate(k=>JSON.parse(localStorage.getItem(k)||'{"cart":[]}').cart,key);
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
try{
 for(const width of [390,1440])for(const target of ['content','account','catalog']){
  const p=await browser.newPage({viewport:{width,height:900}}),first=gate(),second=gate(),errors=[],responses=[];
  p.on('pageerror',e=>errors.push(String(e)));p.on('response',r=>{if(r.url().includes('/catalog/products/moc/resolve'))responses.push(r.status())});
  const global=p.getByRole('complementary',{name:'Yêu cầu thêm sản phẩm chưa hoàn tất'});
  try{
   await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();
   assert.equal(await global.count(),0,'No global notice during ordinary browsing');
   await p.getByText('Gỗ tối',{exact:true}).click();await p.locator('#purchase-quantity').fill('2');
   await p.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2'&&!document.querySelector('.actions button')?.disabled);
   await p.route('**/api/v1/catalog/products/moc/resolve',async r=>{first.seen();await first.hold;if(target==='account')await r.abort('failed');else await r.continue()},{times:1});
   await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await first.entered;
   await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).waitFor();
   assert.equal(await global.count(),0,'PDP owns its local pending notice while mounted');
   if(target==='catalog')await p.getByRole('link',{name:'GRIP, trang chủ',exact:true}).click();
   else{
    if(width===390)await p.getByRole('button',{name:'Mở menu',exact:true}).click();
    await p.locator(width===390?'#grip-menu':'header').getByRole('link',{name:target==='content'?'Về GRIP':'Tài khoản',exact:true}).click();
   }
   await p.waitForURL(u=>u.hash.startsWith('#/'+target));await global.waitFor();
   const status=global.getByRole('status');await status.waitFor();const pendingNode=await status.elementHandle();assert.match(await status.innerText(),/Đang thêm vào giỏ/);assert.match(await status.innerText(),/Gỗ tối.*Số lượng 2/s);
   assert.equal((await lines(p)).length,0);
   first.release();
   if(target==='account'){
    const alert=global.getByRole('alert');await alert.waitFor();assert.match(await alert.innerText(),/Không thể kết nối|Hãy thử lại/);assert.match(await alert.innerText(),/Gỗ tối.*Số lượng 2/s);assert.equal((await lines(p)).length,0);
    await p.route('**/api/v1/catalog/products/moc/resolve',async r=>{second.seen();await second.hold;await r.continue()},{times:1});
    await global.getByRole('button',{name:'Thử lại',exact:true}).click();await second.entered;
    await global.getByRole('status').waitFor();assert.equal(await global.getByRole('button',{name:'Thử lại',exact:true}).count(),0,'Retry must be single flight');
    assert.equal((await lines(p)).length,0);second.release();
   }
   const completed=p.getByRole('complementary',{name:'Thông báo thêm sản phẩm'}),success=completed.getByRole('status');
   await success.waitFor();assert.equal(await completed.getByRole('status').count(),1);
   assert.match(await success.innerText(),/Đã thêm vào giỏ hàng\./);assert.match(await success.innerText(),/Gỗ tối.*Số lượng 2/s);
   assert.equal(await success.getAttribute('aria-atomic'),'true');
   assert.ok(await success.evaluate((current,previous)=>current===previous,pendingNode),'Pending live region must update into success, not be removed and silently replaced');
   assert.match(await p.locator('header a.cart').getAttribute('aria-label'),/2 sản phẩm/);
   await global.waitFor({state:'detached'});await p.waitForFunction(k=>{const a=JSON.parse(localStorage.getItem(k)).cart;return a.length===1&&a[0].variantId==='dark'&&a[0].quantity===2},key);
   await p.locator('header a.cart').click();await p.waitForURL(url=>url.hash==='#/cart');await p.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1,exact:true}).waitFor();
   assert.equal(await global.count(),0,'Cart owns its own feedback surface');assert.equal(await completed.count(),0,'No duplicate detached success in Cart');const final=await lines(p);assert.equal(final.length,1);assert.equal(final[0].quantity,2);assert.equal(final[0].variantId,'dark');assert.equal(responses.filter(s=>s===200).length,1);assert.deepEqual(errors,[]);
   await p.getByRole('link',{name:'GRIP, trang chủ',exact:true}).click();await p.getByRole('heading',{name:'Ghế băng',level:1}).waitFor();
   assert.equal(await completed.count(),0,'A previously announced completion must not reappear after Cart');
   console.log('PASS SF-04 shell',width,target,target==='account'?'detached network failure → retry':'detached success','dark ×2, one explicit live-region success, no stale notice');
  }finally{first.release();second.release();await p.close()}
 }
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
