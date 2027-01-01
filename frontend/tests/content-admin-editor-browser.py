"""Real isolated Content authoring; no real data/action/outbound contact."""
import os,uuid
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
evidence=os.environ.get('GRIP_CONTENT_ADMIN_EVIDENCE_DIR')
if evidence:Path(evidence).mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  title=f'Synthetic editor guide {key}-{width}';slug=f'editor-guide-{key}-{width}'
  p.goto(base+'/#/admin/content/new?kind=guide')
  expect(p.get_by_role('heading',name='Biên tập hướng dẫn',exact=True)).to_be_visible()
  expect(p.get_by_role('combobox',name='Loại nội dung')).to_have_value('guide')
  p.get_by_label('Tiêu đề',exact=True).fill(title)
  p.get_by_label('Slug (đường dẫn công khai)').fill(slug)
  p.get_by_label('Giới thiệu',exact=True).fill('Synthetic local guide summary')
  p.get_by_role('checkbox',name='Không gian nhỏ',exact=True).check()
  p.get_by_label('Tiêu đề SEO',exact=True).fill('Synthetic SEO '+key)
  p.locator('.block textarea').fill('Authored first paragraph')
  def add(kind):
   p.get_by_role('combobox',name='Loại khối',exact=True).select_option(kind)
   p.get_by_role('button',name='Thêm khối',exact=True).click()
  add('heading');p.locator('.active-block textarea').fill('Authored second heading')
  expect(p.locator('.block textarea')).to_have_count(1)
  p.get_by_role('button',name='Di chuyển khối 2 lên',exact=True).click()
  expect(p.locator('.block').first).to_have_class(__import__('re').compile('active-block'))
  expect(p.locator('.block').first.locator('textarea')).to_have_value('Authored second heading')
  add('media');p.get_by_label('Tài nguyên ảnh',exact=True).fill('/assets/storefront/21a9cbcb40e42432.webp')
  p.get_by_label('Mô tả thay thế',exact=True).fill('Authored local synthetic photo')
  add('product');p.get_by_role('combobox',name='Sản phẩm',exact=True).select_option('moc')
  add('category');p.get_by_role('combobox',name='Danh mục',exact=True).select_option('bench')
  add('business');p.locator('.active-block textarea').fill('Synthetic planning CTA')
  # Verify deletion confirmation does not delete until explicit confirmation.
  p.get_by_role('button',name='Xóa khối 6',exact=True).click()
  expect(p.get_by_role('button',name='Giữ lại',exact=True)).to_be_focused()
  p.get_by_role('button',name='Giữ lại',exact=True).click()
  assert p.locator('.block').count()==6
  p.get_by_role('button',name='Xóa khối 6',exact=True).click()
  p.get_by_role('button',name='Bỏ khối',exact=True).click()
  expect(p.locator('.block')).to_have_count(5)
  add('business');p.locator('.active-block textarea').fill('Synthetic planning CTA')
  assert p.locator('.block textarea').count()==1
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_enabled()
  expect(p.locator('.active-block')).to_have_count(0)
  saved=p.url
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.get_by_role('heading',name=title,exact=True)).to_be_visible()
  expect(p.get_by_role('link',name='Khám phá ghế băng →',exact=True)).to_have_attribute('href','#/catalog?category=bench')
  expect(p.get_by_role('link',name='Synthetic planning CTA →',exact=True)).to_have_attribute('href','#/business')
  anon=browser.new_context()
  assert anon.request.get(base+'/api/v1/content/'+slug).status==404
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  live=anon.request.get(base+'/api/v1/content/'+slug);assert live.status==200
  assert live.json()['title']==title and [b['kind'] for b in live.json()['blocks']]==['heading','paragraph','media','product','category','business']
  expect(p.get_by_role('heading',name='Đã xuất bản · Không có thay đổi',exact=True)).to_be_visible()
  p.get_by_label('Tiêu đề',exact=True).fill(title+' draft revised')
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  expect(p.locator('.version-card').first).to_contain_text(title)
  expect(p.locator('.version-card').nth(1)).to_contain_text(title+' draft revised')
  assert anon.request.get(base+'/api/v1/content/'+slug).json()['title']==title
  p.get_by_role('button',name='Sửa khối 1',exact=True).click()
  expect(p.locator('.active-block textarea')).to_have_value('Authored second heading')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  toolbar=p.locator('.editor-toolbar').bounding_box()
  assert toolbar and toolbar['y']>=-1 and toolbar['y']<100,toolbar
  if evidence:
   p.screenshot(path=str(Path(evidence)/f'editor-sticky-{width}.png'))
   p.evaluate('window.scrollTo(0,0)')
   p.screenshot(path=str(Path(evidence)/f'editor-{width}.png'),full_page=True)
  print('PASS',width,'focused editor, reorder/focus, removal confirmation, publish guards, live versus draft, private preview',flush=True)
  # CNT-BLK-001/002: add one missing canonical semantic type through the normal editor.
  # Markup-looking author text is deliberately harmless; it must remain literal.
  prior=live.json();literal='Synthetic ghi chú <em data-grip-qa-literal>nội dung</em>'
  add('callout')
  callout_editor=p.locator('.active-block')
  expect(callout_editor).to_contain_text('Ghi chú')
  callout_editor.locator('textarea').fill(literal)
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==prior
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.locator('aside.callout')).to_have_text(literal)
  expect(p.locator('[data-grip-qa-literal]')).to_have_count(0)
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==prior
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  after=anon.request.get(base+'/api/v1/content/'+slug);assert after.status==200
  assert after.json()['title']==title+' draft revised'
  assert after.json()['blocks']==prior['blocks']+[{'kind':'callout','value':literal}]
  guest=anon.new_page();guest.set_viewport_size({'width':width,'height':900})
  guest_errors=[];guest.on('pageerror',lambda e:guest_errors.append(str(e)))
  guest.goto(base+'/#/content/'+slug)
  expect(guest.get_by_role('heading',name=title+' draft revised',exact=True)).to_be_visible()
  expect(guest.locator('aside.callout')).to_have_text(literal)
  expect(guest.locator('[data-grip-qa-literal]')).to_have_count(0)
  assert not errors and not guest_errors,(errors,guest_errors)
  guest.close()
  print('PASS CNT-BLK-001/002',width,'semantic callout authored, saved, private-previewed and published via normal editor; exact ordered public blocks and literal text',flush=True)
  # CNT-CAT-005: intentionally contradictory synthetic editorial prose remains
  # content text; the typed product reference must use current commerce authority.
  guidance='Tránh sao chép giá, tình trạng hàng hoặc ưu đãi vào văn bản. Dùng khối Sản phẩm hoặc Nhóm sản phẩm để lấy thông tin Catalog hiện tại.'
  expect(p.locator('small').filter(has_text=guidance)).to_be_visible()
  def commerce_authority():
   detail=anon.request.get(base+'/api/v1/catalog/products/moc');assert detail.status==200
   dto=detail.json();m=dto['model'];variant=next(v for v in dto['variants'] if v['id']==m['default_variant_id'])
   assert m['id']=='moc' and m['slug']=='moc' and variant['price_vnd']==m['price_vnd']
   item={'product_id':m['id'],'variant_id':variant['id']}
   offers=anon.request.post(base+'/api/v1/promotions/catalog-prices',data={'items':[item]});assert offers.status==200
   lines=offers.json()['lines'];assert len(lines)==1
   line=lines[0];assert line['product_id']==item['product_id'] and line['variant_id']==item['variant_id']
   assert line['base_unit_vnd']==variant['price_vnd']
   eligibility=anon.request.post(base+'/api/v1/cart/eligibility',data={**item,'requested_qty':1});assert eligibility.status==200
   return {'model':{k:m[k] for k in ('id','slug','name','default_variant_id','price_vnd','variant_count')},
    'variants':[{k:v.get(k) for k in ('id','sku','price_vnd','available')} for v in dto['variants']],
    'offer':line,'eligibility':eligibility.json()}
  before=commerce_authority()
  model=before['model'];chosen=next(v for v in before['variants'] if v['id']==model['default_variant_id'])
  assert chosen['sku'] and before['eligibility']['eligible'] is True,'synthetic fixture must be purchasable before false out-of-stock prose'
  assert model['variant_count']>1 and len(before['variants'])>1,'multi-variant Mộc card must navigate to PDP for the eligibility observation'
  offer=before['offer']
  current_price=offer['effective_unit_vnd'] if offer.get('automatic') and 0<=offer['effective_unit_vnd']<model['price_vnd'] else model['price_vnd']
  assert current_price!=1
  def price_vnd_text(price):return f'{price:,}'.replace(',','.')+'₫'
  price_text=price_vnd_text(current_price)
  false_prose='Giả lập QA, không phải thông tin bán hàng: Mộc 1₫, hết hàng, ưu đãi 99%.'
  published_before=after.json();content_path='/api/v1/admin/content/'+published_before['id']
  observed=[]
  readonly_posts={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
  def observe_authority(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly_posts):
    observed.append((req.method,path))
  ctx.on('request',observe_authority);anon.on('request',observe_authority)
  p.get_by_role('button',name='Sửa khối 2',exact=True).click()
  p.locator('.active-block textarea').fill(false_prose)
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==published_before
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.get_by_text(false_prose,exact=True)).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==published_before
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  editorial=anon.request.get(base+'/api/v1/content/'+slug);assert editorial.status==200
  expected_blocks=list(published_before['blocks']);expected_blocks[1]={'kind':'paragraph','value':false_prose}
  assert editorial.json()['blocks']==expected_blocks
  assert any(b=={'kind':'product','value':model['id']} for b in editorial.json()['blocks'])
  assert commerce_authority()==before
  guest=anon.new_page();guest.set_viewport_size({'width':width,'height':900})
  guest_errors=[];guest.on('pageerror',lambda e:guest_errors.append(str(e)))
  guest.goto(base+'/#/content/'+slug)
  expect(guest.get_by_text(false_prose,exact=True)).to_be_visible()
  expect(guest.locator('.commerce-note')).to_have_text('Giá và tình trạng hiện tại từ Catalog; ưu đãi hiển thị khi khả dụng.')
  card=guest.locator('.refs .catalog-card')
  expect(card).to_have_count(1)
  expect(card.locator('h3 a')).to_have_text(model['name'])
  expect(card.locator('h3 a')).to_have_attribute('href','#/products/'+model['slug'])
  expect(card.locator('.copy > strong')).to_have_text(price_text)
  if current_price<model['price_vnd']:
   savings=price_vnd_text(model['price_vnd']-current_price)
   expect(card.locator('.offer')).to_have_text(price_vnd_text(model['price_vnd'])+' · Tiết kiệm '+savings)
  else:expect(card.locator('.offer')).to_have_count(0)
  def requested_current_default(response):
   if urlsplit(response.url).path!='/api/v1/cart/eligibility' or response.request.method!='POST':return False
   data=response.request.post_data_json
   return isinstance(data,dict) and data=={'product_id':model['id'],'variant_id':chosen['id'],'requested_qty':1}
  def requested_current_offer(response):
   if urlsplit(response.url).path!='/api/v1/promotions/catalog-prices' or response.request.method!='POST':return False
   data=response.request.post_data_json
   return isinstance(data,dict) and data=={'items':[{'product_id':model['id'],'variant_id':chosen['id']}]}
  with guest.expect_response(requested_current_default) as actual_eligibility, guest.expect_response(requested_current_offer) as actual_offer:
   card.locator('h3 a').click()
  assert actual_eligibility.value.status==200 and actual_eligibility.value.json()==before['eligibility']
  assert actual_offer.value.status==200 and actual_offer.value.json()['lines']==[before['offer']]
  expect(guest.get_by_role('heading',name=model['name'],exact=True)).to_be_visible()
  expect(guest.locator('.summary .sku b, .mobile-sku b')).to_have_text(chosen['sku'])
  expect(guest.locator('.price-proof .price')).to_have_text(price_text)
  if current_price<model['price_vnd']:
   expect(guest.locator('.promoprice')).to_have_text(price_vnd_text(model['price_vnd'])+' · '+offer['automatic']['name']+' · Tiết kiệm '+savings)
  else:expect(guest.locator('.promoprice')).to_have_count(0)
  expect(guest.locator('.purchase-cta')).to_be_enabled()
  assert commerce_authority()==before
  assert observed==[('PUT',content_path),('POST',content_path+'/publish')],observed
  assert not errors and not guest_errors,(errors,guest_errors)
  guest.close();ctx.remove_listener('request',observe_authority);anon.remove_listener('request',observe_authority)
  print('PASS CNT-CAT-005',width,'normal semantic guidance and literal editorial price/stock/promo prose; exact Catalog model/default SKU/price, current offer display and eligibility preserved; only editorial save/publish writes',flush=True)
  anon.close();ctx.close()
 browser.close()
