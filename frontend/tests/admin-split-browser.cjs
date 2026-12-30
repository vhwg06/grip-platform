// Developer regression: normal APIs and real Chromium on disposable localhost fixture only.
// Run under backend smoke.sh + with-browser.sh; no QA artifact or state is modified.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {randomUUID}=require('node:crypto');
(async()=>{
 const raw=process.env.GRIP_URL||process.env.GRIP_TEST_WEB;
 assert.ok(raw&&process.env.ADMIN_TOKEN);
 const url=new URL(raw);assert.equal(url.hostname,'127.0.0.1');assert.equal(url.protocol,'http:');
 const base=url.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,...(process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH?{executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH}:{}),args:['--no-sandbox']});
 try{
  const buyer=await browser.newContext(),staff=await browser.newContext(),other=await browser.newContext();
  const page=await staff.newPage();page.setDefaultTimeout(15000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const call=async(ctx,method,path,data,want=200,headers={})=>{
   const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data}),headers});
   assert.equal(r.status(),want,method+' '+path+' returned '+r.status());
   return r.status()===204?null:await r.json();
  };
  await page.goto(base+'#/admin/products');await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();
  await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
  await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  await call(other,'POST','/admin/session',{token:process.env.ADMIN_TOKEN},204);
  const options=await call(buyer,'GET','/checkout/options?zone=HCM');
  const delivery=options.options.find(o=>o.id==='hcm-delivery');assert.ok(delivery?.slots?.length);
  const items=[{product_id:'moc',variant_id:'natural',quantity:1},{product_id:'moc',variant_id:'dark',quantity:1}];
  const quote=await call(buyer,'POST','/checkout/quote',{items,zone:'HCM',option_id:delivery.id,slot:delivery.slots[0]});
  const order=await call(buyer,'POST','/orders',{items,quote_id:quote.id,customer_name:'Synthetic split QA',phone:'0900001234',delivery_address:'Local synthetic address',payment_method:'cod'},201,{'Idempotency-Key':randomUUID()});
  const orderPath='/orders/'+order.id,staffPath='/admin'+orderPath;
  const natural=order.items.find(x=>x.variant_id==='natural'),dark=order.items.find(x=>x.variant_id==='dark');
  assert.ok(natural?.line_id&&dark?.line_id&&natural.sku!==dark.sku);
  const beforeReceipt=await call(buyer,'GET',orderPath+'/receipt');
  const initial=await call(staff,'GET',staffPath+'/fulfillment');
  const group=initial.groups[0];
  const split=await call(staff,'POST',staffPath+'/fulfillments/'+group.id+'/split',{version:group.version,items:[{line_id:dark.line_id,quantity:1}]});
  const nGroup=split.groups.find(g=>g.allocations.some(a=>a.line_id===natural.line_id));
  const dGroup=split.groups.find(g=>g.allocations.some(a=>a.line_id===dark.line_id));
  assert.ok(nGroup&&dGroup&&nGroup.id!==dGroup.id);assert.ok(dGroup.reschedule_slots.length);
  const newSlot=dGroup.reschedule_slots[0];
  await call(buyer,'POST',orderPath+'/fulfillments/'+dGroup.id+'/reschedule',{version:dGroup.version,slot:newSlot});
  await call(staff,'PATCH',staffPath,{status:'confirmed'});
  const staffOrder=async()=> (await call(staff,'GET','/admin/orders')).find(o=>o.id===order.id);
  const canonicalBefore=await staffOrder();assert.equal(canonicalBefore.can_cancel,true);
  const target=base+'#/admin/orders/'+order.id;
  async function assertLabels(width){
   await page.setViewportSize({width,height:900});
   const naturalGroup=page.locator('article.variant').filter({hasText:'SKU '+natural.sku});
   const darkGroup=page.locator('article.variant').filter({hasText:'SKU '+dark.sku});
   await naturalGroup.waitFor();await darkGroup.waitFor();
   assert.equal(await naturalGroup.count(),1);assert.equal(await darkGroup.count(),1);
   assert.equal(await naturalGroup.getByText(new RegExp(dark.sku)).count(),0);
   assert.equal(await darkGroup.getByText(new RegExp(natural.sku)).count(),0);
   assert.ok((await naturalGroup.innerText()).includes(natural.variant_label));assert.ok((await darkGroup.innerText()).includes(dark.variant_label));
   assert.ok((await naturalGroup.innerText()).includes('× 1'));assert.ok((await darkGroup.innerText()).includes('× 1'));
   assert.ok((await darkGroup.innerText()).includes(newSlot));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await page.goto(target);await page.getByRole('heading',{name:order.code,exact:true}).waitFor();
  await assertLabels(1440);await assertLabels(390);
  // Stale tab starts cancellation while all groups are preparing.
  await page.getByRole('button',{name:'Hủy đơn hàng',exact:true}).click();
  await page.getByText('Xác nhận hủy đơn hàng?',{exact:true}).waitFor();
  // A separate authenticated session performs only Natural group.
  let canon=await call(other,'GET',staffPath+'/fulfillment');
  const first=canon.groups.find(g=>g.id===nGroup.id);
  canon=await call(other,'POST',staffPath+'/fulfillments/'+first.id+'/transition',{version:first.version,status:'in_transit'});
  const inTransit=canon.groups.find(g=>g.id===first.id);
  canon=await call(other,'POST',staffPath+'/fulfillments/'+first.id+'/transition',{version:inTransit.version,status:'completed'});
  const mixed=await staffOrder();assert.equal(mixed.can_cancel,false);assert.equal(mixed.status,'confirmed');
  assert.equal(canon.groups.find(g=>g.id===dGroup.id).status,'preparing');assert.equal(canon.groups.find(g=>g.id===dGroup.id).slot,newSlot);
  // Existing backend denies stale cancellation; frontend reconciles, closes
  // the dialog, removes invalid action and retains the factual denial.
  const denied=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url().endsWith(staffPath));
  await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
  const rejected=await denied;assert.equal(rejected.status(),409);
  await page.getByText(/Đã bắt đầu thực hiện đơn; không thể huỷ/).waitFor();
  assert.equal(await page.getByText('Xác nhận hủy đơn hàng?',{exact:true}).count(),0);
  assert.equal(await page.getByRole('button',{name:'Hủy đơn hàng',exact:true}).count(),0);
  assert.equal(await page.getByRole('button',{name:'Đã hủy',exact:true}).count(),0);
  const after=await staffOrder();assert.equal(after.status,mixed.status);assert.deepEqual(after.items,canonicalBefore.items);assert.deepEqual(after.checkout_snapshot,canonicalBefore.checkout_snapshot);
  const afterGroups=await call(staff,'GET',staffPath+'/fulfillment');assert.deepEqual(afterGroups.history,canon.history);
  assert.deepEqual(await call(buyer,'GET',orderPath+'/receipt'),beforeReceipt);
  // Fresh reload in both widths must never offer this invalid action.
  for(const width of [1440,390]){
   await page.reload();await assertLabels(width);
   assert.equal(await page.getByRole('button',{name:'Hủy đơn hàng',exact:true}).count(),0);
   assert.equal(await page.getByRole('button',{name:'Đã hủy',exact:true}).count(),0);
  }
  assert.deepEqual(errors,[]);
  console.log('PASS staff split group immutable SKU/variant/quantity, independently rescheduled group, stale 409 reconciliation, authoritative cancellation eligibility after reload, unchanged purchase history and receipt, 1440/390');
 } finally {await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
