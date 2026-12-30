// R30 real read-only native/short viewport Browse regression. Uses the existing
// public fixture; no created catalog/direct-add items or Cart/Order mutations.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const baseline=process.env.GRIP_BROWSE_BASELINE==='1';
const sameColumns=(a,b)=>{assert.equal(a.length,b.length);a.forEach((n,i)=>assert.ok(Math.abs(n-b[i])<1,{a,b}));};
const geom=async p=>p.evaluate(()=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y+scrollY,w:r.width,h:r.height}};const grid=document.querySelector('.catalog-results .grid');return {scroll:document.documentElement.scrollWidth,grid:rect(grid),columns:getComputedStyle(grid).gridTemplateColumns.split(' ').map(parseFloat),cards:[...grid.querySelectorAll('article.catalog-card')].map(c=>({name:c.querySelector('h3').innerText,box:rect(c),photo:rect(c.querySelector('.photo img')||c.querySelector('.no-photo')),heading:rect(c.querySelector('h3'))}))}});
const count=async(p,n)=>{await p.locator('.toolbar p').filter({hasText:new RegExp('^'+n+' sản phẩm$')}).waitFor();await p.waitForFunction(n=>document.querySelectorAll('.catalog-results .catalog-card').length===n,n)};
async function snapshot(p,name,g){console.log(name,JSON.stringify(g));if(process.env.GRIP_EVIDENCE_DIR)await p.screenshot({path:process.env.GRIP_EVIDENCE_DIR+'/'+(baseline?'baseline':'after')+'-'+name+'.png',fullPage:true})}
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{
 for(const width of [768,1024,1440]){
  const p=await b.newPage({viewport:{width,height:width===1440?2360:900}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
  try{
   await p.goto(base+'/#/catalog');await count(p,3);await p.evaluate(()=>document.fonts.ready);const before=await geom(p);await snapshot(p,width+'-many',before);
   const side=p.getByRole('complementary',{name:'Bộ lọc máy tính'});await side.getByText('Giá',{exact:true}).click();await side.getByLabel('Đến 2.500.000₫',{exact:true}).check();await count(p,1);const single=await geom(p);await snapshot(p,width+'-one',single);
   if(!baseline){assert.equal(before.scroll,width);assert.equal(single.scroll,width);assert.equal(single.cards.length,1);assert.equal(single.cards[0].name,'Ghế băng Noma');assert.ok(Math.abs(single.cards[0].photo.w-before.cards[0].photo.w)<1);assert.ok(Math.abs(single.cards[0].photo.h-before.cards[0].photo.h)<1);sameColumns(single.columns,before.columns);if(width===1440){assert.equal(single.columns.length,4);assert.ok(Math.abs(single.cards[0].photo.w-256)<1);assert.ok(Math.abs(single.cards[0].photo.h-260)<1);assert.ok(single.cards[0].heading.y<1250)}}
   // Clear is a real filter reset, not client-side fake slots.
   await side.getByRole('button',{name:'Xóa bộ lọc',exact:true}).click();await count(p,3);
   // Real read-only search candidate for exactly two records; never insert fixture.
   let query;for(const q of ['a','gỗ','vải dệt','Ghế băng n','chân gỗ','băng','sofa']){const r=await p.request.get(base+'/api/v1/catalog/products?limit=12&page=1&q='+encodeURIComponent(q));if(r.ok()&&(await r.json()).total===2){query=q;break}}
   if(query){console.log('REAL TWO-RESULT SEARCH',query);await p.goto(base+'/#/search?q='+encodeURIComponent(query));await count(p,2);const two=await geom(p);await snapshot(p,width+'-two',two);
    if(!baseline){assert.equal(two.cards.length,2);sameColumns(two.columns,before.columns);assert.ok(two.cards.every(c=>Math.abs(c.photo.w-before.cards[0].photo.w)<1));}
   }else console.log('TWO-RESULT FIXTURE NOT AVAILABLE',width);
   if(!baseline){await p.goto(base+'/#/catalog');await count(p,3);const moc=p.locator('.catalog-card').filter({has:p.getByRole('heading',{name:'Ghế băng Mộc',exact:true})});assert.equal(await moc.getByRole('button',{name:'Thêm vào giỏ',exact:true}).count(),0);const detail=moc.getByRole('link',{name:'Xem chi tiết',exact:true});await detail.focus();await p.keyboard.press('Enter');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);assert.deepEqual(errors,[]);console.log('PASS R30 stable desktop grid',width)}
  }finally{await p.close()}
 }
 for(const height of [844,2220]){
  const p=await b.newPage({viewport:{width:390,height}});p.setDefaultTimeout(15000);
  try{await p.goto(base+'/#/catalog');await count(p,3);const old=await geom(p);await snapshot(p,'390x'+height+'-many',old);
   const trigger=p.getByRole('button',{name:'Lọc sản phẩm',exact:true});await trigger.focus();await p.keyboard.press('Enter');const dialog=p.getByRole('dialog',{name:'Lọc sản phẩm',exact:true});await dialog.waitFor();
   if(!baseline){
    assert.ok(await dialog.getByRole('button',{name:'Đóng bộ lọc'}).evaluate(e=>e===document.activeElement));
    await dialog.getByRole('heading',{name:'Lọc sản phẩm',exact:true}).waitFor();
    const cat=dialog.getByText('Danh mục',{exact:true});await cat.focus();await p.keyboard.press('Enter');
    await dialog.getByLabel('Ghế sofa',{exact:true}).focus();await p.keyboard.press('Space');await dialog.getByRole('button',{name:'Xem 0 sản phẩm',exact:true}).waitFor();await p.locator('.toolbar p').filter({hasText:/^0 sản phẩm$/}).waitFor();
    await dialog.getByLabel('Ghế băng',{exact:true}).focus();await p.keyboard.press('Space');await dialog.getByRole('button',{name:'Xem 3 sản phẩm',exact:true}).waitFor();
    const material=dialog.getByText('Chất liệu',{exact:true});await material.focus();await p.keyboard.press('Enter');
   }
   await dialog.getByText('Giá',{exact:true}).click();await dialog.getByLabel('Đến 2.500.000₫',{exact:true}).check();await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).waitFor();
   const d=await dialog.evaluate(e=>{const r=e.getBoundingClientRect(),a=e.querySelector('.apply').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,apply:[a.x,a.y,a.width,a.height],active:document.activeElement?.tagName}});
   console.log('DIALOG',height,JSON.stringify(d));if(process.env.GRIP_EVIDENCE_DIR)await p.screenshot({path:process.env.GRIP_EVIDENCE_DIR+'/'+(baseline?'baseline':'after')+'-dialog-'+height+'.png',fullPage:true});
   if(!baseline){
    assert.ok(Math.abs(d.x-24)<1&&Math.abs(d.y-96)<1&&Math.abs(d.w-342)<1,d);assert.ok(d.h<=height-112+1,d);
    const view=dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true});await view.scrollIntoViewIfNeeded();const r=await view.boundingBox();assert.ok(r.x>=24&&r.x+r.width<=366&&r.y>=96&&r.y+r.height<=height,r);
    assert.ok(await view.isEnabled());await view.focus();assert.ok(await view.evaluate(e=>e===document.activeElement));
    await p.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});assert.ok(await trigger.evaluate(e=>e===document.activeElement));await count(p,1); // Instant selection survives close; no invented Apply semantics.
    await trigger.click();await dialog.waitFor();await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).waitFor();
   }
   await dialog.getByRole('button',{name:'Xem 1 sản phẩm',exact:true}).click();await dialog.waitFor({state:'hidden'});await count(p,1);const one=await geom(p);await snapshot(p,'390x'+height+'-one',one);
   if(!baseline){assert.equal(one.scroll,390);assert.ok(Math.abs(one.cards[0].photo.w-342)<1);assert.ok(Math.abs(one.cards[0].photo.h-170)<1);assert.ok(Math.abs(one.cards[0].photo.w-old.cards[0].photo.w)<1);
    await trigger.click();await dialog.waitFor();await dialog.getByRole('button',{name:'Xóa bộ lọc',exact:true}).click();await dialog.getByRole('button',{name:'Xem 3 sản phẩm',exact:true}).waitFor();await dialog.getByRole('button',{name:'Đóng bộ lọc'}).click();await dialog.waitFor({state:'hidden'});await count(p,3);
    assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{"cart":[]}').cart.length),0);console.log('PASS R30 inset mobile filter keyboard/instant count/close/clear',height);
   }
  }finally{await p.close()}
 }
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
