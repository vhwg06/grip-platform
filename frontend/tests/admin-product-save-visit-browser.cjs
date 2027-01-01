'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {randomUUID}=require('node:crypto');
(async()=>{
 const u=new URL(process.env.GRIP_TEST_WEB||process.env.GRIP_URL);
 assert.equal(u.hostname,'127.0.0.1','synthetic local fixture only');
 assert.ok(process.env.ADMIN_TOKEN,'local synthetic staff fixture required');
 const base=u.origin+'/',api=base+'api/v1',endpoint=api+'/admin/products',key=randomUUID().slice(0,8);
 const id=letter=>'save-visit-'+letter+'-'+key,title=letter=>'Save visit '+letter+' '+key;
 const browser=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH});
 let releaseAck=()=>{};
 try{
  const ctx=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1}),page=await ctx.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.setDefaultTimeout(18000);
  const call=async(method,path,data,want=200)=>{const r=await ctx.request.fetch(api+path,{method,...(data===undefined?{}:{data})});assert.equal(r.status(),want,method+' '+path);return r.status()===204?null:await r.json();};
  const rows=()=>call('GET','/admin/products');
  const row=async pid=>{const found=(await rows()).filter(x=>x.id===pid);assert.equal(found.length,1,'unique stored row '+pid);return found[0];};
  const absent=async pid=>assert.equal((await rows()).filter(x=>x.id===pid).length,0,'unsaved product must not exist');
  const draft=async(letter,wantName=title(letter))=>{
   const r=await row(id(letter));assert.equal(r.status,'draft');assert.equal(r.name,wantName);assert.equal(r.slug,id(letter));assert.equal(r.variants.length,0);
   assert.equal((await ctx.request.get(api+'/catalog/products/'+id(letter))).status(),404);return r;
  };
  const name=page.locator('#product-overview').getByLabel('Tên sản phẩm',{exact:true}),slug=page.locator('#product-overview').getByLabel('Đường dẫn',{exact:true}),desc=page.locator('#product-overview').getByLabel('Mô tả',{exact:true});
  const post=r=>r.url()===endpoint&&r.request().method()==='POST';
  const listGet=r=>r.url()===endpoint&&r.method()==='GET';
  const newButton=()=>page.getByRole('button',{name:'Tạo bản nháp',exact:true});
  const saveButton=()=>page.getByRole('button',{name:'Lưu thay đổi',exact:true});
  const notices=()=>page.locator('.workspace-notice').allTextContents();
  const alerts=()=>page.locator('.catalog-admin>.error-msg').allTextContents();
  await page.goto(base+'#/admin/products');
  await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();
  await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);
  await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
  await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
  const category=await call('POST','/admin/references',{kind:'category',code:'save-visit-cat-'+key,name:'Save visit category '+key});
  const add=async(letter,categoryName=category.name)=>{
   await page.getByRole('link',{name:'Thêm sản phẩm',exact:true}).click();
   await page.getByRole('heading',{name:'Thêm sản phẩm',exact:true}).waitFor();
   await name.fill(title(letter));await slug.fill(id(letter));
   await page.locator('#product-overview select').selectOption(categoryName);
   await desc.fill('Initial synthetic '+title(letter));
  };
  const list=async()=>{await page.locator('.workspace-top .back').click();await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();};
  const open=async(letter,heading=title(letter))=>{await page.getByRole('link',{name:heading,exact:true}).click();await page.waitForURL('**/#/admin/products/'+id(letter));await page.getByRole('heading',{name:heading,exact:true}).waitFor();};
  const normalCreate=async(letter)=>{
   const pending=page.waitForResponse(post);await newButton().click();const r=await pending;assert.equal(r.status(),201);assert.equal((await r.json()).id,id(letter));
   await page.waitForURL('**/#/admin/products/'+id(letter));await page.getByRole('heading',{name:title(letter),exact:true}).waitFor();
   assert.equal(await name.inputValue(),title(letter));return draft(letter);
  };
  const stage=async(n,d)=>{
   await name.fill(n);await desc.fill(d);await desc.focus();assert.equal(await desc.evaluate(e=>e===document.activeElement),true);
   return {n,d,slug:await slug.inputValue(),notices:await notices(),alerts:await alerts(),route:new URL(page.url()).hash};
  };
  const assertVisit=async(expected,reload,label)=>{
   assert.equal(new URL(page.url()).hash,expected.route,label+' route');
   assert.equal(await name.inputValue(),expected.n,label+' staged name');assert.equal(await desc.inputValue(),expected.d,label+' staged description');assert.equal(await slug.inputValue(),expected.slug,label+' staged slug');
   assert.deepEqual(await notices(),expected.notices,label+' no stale success notice');assert.deepEqual(await alerts(),expected.alerts,label+' no stale error');
   assert.equal(await desc.evaluate(e=>e===document.activeElement),true,label+' focus');assert.equal(reload,false,label+' no stale reload');
  };
  // Keep the actual response, including real server rejection. Only delay its
  // delivery to the browser; do not mock HTTP outcome or repeat the command.
  async function holdCreate(letter,want=201,errorCode=null){
   let resolveReady,rejectReady,postCount=0,fulfillError=null;const paths=[];
   const ready=new Promise((yes,no)=>{resolveReady=yes;rejectReady=no;});ready.catch(()=>{});
   const gate=new Promise(yes=>{releaseAck=yes;});
   const watch=req=>{const url=new URL(req.url());if(url.origin===u.origin&&url.pathname.startsWith('/api/v1/admin/products')&&['POST','PUT','PATCH','DELETE'].includes(req.method()))paths.push(req.method()+' '+url.pathname);};
   page.on('request',watch);
   const handler=async route=>{
    if(route.request().method()!=='POST'){await route.continue();return;}
    try{
     postCount++;const body=route.request().postDataJSON();assert.equal(body.id,id(letter));assert.equal(body.slug,id(letter));assert.equal(body.name,title(letter));
     const actual=await route.fetch();assert.equal(actual.status(),want,'actual fixture backend outcome');
     const result=await actual.json();
     if(want===201)assert.equal(result.id,id(letter));else assert.equal(result.error,errorCode);
     resolveReady();await gate;await route.fulfill({response:actual});
    }catch(e){fulfillError=e;rejectReady(e);await route.abort().catch(()=>{});}
   };
   await page.route(endpoint,handler);await newButton().click();
   let timeout;try{await Promise.race([ready,new Promise((_,reject)=>{timeout=setTimeout(()=>reject(new Error('actual POST did not settle in 15s')),15000);})]);}finally{clearTimeout(timeout);}
   assert.equal(postCount,1);const committed=want===201?await draft(letter):(await absent(id(letter)),null);
   return {committed,async release(){
    const lateGet=page.waitForRequest(listGet,{timeout:4000}).then(()=>true,()=>false);
    const response=page.waitForResponse(post,{timeout:18000});releaseAck();const ack=await response;assert.equal(ack.status(),want);await ack.finished();
    const reload=await lateGet;
    if(reload)await page.locator('#product-overview').waitFor({state:'visible'});
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.unroute(endpoint,handler);page.off('request',watch);assert.equal(fulfillError,null);assert.equal(postCount,1);assert.deepEqual(paths,['POST /api/v1/admin/products']);
    return reload;
   }};
  }
  // Desktop cross-object race; ordinary create first is positive control.
  await add('a');const beforeA=await normalCreate('a');
  console.log('CONTROL PASS: normal create A with real HTTP 201 and stored draft');
  await list();await add('b');const b=await holdCreate('b');
  await list();await open('a');const stagedA=await stage('Unsaved '+title('a'),'Unsaved A description '+key);
  assert.deepEqual(await row(id('a')),beforeA,'A staged edits are not persisted');
  const aReload=await b.release();
  await assertVisit(stagedA,aReload,'1440 stale B ACK');assert.deepEqual(await row(id('a')),beforeA);assert.deepEqual(await row(id('b')),b.committed);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  // Explicit normal save after receipt verifies lock release and normal edit readback.
  const edit=page.waitForResponse(r=>r.url()===endpoint+'/'+id('a')&&r.request().method()==='PUT');
  await saveButton().click();const edited=await edit;assert.equal(edited.status(),200);
  const editedRow=await edited.json();assert.equal(editedRow.id,id('a'));assert.equal(editedRow.name,stagedA.n);assert.equal(editedRow.description,stagedA.d);assert.equal(editedRow.revision,beforeA.revision+1);
  await page.locator('.workspace-notice').filter({hasText:'Đã lưu '+stagedA.n+'.'}).waitFor();
  assert.equal(await name.inputValue(),stagedA.n);assert.equal(await desc.inputValue(),stagedA.d);assert.deepEqual(await row(id('a')),editedRow);
  assert.equal(new URL(page.url()).hash,'#/admin/products/'+id('a'));
  console.log('PASS 1440: late create ACK preserves another product draft; ordinary update after ACK');
  // Same route revisit is a different visit: C finishes while D is staged.
  await page.setViewportSize({width:390,height:900});await list();await add('c');const c=await holdCreate('c');
  await list();await add('d');const stagedD=await stage(title('d'),'Initial synthetic '+title('d'));
  assert.equal(stagedD.route,'#/admin/products/new');await absent(id('d'));
  const dReload=await c.release();await assertVisit(stagedD,dReload,'390 stale same-route C ACK');
  assert.deepEqual(await row(id('c')),c.committed);await absent(id('d'));
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  const d=await normalCreate('d');assert.equal(d.description,stagedD.d);assert.deepEqual(await row(id('c')),c.committed);
  console.log('PASS 390: late same-route new draft ACK does not redirect or reset the new visit; ordinary create succeeds');
  // Real rejection of E: category was active when selected and then became
  // inactive in the isolated fixture before the staff create command reached it.
  await list();
  const inactive=await call('POST','/admin/references',{kind:'category',code:'save-visit-error-'+key,name:'Save visit error '+key});
  await add('e',inactive.name);await call('PUT','/admin/references/'+inactive.id,{...inactive,active:false});
  const e=await holdCreate('e',422,'CATEGORY_INACTIVE');
  await list();await add('f');const stagedF=await stage(title('f'),'Initial synthetic '+title('f'));
  await absent(id('e'));await absent(id('f'));
  const fReload=await e.release();await assertVisit(stagedF,fReload,'390 stale rejected E ACK');
  await absent(id('e'));await absent(id('f'));
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await normalCreate('f');await absent(id('e'));assert.deepEqual(errors,[]);
  console.log('PASS 390: real late 422 category rejection cannot contaminate new visit; normal create after rejection');
 }finally{releaseAck();await browser.close();}
})().catch(e=>{console.error('FAIL '+e.message);process.exitCode=1;});
