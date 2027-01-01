"""Actual Content authoring projection and layout on disposable local fixtures."""
import os, uuid, struct, zlib, re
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
 def draft(kind,blocks,case='reading'):
  slug=kind+'-'+case+'-'+key
  data={'slug':slug,'title':'Synthetic '+kind+' '+key+(' '+case if case!='reading' else ''),'summary':'Authored synthetic summary '+kind,'kind':kind,'tags':['Không gian nhỏ'],'blocks':blocks,'seo_title':'Synthetic SEO '+kind+' '+key,'seo_description':'Synthetic SEO description '+kind}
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
 # CNT-A11Y-001: a real uploaded, private informative synthetic image. A
 # draft may lack alt, but publication must reject missing/whitespace alt
 # without mutating the saved row, public listing/detail or media access.
 def png_chunk(kind,data):
  return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 width,height=48,32
 pixels=b''.join(b'\0'+b''.join(bytes((121,80,51) if 10<=x<38 and 8<=y<24 else (244,234,215)) for x in range(width)) for y in range(height))
 png=b'\x89PNG\r\n\x1a\n'+png_chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+png_chunk(b'IDAT',zlib.compress(pixels))+png_chunk(b'IEND',b'')
 media_response=staff.request.post(base+'/api/v1/admin/editorial-media',data=png,headers={'Content-Type':'image/png'})
 assert media_response.status==200
 media_value=media_response.json()['value'];assert media_value.startswith('media:')
 media_id=media_value[6:];media_path='/api/v1/content-media/'+media_id
 private_media=staff.request.get(base+'/api/v1/admin/editorial-media/'+media_id)
 assert private_media.status==200 and private_media.body()==png
 informative=draft('article',[block('media',media_value),block('heading','Minh họa cấu trúc'),block('paragraph','Giải thích minh họa')],'a11y-alt')
 path='/api/v1/admin/content/'+informative['id'];public_path='/api/v1/content/'+informative['slug']
 def get_saved():
  response=staff.request.get(base+path);assert response.status==200;return response.json()
 def assert_incomplete_publish(row):
  before=get_saved()
  reject=staff.request.post(base+path+'/publish',data={'revision':row['revision']})
  assert reject.status==422 and reject.json()['error']=='Ảnh cần đường dẫn tài nguyên và mô tả thay thế.'
  assert get_saved()==before and anon.request.get(base+public_path).status==404 and anon.request.get(base+media_path).status==404
  discovery=anon.request.get(base+'/api/v1/content');assert discovery.status==200 and all(item['slug']!=informative['slug'] for item in discovery.json())
 assert_incomplete_publish(informative)
 payload={k:informative[k] for k in ('slug','title','summary','kind','tags','blocks','seo_title','seo_description','revision')}
 payload['blocks'][0]['alt']='   '
 replaced=staff.request.put(base+path,data=payload);assert replaced.status==200;informative=replaced.json()
 assert_incomplete_publish(informative)
 editor=staff.new_page()
 editor.goto(base+'/#/admin/content/'+informative['id'])
 publish_button=editor.get_by_role('button',name='Xuất bản ngay',exact=True)
 expect(publish_button).to_be_disabled();expect(editor.get_by_text('Khối 1 (Hình ảnh): nhập mô tả thay thế cho ảnh.',exact=True)).to_be_visible()
 editor.get_by_role('link',name='Xem trước bản đã lưu').click()
 expect(editor.get_by_text('Khối 1: Hình ảnh chưa có mô tả thay thế. Thêm mô tả trong bản nháp trước khi xuất bản.',exact=True)).to_be_visible()
 warning_image=editor.get_by_role('img',name='Ảnh bản nháp chưa có mô tả thay thế',exact=True);expect(warning_image).to_be_visible()
 editor.wait_for_function('() => [...document.images].some(i=>i.alt==="Ảnh bản nháp chưa có mô tả thay thế" && i.naturalWidth===48 && i.naturalHeight===32)')
 editor.get_by_role('link',name='Quay lại bản nháp').click();editor.get_by_role('button',name='Sửa khối 1',exact=True).click()
 alt_input=editor.get_by_label('Mô tả thay thế',exact=True);expect(alt_input).to_have_value('   ')
 meaningful_alt='Hình chữ nhật màu nâu ở giữa nền màu kem'
 alt_input.fill(meaningful_alt)
 with editor.expect_response(lambda r:r.url==base+path and r.request.method=='PUT') as saved_alt:
  editor.get_by_role('button',name='Lưu bản nháp',exact=True).click()
 assert saved_alt.value.status==200 and saved_alt.value.json()['blocks'][0]['alt']==meaningful_alt and get_saved()['blocks'][0]['alt']==meaningful_alt
 expect(publish_button).to_be_enabled();publish_button.click();expect(editor.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
 with editor.expect_response(lambda r:r.url==base+path+'/publish' and r.request.method=='POST') as published_alt:
  editor.get_by_role('button',name='Xác nhận',exact=True).click()
 assert published_alt.value.status==200
 actual=anon.request.get(base+public_path);assert actual.status==200 and actual.json()['blocks'][0]['alt']==meaningful_alt and actual.json()['blocks'][0]['value']==media_value
 media_public=anon.request.get(base+media_path);assert media_public.status==200 and media_public.body()==png
 print('PASS CNT-A11Y-001 actual uploaded informative image missing/whitespace alt publication rejection, canonical rollback/private media, editor preview warning and meaningful alt explicit save/publish/readback',flush=True)
 # Generic author text is allowed; the business destination/action must still
 # be communicated by visible, programmatically associated context, not by
 # a text blacklist or rewriting the author's label.
 generic_guide=draft('guide',[block('heading','Chuẩn bị'),block('paragraph','Kiểm tra kích thước'),block('category','bench'),block('business','Xem thêm'),block('paragraph','Tiếp tục chuẩn bị'),block('business','Xem thêm')],'a11y-guide-cta')
 generic_article=draft('article',[block('heading','Tìm hiểu thêm'),block('paragraph','Cân nhắc phương án'),block('products','moc,noma'),block('business','Xem thêm')],'a11y-article-cta')
 contrast_samples=set()
 def business_context(page,link,description,href):
  expect(link).to_be_visible();expect(link).to_have_attribute('href',href)
  expect(link).to_have_accessible_description(description)
  ref=link.get_attribute('aria-describedby');assert ref and len(ref.split())==1
  cue=page.locator('[id="'+ref+'"]');expect(cue).to_have_count(1);expect(cue).to_be_visible();expect(cue).to_have_text(description)
  # The newly introduced visible context is normal-size text. Test actual
  # rendered foreground/background, not a source-token assumption.
  colors=cue.evaluate('''el=>{const opacity=[];for(let n=el;n;n=n.parentElement)opacity.push(getComputedStyle(n).opacity);return {foreground:getComputedStyle(el).color,background:getComputedStyle(el.closest(".action-band")).backgroundColor,opacity};}''')
  assert all(x=='1' for x in colors['opacity']),colors # actual opaque layers, no alpha blend
  def luminance(rgb):
   components=re.fullmatch(r'rgb\(\s*(\d+),\s*(\d+),\s*(\d+)\s*\)',rgb)
   assert components,rgb
   channels=[int(n)/255 for n in components.groups()]
   linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in channels]
   return sum(c*w for c,w in zip(linear,(.2126,.7152,.0722)))
  a,b=sorted([luminance(colors['foreground']),luminance(colors['background'])])
  ratio=(b+.05)/(a+.05)
  assert ratio>=4.5,colors
  contrast_samples.add((colors['foreground'],colors['background'],round(ratio,3)))
 publish(generic_guide);publish(generic_article)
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
  def semantic_outline(expected_sections=()):
   headings=page.locator('article.content-reading').locator('h1,h2,h3,h4,h5,h6').evaluate_all('xs=>xs.map(e=>({level:Number(e.tagName[1]),text:e.textContent.trim()}))')
   assert headings and headings[0]['level']==1 and sum(h['level']==1 for h in headings)==1
   assert all(b['level']<=a['level']+1 for a,b in zip(headings,headings[1:])),headings
   assert [h['text'] for h in headings if h['text'] in expected_sections]==list(expected_sections)
   assert all(h['level']==2 for h in headings if h['text'] in expected_sections),headings
  def keyboard_dest(link,href):
   expect(link).to_have_attribute('href',href);link.focus();expect(link).to_be_focused();page.keyboard.press('Enter');expect(page).to_have_url(base+'/'+href)
  open_doc(informative);image_loaded(meaningful_alt);semantic_outline(('Minh họa cấu trúc',))
  expect(page.locator('.hero-image img')).to_have_attribute('src',media_path)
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
  semantic_outline(('Authored article opening','Second authored section'))
  if evidence:page.screenshot(path=str(Path(evidence)/f'article-{width}.png'),full_page=True)
  keyboard_dest(page.get_by_role('link',name='Khám phá ghế băng →',exact=True),'#/catalog?category=bench')
  expect(page.get_by_role('heading',name='Ghế băng',exact=True)).to_be_visible()
  open_doc(article)
  keyboard_dest(page.locator('.related-grid').get_by_role('link',name=guide['title'],exact=True),'#/content/'+guide['slug'])
  open_doc(guide);image_loaded('Authored guide hero')
  expect(page.get_by_role('heading',name='Bạn sẽ làm được gì',exact=True)).to_be_visible()
  steps=page.locator('.steps li');assert steps.count()==3
  for i,title in enumerate(['First authored step','Second authored step','Third authored step']):
   expect(steps.nth(i).get_by_role('heading',name=title,exact=True)).to_be_visible()
  a,b=steps.nth(0).bounding_box(),steps.nth(1).bounding_box()
  assert (b['x']>a['x'] if width==1440 else b['y']>a['y'])
  expect(page.get_by_role('link',name=cta+' →',exact=True)).to_have_attribute('href','#/business/new?source=guide&slug='+guide['slug'])
  business_context(page,page.get_by_role('link',name=cta+' →',exact=True),'Mở yêu cầu tư vấn Giải pháp doanh nghiệp','#/business/new?source=guide&slug='+guide['slug'])
  assert page.locator('.steps h3').all_text_contents()==['First authored step','Second authored step','Third authored step']
  expect(page.get_by_role('heading',name='Bạn sẽ làm được gì',level=2,exact=True)).to_be_visible()
  expect(page.get_by_role('heading',name='Các bước',level=2,exact=True)).to_be_visible()
  assert page.locator('ol.steps > li > div > h3').count()==3
  semantic_outline()
  if evidence:page.screenshot(path=str(Path(evidence)/f'guide-{width}.png'),full_page=True)
  keyboard_dest(page.get_by_role('link',name=cta+' →',exact=True),'#/business/new?source=guide&slug='+guide['slug'])
  open_doc(landing);image_loaded('Authored landing hero')
  hero=page.locator('.hero-image').bounding_box();copy=page.locator('.hero-copy').bounding_box()
  assert (hero['x']<copy['x'] if width==1440 else hero['y']<copy['y']), (hero,copy)
  image_loaded('Authored landing section image')
  expect(page.get_by_role('heading',name='Authored seasonal section',exact=True)).to_be_visible()
  expect_authored_product_refs(page)
  expect(page.get_by_role('link',name='Khám phá danh mục sản phẩm →',exact=True)).to_have_attribute('href','#/catalog?category=all')
  expect(page.locator('.related-grid').get_by_role('link',name=article['title'],exact=True)).to_have_attribute('href','#/content/'+article['slug'])
  if evidence:page.screenshot(path=str(Path(evidence)/f'landing-{width}.png'),full_page=True)
  semantic_outline(('Authored seasonal section',))
  print('PASS CNT-A11Y-002/positive003',width,'actual single h1, meaningful authored h2, guide h2/ordered h3 and real category/related/business keyboard destinations',flush=True)
  # Generic authored label remains exact and visible, while the linked
  # business action/destination is conveyed to users and assistive technology.
  business_writes=[]
  page.on('request',lambda r:business_writes.append(r.method) if '/api/v1/business' in r.url and r.method not in ('GET','HEAD','OPTIONS') else None)
  open_doc(generic_guide)
  generic=page.get_by_role('link',name='Xem thêm →',exact=True)
  expect(generic).to_have_count(2)
  intake='#/business/new?source=guide&slug='+generic_guide['slug']
  for link in generic.all():business_context(page,link,'Mở yêu cầu tư vấn Giải pháp doanh nghiệp',intake)
  assert generic.nth(0).get_attribute('aria-describedby')!=generic.nth(1).get_attribute('aria-describedby')
  category_link=page.get_by_role('link',name='Khám phá ghế băng →',exact=True)
  expect(category_link).to_have_attribute('href','#/catalog?category=bench');assert category_link.get_attribute('aria-describedby') is None
  keyboard_dest(generic.first,intake)
  open_doc(generic_article)
  expect_authored_product_refs(page)
  generic=page.get_by_role('link',name='Xem thêm →',exact=True)
  business_context(page,generic,'Tìm hiểu Giải pháp doanh nghiệp','#/business')
  keyboard_dest(generic,'#/business')
  assert not business_writes and not errors,(business_writes,errors)
  context.close();print('PASS',width,'article split/paired media, live product/related refs, guide ordered steps/CTA, landing, SEO and preview privacy; generic CTA visible/accessible destination context and actual no-submit routes',flush=True)
 generic_preview=staff.new_page()
 generic_preview.goto(base+'/#/admin/content/'+generic_guide['id']+'/preview')
 expect(generic_preview.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
 preview_links=generic_preview.get_by_role('link',name='Xem thêm →',exact=True);expect(preview_links).to_have_count(2)
 for link in preview_links.all():business_context(generic_preview,link,'Tìm hiểu Giải pháp doanh nghiệp','#/business')
 assert preview_links.nth(0).get_attribute('aria-describedby')!=preview_links.nth(1).get_attribute('aria-describedby')
 assert len({bg for _,bg,_ in contrast_samples})>=2,contrast_samples
 print('PASS CNT-A11Y-003 visible destination normal-text contrast >=4.5 actual opaque computed colors',sorted(contrast_samples),flush=True)
 print('PASS CNT-A11Y-003 private guide preview links to actual hub with meaningful associated destination, no fabricated intake',flush=True)
 browser.close()
