"""Actual local Content component geometry and navigation. No save/publish/mutations.
Targets are native-size derived composite states, not direct originals/full-shell goldens.
864:3853 720x520; 864:3861 390x600; 864:4359 720x560;
876:7502 720x620 and 876:7526 390x760.
"""
import os,json,pathlib,hashlib,math,struct
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];assert urlsplit(W).hostname=='127.0.0.1';rows=[]
def rect(locator):
 a=locator.bounding_box();assert a;return {k:round(v,2) for k,v in a.items()}
def relative(child,parent):
 # Read the two visible boxes in one browser evaluation. Scroll anchoring and
 # the responsive shell can move both between separate Playwright RPCs.
 handle=parent.element_handle()
 try:
  pair=child.evaluate('(el,parent)=>{const c=el.getBoundingClientRect(),p=parent.getBoundingClientRect();return {child:{x:c.x,y:c.y,width:c.width,height:c.height},parent:{x:p.x,y:p.y,width:p.width,height:p.height}}}',handle)
 finally:handle.dispose()
 c={k:round(v,2) for k,v in pair['child'].items()};p={k:round(v,2) for k,v in pair['parent'].items()}
 assert c['width']>0 and c['height']>0 and p['width']>0 and p['height']>0,(c,p)
 c['x']=round(c['x']-p['x'],2);c['y']=round(c['y']-p['y'],2);return c
def fits(p):
 assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
def shot(p,width,state,data):
 fits(p);rows.append(dict(width=width,state=state,**data));p.screenshot(path=f'{width}-{state}.png',full_page=True)

# Original source pixels and actual same-state public filtered empty body.
# Only the meaningful panel through its generic note is retained.
IDEAS_EMPTY={
 720:('864:3853','State-Content-Ideas-Hub-Empty-Desktop-720__864-3853.svg','39dc9793e1c081d4eabc70674641d701ae520fe2',(720,520),(0,0,720,448),(32,150,656,150),(32,344,128,40)),
 390:('864:3861','State-Content-Ideas-Hub-Empty-Mobile-390__864-3861.svg','a9a8c76d78dd2af395ea4799d8bc0005605e18db',(390,600),(0,0,390,450),(24,166,342,150),(24,350,126,40)),
}
ideas_records=[]
def ideas_png(file):
 data=pathlib.Path(file).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=262144
 return {'file':file,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':list(struct.unpack('>II',data[16:24])),'bytes':len(data)}
def ideas_capture(browser,p,width):
 node,name,blob,canvas,coords,inset_rect,cta_rect=IDEAS_EMPTY[width]
 relative=pathlib.Path('figma/03-module-content/public-content-discovery')/name
 source=pathlib.Path(__file__).resolve().parents[2]/relative;data=source.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==canvas and svg.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def match(r,coords,radius,fill):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')),r.get('fill'))==(*coords,radius,fill)
 assert sum(match(r,inset_rect,12,'#F2EAE0') for r in rects)==1
 assert sum(match(r,cta_rect,8,'#24211D') for r in rects)==1
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=ctx.new_page();q.goto(source.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
  out=f'ideas-filtered-empty-{width}-source.png';q.screenshot(path=out,clip=source_crop,animations='disabled',omit_background=True)
  src_png=ideas_png(out);assert src_png['dimensions']==[w,h]
 finally:ctx.close()
 old=p.viewport_size;old_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.evaluate('devicePixelRatio')==1 and p.url==W+'/#/content?tag=Ph%C3%B2ng%20kh%C3%A1ch'
  panel=p.locator('.empty');expect(panel).to_have_count(1);expect(panel).to_be_visible()
  expect(p.get_by_role('heading',name='Phòng khách',exact=True)).to_be_visible()
  expect(p.locator('.result-count')).to_have_text('0 nội dung')
  expect(p.locator('.cards .editorial-card')).to_have_count(0)
  expected=['Chưa có nội dung phù hợp','Thử chọn một không gian hoặc nhu cầu khác.','Ý tưởng mới sẽ xuất hiện tại đây.','Xóa bộ lọc','Bạn vẫn có thể mở Ý tưởng từ menu.']
  assert panel.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['H2','P','DIV','A','SMALL']
  for i,value in enumerate(expected):
   leaf=panel.locator(':scope > *').nth(i);expect(leaf).to_have_text(value);expect(leaf).to_be_visible()
  clear=panel.get_by_role('link',name='Xóa bộ lọc',exact=True)
  expect(clear).to_have_attribute('href','#/content');expect(clear).not_to_be_focused()
  assert panel.get_by_role('link').count()==1 and panel.locator('img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button').count()==0
  exact=panel.evaluate("""(e,expected)=>{
   const leaves=[...e.children],norm=s=>s.replace(/\\s+/g,' ').trim();
   return {shape:leaves.map(n=>n.tagName).join(',')==='H2,P,DIV,A,SMALL',noRaw:[...e.childNodes].every(n=>n.nodeType!==Node.TEXT_NODE||!n.textContent.trim()),matches:leaves.map((n,i)=>n.childElementCount===0&&norm(n.innerText)===expected[i]&&norm(n.textContent)===expected[i])};
  }""",expected)
  assert exact['shape'] and exact['noRaw'] and exact['matches']==[True]*5,exact
  p.mouse.move(0,0);panel.evaluate("e=>e.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'})")
  panel.evaluate("e=>window.scrollBy({top:e.getBoundingClientRect().top-64,behavior:'instant'})")
  p.evaluate('document.fonts.ready')
  box=panel.bounding_box();note=panel.locator('small').bounding_box();assert box and note
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(note['y']+note['height']+16)-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1] and clip['y']+clip['height']<=math.ceil(box['y']+box['height']),(box,clip)
  assert panel.evaluate("""(e,c)=>{const r=e.getBoundingClientRect(),bottom=c.y+c.height;return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,bottom-12],[r.right-12,bottom-12],[r.x+r.width/2,r.y+(bottom-r.y)/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""",clip)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  metrics=panel.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,focusVisible:n.matches(':focus-visible')}};return {panel:info(e),heading:info(e.querySelector('h2')),guidance:info(e.querySelector('p')),inset:info(e.querySelector('.empty-message')),action:info(e.querySelector('a')),note:info(e.querySelector('small'))}}""")
  out=f'ideas-filtered-empty-{width}-actual.png';p.screenshot(path=out,clip=clip,animations='disabled')
  png=ideas_png(out);assert png['dimensions']==[clip['width'],clip['height']] and panel.bounding_box()==box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':src_png,'actual_png':png,'viewport':list(canvas),'dpr':1,'route_template':'/content?tag=Phòng khách','fixture':'isolated local actual empty public collection, genuine selected room tag','state':'filtered public Ideas with no matching content, enabled Clear link','actual_panel':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'bounded generic no-match panel top through note+16 only; trailing minimum-height blank excluded, source illustrative helper/note/width can differ; no shell or whole-frame claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(old);p.evaluate('s=>window.scrollTo(s.x,s.y)',old_scroll)

with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(320,760),(390,760),(720,800),(1440,900)]:
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(12000);errors=[];writes=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:writes.append(r.method) if '/api/v1/' in r.url and '/content' in r.url and r.method not in ('GET','HEAD','OPTIONS') else None)
  public_nonget=[]
  def observe_public(r):
   if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):public_nonget.append(r.method)
  p.on('request',observe_public)
  with p.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/content' and not urlsplit(r.url).query) as actual_collection:
   p.goto(W+'/#/content?tag=Ph%C3%B2ng%20kh%C3%A1ch')
  assert actual_collection.value.status==200 and actual_collection.value.json()==[]
  expect(p.get_by_role('heading',name='Chưa có nội dung phù hợp',exact=True)).to_be_visible()
  empty=p.locator('.empty');inset=empty.locator('.empty-message');clear=empty.get_by_role('link',name='Xóa bộ lọc',exact=True)
  expect(clear).to_be_visible();expect(p.get_by_role('link',name='Xóa bộ lọc',exact=True)).to_have_count(1)
  assert rect(inset)['height']>=150 and rect(clear)['height']>=40
  assert rect(empty)['height']>=(600 if w<=480 else 520)
  shot(p,w,'public-filtered-empty',{'reference':'864:3861' if w<=480 else '864:3853','panel':rect(empty),'heading':relative(empty.locator('h2'),empty),'support':relative(inset,empty),'clear':relative(clear,empty)})
  ideas_native=ideas_capture(b,p,w) if w in IDEAS_EMPTY else None
  assert not public_nonget and not errors
  clear.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/content')
  expect(p.get_by_role('heading',name='Chưa có nội dung',exact=True)).to_be_visible();expect(p.get_by_role('link',name='Xóa bộ lọc',exact=True)).to_have_count(0);fits(p)
  assert p.url==W+'/#/content' and p.locator('.cards .editorial-card').count()==0
  after_public=c.request.get(W+'/api/v1/content');assert after_public.status==200 and after_public.json()==[]
  assert not public_nonget and not errors
  p.remove_listener('request',observe_public)
  if ideas_native is not None:
   ideas_native['functional']='PASS_SCOPED'
   ideas_native['assertions']={'real_filtered_collection_get200_empty':True,'actual_no_match_and_clear_link':True,'keyboard_clear_unfiltered_empty_unchanged':True,'no_public_nonread_or_page_error':True}
   ideas_records.append(ideas_native)
  print('PASS W35 Ideas filtered empty',w,'actual collection GET200 empty, genuine room-filter no match and keyboard Clear unfiltered empty, no nonread',flush=True)
  # Existing missing-content route remains truthful and links back to Ideas.
  p.goto(W+'/#/content/qa-missing-content');expect(p.get_by_role('heading',name='Nội dung không khả dụng',exact=True)).to_be_visible();p.get_by_role('link',name='Trở lại Ý tưởng',exact=True).click();p.wait_for_url('**/#/content')
  p.goto(W+'/#/admin');p.locator('input[type=email]:visible').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]:visible').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_text('QA admin',exact=True).wait_for()
  p.goto(W+'/#/admin/content');expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  panel=p.locator('.inventory-initial');msg=panel.locator('.inventory-empty-message');action=panel.get_by_role('link',name='Tạo nội dung từ kho trống',exact=True)
  assert rect(msg)['height']>=148 and rect(action)['height']==40 and rect(action)['width']==160
  assert action.inner_text()=='Tạo nội dung';expect(p.get_by_role('link',name='Tạo nội dung',exact=True)).to_have_count(1)
  if w>=720:assert rect(panel)['height']>=560
  shot(p,w,'admin-empty-inventory',{'reference':'864:4359 (desktop structural only)' if w>=720 else '864:4359 responsive adaptation','panel':rect(panel),'heading':relative(panel.locator('h2'),panel),'support':relative(msg,panel),'action':relative(action,panel)})
  action.focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  chooser=p.locator('.type-chooser');cards=chooser.locator('.type-card');expect(cards).to_have_count(3)
  head=p.locator('.choose-head');main=p.locator('main');crumb=head.get_by_role('link',name='Nội dung',exact=True);cancel=head.get_by_role('link',name='Hủy',exact=True)
  expected_top=112 if w<=480 else 92
  # Wait for the actual chooser route and exact relative geometry, returning
  # that one atomic sample; never re-read merely to construct the error.
  p.wait_for_url('**/#/admin/content/new')
  measured=p.wait_for_function('''expected=>{const el=document.querySelector('.type-chooser'),main=document.querySelector('main');
   if (!el||!main) return false;
   const c=el.getBoundingClientRect(),m=main.getBoundingClientRect(),y=c.y-m.y;
   return c.width>0&&c.height>0&&m.width>0&&m.height>0&&y===expected?{x:c.x-m.x,y,width:c.width,height:c.height}:false;}''',arg=expected_top).json_value()
  assert measured['y']==expected_top,(w,measured)
  assert rect(head)['height']==(92 if w<=480 else 64)
  assert rect(cancel)['width']==(70 if w<=480 else 86) and rect(cancel)['height']==38
  if w<=480:assert relative(cancel,head)['y']>relative(crumb,head)['y']
  else:assert relative(cancel,head)['x']>relative(crumb,head)['x']
  assert head.evaluate('(e)=>getComputedStyle(e).backgroundColor')!='rgba(0, 0, 0, 0)'
  geom=[]
  for a in cards.all():
   card=rect(a);cta=relative(a.locator('span'),a);geom.append({'card':relative(a,chooser),'action':cta})
   if w<=480:
    assert card['height']>=150 and cta['x']<48 and cta['y']>90,(card,cta)
   else:assert card['height']>=110 and cta['x']>card['width']*.7,(card,cta)
  shot(p,w,'editor-chooser',{'reference':'876:7526' if w<=480 else '876:7502','panel':rect(chooser),'heading':relative(chooser.locator('h1'),chooser),'cards':geom,'panel_from_main':relative(chooser,main),'head':relative(head,main),'breadcrumb':relative(crumb,head),'cancel':relative(cancel,head)})
  # Breadcrumb and filled Cancel both remain real navigable links with normal Tab order.
  crumb.focus();p.keyboard.press('Tab');expect(cancel).to_be_focused();p.keyboard.press('Enter')
  expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  crumb.focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  # Actual linked chooser retains keyboard and pointer selection, no persistence.
  for label,heading in [('Chọn Bài viết ý tưởng','Biên tập bài viết ý tưởng'),('Chọn Hướng dẫn','Biên tập hướng dẫn'),('Chọn Trang biên tập','Biên tập trang biên tập')]:
   p.get_by_role('link',name=label,exact=True).focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name=heading,exact=True)).to_be_visible();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True).first).to_be_visible();fits(p)
   p.get_by_role('link',name='← Kho nội dung',exact=True).click();expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible();p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  assert not errors and not writes,(errors,writes)
  rows.append({'width':w,'state':'navigation regression','clear_route':True,'missing_content_back':True,'breadcrumb_keyboard_back':True,'filled_cancel_keyboard_back':True,'three_editor_keyboard_entries':True,'content_writes':0})
  c.close()
 b.close()
pathlib.Path('content-r25-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps(rows,ensure_ascii=False))
assert len(ideas_records)==2 and {r['node'] for r in ideas_records}=={'864:3853','864:3861'}
pathlib.Path('ideas-filtered-empty-native-evidence.json').write_text(json.dumps(ideas_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
