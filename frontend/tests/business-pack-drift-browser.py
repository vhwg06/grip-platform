"""PACK-DRIFT: accepted fixed Pack reference renamed and composition changed.
Both widths: use real staff/customer HTTP fixtures and the customer B2B handoff UI.
No direct DB writes; no production environment. Historical snapshots stay untouched.
"""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import req, seed, expect_checkout_pack_summary, expect_checkout_pack_receipt

web=os.environ.get('GRIP_TEST_WEB',os.environ.get('GRIP_URL','http://127.0.0.1:5197')).rstrip('/')
assert urlsplit(web).hostname in ('127.0.0.1','localhost')
assert urlsplit(os.environ['DATABASE_URL']).path.endswith('_test')
ACK='Tôi đã kiểm tra và chấp nhận các điều kiện hiện tại.'
PAY='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.'
OLD='Bộ 4 QA'
NEW='Bộ 5 QA đổi'
def btn(page,name):return page.get_by_role('button',name=name,exact=True)
def at(page,route):page.goto(web+'/#'+route)
with sync_playwright() as pw:
 staff=pw.request.new_context(base_url=web);customer=pw.request.new_context(base_url=web)
 assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
 login={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
 assert customer.post('/api/v1/auth/login',data=login).ok
 pid,slug,name,vid,sku,pack_id=seed(staff)
 product_path='/admin/products/'+pid
 def pack_ref():
  return next(x for x in req(staff,'GET','/admin/references') if x['id']==pack_id)
 def edit_pack(**changes):
  r=pack_ref()
  args={k:r[k] for k in ('kind','code','name','description','position','active','selling_unit','base_unit','revision')}
  args['quantity']=r['quantity'];args.update(changes)
  req(staff,'PUT','/admin/references/'+pack_id,args)
 def set_stock(qty):
  revision=req(staff,'GET',product_path+'/dimensions')['revision']
  req(staff,'PUT',product_path+'/typed-variants/'+vid,{'revision':revision,'price_vnd':120000,'stock':qty,'active':True,'default_variant_id':vid})
 def stock():
  model=next(x for x in req(staff,'GET','/admin/products') if x['id']==pid)
  return next(x for x in model['variants'] if x['id']==vid)['stock']
 def assert_pack(line,label,count):
  assert line['pack']==label,(line,label)
  d=line['pack_details'];assert d['reference_id']==pack_id and d['name']==label and d['quantity']==count and d['selling_unit']=='bộ' and d['base_unit']=='chiếc',d
 def public_pack(label,count):
  product=req(customer,'GET','/catalog/products/'+slug)
  v=next(x for x in product['variants'] if x['id']==vid)
  assert v['sku']==sku and v['price_vnd']==120000
  assert_pack(v,label,count)
 browser=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
 previous=None
 for width in (390,1440):
  if previous:
   edit_pack(name=OLD,quantity=4);set_stock(8)
   assert req(customer,'GET','/orders/'+previous['id'])['items']==previous['items']
  public_pack(OLD,4)
  org=req(customer,'POST','/membership/businesses',{'name':'QA pack drift '+str(width)})
  r=req(customer,'POST','/business/requests',{'business_id':org['id'],'request_type':'planning_help','summary':'QA Pack drift '+str(width),'requirements':'Synthetic fixed Pack purchase'})
  rid=r['id'];path='/business/requests/'+rid;admin='/admin'+path
  line={'product_id':pid,'variant_id':vid,'quantity':2}
  draft=req(staff,'POST',admin+'/proposal',{'summary':'Pack original','items':[line],'draft':True})['proposals'][-1]
  assert_pack(draft['lines'][0],OLD,4)
  shared=req(staff,'POST',admin+'/proposal/'+draft['id']+'/share')['proposals'][-1]
  assert_pack(shared['lines'][0],OLD,4)
  quote=req(staff,'POST',admin+'/quotation',{'proposal_id':shared['id'],'draft':True})['quotations'][-1]
  issued=req(staff,'POST',admin+'/quotation/'+quote['id']+'/issue')['quotations'][-1]
  assert_pack(issued['lines'][0],OLD,4);assert issued['total_vnd']==240000
  accepted=req(customer,'POST',path+'/accept',{'quotation_id':issued['id']})
  assert accepted['handoff']['order_id'] is None and stock()==8
  assert accepted['quotations'][-1]['lines']==issued['lines']
  def unchanged():
   hist=req(customer,'GET',path)
   assert hist['proposals'][-1]['lines']==shared['lines'] and hist['quotations'][-1]['lines']==issued['lines']
   assert hist['quotations'][-1]['total_vnd']==240000
   return hist
  def current_pack(label,count):
   public_pack(label,count)
   h=req(customer,'GET',path+'/handoff/current')
   assert h['quoted_total_vnd']==240000 and h['current_merchandise_vnd']==240000
   assert len(h['lines'])==1
   v=h['lines'][0];assert (v['product_id'],v['variant_id'],v['sku'],v['quantity'],v['current_unit_price_vnd'])==(pid,vid,sku,2,120000)
   assert_pack(v,label,count);unchanged();assert stock()==8
  # Opposite edit order demonstrates the isolated intermediate label-only and
  # quantity-only changes, then the combined final current R10 projection.
  if width==390:
   edit_pack(name=NEW);current_pack(NEW,4)
   edit_pack(quantity=5);current_pack(NEW,5)
  else:
   edit_pack(quantity=5);current_pack(OLD,5)
   edit_pack(name=NEW);current_pack(NEW,5)
  page=browser.new_page(viewport={'width':width,'height':900});page.set_default_timeout(15000)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  at(page,'/account/sign-in?returnTo=%2Fbusiness%2Frequest%2F'+rid)
  page.get_by_label('Email',exact=True).fill(login['email']);page.get_by_label('Mật khẩu',exact=True).fill(login['password']);btn(page,'Đăng nhập').click()
  expect(btn(page,'Tiếp tục mua từ báo giá')).to_be_visible()
  quote_panel=page.locator('aside').filter(has=page.get_by_role('heading',name='Báo giá',exact=True))
  expect(quote_panel.get_by_text('2 bộ × '+OLD,exact=False)).to_be_visible()
  expect(quote_panel.get_by_text('240.000',exact=False).first).to_be_visible()
  # Both purchase intent producers must independently resolve the current
  # stable reference (saved intent an ID, never a frozen pack/price snapshot).
  req(customer,'PUT','/engagement/lists/default/items/'+pid+'?variant_id='+vid)
  at(page,'/account/saved')
  # Open the owner list detail through the real hub control before buying.
  expect(page.get_by_role('heading',name='Đã lưu',level=1,exact=True)).to_be_visible()
  manage=page.get_by_role('button',name='Xem danh sách',exact=True)
  expect(manage).to_have_attribute('aria-expanded','false');manage.click()
  expect(page.get_by_role('button',name='Đóng quản lý',exact=True)).to_have_attribute('aria-expanded','true')
  expect(page).to_have_url(web+'/#/account/saved')
  saved_card=page.locator('article').filter(has=page.get_by_role('heading',name=name,exact=True))
  expect(saved_card).to_have_count(1)
  expect(saved_card.get_by_role('button',name='Thêm vào giỏ hàng',exact=True)).to_be_enabled()
  saved_card.get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click()
  expect(page.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
  at(page,'/cart')
  expect(page.locator('.cartline').filter(has_text=name).get_by_text('1 bộ × '+NEW,exact=True)).to_be_visible()
  saved_cart=page.evaluate("() => JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]")
  assert saved_cart['variantId']==vid and saved_cart['quantity']==1 and saved_cart['pack']==NEW and saved_cart['packDetails']['reference_id']==pack_id and saved_cart['packDetails']['quantity']==5
  page.get_by_role('button',name='Xóa '+name,exact=True).click()
  expect(page.get_by_role('heading',name='Giỏ hàng đang trống')).to_be_visible()
  at(page,'/products/'+slug)
  expect(page.get_by_text('1 bộ × '+NEW,exact=False).first).to_be_visible()
  expect(btn(page,'Thêm vào giỏ')).to_be_enabled();btn(page,'Thêm vào giỏ').click()
  expect(page.get_by_text('Đã thêm vào giỏ hàng.',exact=False)).to_be_visible()
  at(page,'/cart')
  expect(page.locator('.cartline').filter(has_text=name).get_by_text('1 bộ × '+NEW,exact=True)).to_be_visible()
  direct_cart=page.evaluate("() => JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]")
  assert direct_cart['variantId']==vid and direct_cart['quantity']==1 and direct_cart['pack']==NEW and direct_cart['packDetails']['reference_id']==pack_id and direct_cart['packDetails']['quantity']==5
  page.get_by_role('button',name='Xóa '+name,exact=True).click()
  expect(page.get_by_role('heading',name='Giỏ hàng đang trống')).to_be_visible()
  at(page,'/business/request/'+rid)
  btn(page,'Tiếp tục mua từ báo giá').click()
  expect(btn(page,'Tiếp tục')).to_be_enabled()
  cart=page.locator('.cartline').filter(has_text=name);expect(cart).to_have_count(1)
  expect(cart.get_by_text('2 bộ × '+NEW,exact=True)).to_be_visible()
  stored=page.evaluate("() => JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0]")
  assert stored['variantId']==vid and stored['quantity']==2 and stored['pack']==NEW and stored['packDetails']['quantity']==5 and stored['packDetails']['reference_id']==pack_id,stored
  btn(page,'Tiếp tục').click()
  expect_checkout_pack_summary(page,width,'buyer',NEW,2,5)
  page.get_by_label('Họ tên',exact=True).fill('QA Pack buyer')
  page.get_by_label('Số điện thoại',exact=True).fill('0900004321')
  page.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA local address')
  page.get_by_label('Khu vực nhận hàng').select_option('HCM')
  page.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
  page.get_by_label('Lịch khả dụng').select_option(index=1)
  with page.expect_response(lambda x:x.url.endswith('/api/v1/checkout/quote') and x.request.method=='POST') as got:
   btn(page,'Tiếp tục thanh toán').click()
  assert got.value.ok
  snap=got.value.json()['snapshot'];assert snap['lines'][0]['quantity']==2 and snap['lines'][0]['unit_price_vnd']==120000
  assert_pack(snap['lines'][0],NEW,5)
  assert snap['commercial']['regular_merchandise_vnd']==240000 and snap['total_vnd']==320000
  h=snap['handoff'];assert h['revalidation_required'] and h['lines']==issued['lines']
  changes=h['pack_revalidation'];assert len(changes)==1
  c=changes[0];assert c['reason']=='changed' and c['quoted_pack']==OLD and c['current_pack']==NEW
  assert c['quoted_pack_details']['reference_id']==c['current_pack_details']['reference_id']==pack_id
  assert c['quoted_pack_details']['quantity']==4 and c['current_pack_details']['quantity']==5
  page.get_by_role('checkbox',name=PAY,exact=True).check();btn(page,'Xem lại đơn hàng').click()
  expect(page.get_by_text(OLD+' · 1 bộ gồm 4 chiếc',exact=True)).to_be_visible()
  expect(page.get_by_text(NEW+' · 1 bộ gồm 5 chiếc',exact=True)).to_be_visible()
  expect(btn(page,'Đặt hàng')).to_be_disabled()
  consent=page.get_by_role('checkbox',name=ACK,exact=True);expect(consent).not_to_be_checked();consent.check()
  with page.expect_response(lambda x:x.url.endswith('/api/v1/orders') and x.request.method=='POST') as placed:
   btn(page,'Đặt hàng').click()
  assert placed.value.ok and placed.value.request.post_data_json['handoff_revalidation_accepted'] is True
  order=placed.value.json();item=order['items'][0]
  assert (item['product_id'],item['variant_id'],item['sku'],item['quantity'],item['unit_price_vnd'])==(pid,vid,sku,2,120000)
  assert_pack(item,NEW,5)
  assert_pack(order['checkout_snapshot']['lines'][0],NEW,5)
  assert order['checkout_snapshot']['handoff']['lines']==issued['lines'] and order['checkout_snapshot']['handoff']['revalidation_accepted'] is True
  assert order['total_vnd']==320000
  assert unchanged()['handoff']['order_id']==order['id'] and stock()==6
  if previous:assert req(customer,'GET','/orders/'+previous['id'])['items']==previous['items']
  previous=order
  expect_checkout_pack_receipt(page,NEW,2,5,order['id'],True).click()
  expect(page.get_by_text('2 bộ × '+NEW,exact=False).first).to_be_visible()
  assert not errors,errors
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS PACK-DRIFT B2B',width,'intermediate label/quantity-only current reads; saved and direct exact current pack; stable Pack id; old proposal/quote immutable; current renamed Pack5 qty2 cart/checkout explicit ack, real Order history; stock8→6',flush=True)
  page.close()
 browser.close();staff.dispose();customer.dispose()
