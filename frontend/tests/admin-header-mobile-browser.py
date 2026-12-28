"""General Admin header text containment and existing Catalog/Business menu/role navigation."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'

def full_text_fits(link):
 return link.evaluate("""el=>{const r=document.createRange();r.selectNodeContents(el);
 const text=[...r.getClientRects()],nav=el.closest('nav').getBoundingClientRect();
 return text.length>0&&text.every(b=>b.width>0&&b.left>=nav.left-1&&b.right<=nav.right+1&&b.left>=0&&b.right<=innerWidth+1);}""")

links={'Sản phẩm':'products','Khuyến mãi':'promotions','Business Solutions':'business'}
admin_tools=['Sản phẩm','Danh mục & thuộc tính','Khuyến mãi','Đơn hàng','Checkout','Hậu mãi','Business Solutions','Khách hàng','Doanh nghiệp','Đánh giá','Nội dung','Quyền truy cập']
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (320,390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000})
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  header=p.locator('header.admin-bar')
  nav=header.get_by_role('navigation',name='Quản trị',exact=True)
  operator=header.locator('.operator')
  def content():
   p.goto(base+'/#/admin/content/new')
   expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
   expect(operator).to_contain_text('Quản trị')
  content()
  for label,route in links.items():
   link=nav.get_by_role('link',name=label,exact=True)
   expect(link).to_be_visible();expect(link).to_have_attribute('href','#/admin/'+route)
   assert full_text_fits(link),(width,label,'clipped link')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  # Keyboard navigate to Business through full visible General Admin link.
  biz=nav.get_by_role('link',name='Business Solutions',exact=True)
  biz.focus();expect(biz).to_be_focused();p.keyboard.press('Enter')
  expect(p.get_by_role('heading',name='Yêu cầu doanh nghiệp',exact=True)).to_be_visible()
  for area in ('business','products'):
   if area=='products':
    p.goto(base+'/#/admin/products');expect(p.get_by_role('heading',name='Sản phẩm',exact=True)).to_be_visible()
   expect(operator).to_contain_text('Quản trị')
   if width<=700:expect(nav).not_to_be_visible()
   menu=p.locator('details.business-tools');summary=menu.locator('summary')
   # The same AdminApp instance can retain the open details state across
   # special-shell routes. Exercise close (if open) and then keyboard open.
   summary.focus();expect(summary).to_be_focused()
   if menu.evaluate('el=>el.open'):
    p.keyboard.press('Enter');expect(menu).not_to_have_attribute('open','')
   p.keyboard.press('Enter');expect(menu).to_have_attribute('open','')
   tools=menu.get_by_role('navigation',name='Nghiệp vụ quản trị',exact=True)
   for name in admin_tools:expect(tools.get_by_role('link',name=name,exact=True)).to_be_visible()
   expect(menu.get_by_role('button',name='Đăng xuất',exact=True)).to_be_visible()
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,area,'overflow')
  # Catalog menu logout is still available and invalidates the actual session.
  menu.get_by_role('button',name='Đăng xuất',exact=True).click()
  expect(p.get_by_role('heading',name='Đăng nhập quản trị',exact=True)).to_be_visible()
  assert ctx.request.get(base+'/api/v1/admin/session').status==401
  assert not errors,errors
  ctx.close()

  # Role-limited staff see only customer shortcuts, including at 390/320.
  support=browser.new_context(viewport={'width':width,'height':1000})
  assert support.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_SUPPORT_TOKEN']}).status in (200,204)
  q=support.new_page();q.goto(base+'/#/admin/customers')
  sh=q.locator('header.admin-bar');expect(sh.locator('.operator')).to_contain_text('Hỗ trợ')
  sn=sh.get_by_role('navigation',name='Quản trị',exact=True)
  expect(sn.get_by_role('link')).to_have_count(1)
  customer=sn.get_by_role('link',name='Khách hàng',exact=True);expect(customer).to_be_visible()
  assert full_text_fits(customer)
  tools=q.get_by_role('navigation',name='Nghiệp vụ quản trị',exact=True)
  expect(tools.get_by_role('link')).to_have_count(1)
  expect(tools.get_by_role('link',name='Khách hàng',exact=True)).to_be_visible()
  q.get_by_role('button',name='Đăng xuất',exact=True).click()
  expect(q.get_by_role('heading',name='Đăng nhập quản trị',exact=True)).to_be_visible()
  assert support.request.get(base+'/api/v1/admin/session').status==401
  support.close()
  print('PASS',width,'unclipped general admin nav, keyboard Business route and native special-shell menus, admin/support role links and actual logout',flush=True)
 browser.close()
