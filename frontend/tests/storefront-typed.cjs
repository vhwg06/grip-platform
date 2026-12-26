// Prereq: fresh local stack after backend/tests/catalog_dimensions_acceptance.py; real HTTP, no stubs.
const {chromium}=require('playwright'), assert=require('node:assert/strict');const url=process.env.GRIP_BASE_URL||'http://127.0.0.1:5173';
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});try{
 const p=await b.newPage({viewport:{width:390,height:844}}),errors=[];p.on('pageerror',e=>errors.push(String(e)));
 await p.goto(url+'/#/products/typed-table');await p.getByRole('heading',{name:'Bàn kích thước',level:1}).waitFor();
 for(const label of ['Than','1200 mm','Bộ 4 chiếc'])assert.ok(await p.getByRole('radio',{name:label,exact:true}).isChecked());
 await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).waitFor();await p.getByRole('button',{name:'Tăng số lượng'}).click();await p.waitForFunction(()=>document.querySelector('#purchase-quantity')?.value==='2');await p.getByRole('button',{name:'Thêm vào giỏ',exact:true}).click();await p.getByText('Đã thêm vào giỏ hàng.',{exact:false}).waitFor();
 const line=await p.evaluate(()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]);assert.equal(line.pack,'Bộ 4 chiếc');assert.equal(line.quantity,2);assert.equal(line.id,'typed-table');assert.equal(line.configuration,'Than · 1200 mm · Bộ 4 chiếc');assert.equal(line.price,2190000);assert.deepEqual(errors,[]);
 console.log('PASS typed SKU in real browser: explicit default + ordered semantic radio groups + typed resolver, four-piece pack × qty two retained.');
 }finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
