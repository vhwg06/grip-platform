// SF-01 category-specific helper and VIS-01 recommendation region geometry.
// Start a local mock or fresh seeded live app before running.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base=(process.env.GRIP_BASE_URL||'http://127.0.0.1:5173').replace(/\/$/,'');
assert.ok(['127.0.0.1','localhost'].includes(new URL(base).hostname));
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
try{for(const width of [390,1440]){
 const p=await b.newPage({viewport:{width,height:900}});
 await p.goto(base+'/#/catalog');await p.getByRole('heading',{name:'Ghế băng',exact:true}).waitFor();
 await p.locator('.rec .tiles a').first().waitFor();await p.evaluate(()=>document.fonts.ready);
 const g=await p.locator('.rec').evaluate(r=>({section:r.getBoundingClientRect().top+scrollY,reason:getComputedStyle(r.querySelector('p')).lineHeight,rows:Array.from(r.querySelectorAll('.tiles a')).map(e=>({y:e.getBoundingClientRect().top+scrollY,w:e.clientWidth,h:e.clientHeight}))}));
 assert.match(await p.locator('.helper').innerText(),/ghế băng/i);
 if(width===390){assert.equal(g.reason,'16px');assert.ok(Math.abs(g.section-1808)<=2,JSON.stringify(g));assert.ok(Math.abs(g.rows[0].y-1908)<=2,JSON.stringify(g));assert.ok(Math.abs(g.rows[1].y-2036)<=2,JSON.stringify(g));assert.deepEqual(g.rows.map(({w,h})=>[w,h]),[[342,112],[342,112]]);console.log('390px recommendation:',JSON.stringify(g));}
 await p.locator('.category-rail').getByRole('button',{name:'Ghế sofa',exact:true}).click();
 await p.getByRole('heading',{name:'Ghế sofa',exact:true,level:1}).waitFor();assert.match(await p.locator('.helper').innerText(),/ghế sofa/i);await p.close();
}console.log('PASS SF-01 both widths and VIS-01 mobile geometry')}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
