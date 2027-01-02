"""Actual public discovery with disposable synthetic published fixtures only."""
import os, uuid, hashlib, json, math, struct
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
evidence=os.environ.get('GRIP_CONTENT_EVIDENCE_DIR')
if evidence: Path(evidence).mkdir(parents=True,exist_ok=True)
key=uuid.uuid4().hex[:8]
title='Synthetic featured idea '+key
# Source and actual native positive topic continuation. Only the generic
# count/action union is captured, not cards, shell, or editorial fixture text.
CONTINUATION_SOURCES={
 1440:('864:3868','Screen-Content-Taxonomy-result-Room-or-topic-Desktop-1440__864-3868.svg','5369131bfff63df4fac030621b5356da8619d0d1',5719283,(1440,752),(48,608,280,96)),
 390:('864:3887','Screen-Content-Taxonomy-result-Room-or-topic-Mobile-390__864-3887.svg','37bb67ccc55d571ca2d48653d6ec6b29f26a163f',5668427,(390,984),(24,882,280,96)),
}
continuation_records=[]
def continuation_png(file):
 data=Path(file).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=131072
 return {'file':file,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':list(struct.unpack('>II',data[16:24])),'bytes':len(data)}
def topic_route(p,topic):
 route=urlsplit(p.url)
 assert route.scheme=='http' and route.hostname=='127.0.0.1' and route.netloc==urlsplit(base).netloc
 fragment=urlsplit(route.fragment)
 assert fragment.path=='/content' and parse_qs(fragment.query)=={'tag':[topic]}
 expect(p.get_by_role('heading',name=topic,exact=True)).to_be_visible()
 expect(p.locator('.refine').get_by_role('button',name=topic,exact=True)).to_have_attribute('aria-pressed','true')
def continuation_capture(browser,p,width):
 node,name,blob,size,canvas,coords=CONTINUATION_SOURCES[width]
 relative=Path('figma/03-module-content/public-content-discovery')/name
 source=Path(__file__).resolve().parents[2]/relative;data=source.read_bytes()
 assert len(data)==size and hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==canvas and svg.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  source_file=f'cms-continuation-{width}-source.png';q.screenshot(path=source_file,clip=source_crop,animations='disabled',omit_background=True)
  source_png=continuation_png(source_file);assert source_png['dimensions']==[w,h]
 finally:source_ctx.close()
 old=p.viewport_size;old_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.viewport_size=={'width':canvas[0],'height':canvas[1]} and p.evaluate('devicePixelRatio')==1
  topic_route(p,'Không gian nhỏ')
  panel=p.locator('.continuation');expect(panel).to_have_count(1);expect(panel).to_be_visible()
  expect(p.locator('.cards .editorial-card')).to_have_count(3)
  status=panel.get_by_role('status');action=panel.get_by_role('button',name='Xem thêm 3 nội dung',exact=True)
  expect(status).to_have_text('Hiển thị 3 trong 6 nội dung');expect(status).to_be_visible()
  expect(action).to_be_visible();expect(action).to_be_enabled();expect(action).not_to_be_focused()
  expected=['Hiển thị 3 trong 6 nội dung','Xem thêm 3 nội dung']
  exact=panel.evaluate("""(e,expected)=>{
   const leaves=[...e.children],norm=s=>s.replace(/\\s+/g,' ').trim();
   return {shape:leaves.map(n=>n.tagName).join(',')==='P,BUTTON'&&leaves[0].getAttribute('role')==='status',
    noRaw:[...e.childNodes].every(n=>n.nodeType!==Node.TEXT_NODE||!n.textContent.trim()),
    matches:leaves.map((n,i)=>n.childElementCount===0&&norm(n.innerText)===expected[i]&&norm(n.textContent)===expected[i])};
  }""",expected)
  assert exact['shape'] and exact['noRaw'] and exact['matches']==[True,True],exact
  assert panel.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
  p.mouse.move(0,0);panel.scroll_into_view_if_needed();p.evaluate('document.fonts.ready')
  # P spans the row; use its actual rendered text range, not unrelated
  # surrounding whitespace. Bound the native visible union of text and CTA.
  geometry=panel.evaluate("""e=>{
   const rect=r=>({x:r.x,y:r.y,width:r.width,height:r.height}),p=e.querySelector('p'),b=e.querySelector('button'),range=document.createRange();
   range.selectNodeContents(p);
   const text=rect(range.getBoundingClientRect()),status=rect(p.getBoundingClientRect()),action=rect(b.getBoundingClientRect()),s=getComputedStyle(b),t=getComputedStyle(p);
   return {panel:rect(e.getBoundingClientRect()),text,status,action,textStyle:{fg:t.color,font:t.fontSize,line:t.lineHeight,weight:t.fontWeight},
    actionStyle:{bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,font:s.fontSize,line:s.lineHeight,weight:s.fontWeight,focusVisible:b.matches(':focus-visible')}};
  }""")
  text_box=geometry['text'];status_box=geometry['status'];button_box=geometry['action'];panel_box=geometry['panel']
  assert text_box['width']>0 and text_box['height']>0 and button_box['width']>0 and button_box['height']>0 and not geometry['actionStyle']['focusVisible']
  assert text_box['y']>=status_box['y'] and text_box['y']+text_box['height']<=status_box['y']+status_box['height'] and status_box['y']+status_box['height']<=button_box['y']
  left=min(status_box['x'],button_box['x']);top=status_box['y'];right=max(text_box['x']+text_box['width'],button_box['x']+button_box['width']);bottom=button_box['y']+button_box['height']
  clip={'x':math.floor(left),'y':math.floor(top),'width':math.ceil(right)-math.floor(left),'height':math.ceil(bottom)-math.floor(top)}
  padding={'left':left-clip['x'],'top':top-clip['y'],'right':clip['x']+clip['width']-right,'bottom':clip['y']+clip['height']-bottom}
  assert all(0<=v<1 for v in padding.values())
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1] and clip['width']<=320 and clip['height']<=160
  # Rounded CTA hit shape excludes the old diagonal 2px
  # sample (sqrt(6^2+6^2)>8). Keep those samples strictly within this own
  # panel/button and require actual button hits at all real interior edges.
  hit_proof=panel.evaluate("""(e,r)=>{
   const p=e.querySelector('p'),b=e.querySelector('button'),a=r.action;
   const hit=(n,point)=>n.contains(document.elementFromPoint(...point));
   const radius=getComputedStyle(b).borderRadius;
   const points=box=>[[box.x+box.width/2,box.y+box.height/2],[box.x+2,box.y+2],[box.x+box.width-2,box.y+box.height-2]];
   const cx=a.x+a.width/2,cy=a.y+a.height/2,right=a.x+a.width,bottom=a.y+a.height;
   const inside=[[cx,cy],[cx,a.y+2],[cx,bottom-2],[a.x+2,cy],[right-2,cy],
    [a.x+9,a.y+2],[right-9,a.y+2],[a.x+9,bottom-2],[right-9,bottom-2]];
   const corners=points(a).slice(1).map(point=>{const top=document.elementFromPoint(...point);return b.contains(top)?'button':top===e?'own-panel':'foreign'});
   return {radius8:radius==='8px',room:a.width>18&&a.height>18,text:points(r.text).map(point=>hit(p,point)),
    interior:inside.map(point=>hit(b,point)),corners,gap:e.contains(document.elementFromPoint(a.x+2,(r.status.y+r.status.height+a.y)/2))};
  }""",geometry)
  assert hit_proof['radius8'] and hit_proof['room'] and hit_proof['text']==[True]*3 and hit_proof['interior']==[True]*9 and len(hit_proof['corners'])==2 and all(v in ('button','own-panel') for v in hit_proof['corners']) and hit_proof['gap'],hit_proof
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  actual_file=f'cms-continuation-{width}-actual.png';p.screenshot(path=actual_file,clip=clip,animations='disabled')
  actual_png=continuation_png(actual_file);assert actual_png['dimensions']==[clip['width'],clip['height']]
  assert panel.bounding_box()==panel_box and action.bounding_box()==button_box and status.bounding_box()==status_box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),
   'source_canvas':list(canvas),'source_crop':source_crop,'source_png':source_png,'actual_png':actual_png,'viewport':list(canvas),'dpr':1,
   'route_template':'/content?tag=Không gian nhỏ','fixture':'isolated six eligible published Content items all tagged with genuine room and topic, one separate private draft excluded',
   'state':'positive filtered current collection three of six visible, generic continuation action before reveal',
   'actual_pixel_clip':clip,'actual_edge_padding_css_px':padding,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':geometry,
   'scope':'complete generic status and dark continuation action only, tight native text/action union; adjacent content cards and shell excluded; no whole-frame verdict',
   'revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(old);p.evaluate('s=>window.scrollTo(s.x,s.y)',old_scroll)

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
 staff_before=staff.request.get(base+'/api/v1/admin/content');assert staff_before.status==200
 staff_projection=staff_before.json()
 expected_slugs={'discovery-'+key+'-'+str(i) for i in range(6)}
 for width in (390,1440):
  context=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
  p=context.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  public_nonread=[]
  p.on('request',lambda r:public_nonread.append((r.method,urlsplit(r.url).path)) if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS') else None)
  with p.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/content' and not urlsplit(r.url).query) as read:
   p.goto(base+'/#/content')
  assert read.value.status==200
  live_before=read.value.json()
  assert len(live_before)==6 and {r['slug'] for r in live_before}==expected_slugs and len({r['id'] for r in live_before})==6
  assert all(set(r['tags'])=={'Không gian nhỏ','Phòng khách'} for r in live_before) and private not in {r['slug'] for r in live_before}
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
  # The source topic is Không gian nhỏ (not merely a same-count room).
  # Real topic refinement keeps exact current six-item authority.
  p.locator('.refine').get_by_role('button',name='Không gian nhỏ',exact=True).click()
  expect(p.get_by_role('heading',name='Không gian nhỏ',exact=True)).to_be_visible();topic_route(p,'Không gian nhỏ')
  expect(p.locator('.refine').get_by_role('button',name='Phòng khách',exact=True)).to_have_attribute('aria-pressed','false')
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 3 trong 6 nội dung')
  expect(p.locator('.cards .editorial-card')).to_have_count(3)
  first_links=p.locator('.cards .editorial-card h3 a').evaluate_all('(rows)=>rows.map(e=>e.getAttribute("href"))')
  assert len(first_links)==len(set(first_links))==3 and set(first_links)<{'#/content/'+slug for slug in expected_slugs}
  native=continuation_capture(browser,p,width)
  action=p.locator('.continuation').get_by_role('button',name='Xem thêm 3 nội dung',exact=True)
  action.focus();expect(action).to_be_focused();p.keyboard.press('Enter')
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 6 trong 6 nội dung')
  expect(p.locator('.cards .editorial-card')).to_have_count(6)
  expect(p.locator('.cards .editorial-card h3 a').nth(3)).to_be_focused()
  all_links=p.locator('.cards .editorial-card h3 a').evaluate_all('(rows)=>rows.map(e=>e.getAttribute("href"))')
  assert all_links[:3]==first_links and set(all_links)=={'#/content/'+slug for slug in expected_slugs}
  expect(action).to_have_count(0)
  topic_route(p,'Không gian nhỏ')
  after=context.request.get(base+'/api/v1/content');assert after.status==200 and after.json()==live_before
  current_staff=staff.request.get(base+'/api/v1/admin/content');assert current_staff.status==200 and current_staff.json()==staff_projection
  assert not public_nonread and not errors
  native['functional']='PASS_SCOPED';native['assertions']={'actual_topic_refine_current_six':True,'real_three_visible_of_six':True,'keyboard_reveal_exact_six_and_focus_fourth':True,'public_collection_and_staff_exact_unchanged':True,'no_public_nonread_or_page_error':True}
  continuation_records.append(native)
  # Return to the old real room branch, which must reset to three; retain
  # all prior ordinary pointer reveal, kind/search/media and privacy checks.
  p.locator('.refine').get_by_role('button',name='Phòng khách',exact=True).click()
  expect(p.get_by_role('heading',name='Phòng khách',exact=True)).to_be_visible();topic_route(p,'Phòng khách')
  expect(p.locator('.continuation').get_by_role('status')).to_have_text('Hiển thị 3 trong 6 nội dung')
  expect(p.locator('.cards .editorial-card')).to_have_count(3)
  print('PASS W39 positive topic continuation',width,'real Không gian nhỏ current 3/6, native status/action only, genuine keyboard reveal6/focus fourth, exact public/staff unchanged and no writes, return room for old checks',flush=True)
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
  assert not public_nonread
  after=context.request.get(base+'/api/v1/content');assert after.status==200 and after.json()==live_before
  current_staff=staff.request.get(base+'/api/v1/admin/content');assert current_staff.status==200 and current_staff.json()==staff_projection
  context.close();print('PASS',width,'public hub media + room/need/guide lanes + taxonomy + continuation + filters + draft privacy & accessibility',flush=True)
 assert len(continuation_records)==2 and {r['node'] for r in continuation_records}=={'864:3868','864:3887'}
 Path('cms-continuation-native-evidence.json').write_text(json.dumps(continuation_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 browser.close()
