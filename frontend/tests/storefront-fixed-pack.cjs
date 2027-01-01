// SF06 producer-to-Cart regression: fixed Pack vs Pack dimension, real local API.
// Requires disposable grip_test, synthetic admin token and live Vite proxy; never use hosted store.
const {chromium,request}=require('playwright');
const {expect}=require('@playwright/test');
const assert=require('node:assert/strict');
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
  results.push({fixed,id,slug:model.slug,name,variantId:v.variant_id,packId:pack.id});
 }
 return results;
}
(async()=>{const staff=await request.newContext({baseURL:base}),guest=await request.newContext({baseURL:base});
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{
 const items=await fixture(staff);
 for(const item of items){
  const detail=await json(guest,'/catalog/products/'+encodeURIComponent(item.slug));
  const variant=detail.variants.find(v=>v.id===item.variantId);
  assert.equal(variant.pack,PACK);assert.equal(variant.price_vnd,PRICE);
  assert.deepEqual(variant.pack_details,{reference_id:item.packId,name:PACK,selling_unit:'bộ',base_unit:'chiếc',quantity:4});
  assert.deepEqual(detail.typed_dimensions.map(d=>d.role),item.fixed?['finish']:['finish','pack']);
  for(const width of [390,1440]){
   const page=await browser.newPage({viewport:{width,height:900}}),errors=[];page.on('pageerror',e=>errors.push(String(e)));
   try{
    await page.goto(base+'/#/products/'+encodeURIComponent(item.slug));await page.getByRole('heading',{name:item.name,level:1}).waitFor();
    await page.getByText('Mã sản phẩm: '+variant.sku,{exact:true}).waitFor();
    await page.locator('#purchase-quantity').fill('2');
    await page.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2'&&!document.querySelector('.actions button')?.disabled);
    assert.match(await page.locator('.pack-note').innerText(),/2 bộ × Bộ 4 QA \(4 chiếc\/bộ\)/);
    await page.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await page.getByText('Đã thêm vào giỏ hàng.',{exact:false}).first().waitFor();
    await page.locator('header a.cart').click();await page.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1}).waitFor();
    const line=page.locator('.cartline').filter({hasText:item.name});await line.waitFor();
    const cart=await page.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart);
    assert.equal(cart.length,1);assert.equal(cart[0].id,item.id);assert.equal(cart[0].variantId,item.variantId);assert.equal(cart[0].quantity,2);assert.equal(cart[0].price,PRICE);assert.equal(cart[0].pack,PACK);
    assert.deepEqual(cart[0].packDetails,variant.pack_details);
    assert.match(cart[0].configuration,/Red/);assert.equal(cart[0].configuration.split(PACK).length-1,item.fixed?0:1,'Fixed Pack remains separate handoff metadata; dimension Pack remains exact configuration');
    assert.equal((await line.innerText()).split(PACK).length-1,1,'Visible cart must expose canonical Pack exactly once');
    assert.equal(await line.locator('output').innerText(),'2');
    // The live Cart first renders a pending price while its matching promotions
    // quote is resolving. Keep the amount oracle exact; wait for the actual
    // authoritative rendered line, not a local arithmetic fallback.
    await expect(line.locator('.line-total strong')).toHaveText(/^240[. ,]000\s*₫$/,{timeout:15000});
    assert.deepEqual(errors,[]);
    console.log('PASS SF06 '+(item.fixed?'fixed':'dimension')+' Pack '+width+'px',JSON.stringify({variantId:cart[0].variantId,pack:cart[0].pack,quantity:cart[0].quantity,price:cart[0].price,total:cart[0].price*cart[0].quantity}));
   }finally{await page.close()}
  }
 }
}finally{await browser.close();await staff.dispose();await guest.dispose()}
})().catch(e=>{console.error(e);process.exitCode=1});
