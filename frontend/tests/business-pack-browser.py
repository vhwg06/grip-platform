"""QB-PACK: real B2B fixed Pack draft→quote→accept→checkout→order, both widths.
Synthetic fixture through actual customer/staff HTTP APIs; no SQL.
"""
import os, shutil
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect, Error as PlaywrightError
from qa5_pack_fixture import req, seed, expect_checkout_pack_summary, expect_checkout_pack_receipt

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
 # Published Catalog owns model media and variant assignments. Use two distinct
 # real fixture assets so accepted quote time and current variant time cannot
 # be confused with the model-primary image.
 product_path='/admin/products/'+pid
 gallery=req(staff_api,'GET',product_path+'/gallery')
 model_image=gallery['media'][0]['path']
 historical_image='/assets/storefront/a81868cecbf82b71.webp'
 current_image='/assets/storefront/d17bb3947f042c85.webp'
 old_media='handoff-old-'+pid
 new_media='handoff-new-'+pid
 req(staff_api,'PUT',product_path+'/gallery',{'revision':gallery['revision'],'media':gallery['media']+[
  {'id':old_media,'path':historical_image,'alt':'Synthetic old variant photo','primary_image':False},
  {'id':new_media,'path':current_image,'alt':'Synthetic current variant photo','primary_image':False}]})
 variant_gallery_path=product_path+'/typed-variants/'+variant+'/gallery'
 def assign_image(media_id):
  revision=req(staff_api,'GET',variant_gallery_path)['revision']
  req(staff_api,'PUT',variant_gallery_path,{'revision':revision,'images':[{'media_id':media_id,'primary_image':True}] if media_id else []})
 def public_image(expected):
  public=req(customer_api,'GET','/catalog/products/'+slug)
  assert public['model']['id']==pid and public['model']['image']==model_image
  row=next(v for v in public['variants'] if v['id']==variant)
  assert row['sku']==sku and row['image']==expected
  return expected
 previous_order=None
 for width in (390,1440):
  if previous_order:
   # Reference names are unique in the synthetic database. Re-use this fixture
   # and reset only its current price/inventory, never its prior Order.
   product_path='/admin/products/'+pid
   revision=req(staff_api,'GET',product_path+'/dimensions')['revision']
   req(staff_api,'PUT',product_path+'/typed-variants/'+variant,{'revision':revision,'price_vnd':120000,'stock':8,'active':True,'default_variant_id':variant})
   assert req(customer_api,'GET','/orders/'+previous_order['id'])['items']==previous_order['items']
  assign_image(old_media);public_image(historical_image)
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
  # Current variant primary on mobile; authoritative model primary fallback on desktop.
  assign_image(new_media if width==390 else None)
  expected_image=public_image(current_image if width==390 else model_image)
  assert details(customer_api)['quotations'][-1]['lines']==issued['lines']
  if width==390:
   # A draft's media is private to Catalog until published. Never obtain
   # image data from staff endpoints or borrow a slug-alias presentation.
   draft_id=pid+'-private'
   draft_image='/assets/storefront/6039d518e979b1df.webp'
   private=req(staff_api,'POST','/admin/products',{'id':draft_id,'name':'Synthetic private handoff media','category':'Ghế băng','description':'Synthetic draft','price_vnd':0,'stock':0,'status':'draft','image':draft_image,'variants':[]})
   anon=pw.request.new_context(base_url=web)
   assert anon.get('/api/v1/products/'+draft_id).status==404
   assert anon.get('/api/v1/catalog/products/'+private['slug']).status==404
   anon.dispose()
   def optional_media_case(mode):
    # All checkout/handoff responses remain native. Only public image
    # projection transport is deliberately fault-injected in these cases.
    ctx=browser.new_context(viewport={'width':390,'height':900},storage_state=customer.context.storage_state())
    page=ctx.new_page();page.set_default_timeout(15000)
    calls=[];held=[];order_posts=[];private_reads=[]
    page.on('request',lambda r:calls.append(r.url) if r.method=='GET' and r.url.endswith('/handoff/current') else None)
    page.on('request',lambda r:order_posts.append(r.url) if r.method=='POST' and r.url.endswith('/api/v1/orders') else None)
    page.on('request',lambda r:private_reads.append(r.url) if r.url.endswith(draft_image) or '/api/v1/admin/' in r.url else None)
    def local_cart():return page.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
    at(page,'/business/request/'+rid);expect(by_button(page,'Tiếp tục mua từ báo giá')).to_be_visible()
    compat='**/api/v1/products/'+pid
    canonical='**/api/v1/catalog/products/'+slug
    if mode=='404':page.route(compat,lambda r:r.fulfill(status=404,content_type='application/json',body='{}'))
    elif mode in ('wrong-sku','draft-alias','unsafe-path'):
     def inject(route):
      response=route.fetch();assert response.ok
      data=response.json()
      row=next(v for v in data['variants'] if v['id']==variant)
      if mode=='wrong-sku':row['sku']='other-synthetic-sku'
      elif mode=='draft-alias':data['model']['id']=draft_id;row['image']=draft_image
      else:row['image']='/api/v1/admin/private.webp'
      route.fulfill(response=response,json=data)
     page.route(canonical,inject)
    elif mode=='timeout':page.route(compat,lambda r:held.append(r))
    elif mode=='cancel':
     at(page,'/products/moc');by_button(page,'Thêm vào giỏ').click()
     expect(page.locator('header a.cart')).to_have_attribute('aria-label','Giỏ hàng, 1 sản phẩm')
     old=local_cart();assert len(old)==1 and old[0]['id']=='moc'
     at(page,'/business/request/'+rid);expect(by_button(page,'Tiếp tục mua từ báo giá')).to_be_visible()
     page.route(compat,lambda r:held.append(r))
     by_button(page,'Tiếp tục mua từ báo giá').click()
     replace=page.locator('.panel').filter(has=page.get_by_role('heading',name='Thay giỏ hàng hiện tại bằng sản phẩm trong báo giá?',exact=True))
     expect(replace).to_be_visible()
     with page.expect_request(lambda r:r.url.endswith('/api/v1/products/'+pid)):
      replace.get_by_role('button',name='Xác nhận',exact=True).click()
     replace.get_by_role('button',name='Hủy',exact=True).click();expect(replace).to_have_count(0)
     # Try to release a late optional response after explicit cancellation.
     for intercepted in held:
      try:intercepted.continue_()
      except PlaywrightError:pass # native aborted request may already be closed
     expect(by_button(page,'Tiếp tục mua từ báo giá')).to_be_enabled()
     assert page.url.endswith('/business/request/'+rid) and local_cart()==old and not calls and not order_posts
     assert details(customer_api)['quotations'][-1]['lines']==issued['lines'] and stock()==8
     ctx.close();return
    by_button(page,'Tiếp tục mua từ báo giá').click()
    expect(page).to_have_url(web+'/#/cart',timeout=12000)
    row=page.locator('.cartline').filter(has_text=name);expect(row).to_have_count(1)
    expect(row.locator('img')).to_have_count(0)
    stored=local_cart();assert len(stored)==1 and (stored[0]['id'],stored[0]['variantId'],stored[0]['price'],stored[0]['quantity'])==(pid,variant,150000,2) and not stored[0].get('image')
    assert len(calls)==1 and not order_posts and not private_reads
    assert details(customer_api)['quotations'][-1]['lines']==issued['lines'] and stock()==8
    # Release the intentionally stalled test transport so the Playwright route
    # handler cannot outlive its isolated context. The cart already completed.
    for intercepted in held:
     try:intercepted.abort()
     except PlaywrightError:pass
    ctx.close()
   for mode in ('404','wrong-sku','draft-alias','unsafe-path','timeout','cancel'):
    optional_media_case(mode)
   print('PASS optional handoff media faults: actual draft is public 404, injected media 404/mismatch/unsafe/timeout still authoritative one-cart handoff; cancellation preserves exact old cart',flush=True)
  customer.reload();expect(by_button(customer,'Tiếp tục mua từ báo giá')).to_be_visible()
  expect(quote_panel.get_by_text('240.000',exact=False).first).to_be_visible()
  by_button(customer,'Tiếp tục mua từ báo giá').click()
  expect(by_button(customer,'Tiếp tục')).to_be_enabled()
  cart=customer.locator('.cartline').filter(has_text=name);expect(cart).to_have_count(1)
  expect(cart.get_by_text('2 bộ × Bộ 4 QA',exact=True)).to_be_visible()
  expect(cart.get_by_text('300.000',exact=False)).to_be_visible()
  # Same accepted-cart route/width as Figma nodes 1087:21335 / 1087:21261.
  if os.environ.get('GRIP_SCREENSHOTS'):
   folder=Path(os.environ['GRIP_SCREENSHOTS']);folder.mkdir(parents=True,exist_ok=True)
   customer.screenshot(path=folder/f'accepted-cart-{width}.png',full_page=True)
   customer.set_viewport_size({'width':width,'height':1036 if width==390 else 1080})
   customer.screenshot(path=folder/f'accepted-cart-figma-viewport-{width}.png',full_page=True)
   customer.set_viewport_size({'width':width,'height':900})
  image=cart.locator('img')
  expect(image).to_have_count(1);expect(image).to_be_visible()
  expect(image).to_have_attribute('src',expected_image)
  expect(image).to_have_js_property('complete',True)
  assert image.evaluate('e=>e.naturalWidth>0&&e.naturalHeight>0')
  stored=customer.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart")
  assert len(stored)==1 and stored[0]['id']==pid and stored[0]['variantId']==variant and stored[0]['image']==expected_image
  assert details(customer_api)['quotations'][-1]['lines']==issued['lines']

  by_button(customer,'Tiếp tục').click()
  expect_checkout_pack_summary(customer,width,'buyer','Bộ 4 QA',2,4,'300.000')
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
  expect_checkout_pack_summary(customer,width,'payment','Bộ 4 QA',2,4,'380.000')
  terms=customer.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.',exact=True)
  review=by_button(customer,'Xem lại đơn hàng')
  expect(terms).not_to_be_checked();expect(review).to_be_disabled()
  # Source 1102:307 / 1113:1274 uses a full 20×20 control aligned to
  # the content edge. The native input must not shrink beside wrapped text.
  box=terms.bounding_box();label=terms.locator('..').bounding_box()
  assert box and label and abs(box['width']-20)<.5 and abs(box['height']-20)<.5 and abs(box['x']-label['x'])<.5,(box,label)
  expect(terms).to_have_css('appearance','auto')
  toggle_writes=[]
  def capture_toggle_write(r):
   if r.method=='POST' and (r.url.endswith('/api/v1/checkout/quote') or r.url.endswith('/api/v1/orders')):toggle_writes.append(r.url)
  customer.on('request',capture_toggle_write)
  terms.focus();expect(terms).to_be_focused();terms.press('Space')
  expect(terms).to_be_checked();expect(review).to_be_enabled()
  terms.press('Space');expect(terms).not_to_be_checked();expect(review).to_be_disabled()
  terms.press('Space');expect(terms).to_be_checked();expect(review).to_be_enabled()
  assert not toggle_writes and customer.url.endswith('/#/checkout/payment')
  customer.remove_listener('request',capture_toggle_write)
  by_button(customer,'Xem lại đơn hàng').click()
  expect_checkout_pack_summary(customer,width,'review','Bộ 4 QA',2,4,'380.000')
  expect(by_button(customer,'Đặt hàng')).to_be_disabled()
  customer.get_by_role('checkbox',name='Tôi đã kiểm tra và chấp nhận các điều kiện hiện tại.',exact=True).check()
  by_button(customer,'Đặt hàng').click()
  expect(customer.get_by_role('heading',name='Đặt hàng thành công',level=1,exact=True)).to_be_visible()
  final=details(customer_api);oid=final['handoff']['order_id'];assert oid and final['quotations'][-1]['lines']==issued['lines'] and final['quotations'][-1]['total_vnd']==240000
  order=req(customer_api,'GET','/orders/'+oid);item=order['items'][0]
  assert (item['product_id'],item['variant_id'],item['sku'],item['pack'],item['quantity'],item['unit_price_vnd'])==(pid,variant,sku,'Bộ 4 QA',2,150000)
  assert order['checkout_snapshot']['handoff']['quoted_total_vnd']==240000 and order['total_vnd']==380000
  assert order['checkout_snapshot']['lines'][0]['pack_details']['reference_id']==pack_id
  assert stock()==6
  if previous_order:assert req(customer_api,'GET','/orders/'+previous_order['id'])['items']==previous_order['items']
  previous_order=order
  expect_checkout_pack_receipt(customer,'Bộ 4 QA',2,4,oid,True).click()
  expect(customer.get_by_text('2 bộ × Bộ 4 QA',exact=False).first).to_be_visible()
  assert not errors,errors
  assert customer.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS QB-PACK',width,'staff draft/share/issue, exact Pack and composition, immutable 240k, current 300k handoff, no reservation, consent, placed qty2 order and history',flush=True)
  customer.close();staff.close()
 browser.close();customer_api.dispose();staff_api.dispose()
