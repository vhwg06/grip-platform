"""Actual Content Admin inventory, curation and semantic create chooser in disposable local services."""
import os,uuid,datetime
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 staff=browser.new_context()
 assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 def draft(name,kind):
  doc={'slug':'inv-'+name+'-'+key,'title':'Synthetic '+name+' '+key,'summary':'Local inventory verification','kind':kind,'tags':['Không gian nhỏ'],'blocks':[{'kind':'paragraph','value':'Synthetic content'}],'seo_title':'','seo_description':''}
  r=staff.request.post(base+'/api/v1/admin/content',data=doc);assert r.status==200,('draft',r.status)
  return r.json()
 def action(doc,name):
  r=staff.request.post(base+'/api/v1/admin/content/'+doc['id']+'/'+name,data={'revision':doc['revision']});assert r.status==200,(name,r.status);return r.json()
 posted=action(draft('published','article'),'publish')
 r=staff.request.put(base+'/api/v1/admin/content/'+posted['id']+'/feature',data={'revision':posted['revision'],'featured_rank':1});assert r.status==200
 posted=r.json();drafted=draft('draft','guide')
 future=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).isoformat()
 r=staff.request.put(base+'/api/v1/admin/content/'+drafted['id']+'/schedule',data={'revision':drafted['revision'],'publish_at':future,'unpublish_at':None,'schedule_timezone':'Asia/Bangkok'});assert r.status==200;drafted=r.json()
 removed=action(action(draft('unpublished','landing'),'publish'),'unpublish')
 archived=action(draft('archived','article'),'archive')
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000},timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  def goto_inventory():
   p.goto(base+'/#/admin/content')
   expect(p.get_by_role('heading',name='Nội dung',exact=True)).to_be_visible()
  goto_inventory()
  if width<=760:
   expect(p.locator('.inventory-cards')).to_be_visible();expect(p.locator('.desktop-table')).not_to_be_visible()
   cards=p.locator('.inventory-cards li')
   assert cards.count()==3
  else:
   expect(p.locator('.desktop-table')).to_be_visible();expect(p.locator('.inventory-cards')).not_to_be_visible()
   cards=p.locator('.desktop-table tbody tr')
   assert cards.count()==3
  expect(cards.filter(has_text=posted['title'])).to_contain_text('Đã xuất bản')
  expect(cards.filter(has_text=drafted['title'])).to_contain_text('Bản nháp')
  expect(cards.filter(has_text=drafted['title'])).to_contain_text('Asia/Bangkok')
  expect(cards.filter(has_text=removed['title'])).to_contain_text('Đã ngừng xuất bản')
  expect(cards.filter(has_text=archived['title'])).to_have_count(0)
  if width<=760:p.locator('.filter-disclosure summary').click()
  p.get_by_role('combobox',name='Trạng thái',exact=True).select_option('archived')
  expect(cards.filter(has_text=archived['title'])).to_be_visible()
  assert cards.count()==1
  p.get_by_role('combobox',name='Trạng thái',exact=True).select_option('active')
  p.get_by_role('searchbox',name='Tìm theo tiêu đề hoặc slug',exact=True).fill('notfound-'+key)
  expect(p.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  p.get_by_role('button',name='Xóa bộ lọc',exact=True).click()
  expect(cards).to_have_count(3)
  p.get_by_role('link',name='Nội dung nổi bật',exact=True).click()
  expect(p.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  curation=p.locator('.curation-cards' if width<=760 else '.placement-table')
  expect(curation.get_by_role('link',name=posted['title'],exact=True)).to_be_visible()
  expect(curation.get_by_role('link',name=drafted['title'],exact=True)).to_have_count(0)
  rank=curation.get_by_role('spinbutton',name='Thứ tự '+posted['title'],exact=True)
  rank.fill(str(width//10));curation.get_by_role('button',name='Lưu vị trí',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật')).to_be_visible()
  live=ctx.request.get(base+'/api/v1/content/'+posted['slug']);assert live.status==200 and live.json()['featured_rank']==width//10
  goto_inventory();p.get_by_role('link',name='Tạo nội dung',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
  for label,kind in [('Bài viết ý tưởng','article'),('Hướng dẫn','guide'),('Trang biên tập','landing')]:
   p.get_by_role('link',name='Chọn '+label,exact=True).click()
   expect(p.get_by_role('combobox',name='Loại nội dung',exact=True)).to_have_value(kind)
   p.get_by_role('link',name='Kho nội dung').click();p.get_by_role('link',name='Tạo nội dung',exact=True).click()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  print('PASS',width,'inventory desktop/mobile, lifecycle/schedule truth, filters, published curation rank, type choices',flush=True)
  ctx.close()
 browser.close()
