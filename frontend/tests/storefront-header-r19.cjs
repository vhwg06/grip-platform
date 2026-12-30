// R19 public header native-board geometry + responsive/keyboard navigation.
// Actual local browser/API only; no order placement.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=process.env.GRIP_TEST_WEB.replace(/\/$/,'');assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));assert.equal(new URL(process.env.DATABASE_URL).pathname,'/grip_test');
const close=(n,m,tol=1)=>assert.ok(Math.abs(n-m)<=tol,{actual:n,expected:m});
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.GRIP_CHROMIUM||process.env.BROWSER_PATH,args:['--no-sandbox']});
try{for(const width of [390,801,1024,1440]){
 const p=await b.newPage({viewport:{width,height:900}});p.setDefaultTimeout(15000);const errors=[];p.on('pageerror',e=>errors.push(String(e)));
 try{await p.goto(base+'/#/products/moc');await p.getByRole('heading',{name:'Ghế băng Mộc',level:1}).waitFor();await p.evaluate(()=>document.fonts.ready);
 const g=await p.locator('.grip-header .bar').evaluate(el=>{const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right}};return {bar:rect(el),brand:rect(el.querySelector('.brand')),nav:[...el.querySelectorAll('.primary a')].map(rect),search:rect(el.querySelector('.search')),utility:[...el.querySelectorAll('.utility a')].map(e=>({name:e.getAttribute('aria-label'),...rect(e)})),scroll:document.documentElement.scrollWidth};});
 assert.equal(g.scroll,width);assert.deepEqual(g.utility.map(e=>e.name),['Đã lưu','Tài khoản','Giỏ hàng']);
 if(width===1440){close(g.brand.x,32);[180,280,410].forEach((x,i)=>close(g.nav[i].x,x));close(g.search.x,690);close(g.search.w,360);close(g.search.h,40);close(g.bar.h,71);assert.equal(await p.locator('.search img.grip-icon').count(),1);}
 if(width>800){for(const x of [...g.nav,g.search,...g.utility])assert.ok(x.x>=0&&x.right<=width,x);assert.ok(g.nav.at(-1).right<=g.search.x);assert.ok(g.search.right<=g.utility[0].x);
  const saved=p.getByRole('link',{name:'Đã lưu',exact:true});await saved.focus();await p.keyboard.press('Tab');assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('aria-label')),'Tài khoản');await p.keyboard.press('Tab');assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('aria-label')),'Giỏ hàng');
  await saved.focus();await p.keyboard.press('Enter');await p.waitForURL(/#\/account\/saved/);
 }else{const menu=p.getByRole('button',{name:'Mở menu',exact:true});await menu.focus();await p.keyboard.press('Enter');const drawer=p.getByRole('navigation',{name:'Điều hướng di động'});await drawer.waitFor();await drawer.getByRole('link',{name:'Đã lưu',exact:true}).focus();await p.keyboard.press('Escape');await drawer.waitFor({state:'hidden'});assert.ok(await menu.evaluate(e=>e===document.activeElement));await menu.click();await drawer.getByRole('link',{name:'Tài khoản',exact:true}).click();await p.waitForURL(/#\/account/);}
 await p.goto(base+'/#/cart');await p.getByRole('heading',{name:'Kiểm tra đơn hàng',level:1}).waitFor();assert.equal(await p.locator('.checkout-bar').count(),1);assert.equal(await p.locator('.grip-header .bar').count(),0);assert.equal(await p.getByRole('link',{name:'Thoát',exact:true}).count(),1);
 assert.deepEqual(errors,[]);console.log('PASS public header',width,JSON.stringify(g));
 }finally{await p.close()}
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
