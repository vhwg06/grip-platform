// Actual Catalog entry integration: contextual Save/auth exact SKU + qty and
// listing filter/sort/page-2 context reload; no unstated purchase or order writes.
const {chromium,request}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
async function login(page){await page.getByLabel('Email',{exact:true}).fill(process.env.GRIP_TEST_EMAIL);await page.getByLabel('Mật khẩu',{exact:true}).fill(process.env.GRIP_TEST_PASSWORD);await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();}
async function fixture(){const staff=await request.newContext({baseURL:base});try{
 const req=async(path,method='GET',data)=>{const r=await staff.fetch('/api/v1'+path,{method,...(data?{data}:{})});assert.ok(r.ok(),await r.text());return r.status()===204?null:r.json()};
 await req('/admin/session','POST',{token:process.env.ADMIN_TOKEN});
 for(let i=1;i<=14;i++){const id='qa17-save-list-'+i,name='QA17 Save '+String(i).padStart(2,'0'),price=10000*i;
  await req('/admin/products','POST',{id,slug:id,name,category:'Ghế băng',description:'Synthetic QA17 listing',price_vnd:price,stock:5,status:'draft',image:'/assets/storefront/21a9cbcb40e42432.webp',default_variant_id:'natural',variants:[{id:'natural',sku:id+'-natural',label:'Gỗ tự nhiên',finish:'Gỗ tự nhiên',size:'',pack:'',stock:5,price_vnd:price}]});
  const model=(await req('/admin/products')).find(x=>x.id===id);await req('/admin/products/'+id,'PUT',{...model,status:'published',preserve_variants:false});}
 }finally{await staff.dispose()}}
(async()=>{await fixture();const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const width of [390,1440]){
 const p=await b.newPage({viewport:{width,height:900}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 try{
 // Same actual product on the second viewport is already saved from first run;
 // guest contextual sign-in still performs the intended idempotent exact Save.
 await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await p.getByRole('radio',{name:'Gỗ tối',exact:true}).check();await p.locator('#purchase-quantity').fill('2');
 await p.locator('.contextual-save.pdp').getByRole('button',{name:'Lưu sản phẩm',exact:true}).click();
 let dialog=p.getByRole('dialog',{name:'Đăng nhập để lưu',exact:true});await dialog.waitFor();assert.ok(p.url().includes('/products/moc'));
 await dialog.getByRole('button',{name:'Đăng nhập để lưu',exact:true}).click();await login(p);
 const back=p.getByRole('dialog',{name:'Quay lại sản phẩm',exact:true});await back.waitFor();assert.ok(p.url().endsWith('/products/moc'));assert.ok(await p.getByRole('radio',{name:'Gỗ tối',exact:true}).isChecked());assert.equal(await p.locator('#purchase-quantity').inputValue(),'2');assert.equal(await p.locator('.contextual-save.pdp .trigger').getAttribute('aria-pressed'),'true');
 await back.getByRole('button',{name:'Đã lưu',exact:true}).click();
 // Check stored exact selection only once, no cart/order creation.
 const lists=await(await p.request.get(base+'/api/v1/engagement/lists')).json();assert.equal(lists.find(x=>x.id==='default').selections.filter(s=>s.product_id==='moc'&&s.variant_id==='dark').length,1);
 assert.deepEqual(errors,[]);console.log('PASS Catalog PDP contextual auth',width,'exact dark qty2, returned panel, one saved selection');
 }finally{await p.close()}
 const q=await b.newPage({viewport:{width,height:900}});q.setDefaultTimeout(15000);
 try{await q.goto(base+'/#/search?q=QA17%20Save');await q.locator('.catalog-card').first().waitFor();await q.locator('.sort select').selectOption('price-asc');await q.waitForFunction(()=>document.querySelector('.catalog-card h3')?.textContent.includes('QA17 Save 01'));
 await q.getByRole('button',{name:'Xem thêm',exact:true}).click();const suffix=width===390?14:13;const target='QA17 Save '+suffix;const card=q.locator('.catalog-card').filter({has:q.getByRole('heading',{name:target,exact:true})});await card.waitFor();assert.equal(await q.locator('.catalog-card').count(),14);
 await card.getByRole('button',{name:'Lưu sản phẩm',exact:true}).click();const auth=card.getByRole('dialog',{name:'Đăng nhập để lưu',exact:true});await auth.waitFor();await auth.getByRole('button',{name:'Đăng nhập để lưu',exact:true}).click();await login(q);
 const returned=card.getByRole('dialog',{name:'Quay lại sản phẩm',exact:true});await returned.waitFor();assert.equal(await q.getByLabel('Từ khóa').inputValue(),'QA17 Save');assert.equal(await q.locator('.sort select').inputValue(),'price-asc');assert.equal(await q.locator('.catalog-card').count(),14);assert.equal(await card.locator('.trigger').getAttribute('aria-pressed'),'true');
 const selections=(await(await q.request.get(base+'/api/v1/engagement/lists')).json()).find(x=>x.id==='default').selections;
 assert.equal(selections.filter(s=>s.product_id==='qa17-save-list-'+suffix&&s.variant_id==='natural').length,1);console.log('PASS Catalog listing auth return',width,'search query, price-asc, page2 and exact card restored (14 actual records)');
 // Same listing direct Add uses same canonical preview after successful actual validation.
 await returned.getByRole('button',{name:'Đã lưu',exact:true}).click();await card.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();const preview=q.getByRole('dialog',{name:'Giỏ hàng',exact:true});await preview.waitFor();assert.equal(await preview.locator('.preview-line').count(),1);assert.match(await preview.locator('.preview-line').innerText(),new RegExp(target));const cart=await q.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart);assert.equal(cart[0].id,'qa17-save-list-'+suffix);assert.equal(cart[0].quantity,1);assert.equal(cart[0].variantId,'natural');console.log('PASS shared listing local cart preview',width);
 }finally{await q.close()}
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
