// Synthetic localhost database only; launch with the disposable backend smoke wrapper.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
(async () => {
  if (!process.env.ADMIN_TOKEN) throw Error('Requires disposable staff token');
  const base = process.env.GRIP_URL;
  assert.match(base, /^http:\/\/127\.0\.0\.1:\d+\/$/);
  const browser = await chromium.launch({headless:true,...(process.env.BROWSER_PATH?{executablePath:process.env.BROWSER_PATH}:{}),args:['--no-sandbox']});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900}});
    page.setDefaultTimeout(12000);
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto(base+'#/admin/products');
    await page.getByRole('heading',{name:'Đăng nhập quản trị'}).waitFor();
    assert.equal(await page.locator('.operator').count(),0);
    await page.getByRole('button',{name:'Dùng mã thiết lập quản trị'}).click();
    await page.getByLabel('Mã truy cập quản trị').fill(process.env.ADMIN_TOKEN);
    await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
    await page.getByRole('heading',{name:'Sản phẩm',exact:true}).waitFor();
    await page.goto(base+'#/admin/references/new');
    // The group navigation landmark and the form field share this label.
    const recordType=page.getByRole('combobox',{name:/^Loại bản ghi/});
    await recordType.selectOption('definition');
    await page.getByLabel('Mã ổn định').fill('test-width-ui');
    await page.getByLabel('Tên hiển thị').fill('Chiều rộng kiểm thử');
    await page.getByLabel('Kiểu giá trị').selectOption('number');
    await page.getByRole('button',{name:'Lưu thay đổi'}).click();
    await page.getByRole('heading',{name:'Chiều rộng kiểm thử'}).waitFor();
    await page.goto(base+'#/admin/references/new');
    await recordType.selectOption('pack');
    await page.getByLabel('Mã ổn định').fill('test-pack-ui');
    await page.getByLabel('Tên hiển thị').fill('Bộ kiểm thử');
    await page.getByLabel('Đơn vị bán',{exact:true}).fill('Bộ');
    await page.getByLabel('Số lượng mỗi đơn vị').fill('2');
    await page.getByLabel('Đơn vị cơ sở').fill('Chiếc');
    await page.getByRole('button',{name:'Lưu thay đổi'}).click();
    await page.getByRole('heading',{name:'Bộ kiểm thử'}).waitFor();
    await page.goto(base+'#/admin/products/new');
    await page.getByLabel('Tên sản phẩm').fill('Sản phẩm kiểm thử');
    const categories=page.locator('.admin-page .form-grid select').first();
    await categories.locator('option').nth(1).waitFor({state:'attached'});
    await categories.selectOption({index:1});
    await page.getByRole('button',{name:'Tạo bản nháp'}).click();
    await page.getByRole('heading',{name:'Sản phẩm kiểm thử'}).waitFor();
    for(const code of ['MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT','DEFAULT_VARIANT_REQUIRED'])await page.getByText(code,{exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Đăng bán',exact:true}).isDisabled(),true);
    await page.locator('.readiness-issues li').filter({hasText:'NO_SALE_READY_VARIANT'}).getByRole('button').click();
    const draftUrl=page.url();await page.goto(base+'#/admin/products');
    await page.locator('.product-row').filter({hasText:'Sản phẩm kiểm thử'}).getByText(/mục cần xử lý/).waitFor();
    await page.goto(draftUrl);
    await page.getByText('DEFAULT_VARIANT_REQUIRED',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Bắt đầu cấu hình phiên bản'}).click();
    await page.getByRole('button',{name:'Thêm nhóm',exact:true}).click();
    await page.getByLabel('Định nghĩa nhóm').selectOption({label:'Chiều rộng kiểm thử'});
    await page.getByLabel('Vai trò').selectOption('size');
    await page.getByLabel('Giá trị độ dài (phân cách dấu phẩy)').fill('200,300');
    await page.getByRole('button',{name:'Lưu nhóm'}).click();
    const widthGroup=page.locator('.dimension-row').filter({has:page.getByText('Chiều rộng kiểm thử',{exact:true})});
    for(const value of ['200 mm','·','300 mm'])await widthGroup.getByText(value,{exact:true}).waitFor();
    assert.deepEqual(await widthGroup.locator('.dimension-chip').allTextContents(),['200 mm','300 mm']);
    await page.getByRole('button',{name:'Xem trước tổ hợp'}).click();
    const generation=page.getByRole('dialog',{name:'Tạo từ lựa chọn',exact:true});await generation.waitFor();
    await generation.getByLabel('200 mm · Mới').check();
    await generation.getByRole('button',{name:'Tạo 1 phiên bản đã chọn'}).click();
    await page.getByRole('button',{name:'Chỉnh sửa phiên bản'}).click();
    // Gallery editing and preview use dedicated protected APIs and fresh revisions.
    await page.getByRole('button',{name:'Thêm ảnh',exact:true}).click();
    await page.getByLabel('Đường dẫn ảnh 1',{exact:true}).fill('/media/test-gallery.webp');
    await page.getByLabel('Chú thích',{exact:true}).fill('Ảnh thử nghiệm');
    await page.getByRole('button',{name:'Lưu thư viện ảnh',exact:true}).click();
    await page.getByText('Đã lưu ảnh.',{exact:true}).waitFor();

    const saveSelling=async()=>{
      await page.getByLabel('Giá bán (₫)',{exact:true}).fill('500000');
      await page.getByLabel('Tồn kho từ dịch vụ thương mại').fill('2');
      await page.getByLabel('Hoạt động',{exact:true}).check();
      await page.getByLabel('Phiên bản mặc định',{exact:true}).check();
      await page.getByRole('button',{name:'Lưu phiên bản'}).click();
    };
    // The product gallery write changes the schema revision captured when the selling editor opened.
    await saveSelling();
    const stale=page.getByRole('alert').filter({hasText:'Phiên bản đã thay đổi. Tải lại và chỉnh sửa lại.'});
    await stale.getByRole('button',{name:'Tải lại',exact:true}).click();
    await page.getByRole('button',{name:'Chỉnh sửa phiên bản',exact:true}).click();
    await saveSelling();
    await page.getByText('500.000',{exact:false}).first().waitFor();
    await page.getByLabel('Chọn phiên bản',{exact:true}).check();
    await page.getByRole('button',{name:'Chỉnh sửa nhiều phiên bản',exact:true}).click();
    const bulk=page.getByRole('dialog',{name:'Chỉnh sửa nhiều phiên bản',exact:true});await bulk.getByRole('button',{name:/^(Đổi )?[Đđ]óng gói$/}).click();
    await bulk.getByLabel('Quy cách bán',{exact:true}).selectOption({label:'Bộ kiểm thử (2 Chiếc)'});
    await page.getByRole('button',{name:'Lưu thay đổi · Áp dụng cho 1 phiên bản'}).click();
    await page.locator('.variant-record').filter({has:page.getByText('200 mm',{exact:true})}).getByText('Quy cách bán: Bộ kiểm thử · 2 Chiếc/Bộ',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Xem trước',exact:true}).click();
    await page.getByRole('heading',{name:'Xem trước cửa hàng'}).waitFor();
    await page.locator('.preview').getByText('500.000',{exact:false}).first().waitFor();
    await page.getByRole('button',{name:'Đóng xem trước',exact:true}).first().click();
    await page.getByRole('button',{name:'Đăng bán',exact:true}).click();
    await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
    await page.getByRole('button',{name:'Ngừng kinh doanh',exact:true}).waitFor();
    const publicResult=await page.evaluate(async()=>{const r=await fetch('/api/v1/catalog/products/san-pham-kiem-thu');return r.status;});
    assert.equal(publicResult,200);
    const fixturePassword=process.env.GRIP_TEST_PASSWORD;
    assert.ok(fixturePassword&&fixturePassword.length>=12);
    await page.goto(base+'#/admin/access/new');
    await page.getByLabel('Tên hiển thị').fill('Operator QA');
    await page.getByLabel('Email',{exact:true}).fill('operator-ui@example.test');
    await page.getByLabel('Mật khẩu ban đầu').fill(fixturePassword);
    await page.getByLabel('Vai trò').selectOption('admin');
    await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();
    await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
    await page.getByRole('heading',{name:'Operator QA',exact:true}).waitFor();
    const operatorContext=await browser.newContext();const operatorPage=await operatorContext.newPage();
    await operatorPage.goto(base+'#/admin/products');
    await operatorPage.getByLabel('Email quản trị').fill('operator-ui@example.test');await operatorPage.getByLabel('Mật khẩu quản trị').fill(fixturePassword);
    await operatorPage.getByRole('button',{name:'Đăng nhập',exact:true}).click();
    await operatorPage.locator('.operator').getByText('Operator QA',{exact:true}).waitFor();
    await operatorPage.locator('.operator').getByText('Quản trị',{exact:true}).waitFor();
    // Products expose the session controls inside the administrative disclosure.
    const menu=operatorPage.locator('details').filter({has:operatorPage.locator('summary').getByText('Menu quản trị',{exact:true})});
    await menu.locator('summary').getByText('Menu quản trị',{exact:true}).click();
    assert.equal(await menu.evaluate(el=>el.open),true);
    await menu.getByRole('button',{name:'Đăng xuất',exact:true}).click();
    await operatorPage.locator('.operator').waitFor({state:'detached'});
    await operatorPage.getByRole('heading',{name:'Đăng nhập quản trị'}).waitFor();
    await operatorContext.close();
    // CI provisions a named synthetic administrator before each isolated scenario.
    // Establish the actual last-admin precondition through authorized API writes,
    // never touching unknown principals, and restore the seed in finally.
    const principalsUrl=base+'api/v1/admin/staff-principals';
    const principals=async()=>{
      const r=await page.request.get(principalsUrl);assert.equal(r.status(),200);return r.json();
    };
    const setActive=async(principal,active)=>{
      const r=await page.request.patch(principalsUrl+'/'+principal.id,{data:{revision:principal.revision,active}});
      assert.equal(r.status(),200);const updated=await r.json();
      assert.equal(updated.active,active);assert.equal(updated.role,principal.role);return updated;
    };
    const activeAdmins=rows=>rows.filter(r=>r.role==='admin'&&r.active);
    const before=await principals();
    const operator=before.find(r=>r.email==='operator-ui@example.test');
    assert.ok(operator?.active&&operator.role==='admin');
    const otherAdmins=activeAdmins(before).filter(r=>r.id!==operator.id);
    assert.ok(otherAdmins.length<=1,'Only the disposable CI seed may be temporarily changed');
    const seed=otherAdmins[0];
    if(seed){assert.equal(seed.email,'ci-admin@example.test');assert.equal(seed.email,process.env.QA_STAFF_EMAIL);assert.equal(seed.display_name,'QA admin');}
    try {
      if(seed)await setActive(seed,false);
      assert.deepEqual(activeAdmins(await principals()).map(r=>r.id),[operator.id]);
      await page.getByRole('button',{name:'Thay đổi quyền truy cập',exact:true}).click();
      await page.getByLabel('Vai trò').selectOption('support');
      await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();
      const blocked=page.waitForResponse(r=>r.url()===principalsUrl+'/'+operator.id&&r.request().method()==='PATCH');
      await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
      assert.equal((await blocked).status(),409);
      await page.getByRole('alert').getByText(/LAST_ACTIVE_ADMIN/).waitFor();
      assert.deepEqual((await principals()).find(r=>r.id===operator.id),operator);
    } finally {
      if(seed){
        const current=(await principals()).find(r=>r.id===seed.id);
        assert.equal(current.role,seed.role);
        if(!current.active)await setActive(current,true);
        assert.ok(activeAdmins(await principals()).some(r=>r.id===seed.id));
      }
    }
    await page.goto(base+'#/admin/access/new');
    await page.getByLabel('Tên hiển thị').fill('Support QA');
    await page.getByLabel('Email',{exact:true}).fill('support-ui@example.test');
    await page.getByLabel('Mật khẩu ban đầu').fill(fixturePassword);
    await page.getByLabel('Vai trò').selectOption('support');
    await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();
    await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
    await page.getByRole('heading',{name:'Support QA',exact:true}).waitFor();
    const supportContext=await browser.newContext();
    const support=await supportContext.newPage();
    await support.goto(base+'#/admin/products');
    await support.getByLabel('Email quản trị').fill('support-ui@example.test');
    await support.getByLabel('Mật khẩu quản trị').fill(fixturePassword);
    await support.getByRole('button',{name:'Đăng nhập',exact:true}).click();
    await support.getByRole('heading',{name:'Khách hàng',exact:true}).waitFor();
    await support.locator('.operator').getByText('Support QA',{exact:true}).waitFor();await support.locator('.operator').getByText('Hỗ trợ',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Thay đổi quyền truy cập',exact:true}).click();
    await page.getByLabel('Vai trò').selectOption('admin');
    await page.getByRole('button',{name:'Lưu thay đổi',exact:true}).click();
    await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
    await page.getByText('Đã lưu quyền truy cập.',{exact:true}).waitFor();
    await support.reload();
    await support.getByRole('heading',{name:'Đăng nhập quản trị'}).waitFor();await support.locator('.operator').waitFor({state:'detached'});
    await supportContext.close();
    await page.getByRole('heading',{name:'Lịch sử quyền truy cập'}).waitFor();
    // Synthetic local customer order through normal APIs; staff UI must use actual human order code.
    const guest=await browser.newContext();const apiBase=base+'api/v1';
    const opt=(await (await guest.request.get(apiBase+'/checkout/options?zone=HCM')).json()).options.find(x=>x.id==='hcm-delivery');
    const items=[{product_id:'moc',variant_id:'natural',quantity:1}];
    const quote=await (await guest.request.post(apiBase+'/checkout/quote',{data:{items,zone:'HCM',option_id:opt.id,slot:opt.slots[0]}})).json();
    const placed=await guest.request.post(apiBase+'/orders',{data:{items,quote_id:quote.id,customer_name:'Synthetic QA',phone:'0900001234',delivery_address:'Local QA address',payment_method:'cod'},headers:{'Idempotency-Key':require('node:crypto').randomUUID()}});
    assert.equal(placed.status(),201);const order=await placed.json();const orderPath='/orders/'+order.id;
    const group=(await(await guest.request.get(apiBase+orderPath+'/fulfillment')).json()).groups[0];
    const transition=apiBase+'/admin'+orderPath+'/fulfillments/'+group.id+'/transition';
    const transit=await page.request.post(transition,{data:{version:group.version,status:'in_transit'}});assert.equal(transit.status(),200);
    const nextGroup=(await transit.json()).groups.find(x=>x.id===group.id);
    assert.equal((await page.request.post(transition,{data:{version:nextGroup.version,status:'completed'}})).status(),200);
    // Same SKU, quantity and description; distinct reported intent must remain visible.
    const cases=[['part','Thiếu bộ phận sản phẩm'],['quality','Vấn đề chất lượng']];
    for(const [intent] of cases){
      const caseResponse=await guest.request.post(apiBase+orderPath+'/support',{data:{line_id:order.items[0].line_id,quantity:1,intent,description:'QA identical report'}});
      assert.ok([200,201].includes(caseResponse.status()));
    }
    for(const [intent,label] of cases){
      await page.goto(base+'#/admin/aftersales');
      await page.getByLabel('Tìm kiếm').fill(order.code.toLowerCase());
      const row=page.locator('.queue-row').filter({hasText:order.code}).filter({hasText:label});
      await row.waitFor();
      assert.equal(await row.count(),1);
      await row.getByRole('link',{name:'Xem chi tiết'}).click();
      await page.getByRole('heading',{name:new RegExp(order.code)}).waitFor();
      await page.getByRole('link',{name:order.code,exact:true}).waitFor();
      await page.getByText(new RegExp('Yêu cầu: '+label+' · 1 sản phẩm')).waitFor();
    }
    await guest.close();
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    assert.deepEqual(errors,[]);
    console.log('PASS live browser: staff auth, typed reference, preview/generation, selling/default, Pack assignment, gallery and preview, publication/public projection, principal provisioning, last-admin block, support role/session invalidation, mobile width');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.message);process.exitCode=1;});
