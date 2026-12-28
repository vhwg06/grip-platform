"""Actual public discovery with disposable synthetic published fixtures only."""
import os, uuid
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
evidence=os.environ.get('GRIP_CONTENT_EVIDENCE_DIR')
if evidence: Path(evidence).mkdir(parents=True,exist_ok=True)
key=uuid.uuid4().hex[:8]
title='Synthetic featured idea '+key
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 staff=browser.new_context()
 assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 def create(index,kind='article',published=True,feature=False):
  slug='discovery-'+key+'-'+str(index)
  name=title if feature else 'Synthetic '+kind+' '+key+' '+str(index)
  blocks=[{'kind':'paragraph','value':'Synthetic narrative'}]
  if index!=5:blocks.insert(0,{'kind':'media','value':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic authored media '+str(index)})
  doc={'slug':slug,'title':name,'summary':'Synthetic summary '+str(index),'kind':kind,'tags':['Không gian nhỏ','Phòng khách'],'blocks':blocks,'seo_title':'','seo_description':''}
  r=staff.request.post(base+'/api/v1/admin/content',data=doc);assert r.status==200,('draft',r.status)
  created=r.json()
  if published:
   p=staff.request.post(base+'/api/v1/admin/content/'+created['id']+'/publish',data={'revision':created['revision']});assert p.status==200,('synthetic publish',p.status)
   if feature:
    r=staff.request.put(base+'/api/v1/admin/content/'+created['id']+'/feature',data={'revision':p.json()['revision'],'featured_rank':1});assert r.status==200,('feature synthetic published',r.status)
  return slug,name
 lead,_=create(0,feature=True)
 for i in range(1,5):create(i)
 guide,_=create(5,'guide')
 private,private_title=create(6,published=False)
 for width in (390,1440):
  context=browser.new_context(viewport={'width':width,'height':900})
  p=context.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto(base+'/#/content')
  expect(p.get_by_role('heading',name='Ý tưởng & cảm hứng',exact=True)).to_be_visible()
  hero=p.locator('.lead')
  expect(hero.get_by_role('heading',name=title,exact=True)).to_be_visible()
  image=hero.get_by_role('img',name='Synthetic authored media 0')
  expect(image).to_be_visible();p.wait_for_function("document.querySelector('.lead img').naturalWidth>0")
  expect(p.get_by_role('heading',name='Khám phá theo không gian',exact=True)).to_be_visible()
  expect(p.get_by_role('heading',name='Giải pháp theo nhu cầu',exact=True)).to_be_visible()
  expect(p.get_by_role('heading',name='Hướng dẫn mua sắm',exact=True)).to_be_visible()
  expect(p.locator('.guide-band').get_by_role('link',name='Xem hướng dẫn')).to_have_attribute('href','#/content/'+guide)
  assert private_title not in p.locator('main').inner_text()
  if evidence:p.screenshot(path=str(Path(evidence)/f'hub-{width}.png'),full_page=True)
  hb=hero.locator('.lead-media').bounding_box();cb=hero.locator('.lead-copy').bounding_box()
  assert (hb['x']<cb['x'] if width==1440 else hb['y']<cb['y']), (hb,cb)
  p.get_by_role('button',name='Phòng khách',exact=True).click()
  expect(p.get_by_role('heading',name='Phòng khách',exact=True)).to_be_visible()
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 3 trong 6 nội dung')
  assert p.locator('.cards .editorial-card').count()==3
  if evidence:p.screenshot(path=str(Path(evidence)/f'taxonomy-{width}.png'),full_page=True)
  p.get_by_role('button',name='Xem thêm 3 nội dung',exact=True).click()
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 6 trong 6 nội dung')
  assert p.locator('.cards .editorial-card').count()==6
  expect(p.locator('.cards .editorial-card h3 a').nth(3)).to_be_focused()
  p.get_by_label('Loại nội dung',exact=True).select_option('guide')
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 1 trong 1 nội dung')
  assert p.locator('.cards .editorial-card img').count()==0, 'Text-only guide must not invent media'
  p.get_by_label('Tìm nội dung',exact=True).fill('No matching '+key)
  p.get_by_role('button',name='Tìm',exact=True).click()
  expect(p.get_by_role('heading',name='Chưa có nội dung phù hợp',exact=True)).to_be_visible()
  expect(p.get_by_role('link',name='Xóa bộ lọc',exact=True)).to_be_visible()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  context.close();print('PASS',width,'public hub media + room/need/guide lanes + taxonomy + continuation + filters + draft privacy & accessibility',flush=True)
 browser.close()
