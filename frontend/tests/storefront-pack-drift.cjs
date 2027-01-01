// PACK-DRIFT producer regression: actual stable-reference edits, live PDP recovery and cart checkout quote.
// Requires disposable grip_test, synthetic admin token and live Vite proxy; never use hosted store.
const {chromium,request}=require('playwright');
const assert=require('node:assert/strict');
const {expect}=require('@playwright/test');
const base=(process.env.GRIP_BASE_URL||process.env.GRIP_TEST_WEB||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
assert.ok(process.env.DATABASE_URL&&new URL(process.env.DATABASE_URL).pathname==='/grip_test');
assert.ok(process.env.ADMIN_TOKEN,'Fresh disposable fixture admin token required');
const PACK='Bộ 4 QA',PRICE=120000;
const image='/assets/storefront/21a9cbcb40e42432.webp';
async function json(ctx,path,method='GET',data){
 const r=await ctx.fetch('/api/v1'+path,{method,...(data===undefined?{}:{data})});
 assert.ok(r.ok(),method+' '+path+' '+r.status()+': '+await r.text());
 return r.status()===204?undefined:r.json();
}
async function fixture(staff){
 await json(staff,'/admin/session','POST',{token:process.env.ADMIN_TOKEN});
 const ref=data=>json(staff,'/admin/references','POST',data);
 const finish=await ref({kind:'definition',code:'sf06-finish',name:'Hoàn thiện QA',value_kind:'enum'});
 const red=await ref({kind:'option',code:'sf06-red',name:'Red',parent_id:finish.id});
 const packDef=await ref({kind:'definition',code:'sf06-pack',name:'Quy cách QA',value_kind:'master_reference',target_kind:'pack'});
 const pack=await ref({kind:'pack',code:'sf06-pack4',name:PACK,quantity:4,selling_unit:'bộ',base_unit:'chiếc'});
 const results=[];
 for(const fixed of [true,false]){
  const tag=fixed?'fixed':'dimension',id='sf06-storefront-'+tag,root='/admin/products/'+id,name='QA pack '+tag;
  const created=await json(staff,'/admin/products','POST',{id,slug:id,name,category:'Ghế băng',description:'Synthetic local SF06 fixture',price_vnd:0,stock:0,status:'draft',image,variants:[]});
  if(fixed)await json(staff,root+'/fixed-values/'+packDef.id,'PUT',{value:pack.id,revision:created.revision});
  const dimensions=[{definition_id:finish.id,role:'finish',values:[red.id]}];
  const selection={[finish.id]:red.id};
  if(!fixed){dimensions.push({definition_id:packDef.id,role:'pack',values:[pack.id]});selection[packDef.id]=pack.id}
  let schema=await json(staff,root+'/dimensions','PUT',{revision:0,dimensions});
  const v=await json(staff,root+'/variants/create','POST',{revision:schema.revision,selection,sku:id+'-red'});
  await json(staff,root+'/typed-variants/'+v.variant_id,'PUT',{revision:v.revision,price_vnd:PRICE,stock:9,active:true,default_variant_id:v.variant_id});
  await json(staff,root+'/gallery','PUT',{revision:0,media:[{id:id+'-primary',path:image,alt:'Synthetic local fixture',primary_image:true}]});
  const model=(await json(staff,'/admin/products')).find(p=>p.id===id);
  const product={};for(const key of ['id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id'])product[key]=model[key];
  await json(staff,root,'PUT',{...product,status:'published',preserve_variants:true,variants:[]});
  results.push({fixed,id,slug:model.slug,name,variantId:v.variant_id});
 }
 return {items:results,packId:pack.id};
}

(async()=>{const staff=await request.newContext({baseURL:base}),guest=await request.newContext({baseURL:base});
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{
 const {items,packId}=await fixture(staff);const NEW='Bộ QA đổi tên';
 async function edit(name,quantity){
   const ref=(await json(staff,'/admin/references')).find(r=>r.id===packId);
   await json(staff,'/admin/references/'+packId,'PUT',{...ref,name,quantity});
 }
 const detail=async item=>(await json(guest,'/catalog/products/'+encodeURIComponent(item.slug))).variants.find(v=>v.id===item.variantId);
 function assertPack(v,label,count,field='pack_details'){
   assert.equal(v.pack,label);assert.deepEqual(v[field],{reference_id:packId,name:label,selling_unit:'bộ',base_unit:'chiếc',quantity:count});
 }
 const cart=page=>page.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart);
 for(const item of items)for(const width of [390,1440])for(const [mode,label,count] of [['rename',NEW,4],['quantity',PACK,5],['combined',NEW,5]]){
   await edit(PACK,4);const before=await detail(item);assertPack(before,PACK,4);
   const page=await browser.newPage({viewport:{width,height:900}}),errors=[];page.on('pageerror',e=>errors.push(String(e)));
   page.setDefaultTimeout(15000);
   try{
    await page.goto(base+'/#/products/'+encodeURIComponent(item.slug));await page.getByRole('heading',{name:item.name,level:1}).waitFor();
    await page.getByText('Mã sản phẩm: '+before.sku,{exact:true}).waitFor();
    await page.locator('#purchase-quantity').fill('2');
    await page.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2'&&!document.querySelector('.actions button')?.disabled);
    await edit(label,count);const current=await detail(item);assertPack(current,label,count);assert.equal(current.id,before.id);assert.equal(current.sku,before.sku);
    const r=await json(guest,'/catalog/products/'+item.slug+'/resolve','POST',{dimensions:current.typed_selection});assertPack(r.variant,label,count);
    await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();
    const refresh=page.getByRole('button',{name:'Tải lại thông tin sản phẩm',exact:true});await refresh.waitFor();
    assert.equal((await cart(page)).length,0);assert.ok(await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).isDisabled());
    assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');
    await refresh.click();await page.waitForFunction(()=>!document.querySelector('.actions button')?.disabled);
    assert.equal(await page.locator('#purchase-quantity').inputValue(),'2');
    assert.match(await page.locator('.pack-note').innerText(),new RegExp('2 bộ × '+label+' \\('+count+' chiếc/bộ\\)'));
    await page.getByText('Mã sản phẩm: '+before.sku,{exact:true}).waitFor();
    assert.equal((await cart(page)).length,0,'Refresh is explicit review, not silent Add');
    await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await page.getByText('Đã thêm vào giỏ hàng.',{exact:false}).first().waitFor();
    const [line]=await cart(page);assert.equal((await cart(page)).length,1);
    assert.equal(line.variantId,item.variantId);assert.equal(line.quantity,2);assert.equal(line.price,PRICE);assertPack(line,label,count,'packDetails');
    await page.locator('header a.cart').click();await page.waitForURL(url=>url.hash==='#/cart');await page.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1,exact:true}).waitFor();
    const row=page.locator('.cartline').filter({hasText:item.name});await row.waitFor();
    assert.match(await row.innerText(),new RegExp(label));
    // The real cart initially shows a pending price until its matching promotions quote is bound.
    await expect(row.locator('.line-total strong')).toHaveText(/240[. ,]000/,{timeout:15000});
    // Real normal direct checkout must accept the canonical line, not a stale label.
    await page.getByRole('button',{name:'Tiếp tục',exact:true}).click();
    await page.getByLabel('Họ tên',{exact:true}).fill('QA Pack buyer');
    await page.getByLabel('Số điện thoại',{exact:true}).fill('0900004321');
    await page.getByLabel('Địa chỉ giao hàng',{exact:true}).fill('QA local address');
    await page.getByLabel('Khu vực nhận hàng').selectOption('HCM');
    await page.getByLabel('Hình thức nhận hàng').selectOption('hcm-delivery');
    await page.getByLabel('Lịch khả dụng').selectOption({index:1});
    const got=page.waitForResponse(r=>r.url().endsWith('/api/v1/checkout/quote')&&r.request().method()==='POST');
    await page.getByRole('button',{name:'Tiếp tục thanh toán',exact:true}).click();
    const quote=await got;assert.ok(quote.ok(),await quote.text());
    const snap=(await quote.json()).snapshot;assert.equal(snap.lines[0].variant_id,item.variantId);assert.equal(snap.lines[0].quantity,2);assert.equal(snap.lines[0].unit_price_vnd,PRICE);assertPack(snap.lines[0],label,count);assert.equal(snap.commercial.regular_merchandise_vnd,240000);
    assert.deepEqual(errors,[]);
    console.log('PASS PACK-DRIFT',item.fixed?'fixed':'dimension',width,mode,'stale blocked + explicit same SKU/qty recovery + cart authoritative details + real checkout quote');
   }finally{await page.close()}
   // A fresh single-SKU card has no stale Pack snapshot; direct Add must use
   // actual detail and resolver, not infer label/composition from card metadata.
   const direct=await browser.newPage({viewport:{width,height:900}});
   try{
    await direct.goto(base+'/#/search?q='+encodeURIComponent(item.name));
    const tile=direct.locator('.catalog-card').filter({has:direct.getByRole('heading',{name:item.name,exact:true})});await tile.waitFor();
    await tile.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();
    await tile.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
    const rows=await cart(direct);assert.equal(rows.length,1);assert.equal(rows[0].variantId,item.variantId);assert.equal(rows[0].quantity,1);assertPack(rows[0],label,count,'packDetails');
    console.log('PASS direct canonical Pack',item.fixed?'fixed':'dimension',width,mode);
   }finally{await direct.close()}
 }
}finally{await browser.close();await staff.dispose();await guest.dispose()}
})().catch(e=>{console.error(e);process.exitCode=1});
