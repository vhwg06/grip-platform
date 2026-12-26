"""QB-PACK: real B2B fixed Pack draft→quote→accept→checkout→order, both widths.
Synthetic fixture through actual customer/staff HTTP APIs; no SQL.
"""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import req, seed

web=os.environ.get('GRIP_TEST_WEB',os.environ.get('GRIP_URL','http://127.0.0.1:5197')).rstrip('/')
assert urlsplit(web).hostname in ('127.0.0.1','localhost')
assert urlsplit(os.environ['DATABASE_URL']).path.endswith('_test')
def by_button(page,name):return page.get_by_role('button',name=name,exact=True)
def at(page,route):page.goto(web+'/#'+route)
with sync_playwright() as pw:
 staff_api=pw.request.new_context(base_url=web);customer_api=pw.request.new_context(base_url=web)
 assert staff_api.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
 customer_login={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
 assert customer_api.post('/api/v1/auth/login',data=customer_login).ok
 browser=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
 pid,slug,name,variant,sku,pack_id=seed(staff_api)
 previous_order=None
 for width in (390,1440):
  if previous_order:
   # Reference names are unique in the synthetic database. Re-use this fixture
   # and reset only its current price/inventory, never its prior Order.
   product_path='/admin/products/'+pid
   revision=req(staff_api,'GET',product_path+'/dimensions')['revision']
   req(staff_api,'PUT',product_path+'/typed-variants/'+variant,{'revision':revision,'price_vnd':120000,'stock':8,'active':True,'default_variant_id':variant})
   assert req(customer_api,'GET','/orders/'+previous_order['id'])['items']==previous_order['items']
  org=req(customer_api,'POST','/membership/businesses',{'name':'QA Pack studio '+str(width)})
  request=req(customer_api,'POST','/business/requests',{'business_id':org['id'],'request_type':'planning_help','summary':'QA Pack proposal '+str(width),'requirements':'Synthetic fixed-pack purchase'})
  rid=request['id'];base='/business/requests/'+rid
  def details(ctx,staff=False):return req(ctx,'GET',('/admin' if staff else '')+base)
  def stock():
   product=next(x for x in req(staff_api,'GET','/admin/products') if x['id']==pid)
   return next(v for v in product['variants'] if v['id']==variant)['stock']
  def validate_snapshot(line,price):
   assert (line['product_id'],line['variant_id'],line['sku'],line['quantity'],line['pack'],line['quoted_unit_price_vnd'])==(pid,variant,sku,2,'Bộ 4 QA',price),line
   d=line['pack_details'];assert d['reference_id']==pack_id and d['name']=='Bộ 4 QA' and d['selling_unit']=='bộ' and d['base_unit']=='chiếc' and d['quantity']==4,d
  staff=browser.new_page(viewport={'width':width,'height':900});staff.set_default_timeout(15000);errors=[];staff.on('pageerror',lambda e:errors.append(str(e)))
  at(staff,'/admin/business/'+rid)
  by_button(staff,'Dùng mã thiết lập quản trị').click();staff.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN']);by_button(staff,'Đăng nhập').click()
  expect(staff.get_by_role('heading',name=org['name']).first).to_be_visible()
  picker=staff.locator('label').filter(has_text='Phiên bản đang bán').locator('select')
  opt=picker.locator('option').filter(has_text=name);expect(opt).to_have_count(1)
  assert 'Bộ 4 QA' in opt.inner_text(),opt.inner_text()
  picker.select_option(value=pid+'/'+variant)
  staff.get_by_label('Tóm tắt đề xuất').fill('Fixed Pack v1')
  staff.locator('label').filter(has_text='Số lượng').locator('input').fill('2')
  by_button(staff,'Thêm vào đề xuất').click();expect(staff.get_by_text('Bộ 4 QA',exact=False).filter(has_text='240.000').last).to_be_visible()
  by_button(staff,'Lưu đề xuất nháp').click();expect(staff.get_by_text('Nháp riêng tư',exact=True)).to_be_visible()
  draft=details(staff_api,True)['proposals'][-1];validate_snapshot(draft['lines'][0],120000)
  expect(staff.get_by_text('2 bộ × Bộ 4 QA',exact=False).last).to_be_visible()
  assert details(customer_api)['proposals']==[] and stock()==8
  by_button(staff,'Chia sẻ đề xuất').click();by_button(staff,'Xác nhận').click();expect(staff.get_by_text('Đã chia sẻ đề xuất.',exact=True)).to_be_visible()
  shared=details(customer_api)['proposals'][-1];validate_snapshot(shared['lines'][0],120000)
  by_button(staff,'Lưu báo giá nháp').click();expect(by_button(staff,'Phát hành báo giá')).to_be_visible()
  qdraft=details(staff_api,True)['quotations'][-1];validate_snapshot(qdraft['lines'][0],120000);assert qdraft['total_vnd']==240000
  assert details(customer_api)['quotations']==[]
  by_button(staff,'Phát hành báo giá').click();by_button(staff,'Xác nhận').click();expect(staff.get_by_text('Đã phát hành báo giá.',exact=True)).to_be_visible()
  issued=details(customer_api)['quotations'][-1];validate_snapshot(issued['lines'][0],120000);assert issued['total_vnd']==240000 and stock()==8
  customer=browser.new_page(viewport={'width':width,'height':900});customer.set_default_timeout(15000);customer.on('pageerror',lambda e:errors.append(str(e)))
  at(customer,'/account/sign-in?returnTo=%2Fbusiness%2Frequest%2F'+rid);customer.get_by_label('Email',exact=True).fill(customer_login['email']);customer.get_by_label('Mật khẩu',exact=True).fill(customer_login['password']);by_button(customer,'Đăng nhập').click()
  expect(by_button(customer,'Chấp nhận báo giá')).to_be_visible()
  quote_panel=customer.locator('aside').filter(has=customer.get_by_role('heading',name='Báo giá',exact=True))
  expect(quote_panel.get_by_text('2 bộ × Bộ 4 QA',exact=False)).to_be_visible()
  expect(quote_panel.get_by_text('240.000',exact=False).first).to_be_visible()
  by_button(customer,'Chấp nhận báo giá').click();by_button(customer,'Xác nhận').click()
  expect(by_button(customer,'Tiếp tục mua từ báo giá')).to_be_visible()
  accepted=details(customer_api);assert accepted['handoff']['order_id'] is None and accepted['quotations'][-1]['lines']==issued['lines'] and stock()==8
  # Change current SKU price through its real catalog command. Accepted quote stays historical.
  product_path='/admin/products/'+pid
  revision=req(staff_api,'GET',product_path+'/dimensions')['revision']
  req(staff_api,'PUT',product_path+'/typed-variants/'+variant,{'revision':revision,'price_vnd':150000,'stock':8,'active':True,'default_variant_id':variant})
  current=req(customer_api,'GET',base+'/handoff/current')
  assert current['quoted_total_vnd']==240000 and current['current_merchandise_vnd']==300000
  current_line=current['lines'][0];assert current_line['pack']=='Bộ 4 QA' and current_line['pack_details']['reference_id']==pack_id and current_line['quantity']==2
  assert current_line['current_unit_price_vnd']==150000 and details(customer_api)['quotations'][-1]['lines']==issued['lines']
  customer.reload();expect(by_button(customer,'Tiếp tục mua từ báo giá')).to_be_visible()
  expect(quote_panel.get_by_text('240.000',exact=False).first).to_be_visible()
  by_button(customer,'Tiếp tục mua từ báo giá').click()
  expect(by_button(customer,'Tiếp tục đặt hàng')).to_be_enabled()
  cart=customer.locator('.cartline').filter(has_text=name);expect(cart).to_have_count(1)
  expect(cart.get_by_text('2 bộ × Bộ 4 QA',exact=True)).to_be_visible()
  expect(cart.get_by_text('300.000',exact=False)).to_be_visible()
  by_button(customer,'Tiếp tục đặt hàng').click()
  summary=customer.get_by_role('complementary',name='Tóm tắt đơn hàng')
  expect(summary.get_by_text('2 bộ × Bộ 4 QA',exact=True)).to_be_visible()
  customer.get_by_label('Họ tên',exact=True).fill('QA Pack Buyer')
  customer.get_by_label('Số điện thoại',exact=True).fill('0900004321')
  customer.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA local address')
  customer.get_by_label('Khu vực nhận hàng').select_option('HCM')
  customer.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
  customer.get_by_label('Lịch khả dụng').select_option(index=1)
  with customer.expect_response(lambda r:r.url.endswith('/api/v1/checkout/quote') and r.request.method=='POST') as quoted:
   by_button(customer,'Tiếp tục thanh toán').click()
  assert quoted.value.ok
  snapshot=quoted.value.json()['snapshot'];line=snapshot['lines'][0]
  assert line['variant_id']==variant and line['pack']=='Bộ 4 QA' and line['quantity']==2 and line['unit_price_vnd']==150000 and line['pack_details']['reference_id']==pack_id,line
  assert snapshot['commercial']['regular_merchandise_vnd']==300000 and snapshot['handoff']['revalidation_required'] and snapshot['handoff']['quoted_total_vnd']==240000
  expect(summary.get_by_text('2 bộ × Bộ 4 QA',exact=True)).to_be_visible()
  expect(summary.get_by_text('380.000',exact=False).first).to_be_visible()
  customer.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.').check()
  by_button(customer,'Kiểm tra đơn hàng').click()
  expect(by_button(customer,'Xác nhận đặt hàng')).to_be_disabled()
  customer.get_by_role('checkbox',name='Tôi đã kiểm tra và chấp nhận các điều kiện hiện tại.',exact=True).check()
  by_button(customer,'Xác nhận đặt hàng').click()
  expect(customer.get_by_role('heading',name='Đã đặt hàng thành công')).to_be_visible()
  expect(customer.get_by_text('2 bộ × Bộ 4 QA',exact=False).first).to_be_visible()
  final=details(customer_api);oid=final['handoff']['order_id'];assert oid and final['quotations'][-1]['lines']==issued['lines'] and final['quotations'][-1]['total_vnd']==240000
  order=req(customer_api,'GET','/orders/'+oid);item=order['items'][0]
  assert (item['product_id'],item['variant_id'],item['sku'],item['pack'],item['quantity'],item['unit_price_vnd'])==(pid,variant,sku,'Bộ 4 QA',2,150000)
  assert order['checkout_snapshot']['handoff']['quoted_total_vnd']==240000 and order['total_vnd']==380000
  assert order['checkout_snapshot']['lines'][0]['pack_details']['reference_id']==pack_id
  assert stock()==6
  if previous_order:assert req(customer_api,'GET','/orders/'+previous_order['id'])['items']==previous_order['items']
  previous_order=order
  customer.get_by_role('link',name='Xem chi tiết đơn hàng').click()
  expect(customer.get_by_text('2 bộ × Bộ 4 QA',exact=False).first).to_be_visible()
  assert not errors,errors
  assert customer.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS QB-PACK',width,'staff draft/share/issue, exact Pack and composition, immutable 240k, current 300k handoff, no reservation, consent, placed qty2 order and history',flush=True)
  customer.close();staff.close()
 browser.close();customer_api.dispose();staff_api.dispose()
