// R17 local actual Cart Preview + CTA geometry: no order placement or external calls.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
const base=(process.env.GRIP_TEST_WEB||process.env.GRIP_BASE_URL).replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const data=p=>p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
const gate=()=>{let open,seen;return{wait:new Promise(r=>open=r),hit:new Promise(r=>seen=r),open,seen}};
const geom=async(button,width,color)=>{const r=await button.evaluate(e=>{const b=e.getBoundingClientRect();return {w:b.width,h:b.height,bg:getComputedStyle(e).backgroundColor}});assert.ok(Math.abs(r.w-width)<1,r);assert.equal(r.h,48);assert.equal(r.bg,color);return r};
async function ready(page){await page.goto(base+'/#/products/moc');await page.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await page.getByText('Gỗ tối',{exact:true}).click();await page.locator('#purchase-quantity').fill('2');await page.getByText(/Mã sản phẩm: MOC-DARK/i).waitFor();await page.waitForFunction(()=>document.querySelector('.purchase-cta')&&!document.querySelector('.purchase-cta').disabled);}
async function exact(page,n){const c=await data(page);assert.equal(c.length,1);assert.equal(c[0].id,'moc');assert.equal(c[0].variantId,'dark');assert.equal(c[0].quantity,n);assert.equal(c[0].price,3190000)}
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const [width,height,col] of [[390,2600,342],[1440,1800,512]]){
 const page=await browser.newPage({viewport:{width,height}});page.setDefaultTimeout(15000);const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 try{
 await ready(page);const cta=page.locator('.purchase-cta');await geom(cta,col,'rgb(36, 33, 29)'); // Idle #24211D in 864:4563/4564; pending/success/retry source colors unchanged.
 const g=gate();await page.route('**/api/v1/catalog/products/moc/resolve',async r=>{g.seen();await g.wait;await r.continue()},{times:1});
 await cta.click();await g.hit;assert.equal(await cta.innerText(),'Đang thêm vào giỏ');assert.ok(await cta.isDisabled());await geom(cta,col,'rgb(111, 103, 94)');assert.equal((await data(page)).length,0);assert.equal(await page.getByRole('dialog',{name:'Giỏ hàng',exact:true}).count(),0);g.open();
 const dialog=page.getByRole('dialog',{name:'Giỏ hàng',exact:true});await dialog.waitFor();await exact(page,2);
 assert.equal(await cta.innerText(),'Đã thêm vào giỏ');await geom(cta,col,'rgb(47, 107, 80)');assert.ok(await cta.isDisabled());
 assert.equal(await page.locator('header a.cart .badge').innerText(),'2');assert.match(await page.locator('.notice').innerText(),/Đã thêm 2 sản phẩm.*Gỗ tối/);
 const line=dialog.locator('.preview-line');assert.equal(await line.getAttribute('data-variant-id'),'dark');assert.match(await line.innerText(),/Gỗ tối/);
 assert.equal(await line.getByRole('status').count(),1);assert.equal(await line.locator('output').innerText(),'2');assert.match(await dialog.locator('.subtotal').innerText(),/6[. ]380[. ]000/);
 assert.ok(await dialog.getByRole('button',{name:'Đóng giỏ hàng xem trước'}).evaluate(e=>e===document.activeElement));
 const plus=line.getByRole('button',{name:/Tăng số lượng/});const response=page.waitForResponse(r=>r.url().endsWith('/api/v1/cart/eligibility')&&r.request().postDataJSON()?.requested_qty===3);await plus.click();assert.ok((await response).ok());await page.waitForFunction(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]?.quantity===3);await exact(page,3);assert.match(await dialog.locator('.subtotal').innerText(),/9[. ]570[. ]000/);
 await line.getByRole('button',{name:/Giảm số lượng/}).click();await exact(page,2);await line.getByRole('button',{name:/Xóa /}).click();assert.equal((await data(page)).length,0);await dialog.getByText('Giỏ hàng của bạn đang trống.',{exact:true}).waitFor();
 await dialog.getByRole('button',{name:'Tiếp tục mua sắm',exact:true}).click();await dialog.waitFor({state:'hidden'});assert.ok(page.url().endsWith('/products/moc'));await page.waitForFunction(()=>document.querySelector('.purchase-cta')?.textContent.trim()==='Thêm vào giỏ'&&!document.querySelector('.purchase-cta').disabled);
 // Real browser offline, then explicit Retry. No fake success or duplicate cart line.
 await page.context().setOffline(true);await cta.click();await page.getByRole('button',{name:'Thử lại',exact:true}).waitFor();await geom(cta,col,'rgb(166, 61, 50)');assert.equal((await data(page)).length,0);assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');assert.equal(await dialog.count(),0);
 await page.context().setOffline(false);await cta.click();await dialog.waitFor();await exact(page,2);await geom(cta,col,'rgb(47, 107, 80)');
 await page.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});await page.waitForFunction(()=>document.activeElement?.classList.contains('purchase-cta'));assert.ok(page.url().endsWith('/products/moc'));assert.equal((await data(page))[0].quantity,2);
 // Another explicitly chosen Add after closing is a separate intent, not a duplicate.
 await page.waitForFunction(()=>!document.querySelector('.purchase-cta').disabled);await cta.click();await dialog.waitFor();await exact(page,4);
 await dialog.getByRole('link',{name:'Xem giỏ hàng',exact:true}).click();await page.waitForURL(url=>url.hash==='#/cart');await page.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1,exact:true}).waitFor();assert.equal(await dialog.count(),0);await exact(page,4);
 assert.deepEqual(errors,[]);console.log('PASS VIS-CAT-01/02',width,'actual pending/success/error CTA 48px and stable column; exact preview, cart edit/remove/subtotal, offline Retry, Escape/continue/view cart, no duplicate');
 }finally{await page.close()}
 // Detached route during pending Add: manager owns commit; do not open stale dialog.
 const detached=await browser.newPage({viewport:{width,height}});try{await ready(detached);const g=gate();await detached.route('**/api/v1/catalog/products/moc/resolve',async r=>{g.seen();await g.wait;await r.continue()},{times:1});await detached.locator('.purchase-cta').click();await g.hit;await detached.locator('header a.cart').click();await detached.waitForURL(url=>url.hash==='#/cart');await detached.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1,exact:true}).waitFor();g.open();await detached.locator('.cartline').waitFor();await exact(detached,2);assert.equal(await detached.getByRole('dialog',{name:'Giỏ hàng',exact:true}).count(),0);console.log('PASS detached cart navigation',width);}finally{await detached.close()}
 }
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
