// Regression for release4 defects SF-01, SF-02, SF-03, VIS-01. Run on a fresh disposable local live stack.
const { chromium,request }=require('playwright');
const assert=require('node:assert/strict');
const url=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(url).hostname),'Local disposable app only');
assert.ok(process.env.ADMIN_TOKEN,'Local development admin token required');
const waitEnabled=async(page,selector)=>page.waitForFunction(s=>{const e=document.querySelector(s);return !!e&&!e.disabled},selector);
const waitDisabled=async(page,selector)=>page.waitForFunction(s=>{const e=document.querySelector(s);return !!e&&e.disabled},selector);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
 const staff=await request.newContext({baseURL:url,extraHTTPHeaders:{Accept:'application/json'}});
 const id='sf-repair-fixture';
 const product=async()=>{const r=await staff.get('/api/v1/admin/products');assert.ok(r.ok());return (await r.json()).find(p=>p.id===id)};
 const changeStock=async(n)=>{const p=await product();assert.ok(p&&p.status==='published'&&p.default_variant_id&&p.variants.some(v=>v.id===p.default_variant_id),'Expected fresh QA product');
  const response=await staff.put('/api/v1/admin/products/'+id,{data:{...p,preserve_variants:false,variants:p.variants.map(v=>v.id===p.default_variant_id?{...v,stock:n}:v)}});
  assert.ok(response.ok(),await response.text());
 };
  try{
  const signed=await staff.post('/api/v1/admin/session',{data:{token:process.env.ADMIN_TOKEN}});assert.ok(signed.ok(),await signed.text());
  let created=false;
  for(const width of [390,1440]){
    const page=await browser.newPage({viewport:{width,height:900}}); const errors=[];page.on('pageerror',e=>errors.push(String(e)));
    await page.goto(url+'/#/catalog');await page.getByRole('heading',{name:'Ghế băng',exact:true,level:1}).waitFor();
    await page.locator('.rec .tiles a').first().waitFor();assert.match(await page.locator('.helper').innerText(),/ghế băng/i);
    if(width===390){
      await page.evaluate(()=>document.fonts.ready);
      const geo=await page.locator('.rec').evaluate(r=>({section:r.getBoundingClientRect().top+scrollY,reason:parseFloat(getComputedStyle(r.querySelector('p')).lineHeight),rows:Array.from(r.querySelectorAll('.tiles a')).map(e=>({y:e.getBoundingClientRect().top+scrollY,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height}))}));
      assert.equal(geo.reason,16);assert.ok(Math.abs(geo.rows[0].y-1908)<=2,JSON.stringify(geo));assert.ok(Math.abs(geo.rows[1].y-2036)<=2,JSON.stringify(geo));assert.ok(Math.abs(geo.section-1808)<=2,JSON.stringify(geo));
      assert.equal(geo.rows[0].width,342);assert.equal(geo.rows[0].height,112);console.log('VIS-01:',JSON.stringify(geo));
    }
    await page.locator('.category-rail').getByRole('button',{name:'Ghế sofa',exact:true}).click();
    await page.getByRole('heading',{name:'Ghế sofa',level:1,exact:true}).waitFor();assert.match(await page.locator('.helper').innerText(),/ghế sofa/i);
    if(!created){
      // The source seeds lack legacy product.image metadata needed by core writes; create a private disposable QA SKU via the real admin lifecycle.
      const draft={id,slug:id,name:'Ghế băng QA',category:'Ghế băng',description:'Local test fixture only',price_vnd:3190000,stock:10,status:'draft',image:'/assets/storefront/21a9cbcb40e42432.webp',default_variant_id:'natural',variants:[{id:'natural',sku:'sf-qa-natural',label:'Gỗ tự nhiên',finish:'Gỗ tự nhiên',size:'',pack:'',stock:5,price_vnd:3190000},{id:'dark',sku:'sf-qa-dark',label:'Gỗ tối',finish:'Gỗ tối',size:'',pack:'',stock:5,price_vnd:3190000}]};
      const create=await staff.post('/api/v1/admin/products',{data:draft});assert.ok(create.ok(),await create.text());
      const persisted=await product();const published=await staff.put('/api/v1/admin/products/'+id,{data:{...persisted,status:'published',preserve_variants:false}});assert.ok(published.ok(),await published.text());created=true;
    }
    await page.goto(url+'/#/products/'+id);await page.locator('.product-detail h1').waitFor();await waitEnabled(page,'.actions button');
    const summary=await page.locator('.summary').innerText();
    await page.getByRole('button',{name:'Tăng số lượng'}).click();await page.waitForFunction(()=>document.querySelector('#purchase-quantity').value==='2');await waitEnabled(page,'.actions button');
    // Stock changes after the PDP's successful availability read; no route reload.
    await changeStock(0);await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();
    await page.getByRole('button',{name:'Hết hàng',exact:true}).waitFor();
    await page.waitForFunction(()=>document.querySelector('.pack-note')?.textContent.includes('Tạm hết hàng'));
    await waitDisabled(page,'#purchase-quantity');assert.ok(await page.getByRole('button',{name:'Giảm số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Tăng số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Hết hàng',exact:true}).isDisabled());
    assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');assert.equal(await page.locator('.summary').innerText(),summary);assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);
    await changeStock(5);await page.getByRole('button',{name:'Kiểm tra lại',exact:true}).click();await waitEnabled(page,'#purchase-quantity');await waitEnabled(page,'.actions button');assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');
    // A page first opened with stock zero must also disable every quantity control.
    await changeStock(0);await page.reload();await page.getByRole('button',{name:'Hết hàng',exact:true}).waitFor();await waitDisabled(page,'#purchase-quantity');
    assert.ok(await page.getByRole('button',{name:'Giảm số lượng'}).isDisabled());assert.ok(await page.getByRole('button',{name:'Tăng số lượng'}).isDisabled());
    await changeStock(5);await page.getByRole('button',{name:'Kiểm tra lại',exact:true}).click();await waitEnabled(page,'.actions button');await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await page.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
    assert.deepEqual(errors,[]);await page.close();console.log('SF-01/02/03 PASS viewport',width);
  }
 }finally{await staff.dispose();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
