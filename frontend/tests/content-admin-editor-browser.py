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
  anon.close();ctx.close()
 browser.close()
