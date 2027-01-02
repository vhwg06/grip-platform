// Actual B2B visual-stage and role regression; disposable synthetic local service only. No order.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),{randomUUID,createHash}=require('node:crypto'),{pathToFileURL}=require('node:url'),fs=require('node:fs'),path=require('node:path');
const SAVED_DRAFT_NATIVE={
 1440:{node:'1106:795',height:900,file:'State-Business-Solutions-Admin-Proposal-builder-Draft-saved-Desktop-1440__1106-795.svg',sha:'ae017c5715efd6e9aae843d81369b5fa5fb88162',crop:{x:88,y:486,width:200,height:100}},
 390:{node:'1106:815',height:1000,file:'State-Business-Solutions-Admin-Proposal-builder-Draft-saved-Mobile-390__1106-815.svg',sha:'d0359d2348771c14e0377d7c216f397dc0b5ea30',crop:{x:48,y:506,width:294,height:100}}
};
function safePNG(node,kind,data){
 assert.ok(data.length<=65536&&data.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])));
 const filename=node.replace(':','-')+'-'+kind+'.png';
 fs.writeFileSync(path.join(process.cwd(),filename),data);
 return {kind,filename,sha256:createHash('sha256').update(data).digest('hex'),dimensions:[data.readUInt32BE(16),data.readUInt32BE(20)]};
}
async function captureDraftActions(browser,page,width,rid){
 const ref=SAVED_DRAFT_NATIVE[width],old=page.viewportSize(),viewport={width,height:ref.height};
 assert.deepEqual(old,{width,height:900});
 assert.equal(new URL(page.url()).hash,'#/admin/business/'+rid);
 const file=path.resolve(__dirname,'../../figma/09-module-business-solutions',ref.file),svg=fs.readFileSync(file);
 assert.equal(createHash('sha1').update('blob '+svg.length+'\0').update(svg).digest('hex'),ref.sha);
 const text=svg.toString();
 assert.ok(text.startsWith('<svg width="'+width+'" height="'+ref.height+'"'));
 const c=ref.crop;
 assert.ok(text.includes('<rect x="'+(c.x+.5)+'" y="'+(c.y+.5)+'" width="'+(width===1440?189:293)+'" height="43" rx="7.5" fill="#FFFDF9"/>'));
 assert.ok(text.includes('<rect x="'+c.x+'" y="'+(c.y+56)+'" width="'+c.width+'" height="44" rx="8" fill="#805F24"/>'));
 try{
  await page.setViewportSize(viewport);
  assert.equal(await page.evaluate(()=>devicePixelRatio),1);
  // Genuine browser keyboard scroll to the native viewport origin. Do not
  // change focus or style to imitate Figma.
  await page.keyboard.press('Control+Home');
  await page.waitForFunction(()=>window.scrollX===0&&window.scrollY===0);
  const panel=page.locator('.proposal-saved-panel'),actions=panel.locator('.stage-actions');
  await panel.getByRole('heading',{name:'Đã lưu bản nháp',exact:true}).waitFor();
  assert.equal(await panel.getByText('Nháp riêng tư',{exact:true}).count(),1);
  assert.equal((await actions.innerText()).replace(/\s+/g,' ').trim(),'Sửa bản nháp Chia sẻ đề xuất');
  assert.equal(await actions.locator('button').count(),2);
  assert.equal(await actions.locator('a,input,textarea,select,img,svg,iframe,canvas,[role=alert]').count(),0);
  const buttons=[actions.getByRole('button',{name:'Sửa bản nháp',exact:true}),actions.getByRole('button',{name:'Chia sẻ đề xuất',exact:true})];
  for(const button of buttons){assert.ok(await button.isVisible());assert.ok(await button.isEnabled());}
  const metrics=await actions.evaluate(e=>{
   const buttons=Array.from(e.querySelectorAll('button'));
   const items=buttons.map(b=>{const r=b.getBoundingClientRect(),s=getComputedStyle(b);return {x:r.x,y:r.y,width:r.width,height:r.height,background:s.backgroundColor,border:s.borderTopColor,radius:s.borderRadius,focusVisible:b.matches(':focus-visible')};});
   const [a,b]=items,pointInside=(x,y,contains)=>{const hit=document.elementFromPoint(x,y);return !!hit&&contains(hit);};
   const hit=items.every((r,i)=>[[r.x+r.width/2,r.y+r.height/2],[r.x+5,r.y+5],[r.x+r.width-5,r.y+r.height-5]].every(([x,y])=>pointInside(x,y,h=>h===buttons[i]||buttons[i].contains(h))));
   const gap=b.y-a.y-a.height;
   return {items,gap,hit,gapSafe:pointInside(a.x+a.width/2,a.y+a.height+gap/2,h=>h===e||h===e.parentElement),panelBackground:getComputedStyle(e.parentElement).backgroundColor};
  });
  const [a,b]=metrics.items;
  assert.ok(metrics.hit&&metrics.gapSafe&&Math.abs(metrics.gap-12)<=1);
  assert.ok(Math.abs(a.x-b.x)<=1&&Math.abs(a.width-(width===1440?190:294))<=2&&Math.abs(b.width-c.width)<=2);
  assert.ok(a.height>=44&&a.height<=47&&b.height>=44&&b.height<=47);
  const left=Math.floor(Math.min(a.x,b.x)),top=Math.floor(a.y),right=Math.ceil(Math.max(a.x+a.width,b.x+b.width)),bottom=Math.ceil(b.y+b.height);
  const clip={x:left,y:top,width:right-left,height:bottom-top};
  assert.ok(left>=0&&top>=0&&right<=width&&bottom<=ref.height);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&window.scrollY===0));
  const context=await browser.newContext({viewport,deviceScaleFactor:1,offline:true});
  let sourcePNG;
  try{
   const p=await context.newPage();await p.goto(pathToFileURL(file).href);
   assert.deepEqual(await p.locator('svg').boundingBox(),{x:0,y:0,width,height:ref.height});
   sourcePNG=await p.screenshot({clip:c,animations:'disabled'});
  }finally{await context.close();}
  assert.equal((await actions.innerText()).replace(/\s+/g,' ').trim(),'Sửa bản nháp Chia sẻ đề xuất');
  assert.deepEqual(await buttons[0].boundingBox(),{x:a.x,y:a.y,width:a.width,height:a.height});
  assert.deepEqual(await buttons[1].boundingBox(),{x:b.x,y:b.y,width:b.width,height:b.height});
  assert.equal(await page.evaluate(()=>window.scrollY),0);
  const actualPNG=await page.screenshot({clip,animations:'disabled'});
  const screenshots=[safePNG(ref.node,'source-draft-actions',sourcePNG),safePNG(ref.node,'actual-draft-actions',actualPNG)];
  const data={node:ref.node,source_blob:ref.sha,viewport,dpr:1,route:'#/admin/business/:id',fixture:'isolated synthetic staff saved private proposal',state:'draft saved, private, edit or explicit share',commit:process.env.GITHUB_SHA,source_crop:c,actual_crop:clip,metrics,screenshots,copy:{source:['Tiếp tục chỉnh sửa','Chia sẻ với khách'],actual:['Sửa bản nháp','Chia sẻ đề xuất']},scope:'two action buttons and gap only; wording, focus and background/position measured; no full-frame parity'};
  fs.writeFileSync(path.join(process.cwd(),ref.node.replace(':','-')+'-draft-native.json'),JSON.stringify(data,null,2)+'\n');
  console.log('DRAFT_ACTIONS_NATIVE '+JSON.stringify(data));
 }finally{await page.setViewportSize(old);}
}
(async()=>{
 const url=new URL(process.env.GRIP_TEST_WEB);assert.equal(url.hostname,'127.0.0.1');const base=url.origin+'/',api=base+'api/v1';
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM,args:['--no-sandbox']});
 try{
  const buyer=await browser.newContext(),errors=[];
  const call=async(ctx,method,p,data,want=200)=>{const r=await ctx.request.fetch(api+p,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+p);return r.status()===204?null:await r.json();};
  await call(buyer,'POST','/auth/login',{email:process.env.GRIP_TEST_EMAIL,password:process.env.GRIP_TEST_PASSWORD});
  const evidence=process.env.GRIP_DEV_EVIDENCE;if(evidence)fs.mkdirSync(evidence,{recursive:true});
  for(const width of [390,1440]){
   const key=randomUUID().slice(0,8),name='Local B2B '+width+' '+key,staff=await browser.newContext({viewport:{width,height:900},deviceScaleFactor:1}),page=await staff.newPage();page.setDefaultTimeout(20000);page.on('pageerror',e=>errors.push(e.message));
   const org=await call(buyer,'POST','/membership/businesses',{name},201),summary='Planning '+width+' '+key;
   const r=await call(buyer,'POST','/business/requests',{business_id:org.id,request_type:'planning_help',summary,requirements:'Synthetic workspace seats'},201),rid=r.id,detailPath='/business/requests/'+rid;
   const customer=()=>call(buyer,'GET',detailPath),staffDetail=()=>call(staff,'GET','/admin'+detailPath);
   const btn=n=>page.getByRole('button',{name:n,exact:true}),heading=n=>page.getByRole('heading',{name:n,exact:true});
   async function view(label){assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),label+' overflow '+width);if(evidence)await page.screenshot({path:path.join(evidence,width+'-'+label+'.png'),fullPage:true});}
   async function panelLayout(selector){const boxes=await page.locator(selector).evaluateAll(es=>es.map(e=>{const b=e.getBoundingClientRect();return{x:b.x,y:b.y,right:b.right,bottom:b.bottom}}));assert.equal(boxes.length,2);if(width===390)assert.ok(boxes[1].y>=boxes[0].bottom);else assert.ok(boxes[1].x>=boxes[0].right-1);}
   await page.goto(base+'#/admin/business');await btn('Dùng mã thiết lập quản trị').click();await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);await btn('Đăng nhập').click();await heading('Yêu cầu doanh nghiệp').waitFor();
   assert.equal(await page.locator('.admin-bar').getByText('GRIP Admin',{exact:true}).count(),1);assert.equal(await page.locator('.business-tools').getAttribute('open'),null);
   await page.getByText('Menu quản trị',{exact:true}).click();await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).waitFor({state:'visible'});assert.ok(await page.getByRole('navigation',{name:'Nghiệp vụ quản trị'}).getByRole('link').count()>=10);assert.ok(await btn('Đăng xuất').isVisible());await page.getByText('Menu quản trị',{exact:true}).click();
   await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Đang làm').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByRole('heading',{name:summary,exact:true}).waitFor();await view('queue-working');
   await page.locator('.biz-row').getByRole('link',{name:'Mở phương án',exact:true}).click();
   await heading('Phương án v1: Bản nháp').waitFor();await heading(name).waitFor();await panelLayout('.builder>.work-panel');await view('builder-empty');
   const option=page.locator('label').filter({hasText:'Phiên bản đang bán'}).locator('select');
   await option.selectOption('moc/natural');await page.getByLabel('Tìm sản phẩm hoặc SKU').fill('MOC-NATURAL');await page.locator('.catalog-choice').getByText('Ghế băng Mộc',{exact:true}).waitFor();assert.equal(await page.locator('.catalog-choice').count(),1);
   await page.getByLabel('Tóm tắt đề xuất').fill('Synthetic proposal '+key);await page.getByLabel('Ghi chú phương án').fill('Synthetic working note');await page.getByLabel('Số lượng',{exact:true}).fill('2');await btn('Thêm vào đề xuất').click();
   const beforeDraft=await customer(),ordersBefore=await call(buyer,'GET','/orders');assert.deepEqual(ordersBefore,[]);
   const draftPath='/api/v1/admin'+detailPath+'/proposal',draftWrites=[];
   const observe=request=>{const p=new URL(request.url()).pathname;if(p.startsWith('/api/v1/')&&!['GET','HEAD','OPTIONS'].includes(request.method()))draftWrites.push([request.method(),p]);};
   page.on('request',observe);
   await view('builder-selected');const [saved]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname===draftPath&&r.request().method()==='POST'),btn('Lưu đề xuất nháp').click()]);
   assert.equal(saved.status(),200);assert.deepEqual(saved.request().postDataJSON(),{summary:'Synthetic proposal '+key,items:[{product_id:'moc',variant_id:'natural',quantity:2}],notes:'Synthetic working note',draft:true});
   await heading('Phương án v1: Đã lưu').waitFor();await page.getByText('Nháp riêng tư',{exact:true}).waitFor();assert.deepEqual((await customer()).proposals,[]);let d=await staffDetail();assert.equal(d.proposals[0].status,'draft');assert.equal(d.proposals[0].lines[0].quantity,2);
   const savedDraft=d.proposals[0];assert.deepEqual(await saved.json(),d);assert.deepEqual(await customer(),beforeDraft);
   assert.deepEqual(draftWrites,[['POST',draftPath]]);
   await view('proposal-saved');await captureDraftActions(browser,page,width,rid);await btn('Sửa bản nháp').click();await heading('Phương án v1: Bản nháp').waitFor();assert.equal(await page.getByLabel('Tóm tắt đề xuất').inputValue(),'Synthetic proposal '+key);await btn('Quay lại bản đã lưu').click();await heading('Phương án v1: Đã lưu').waitFor();
   assert.deepEqual(await staffDetail(),d);assert.deepEqual(await customer(),beforeDraft);assert.deepEqual(draftWrites,[['POST',draftPath]]);
   await btn('Chia sẻ đề xuất').click();const confirmation=page.locator('.publish-confirm');
   await confirmation.getByRole('heading',{name:'Chia sẻ đề xuất nháp này với khách hàng?',exact:true}).waitFor();
   await confirmation.getByRole('button',{name:'Hủy',exact:true}).click();await confirmation.waitFor({state:'detached'});
   assert.deepEqual(await staffDetail(),d);assert.deepEqual(await customer(),beforeDraft);assert.deepEqual(draftWrites,[['POST',draftPath]]);
   const sharePath=draftPath+'/'+savedDraft.id+'/share';
   await btn('Chia sẻ đề xuất').click();const [published]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname===sharePath&&r.request().method()==='POST'),btn('Xác nhận').click()]);
   assert.equal(published.status(),200);assert.deepEqual(published.request().postDataJSON(),{});
   await heading('Báo giá: Bản nháp').waitFor();assert.equal((await customer()).proposals[0].status,'shared');
   const publicShared=await customer(),staffShared=await staffDetail();
   assert.deepEqual(await published.json(),staffShared);
   assert.equal(publicShared.proposals.length,1);assert.equal(publicShared.proposals[0].id,savedDraft.id);assert.equal(publicShared.proposals[0].version,savedDraft.version);assert.equal(publicShared.proposals[0].summary,savedDraft.summary);
   assert.equal(publicShared.proposals[0].lines[0].quantity,2);assert.ok(!Object.hasOwn(publicShared.proposals[0],'notes'));assert.deepEqual(publicShared.quotations,[]);assert.equal(publicShared.handoff,null);
   assert.deepEqual(await call(buyer,'GET','/orders'),ordersBefore);assert.deepEqual(draftWrites,[['POST',draftPath],['POST',sharePath]]);page.off('request',observe);
   console.log('PASS saved private proposal '+width+': save200 and exact draft, edit/back and cancel unchanged, explicit share200 same draft ID, customer visibility, no Order/handoff');
   await btn('Lưu báo giá nháp').click();await heading('Báo giá: Đã lưu').waitFor();d=await staffDetail();assert.equal(d.quotations[0].status,'draft');assert.deepEqual((await customer()).quotations,[]);await view('quote-saved');
   await btn('Phát hành báo giá').click();await btn('Xác nhận').click();await heading('Báo giá: Đã phát hành').waitFor();d=await customer();assert.equal(d.quotations[0].status,'issued');assert.equal(d.handoff,null);assert.equal(d.quotations[0].lines[0].quantity,2);await panelLayout('.quote-grid>.work-panel');await view('issued');
   await btn('Theo dõi phản hồi khách').click();await heading('Lịch sử đề xuất và báo giá').waitFor();await btn('Quay lại phương án / báo giá').click();await heading('Báo giá: Đã phát hành').waitFor();
   await page.getByRole('link',{name:'Quay lại yêu cầu doanh nghiệp',exact:true}).click();await heading('Yêu cầu doanh nghiệp').waitFor();await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Chờ khách').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByText('Đã phát hành báo giá',{exact:true}).waitFor();await view('queue-waiting');
   await call(buyer,'POST',detailPath+'/decline',{quotation_id:d.quotations[0].id});await page.reload();await heading('Yêu cầu doanh nghiệp').waitFor();await page.getByLabel('Tìm doanh nghiệp').fill(name);await btn('Hoàn tất').click();await page.locator('.queue-count').getByText('1 yêu cầu',{exact:true}).waitFor();await page.locator('.biz-row').getByText('Đã từ chối',{exact:true}).waitFor();await view('queue-done');assert.equal((await customer()).handoff,null);assert.deepEqual(await call(buyer,'GET','/orders'),ordersBefore);await staff.close();
  }
  const support=await browser.newContext();await call(support,'POST','/admin/session',{token:process.env.ADMIN_SUPPORT_TOKEN},204);await call(support,'GET','/admin/business/requests',undefined,403);const sp=await support.newPage();sp.setDefaultTimeout(15000);await sp.goto(base+'#/admin/business');await sp.waitForURL('**/#/admin/customers');assert.equal(await sp.getByRole('heading',{name:'Yêu cầu doanh nghiệp',exact:true}).count(),0);await support.close();
  assert.deepEqual(errors,[]);console.log('PASS R17 B2B actual queue working/waiting/done, search/counts, compact accessible menu, two-panel builder and issued layout at 390/1440, private draft/save/edit/share/issue and actual decline, role denied, no order');
 }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1;});

