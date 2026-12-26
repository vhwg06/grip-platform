// Run in a dev environment with Playwright installed. GRIP_URL points at the running Vite app.
const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch({headless:true,...(process.env.BROWSER_PATH?{executablePath:process.env.BROWSER_PATH}:{}),args:['--no-sandbox']});
try{const page=await browser.newPage({viewport:{width:1440,height:900}});page.setDefaultTimeout(9000);const errors=[];
page.on('pageerror',e=>errors.push(e.message));const base=process.env.GRIP_URL||'http://127.0.0.1:5173/';
await page.goto(base+'#/admin/products');await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();assert.equal(await page.locator('.product-row').count(),3);
await page.getByLabel('Tìm sản phẩm').fill('KIVIK');assert.equal(await page.locator('.product-row').count(),1);
await page.getByRole('link',{name:'Thêm sản phẩm'}).click();await page.getByLabel('Tên sản phẩm',{exact:true}).fill('Đèn thử nghiệm');await page.getByLabel('Danh mục',{exact:true}).fill('Đèn bàn');await page.getByRole('button',{name:'Tạo bản nháp',exact:true}).click();
await page.getByRole('heading',{name:'Đèn thử nghiệm',exact:true}).waitFor();
await page.getByRole('button',{name:'Cấu hình & tạo phiên bản'}).click();await page.getByRole('button',{name:'Xem trước tổ hợp'}).click();await page.getByLabel('Tiêu chuẩn',{exact:true}).check();await page.getByRole('button',{name:'Tạo 1 phiên bản đã chọn'}).click();
await page.getByLabel('Giá bán (₫)').fill('123000');await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();await page.getByText('Đã lưu Đèn thử nghiệm.').waitFor();
await page.reload();await page.getByLabel('Giá bán (₫)').waitFor();assert.equal(await page.getByLabel('Giá bán (₫)').inputValue(),'123000');
await page.goto(base+'#/admin/promotions/new');await page.getByLabel('Tên nội bộ').fill('Chào mừng');await page.getByLabel('Mã khuyến mãi',{exact:true}).fill('HELLO');await page.getByRole('button',{name:'Lưu',exact:true}).click();
await page.getByRole('heading',{name:'Chào mừng',exact:true}).waitFor();await page.getByRole('button',{name:'Kích hoạt',exact:true}).click();await page.getByRole('button',{name:'Xác nhận',exact:true}).click();await page.getByText('Đang áp dụng',{exact:true}).waitFor();
await page.goto(base+'#/admin/business/BS-1024');await page.getByRole('heading',{name:'Đề xuất sản phẩm'}).waitFor();
await page.setViewportSize({width:390,height:844});await page.goto(base+'#/admin/products');await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
assert.deepEqual(errors,[]);if(process.env.ADMIN_EVIDENCE){await page.screenshot({path:process.env.ADMIN_EVIDENCE+'/admin-products-390.png',fullPage:true});await page.setViewportSize({width:1440,height:900});await page.screenshot({path:process.env.ADMIN_EVIDENCE+'/admin-products-1440.png',fullPage:true});}
console.log('PASS: admin list/search, new persistent product + variant generation, promo activation, B2B route, mobile overflow, zero page exceptions.');
}catch(e){console.error(e);process.exitCode=1;}finally{await browser.close();}})();
