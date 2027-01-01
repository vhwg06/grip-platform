// R17 direct-native layout controls, actual public catalog and delivery APIs.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const [width,height,columns] of [[390,2600,2],[1440,1800,3]]){
 const p=await b.newPage({viewport:{width,height}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 try{
 await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();
 await p.getByText('Gỗ tối',{exact:true}).click();await p.getByText(/Mã sản phẩm: MOC-DARK/i).waitFor();
 const summary=p.locator('.summary');assert.equal(await summary.getByText('Gỗ tối',{exact:true}).count(),1);
 const geom=await summary.evaluate(e=>({bg:getComputedStyle(e).backgroundColor,columns:getComputedStyle(e).gridTemplateColumns,w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}));
 // Exact selected summary fill #DFE7DE in 864:4565/4566 and 952:1116/1245.
 assert.equal(geom.bg,'rgb(223, 231, 222)');assert.equal(geom.columns.split(' ').length,width===390?1:2);assert.ok(Math.abs(geom.w-(width===390?342:512))<1,geom);
 const [delivery,pickup]=await p.locator('.destination').all();assert.equal(await delivery.getAttribute('aria-expanded'),'false');assert.equal(await pickup.getAttribute('aria-expanded'),'false');
 await delivery.focus();await p.keyboard.press('Enter');assert.equal(await delivery.getAttribute('aria-expanded'),'true');
 const req=p.waitForResponse(r=>r.url().includes('/api/v1/checkout/options?zone=HCM')&&r.ok());await p.getByLabel('Khu vực').selectOption('HCM');const choices=(await(await req).json()).options.filter(x=>x.method==='delivery'&&x.slots.length);assert.ok(choices.length);
 const panel=p.locator('#destination-delivery');for(const choice of choices)await panel.getByText(choice.label,{exact:true}).waitFor();
 await pickup.click();assert.equal(await delivery.getAttribute('aria-expanded'),'false');assert.equal(await pickup.getAttribute('aria-expanded'),'true');
 const pick=(await (await p.request.get(base+'/api/v1/checkout/options?zone=HCM')).json()).options.filter(x=>x.method==='pickup'&&x.slots.length);
 for(const choice of pick)await p.locator('#destination-pickup').getByText(choice.label,{exact:true}).waitFor();
 if(!pick.length)await p.locator('#destination-pickup').getByText('Chưa có lịch phù hợp.',{exact:true}).waitFor();
 await pickup.click();const actual=await (await p.request.get(base+'/api/v1/catalog/products/moc/recommendations')).json();
 const strip=p.locator('.similar .strip');await strip.waitFor();assert.equal(await strip.locator('a').count(),actual.length);
 const layout=await strip.evaluate(e=>({cols:getComputedStyle(e).gridTemplateColumns.split(' ').length,rects:[...e.querySelectorAll('a')].map(a=>({x:a.offsetLeft,y:a.offsetTop,w:a.getBoundingClientRect().width,h:a.querySelector('img')?.getBoundingClientRect().height}))}));assert.equal(layout.cols,columns);assert.equal(layout.rects[0].h,width===390?120:170);assert.equal(layout.rects[0].y,layout.rects[1].y);
 for(const item of actual){const a=strip.locator('a').filter({hasText:item.model.name});assert.equal(await a.count(),1);assert.equal(await a.getAttribute('href'),'#/products/'+encodeURIComponent(item.model.slug));}
 const spec=p.locator('.spec-grid');assert.equal(await spec.evaluate(e=>getComputedStyle(e).gridTemplateColumns.split(' ').length),width===390?1:3);
 const first=spec.locator('details').first();await first.locator('summary').focus();const was=await first.evaluate(e=>e.open);await p.keyboard.press('Enter');assert.equal(await first.evaluate(e=>e.open),!was);await p.keyboard.press('Enter');assert.equal(await first.evaluate(e=>e.open),was);
 assert.deepEqual(errors,[]);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
 console.log('PASS VIS-CAT-03',width,JSON.stringify({summary:geom,related:layout,delivery:choices.length,pickup:pick.length,actualRelated:actual.length}));
 }finally{await p.close()}
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
