"""Actual Content authoring projection and layout on disposable local fixtures."""
import os, uuid
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
evidence=os.environ.get('GRIP_CONTENT_EVIDENCE_DIR')
if evidence: Path(evidence).mkdir(parents=True,exist_ok=True)
key=uuid.uuid4().hex[:8]
def block(kind,value,alt=None):
 return {'kind':kind,'value':value,**({'alt':alt} if alt is not None else {})}
def img(name):return block('media','/assets/storefront/21a9cbcb40e42432.webp',name)
def expect_authored_product_refs(page):
 # The editorial route and media can be ready while the independent current
 # Catalog projection still loads. Wait for the exact authored pair, not just
 # the reading title; assert both visible cards and their canonical identity/order.
 cards=page.locator('.refs .catalog-card')
 expect(cards).to_have_count(2)
 for i,slug in enumerate(('moc','noma')):
  card=cards.nth(i)
  expect(card).to_be_visible()
  expect(card.locator('h3 a')).to_have_attribute('href','#/products/'+slug)
 assert cards.count()==2
cta='Synthetic planning guidance '+key
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 staff=browser.new_context()
 assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 def draft(kind,blocks):
  slug=kind+'-reading-'+key
  data={'slug':slug,'title':'Synthetic '+kind+' '+key,'summary':'Authored synthetic summary '+kind,'kind':kind,'tags':['Không gian nhỏ'],'blocks':blocks,'seo_title':'Synthetic SEO '+kind+' '+key,'seo_description':'Synthetic SEO description '+kind}
  r=staff.request.post(base+'/api/v1/admin/content',data=data);assert r.status==200,('draft',r.status)
  return r.json()
 def publish(doc):
  r=staff.request.post(base+'/api/v1/admin/content/'+doc['id']+'/publish',data={'revision':doc['revision']});assert r.status==200,('synthetic publish',r.status)
  return r.json()
 guide=draft('guide',[img('Authored guide hero'),block('heading','1. First authored step'),block('paragraph','First authored instruction'),block('heading','2. Second authored step'),block('paragraph','Second authored instruction'),block('heading','3. Third authored step'),block('paragraph','Third authored instruction'),block('category','bench'),block('business',cta)])
 private=staff.new_page()
 private.goto(base+'/#/admin/content/'+guide['id']+'/preview')
 expect(private.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
 expect(private.get_by_role('link',name=cta+' →',exact=True)).to_have_attribute('href','#/business')
 anon=browser.new_context()
 assert anon.request.get(base+'/api/v1/content/'+guide['slug']).status==404
 publish(guide)
 article=draft('article',[img('Authored article hero'),block('heading','Authored article opening'),block('paragraph','Opening body'),img('Authored paired editorial image'),img('Authored second paired image'),block('heading','Second authored section'),block('paragraph','Second body'),block('products','moc,noma'),block('category','bench'),block('related',guide['slug'])])
 publish(article)
 landing=draft('landing',[img('Authored landing hero'),block('heading','Authored seasonal section'),block('paragraph','Seasonal body'),img('Authored landing section image'),block('products','moc,noma'),block('category','all'),block('related',article['slug'])])
 publish(landing)
 for width in (390,1440):
  context=browser.new_context(viewport={'width':width,'height':900})
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def open_doc(doc):
   page.goto(base+'/#/content/'+doc['slug'])
   expect(page.get_by_role('heading',name=doc['title'],exact=True)).to_be_visible()
   expect(page.locator('meta[name=description]')).to_have_attribute('content',doc['seo_description'])
   assert page.locator('main').count()==1 and page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  def image_loaded(alt):
   image=page.get_by_role('img',name=alt,exact=True)
   expect(image).to_be_visible()
   image.scroll_into_view_if_needed()
   page.wait_for_function('(alt) => [...document.images].some(i => i.alt===alt && i.naturalWidth>0)',arg=alt)
  open_doc(article);image_loaded('Authored article hero')
  hero=page.locator('.hero-image').bounding_box();copy=page.locator('.hero-copy').bounding_box()
  assert (hero['x']>copy['x'] if width==1440 else hero['y']>copy['y']), (hero,copy)
  assert page.locator('.paired').count()==2
  assert page.locator('.paired').nth(1).get_attribute('class').find('image-first')>=0
  image_loaded('Authored paired editorial image');image_loaded('Authored second paired image')
  expect(page.get_by_role('heading',name='Authored article opening',exact=True)).to_be_visible()
  expect(page.get_by_role('heading',name='Second authored section',exact=True)).to_be_visible()
  expect_authored_product_refs(page)
  expect(page.get_by_role('link',name='Khám phá ghế băng →',exact=True)).to_have_attribute('href','#/catalog?category=bench')
  expect(page.locator('.related-grid').get_by_role('link',name=guide['title'],exact=True)).to_have_attribute('href','#/content/'+guide['slug'])
  if evidence:page.screenshot(path=str(Path(evidence)/f'article-{width}.png'),full_page=True)
  open_doc(guide);image_loaded('Authored guide hero')
  expect(page.get_by_role('heading',name='Bạn sẽ làm được gì',exact=True)).to_be_visible()
  steps=page.locator('.steps li');assert steps.count()==3
  for i,title in enumerate(['First authored step','Second authored step','Third authored step']):
   expect(steps.nth(i).get_by_role('heading',name=title,exact=True)).to_be_visible()
  a,b=steps.nth(0).bounding_box(),steps.nth(1).bounding_box()
  assert (b['x']>a['x'] if width==1440 else b['y']>a['y'])
  expect(page.get_by_role('link',name=cta+' →',exact=True)).to_have_attribute('href','#/business/new?source=guide&slug='+guide['slug'])
  assert page.locator('.steps h3').all_text_contents()==['First authored step','Second authored step','Third authored step']
  if evidence:page.screenshot(path=str(Path(evidence)/f'guide-{width}.png'),full_page=True)
  open_doc(landing);image_loaded('Authored landing hero')
  hero=page.locator('.hero-image').bounding_box();copy=page.locator('.hero-copy').bounding_box()
  assert (hero['x']<copy['x'] if width==1440 else hero['y']<copy['y']), (hero,copy)
  image_loaded('Authored landing section image')
  expect(page.get_by_role('heading',name='Authored seasonal section',exact=True)).to_be_visible()
  expect_authored_product_refs(page)
  expect(page.get_by_role('link',name='Khám phá danh mục sản phẩm →',exact=True)).to_have_attribute('href','#/catalog?category=all')
  expect(page.locator('.related-grid').get_by_role('link',name=article['title'],exact=True)).to_have_attribute('href','#/content/'+article['slug'])
  if evidence:page.screenshot(path=str(Path(evidence)/f'landing-{width}.png'),full_page=True)
  assert not errors,errors
  context.close();print('PASS',width,'article split/paired media, live product/related refs, guide ordered steps/CTA, landing, SEO and preview privacy',flush=True)
 browser.close()
