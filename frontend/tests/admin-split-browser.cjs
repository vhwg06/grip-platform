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
  // Focused confirmation is a real accessible region, not the old inline prompt.
  // Opening it or choosing Keep must not send a cancellation or alter the order.
  const cancellation=page.getByRole('region',{name:'Xác nhận hủy đơn',exact:true});
  const cancelButton=page.getByRole('button',{name:'Hủy đơn hàng',exact:true});
  const confirm=cancellation.getByRole('button',{name:'Xác nhận hủy đơn',exact:true});
  const keep=cancellation.getByRole('button',{name:'Giữ đơn hàng',exact:true});
  const cancelRequests=[];page.on('request',r=>{if(r.method()==='PATCH'&&r.url()===api+staffPath)cancelRequests.push(r.postDataJSON());});
  const beforeGroups=await call(staff,'GET',staffPath+'/fulfillment');
  async function keyboardActivate(button){
   await button.waitFor({state:'visible'});await button.focus();assert.equal(await button.evaluate(e=>document.activeElement===e),true);await page.keyboard.press('Enter');
  }
  async function focused(selector){await page.waitForFunction(s=>document.activeElement?.matches(s),selector);}
  async function openConfirmation(){
   await keyboardActivate(cancelButton);
   await cancellation.getByRole('heading',{name:'Xác nhận hủy đơn',exact:true}).waitFor();
   await focused('#cancel-title');
   await cancellation.getByText(order.code+' · Đã xác nhận',{exact:true}).waitFor();
   await cancellation.getByText('Đơn hàng sẽ dừng xử lý. Thao tác này không thể hoàn tác.',{exact:true}).waitFor();
   await cancellation.getByText('Hủy đơn không phải là xác nhận hoàn tiền.',{exact:true}).waitFor();
   await cancellation.getByText('Hệ thống kiểm tra lại quyền và trạng thái đơn khi gửi.',{exact:true}).waitFor();
   const groupContext=cancellation.getByRole('region',{name:'Nhóm giao nhận của đơn hàng',exact:true});
   const naturalContext=groupContext.locator('.cancel-group').filter({hasText:natural.sku}),darkContext=groupContext.locator('.cancel-group').filter({hasText:dark.sku});
   await naturalContext.getByText(/Đang chuẩn bị/).waitFor();await darkContext.getByText(/Đang chuẩn bị/).waitFor();
   assert.equal(await groupContext.locator('.cancel-group').count(),2);
   assert.ok((await naturalContext.innerText()).includes(natural.variant_label+' · '+natural.sku+' × 1'));
   assert.ok((await darkContext.innerText()).includes(dark.variant_label+' · '+dark.sku+' × 1'));
   assert.ok((await darkContext.innerText()).includes(newSlot.split('-').reverse().join('/')));
   assert.equal(await confirm.isEnabled(),true);
   assert.equal(cancelRequests.length,0);assert.deepEqual(await staffOrder(),canonicalBefore);
   assert.deepEqual(await call(staff,'GET',staffPath+'/fulfillment'),beforeGroups);
  }
  async function kept(){
   await cancellation.waitFor({state:'detached'});await page.getByRole('heading',{name:order.code,exact:true}).waitFor();
   await focused('#admin-cancel-trigger');assert.equal(cancelRequests.length,0);assert.deepEqual(await staffOrder(),canonicalBefore);
   assert.deepEqual(await call(staff,'GET',staffPath+'/fulfillment'),beforeGroups);
  }
  for(const width of [1440,390]){
   await assertLabels(width);
   await openConfirmation();await page.keyboard.press('Tab');assert.equal(await keep.evaluate(e=>document.activeElement===e),true);
   await page.keyboard.press('Enter');await kept();
   await openConfirmation();await page.keyboard.press('Escape');await kept();
  }
  await openConfirmation();await keyboardActivate(page.getByRole('link',{name:'← Quay lại đơn hàng',exact:true}));await kept();
  // Stale tab starts cancellation while all groups are preparing.
  await openConfirmation();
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
  assert.equal(cancelRequests.length,0);
  await page.keyboard.press('Tab');assert.equal(await keep.evaluate(e=>document.activeElement===e),true);
  await page.keyboard.press('Tab');assert.equal(await confirm.evaluate(e=>document.activeElement===e),true);
  await page.keyboard.press('Enter');
  const rejected=await denied;assert.equal(rejected.status(),409);
  assert.deepEqual(cancelRequests,[{status:'cancelled'}]);
  const denial=page.getByRole('alert').filter({hasText:/Đã bắt đầu thực hiện đơn; không thể huỷ/});
  await denial.waitFor();await denial.getByText(/Dữ liệu đơn hàng đã được tải lại/).waitFor();
  await focused('#admin-order-error');
  await cancellation.waitFor({state:'detached'});
  await page.getByRole('heading',{name:order.code,exact:true}).waitFor();assert.equal(page.url(),target);
  assert.equal(await page.getByText('Đã cập nhật trạng thái.',{exact:true}).count(),0);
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
  // Separate real synthetic orders: buffer authentic stale PATCH responses
  // while the operator deliberately moves focus or leaves the order route.
  // The actual late response must not steal that newer focus in either case.
  for(const departure of ['focus','navigation']){
  const buyer2=await browser.newContext();
  const nextItems=[{product_id:'moc',variant_id:'natural',quantity:1}];
  const newOptions=await call(buyer2,'GET','/checkout/options?zone=HCM'),newDelivery=newOptions.options.find(o=>o.id==='hcm-delivery');assert.ok(newDelivery?.slots?.length);
  const nextQuote=await call(buyer2,'POST','/checkout/quote',{items:nextItems,zone:'HCM',option_id:newDelivery.id,slot:newDelivery.slots[0]});
  const movedOrder=await call(buyer2,'POST','/orders',{items:nextItems,quote_id:nextQuote.id,customer_name:'Synthetic focus QA',phone:'0900005678',delivery_address:'Local synthetic address',payment_method:'cod'},201,{'Idempotency-Key':randomUUID()});
  const movedPath='/orders/'+movedOrder.id,movedStaff='/admin'+movedPath,movedTarget=base+'#/admin/orders/'+movedOrder.id;
  await call(staff,'PATCH',movedStaff,{status:'confirmed'});
  const movedRow=async()=> (await call(staff,'GET','/admin/orders')).find(o=>o.id===movedOrder.id);
  const movedBefore=await movedRow(),movedReceipt=await call(buyer2,'GET',movedPath+'/receipt');assert.equal(movedBefore.can_cancel,true);
  await page.goto(movedTarget);await page.getByRole('heading',{name:movedOrder.code,exact:true}).waitFor();
  const movedRequests=[];page.on('request',r=>{if(r.method()==='PATCH'&&r.url()===api+movedStaff)movedRequests.push(r.postDataJSON());});
  await keyboardActivate(cancelButton);await cancellation.getByRole('heading',{name:'Xác nhận hủy đơn',exact:true}).waitFor();await focused('#cancel-title');
  await cancellation.getByRole('region',{name:'Nhóm giao nhận của đơn hàng',exact:true}).getByText(/Đang chuẩn bị/).waitFor();assert.equal(await confirm.isEnabled(),true);
  assert.equal(movedRequests.length,0);assert.deepEqual(await movedRow(),movedBefore);
  const beforeMove=await call(other,'GET',movedStaff+'/fulfillment'),movedGroup=beforeMove.groups[0];
  const movedCanon=await call(other,'POST',movedStaff+'/fulfillments/'+movedGroup.id+'/transition',{version:movedGroup.version,status:'in_transit'});assert.equal((await movedRow()).can_cancel,false);
  let release,seen;const gate=new Promise(resolve=>release=resolve),received=new Promise(resolve=>seen=resolve);
  const heldRoute=async route=>{
   if(route.request().method()!=='PATCH'){await route.continue();return;}
   try{const response=await route.fetch({timeout:15000});seen(response.status());await gate;await route.fulfill({response});}
   catch(error){seen(String(error));await route.abort().catch(()=>{});}
  };
  await page.route(api+movedStaff,heldRoute);
  try{
   assert.equal(movedRequests.length,0);
   await page.keyboard.press('Tab');assert.equal(await keep.evaluate(e=>document.activeElement===e),true);
   await page.keyboard.press('Tab');assert.equal(await confirm.evaluate(e=>document.activeElement===e),true);
   const sent=page.waitForRequest(r=>r.method()==='PATCH'&&r.url()===api+movedStaff);
   await page.keyboard.press('Enter');await sent;assert.equal(await received,409);assert.deepEqual(movedRequests,[{status:'cancelled'}]);
   const otherLink=page.locator('.admin-bar nav').getByRole('link',{name:'Sản phẩm',exact:true});await otherLink.focus();assert.equal(await otherLink.evaluate(e=>document.activeElement===e),true);
   await page.keyboard.press('Escape');assert.equal(await cancellation.isVisible(),true); // Cannot dismiss a submitted cancellation.
   let preserved=otherLink;
   if(departure==='navigation'){
    await page.keyboard.press('Enter');await page.waitForURL(base+'#/admin/products');await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
    preserved=page.getByRole('link',{name:'Thêm sản phẩm',exact:true});await preserved.focus();assert.equal(await preserved.evaluate(e=>document.activeElement===e),true);
   }
   const movedDenied=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url()===api+movedStaff);release();assert.equal((await movedDenied).status(),409);
   if(departure==='focus'){
    await denial.waitFor();await denial.getByText(/Dữ liệu đơn hàng đã được tải lại/).waitFor();await cancellation.waitFor({state:'detached'});
    assert.equal(page.url(),movedTarget);assert.equal(await cancelButton.count(),0);
   }else{
    assert.equal(page.url(),base+'#/admin/products');await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();assert.equal(await denial.count(),0);
   }
   assert.equal(await preserved.evaluate(e=>document.activeElement===e),true);assert.equal(await page.getByText('Đã cập nhật trạng thái.',{exact:true}).count(),0);
   const unchanged=await movedRow();assert.equal(unchanged.status,movedBefore.status);assert.equal(unchanged.can_cancel,false);assert.deepEqual(unchanged.items,movedBefore.items);assert.deepEqual(unchanged.checkout_snapshot,movedBefore.checkout_snapshot);
   assert.deepEqual((await call(staff,'GET',movedStaff+'/fulfillment')).history,movedCanon.history);assert.deepEqual(await call(buyer2,'GET',movedPath+'/receipt'),movedReceipt);
  }finally{release();await page.unroute(api+movedStaff,heldRoute);await buyer2.close();}
  }
  // Native stale-cancellation recovery states use actual single-group orders.
  // A separate staff actor advances the genuine group AND parent to shipping.
  // This is the reference's semantic state, not the split fixture's confirmed
  // parent; no synthetic replacement status or response is rendered.
  const evidence=process.env.GRIP_DEV_EVIDENCE;
  if(evidence)require('node:fs').mkdirSync(evidence,{recursive:true});
  async function singleOrder(customer){
   const options=await call(customer,'GET','/checkout/options?zone=HCM'),delivery=options.options.find(o=>o.id==='hcm-delivery');assert.ok(delivery?.slots?.length);
   const items=[{product_id:'moc',variant_id:'natural',quantity:1}];
   const quote=await call(customer,'POST','/checkout/quote',{items,zone:'HCM',option_id:delivery.id,slot:delivery.slots[0]});
   const placed=await call(customer,'POST','/orders',{items,quote_id:quote.id,customer_name:'Synthetic stale cancellation visual',phone:'0900001111',delivery_address:'Local synthetic order',payment_method:'cod'},201,{'Idempotency-Key':randomUUID()});
   const path='/orders/'+placed.id,staffPath='/admin'+path;
   await call(other,'PATCH',staffPath,{status:'confirmed'});
   const read=async()=> (await call(other,'GET','/admin/orders')).find(o=>o.id===placed.id);
   const before=await read(),receipt=await call(customer,'GET',path+'/receipt'),groups=await call(other,'GET',staffPath+'/fulfillment');
   assert.equal(before.can_cancel,true);assert.equal(before.status,'confirmed');assert.equal(groups.groups.length,1);
   return {placed,path,staffPath,read,before,receipt,groups};
  }
  async function advanceSingle(f){
   const group=f.groups.groups[0];
   await call(other,'POST',f.staffPath+'/fulfillments/'+group.id+'/transition',{version:group.version,status:'in_transit'});
   await call(other,'PATCH',f.staffPath,{status:'shipping'});
   const row=await f.read(),groups=await call(other,'GET',f.staffPath+'/fulfillment');
   assert.equal(row.status,'shipping');assert.equal(row.can_cancel,false);assert.equal(groups.groups[0].status,'in_transit');
   return {row,groups};
  }
  for(const [width,height,action] of [[390,780,'back'],[720,760,'refresh'],[720,760,'list'],[390,780,'failed-read']]){
   const customer=await browser.newContext();const f=await singleOrder(customer);
   const route=base+'#/admin/orders/'+f.placed.id;
   await page.setViewportSize({width,height});await page.goto(route);await page.getByRole('heading',{name:f.placed.code,exact:true}).waitFor();
   const requests=[];const requestListener=r=>{if(r.method()==='PATCH'&&r.url()===api+f.staffPath)requests.push(r.postDataJSON());};page.on('request',requestListener);
   await keyboardActivate(cancelButton);await focused('#cancel-title');await cancellation.getByRole('region',{name:'Nhóm giao nhận của đơn hàng',exact:true}).getByText(/Đang chuẩn bị/).waitFor();assert.equal(await confirm.isEnabled(),true);
   assert.deepEqual(requests,[]);assert.deepEqual(await f.read(),f.before);
   const advanced=await advanceSingle(f);
   const readFailure=action==='failed-read';
   let failedReads=0;
   const blockRead=async r=>{if(r.request().method()==='GET'&&failedReads===0){failedReads++;await r.abort('failed');}else await r.continue();};
   if(readFailure)await page.route(api+'/admin/orders',blockRead);
   try{
    const denied=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url()===api+f.staffPath);
    await page.keyboard.press('Tab');assert.equal(await keep.evaluate(e=>document.activeElement===e),true);
    await page.keyboard.press('Tab');assert.equal(await confirm.evaluate(e=>document.activeElement===e),true);await page.keyboard.press('Enter');assert.equal((await denied).status(),409);
    const recovery=page.getByRole('region',{name:'Không thể hủy đơn',exact:true});
    await recovery.waitFor();await focused('#admin-order-error');
    assert.deepEqual(requests,[{status:'cancelled'}]);assert.equal(page.url(),route);
    assert.equal(await page.getByText('Đã cập nhật trạng thái.',{exact:true}).count(),0);
    assert.equal(await cancelButton.count(),0);
    if(readFailure){
     assert.equal(failedReads,1);await recovery.getByText('Không thể tải lại trạng thái mới; vui lòng thử lại.',{exact:true}).waitFor();
     assert.equal(await recovery.getByText('Đang giao',{exact:true}).count(),0);
     await page.getByText(/Chi tiết đơn hàng bên dưới là dữ liệu đã tải trước đó/).waitFor();
     assert.equal(await page.getByRole('button',{name:'Đã giao',exact:true}).count(),0);
     await page.unroute(api+'/admin/orders',blockRead);
    }else{
     await recovery.getByText('Đang giao',{exact:true}).waitFor();
     await recovery.getByText('Dữ liệu đơn hàng đã được tải lại.',{exact:true}).waitFor();
     await page.getByRole('heading',{name:f.placed.code,exact:true}).waitFor();
     const group=page.locator('article.variant').filter({hasText:'SKU '+f.placed.items[0].sku});
     await group.getByText('Đang vận chuyển',{exact:true}).waitFor();
     assert.equal(await group.count(),1);
     const d=await recovery.evaluate(el=>{const r=el.getBoundingClientRect();return {width:r.width,height:r.height,x:r.x,y:r.y,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth};});
     assert.equal(d.dpr,1);assert.ok(d.x>=0&&d.x+d.width<=width+1&&d.overflow<=width);
     if(evidence&&action!=='list')await page.screenshot({path:require('node:path').join(evidence,width===390?'968-5935-actual.png':'968-5934-actual.png')});
     console.log('Native stale cancellation viewport '+width+'×'+height,JSON.stringify(d));
    }
    assert.deepEqual(await f.read(),advanced.row);assert.deepEqual(await call(other,'GET',f.staffPath+'/fulfillment'),advanced.groups);assert.deepEqual(await call(customer,'GET',f.path+'/receipt'),f.receipt);
    if(action==='list'){
     await keyboardActivate(recovery.getByRole('link',{name:'Quay lại danh sách',exact:true}));await page.waitForURL(base+'#/admin/orders');
     const link=page.getByRole('link',{name:f.placed.code,exact:true});await link.waitFor();await link.click();await page.waitForURL(route);
    }else{
     const read=page.waitForResponse(r=>r.request().method()==='GET'&&r.url()===api+'/admin/orders');
     await keyboardActivate(action==='back'?page.getByRole('link',{name:'Quay lại đơn hàng',exact:true}):recovery.getByRole('button',{name:'Làm mới đơn hàng',exact:true}));
     assert.equal((await read).status(),200);
     await focused('#admin-order-heading');
    }
    await recovery.waitFor({state:'detached'});
    await page.getByRole('heading',{name:f.placed.code,exact:true}).waitFor();
    await page.locator('article.variant').filter({hasText:'SKU '+f.placed.items[0].sku}).getByText('Đang vận chuyển',{exact:true}).waitFor();
    assert.equal(await cancelButton.count(),0);assert.deepEqual(requests,[{status:'cancelled'}]);
    assert.deepEqual(await f.read(),advanced.row);assert.deepEqual(await call(other,'GET',f.staffPath+'/fulfillment'),advanced.groups);assert.deepEqual(await call(customer,'GET',f.path+'/receipt'),f.receipt);
    console.log('PASS native staff stale cancellation '+width+'×'+height+' '+action+' exact shipping, one 409, canonical detail/receipt/history unchanged, zero retry mutation');
   }finally{
    if(readFailure)await page.unroute(api+'/admin/orders',blockRead);
    page.off('request',requestListener);await customer.close();
   }
  }
  // Actual session invalidation while a genuine denied PATCH is in flight:
  // readback may no longer be authorized. Never render cached protected order
  // details as if they were still accessible to the logged-out context.
  const authCustomer=await browser.newContext(),revoked=await browser.newContext();
  const authFixture=await singleOrder(authCustomer);
  await call(revoked,'POST','/admin/session',{token:process.env.ADMIN_TOKEN},204);
  const authPage=await revoked.newPage();authPage.setDefaultTimeout(15000);
  const authTarget=base+'#/admin/orders/'+authFixture.placed.id;
  await authPage.goto(authTarget);await authPage.getByRole('heading',{name:authFixture.placed.code,exact:true}).waitFor();
  await authPage.getByRole('button',{name:'Hủy đơn hàng',exact:true}).click();
  const authConfirm=authPage.getByRole('region',{name:'Xác nhận hủy đơn',exact:true});
  await authConfirm.getByRole('region',{name:'Nhóm giao nhận của đơn hàng',exact:true}).getByText(/Đang chuẩn bị/).waitFor();
  const authAdvanced=await advanceSingle(authFixture);
  let releaseAuth,seenAuth;const authGate=new Promise(resolve=>releaseAuth=resolve),authSeen=new Promise(resolve=>seenAuth=resolve);
  const withheld=async route=>{
   if(route.request().method()!=='PATCH'){await route.continue();return;}
   try{const response=await route.fetch({timeout:15000});seenAuth(response.status());await authGate;await route.fulfill({response});}
   catch(error){seenAuth(String(error));await route.abort().catch(()=>{});}
  };
  await authPage.route(api+authFixture.staffPath,withheld);
  const authRequests=[];authPage.on('request',r=>{if(r.method()==='PATCH'&&r.url()===api+authFixture.staffPath)authRequests.push(r.postDataJSON());});
  try{
   await authConfirm.getByRole('button',{name:'Xác nhận hủy đơn',exact:true}).click();assert.equal(await authSeen,409);
   assert.deepEqual(authRequests,[{status:'cancelled'}]);
   await call(revoked,'DELETE','/admin/session',undefined,204);
   const unauthorized=await revoked.request.get(api+'/admin/orders');assert.ok([401,403].includes(unauthorized.status()));
   const staleResponse=authPage.waitForResponse(r=>r.request().method()==='PATCH'&&r.url()===api+authFixture.staffPath);
   releaseAuth();assert.equal((await staleResponse).status(),409);
   const recovery=authPage.getByRole('region',{name:'Không thể hủy đơn',exact:true});await recovery.waitFor();
   await recovery.getByText('Không thể tải lại trạng thái mới; vui lòng thử lại.',{exact:true}).waitFor();
   assert.equal(await recovery.getByText('Đang giao',{exact:true}).count(),0);
   assert.equal(await authPage.getByText(authFixture.placed.code,{exact:false}).count(),0);
   assert.equal(await authPage.getByText(authFixture.placed.items[0].sku,{exact:false}).count(),0);
   assert.equal(await authPage.getByRole('button',{name:'Hủy đơn hàng',exact:true}).count(),0);
   assert.deepEqual(await authFixture.read(),authAdvanced.row);
   assert.deepEqual(await call(other,'GET',authFixture.staffPath+'/fulfillment'),authAdvanced.groups);
   assert.deepEqual(await call(authCustomer,'GET',authFixture.path+'/receipt'),authFixture.receipt);
   console.log('PASS stale staff cancellation actual session invalidation: denied authoritative GET, no cached protected detail or optimistic success, canonical receipt/groups unchanged');
  }finally{releaseAuth();await authPage.unroute(api+authFixture.staffPath,withheld);await revoked.close();await authCustomer.close();}
  assert.deepEqual(errors,[]);
  console.log('PASS staff split group immutable SKU/variant/quantity, independently rescheduled group, keyboard focus and safe Keep/Escape, stale 409 reconciliation, no later-focus/navigation steal, authoritative cancellation eligibility after reload, unchanged purchase history and receipt, 1440/390');
 } finally {await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
