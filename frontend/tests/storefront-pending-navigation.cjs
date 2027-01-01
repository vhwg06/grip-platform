// SF-04: route-independent add intent, real release5 API. On a disposable local stack only.
const {chromium,request}=require('playwright'),assert=require('node:assert/strict');
const base=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const key='grip.commerce.v1';
async function lines(p){return p.evaluate(k=>JSON.parse(localStorage.getItem(k)||'{"cart":[]}').cart,key)}
async function open(p){
 await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();
 await p.getByText('Gỗ tối',{exact:true}).click();assert.ok(await p.getByRole('radio',{name:'Gỗ tối',exact:true}).isChecked());
 await p.locator('#purchase-quantity').fill('2');
 await p.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2'&&!document.querySelector('.actions button')?.disabled);
}
async function openCart(p){await p.locator('header a.cart').click();await p.waitForURL(url=>url.hash==='#/cart');await p.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1,exact:true}).waitFor()}
async function exact(p,productId='moc',variantId='dark',quantity=2){
 const expected={productId,variantId,quantity};
 await p.waitForFunction(({key,expected:e})=>{const a=JSON.parse(localStorage.getItem(key)||'{"cart":[]}').cart;return a.length===1&&a[0].id===e.productId&&a[0].variantId===e.variantId&&a[0].quantity===e.quantity},{key,expected});
 await sleep(250);const a=await lines(p);assert.equal(a.length,1);assert.equal(a[0].variantId,variantId);assert.equal(a[0].quantity,quantity);
 assert.match(a[0].configuration,variantId==='dark'?/Gỗ tối/:/Gỗ tự nhiên/);
 // Checkout has its own focused header. Check the actual cart row there, then the badge back in the storefront.
 const qty=p.locator('.cartline .qty output');assert.equal(await qty.count(),1);assert.equal(await qty.innerText(),String(quantity));
 await p.getByRole('link',{name:'Thoát',exact:true}).click();await p.waitForURL(url=>url.hash==='#/catalog');
 const badge=p.locator('header a.cart');assert.equal(await badge.getAttribute('aria-label'),'Giỏ hàng, '+quantity+' sản phẩm');
 assert.equal(await badge.locator('.badge').innerText(),String(quantity));
}
function gate(){let release,seen;return {hold:new Promise(r=>release=r),entered:new Promise(r=>seen=r),release,seen}}
async function createSingle(){
 const staff=await request.newContext({baseURL:base});try{
  assert.ok(process.env.ADMIN_TOKEN,'Disposable dev admin token required');
  let r=await staff.post('/api/v1/admin/session',{data:{token:process.env.ADMIN_TOKEN}});assert.ok(r.ok(),await r.text());
  const id='sf-pending-single';
  r=await staff.post('/api/v1/admin/products',{data:{id,slug:id,name:'Ghế băng QA đơn',category:'Ghế băng',description:'Local test fixture only',price_vnd:3190000,stock:5,status:'draft',image:'/assets/storefront/21a9cbcb40e42432.webp',default_variant_id:'natural',variants:[{id:'natural',sku:'sf-pending-single-natural',label:'Gỗ tự nhiên',finish:'Gỗ tự nhiên',size:'',pack:'',stock:5,price_vnd:3190000}]}});assert.ok(r.ok(),await r.text());
  r=await staff.get('/api/v1/admin/products');assert.ok(r.ok());const p=(await r.json()).find(x=>x.id===id);
  r=await staff.put('/api/v1/admin/products/'+id,{data:{...p,status:'published',preserve_variants:false}});assert.ok(r.ok(),await r.text());return id;
 }finally{await staff.dispose()}
}
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
try {for (const width of [390,1440]){
 for (const mode of ['normal','rapid-real','rapid-delayed','failed-retry']){
  const p=await b.newPage({viewport:{width,height:900}}),errors=[],responses=[];p.on('pageerror',e=>errors.push(String(e)));
  p.on('response',r=>{if(r.url().includes('/catalog/products/moc/resolve'))responses.push(r.status())});
  const g=gate();
  try{
   await open(p);
   if(mode==='rapid-delayed'||mode==='failed-retry')await p.route('**/api/v1/catalog/products/moc/resolve',async r=>{g.seen();await g.hold;if(mode==='failed-retry')await r.abort('failed');else await r.continue()},{times:1});
   const add=p.getByRole('button',{name:'Thêm vào giỏ',exact:true});await add.click();
   if(mode==='normal'){await p.getByText('Đã thêm vào giỏ hàng.',{exact:false}).first().waitFor();await openCart(p)}
   else if(mode==='rapid-real')await openCart(p);
   else {
    await Promise.race([g.entered,sleep(5000).then(()=>{throw Error('Resolver was not called')})]);
    await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).waitFor();
    assert.ok(await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).isDisabled(),'Repeated pending Add must be disabled');
    await openCart(p);assert.equal((await lines(p)).length,0,'Do not show a committed cart line before validation');
    await p.getByText(/Đang thêm vào giỏ/).first().waitFor();
    if(mode==='rapid-delayed'){
      // Back to the PDP during the same pending click; the same variant must stay locked after remount.
      await p.goBack();await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await p.getByText('Gỗ tối',{exact:true}).click();await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).waitFor();assert.ok(await p.getByRole('button',{name:'Đang thêm vào giỏ',exact:true}).isDisabled());await openCart(p);
    }
    g.release();
    if(mode==='failed-retry'){
      const retry=p.getByRole('button',{name:'Thử lại',exact:true});await retry.waitFor();
      assert.equal((await lines(p)).length,0,'Failure cannot add a line');
      await retry.click();
    }
   }
   await exact(p);assert.equal(responses.filter(s=>s===200).length,1,'Exactly one successful resolver for customer intent');assert.deepEqual(errors,[]);
   console.log('PASS SF-04',width,mode,JSON.stringify((await lines(p)).map(x=>({id:x.id,variant:x.variantId,quantity:x.quantity}))));
  }finally{g.release();await p.close()}
 }
 }
 const id=await createSingle();
 for(const width of [390,1440]){
  const page=await b.newPage({viewport:{width,height:900}}),g=gate();
  try{
   await page.goto(base+'/#/search?q='+encodeURIComponent('Ghế băng QA đơn'));const tile=page.locator('.catalog-card').filter({hasText:'Ghế băng QA đơn'});await tile.waitFor();
   await page.route('**/api/v1/catalog/products/'+id+'/resolve',async r=>{g.seen();await g.hold;await r.continue()},{times:1});
   await tile.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await Promise.race([g.entered,sleep(5000).then(()=>{throw Error('Single-variant resolver not called')})]);assert.ok(await tile.getByRole('button',{name:'Đang thêm…',exact:true}).isDisabled());
   await openCart(page);assert.equal((await lines(page)).length,0);g.release();await exact(page,id,'natural',1);
   console.log('PASS SF-04 direct tile navigation',width);
  }finally{g.release();await page.close()}
 }
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
