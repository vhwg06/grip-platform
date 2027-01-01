"""Supplemental 320px admin responsive regression, real typed bulk selection.
Canonical 390/768/1440 widths and keyboard-accessible nav remain operable.
Run only against disposable synthetic database and localhost.
"""
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from qa5_pack_fixture import seed
URL=os.environ['GRIP_TEST_WEB'];assert urlsplit(URL).hostname in ('127.0.0.1','localhost')
assert urlsplit(os.environ['DATABASE_URL']).path=='/grip_test'
BASELINE=os.environ.get('GRIP_GEOMETRY_BASELINE')=='1'
with sync_playwright() as p:
 staff=p.request.new_context(base_url=URL)
 assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
 pid,slug,name,vid,sku,packid=seed(staff)
 b=p.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],headless=True,args=['--no-sandbox'])
 for width in (320,390,768,1440):
  page=b.new_page(viewport={'width':width,'height':900});page.set_default_timeout(12000)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  assert page.request.post(URL+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
  page.goto(URL+'/#/admin/products/'+pid)
  # The published seed opens lifecycle view; enter its editable workspace first.
  expect(page.get_by_role('heading',name='Sản phẩm đang hiển thị trên cửa hàng.',exact=True)).to_be_visible()
  page.get_by_role('button',name='Chỉnh sửa sản phẩm',exact=True).click()
  variant=page.locator('#product-variants article.variant-record')
  expect(variant).to_have_count(1)
  # The compact SKU is deliberately disclosed on mobile, not the desktop row.
  if width<=760:
   variant.locator('.mobile-sku summary').get_by_text('SKU',exact=True).click()
   expect(variant.locator('.mobile-sku').get_by_text(sku,exact=True)).to_be_visible()
  else:
   expect(variant.get_by_text('SKU: '+sku,exact=True)).to_be_visible()
  expect(page.get_by_label('Người vận hành hiện tại')).to_be_visible()
  menu=page.locator('details.business-tools')
  menu.locator('summary').get_by_text('Menu quản trị',exact=True).click()
  nav=menu.get_by_role('navigation',name='Nghiệp vụ quản trị',exact=True)
  expect(nav).to_be_visible()
  for phase in ('before','after'):
   if phase=='after':
    variant.get_by_label('Chọn phiên bản',exact=True).check()
    opener=page.get_by_role('button',name='Chỉnh sửa nhiều phiên bản',exact=True)
    expect(opener).to_be_visible();opener.click()
    dialog=page.get_by_role('dialog',name='Chỉnh sửa nhiều phiên bản',exact=True)
    expect(dialog).to_be_visible()
    if width<=600:dialog.get_by_role('button',name='Đổi giá',exact=True).click()
    expect(dialog.get_by_role('button',name='Lưu thay đổi · Áp dụng cho 1 phiên bản',exact=True)).to_be_visible()
    page.keyboard.press('Escape');expect(dialog).not_to_be_visible();expect(opener).to_be_focused()
   result=page.evaluate("""() => {const rect=e=>{const r=e.getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height),Math.round(r.right)]};return {w:innerWidth,scroll:document.documentElement.scrollWidth,header:rect(document.querySelector('.admin-bar')),nav:rect(document.querySelector('.business-tools .admin-navigation')),links:[...document.querySelectorAll('.business-tools .admin-navigation a')].map(e=>[e.textContent,rect(e)]),overflow:[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().right>innerWidth+1).slice(0,20).map(e=>[e.tagName,e.className?.baseVal||e.className,rect(e),e.textContent.trim().slice(0,60)])}}""")
   print(width,phase,result,flush=True)
   if not BASELINE:
    assert result['scroll']<=width,result
    if width==320:assert result['links'] and all(rect[2]>0 and rect[3]>0 and 0<=rect[0] and rect[-1]<=width for _,rect in result['links']),result
  if not BASELINE:
   link=nav.get_by_role('link',name='Business Solutions',exact=True);link.focus();expect(link).to_be_focused();page.keyboard.press('Enter')
   expect(page).to_have_url(URL+'/#/admin/business')
   expect(page.get_by_role('heading',name='Yêu cầu doanh nghiệp',exact=True)).to_be_visible()
   assert not errors,errors
  page.close()
 b.close();staff.dispose()
