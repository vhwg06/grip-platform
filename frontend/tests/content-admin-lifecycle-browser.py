"""Real local CMS mutation/guard and deliberate scoped browser transport faults.
Fault responses are explicit dev-only intercepts, state independently checked via actual API.
"""
import os,uuid,datetime,pathlib,hashlib,struct,math,json
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]

# Native invalid schedule-order card only: source assets pinned to exact nodes,
# actual content is bounded to the generic modal and local staged synthetic times.
REPO=pathlib.Path(__file__).resolve().parents[2]
SOURCES={
 720:('882:8568','State-Content-Admin-Schedule-conflict-Invalid-action-order-Desktop-720__882-8568.svg','4b1e55f72aa6c3d5ad7eb22005b5f63a04b9871f',(720,700),(24,92,672,574)),
 390:('882:8589','State-Content-Admin-Schedule-conflict-Invalid-action-order-Mobile-390__882-8589.svg','47a5bd66a194c65505fce502bf87bcdf931f72c0',(390,760),(16,112,358,632)),
}
native_evidence=[]
def png_evidence(file):
 data=pathlib.Path(file).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=262144
 return {'file':file,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':list(struct.unpack('>II',data[16:24])),'bytes':len(data)}
def source_capture(browser,width):
 node,name,blob,canvas,crop_xy=SOURCES[width]
 relative=pathlib.Path('figma/03-module-content/admin-preview-and-publication-lifecycle')/name
 file=REPO/relative;data=file.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==canvas and svg.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=crop_xy
 rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def card_rect(r):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,11.5)
 assert sum(card_rect(r) and r.get('fill')=='#F7F3ED' for r in rects)==1
 assert sum(card_rect(r) and r.get('stroke')=='#D9D0C5' for r in rects)==1
 c=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=c.new_page();q.goto(file.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  crop={'x':x,'y':y,'width':w,'height':h};out=f'cms-schedule-conflict-{width}-source.png'
  q.screenshot(path=out,clip=crop,animations='disabled',omit_background=True)
  png=png_evidence(out);assert png['dimensions']==[w,h]
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':crop,'source_png':png}
 finally:c.close()
def actual_capture(browser,p,dialog,width,first,second):
 source=source_capture(browser,width);canvas=source['source_canvas'];original=p.viewport_size
 heading=dialog.get_by_role('heading',name='Lịch hành động chưa hợp lệ',exact=True)
 expect(heading).to_be_focused()
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  expect(dialog).to_be_visible();expect(heading).to_be_focused()
  assert p.evaluate('devicePixelRatio')==1 and dialog.get_attribute('data-design-reference')=='882:8589 882:8568'
  card=dialog.locator('.conflict-card');expect(card).to_be_visible()
  assert card.locator(':scope > *').count()==5
  assert card.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['H2','P','DIV','DL','DIV']
  expect(card.locator('h2')).to_have_text('Lịch hành động chưa hợp lệ')
  expect(card.locator('.conflict-intro')).to_have_text('Chỉnh lại thứ tự thời gian trước khi lưu.')
  expect(card.get_by_role('alert').locator('strong')).to_have_text('Thời điểm gỡ phải sau thời điểm xuất bản.')
  expect(card.get_by_role('alert').locator('p')).to_have_text('Hệ thống chưa lưu lịch này.')
  assert card.locator('dt').all_inner_texts()==['Xuất bản','Gỡ' if width==390 else 'Gỡ khỏi storefront']
  times=card.locator('time');assert times.count()==2
  def safe_time(value):
   d=datetime.datetime.fromisoformat(value);today=datetime.datetime.now(ZoneInfo('Asia/Bangkok'))
   return d.strftime('%d/%m'+('/%Y' if d.year!=today.year else '')+' · %H:%M · Asia/Bangkok')
  for i,value in enumerate((second,first)):
   expect(times.nth(i)).to_have_attribute('datetime',value)
   expect(times.nth(i)).to_have_text(safe_time(value));expect(times.nth(i)).to_be_visible()
  assert card.get_by_role('button').all_inner_texts()==['Chỉnh lịch','Hủy']
  for label in ('Chỉnh lịch','Hủy'):
   control=card.get_by_role('button',name=label,exact=True);expect(control).to_be_visible();expect(control).to_be_enabled();expect(control).not_to_be_focused()
  assert card.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
  # All visible strings must be from the fixed warning/action vocabulary or
  # the two controlled local future fixture times. No surrounding editor data.
  allowed=' '.join(['Lịch hành động chưa hợp lệ','Chỉnh lại thứ tự thời gian trước khi lưu.','Thời điểm gỡ phải sau thời điểm xuất bản.','Hệ thống chưa lưu lịch này.','Xuất bản',safe_time(second),'Gỡ' if width==390 else 'Gỡ khỏi storefront',safe_time(first),'Chỉnh lịch','Hủy'])
  assert ' '.join(card.inner_text().split())==allowed
  p.evaluate('document.fonts.ready');box=card.bounding_box();dialog_box=dialog.bounding_box();assert box and dialog_box
  assert dialog_box=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]}
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=1 and clip['y']>=1 and clip['x']+clip['width']<canvas[0] and clip['y']+clip['height']<canvas[1],(box,clip)
  metrics=card.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,weight:s.fontWeight,font:s.fontSize,line:s.lineHeight,outline:s.outlineStyle,focusVisible:n.matches(':focus-visible')}};return {panel:info(e),heading:info(e.querySelector('h2')),alert:info(e.querySelector('[role=alert]')),rows:[...e.querySelectorAll('dl>div')].map(info),actions:[...e.querySelectorAll('button')].map(info)}}""")
  out=f'cms-schedule-conflict-{width}-actual.png';p.screenshot(path=out,clip=clip,animations='disabled')
  png=png_evidence(out);assert png['dimensions']==[clip['width'],clip['height']] and card.bounding_box()==box
  expect(heading).to_be_focused()
  return {'node':source['node'],'source_evidence':source,'actual_png':png,'viewport':canvas,'dpr':1,'route_template':'/admin/content/:id','fixture':'isolated synthetic published article, real invalid reversed future local schedule in Asia/Bangkok','state':'invalid local order, unchanged stored schedule, modal heading focused before keyboard action','actual_card':box,'actual_pixel_clip':clip,'metrics':metrics,'scope':'bounded generic invalid schedule card only; illustrative source dates vs synthetic actual dates, native heading focus and mobile control sizing may differ; no underlying editor, identity or whole-frame/pixel claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original)
  expect(heading).to_be_focused()


# Native cancel-confirmation card, distinct from invalid-order modal above.
CANCEL_SOURCE=('864:6722','State-Content-Admin-Cancel-schedule-Confirmation-Desktop-720__864-6722.svg','b3ff9dc7f79327c8db20781d20750d1e5bb7a74a',(720,600),(24,92,672,474))
cancel_native=[]
def cancel_capture(browser,p,first,second):
 node,name,blob,canvas,coords=CANCEL_SOURCE
 relative=pathlib.Path('figma/03-module-content/admin-preview-and-publication-lifecycle')/name
 file=REPO/relative;data=file.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']=='0 0 720 600'
 x,y,w,h=coords
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def matches(r):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,11.5)
 assert sum(matches(r) and r.get('fill')=='#F7F3ED' for r in rects)==1
 assert sum(matches(r) and r.get('stroke')=='#D9D0C5' for r in rects)==1
 ctx=browser.new_context(viewport={'width':720,'height':600},device_scale_factor=1,offline=True)
 try:
  q=ctx.new_page();q.goto(file.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':720,'height':600} and q.evaluate('devicePixelRatio')==1
  crop={'x':x,'y':y,'width':w,'height':h};out='cms-cancel-schedule-720-source.png'
  q.screenshot(path=out,clip=crop,animations='disabled',omit_background=True)
  src_png=png_evidence(out);assert src_png['dimensions']==[w,h]
 finally:ctx.close()
 original=p.viewport_size
 try:
  p.set_viewport_size({'width':720,'height':600})
  assert p.evaluate('devicePixelRatio')==1
  card=p.locator('.publication-card .schedule-state');expect(card).to_be_visible()
  assert card.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['B','P','SMALL','BUTTON','DIV']
  expect(card.locator(':scope > b')).to_have_text('Đã lên lịch')
  def display_time(local):
   return datetime.datetime.fromisoformat(local).strftime('%d/%m/%Y %H:%M')+' GMT+7 · Asia/Bangkok'
  schedule_text='Xuất bản '+display_time(first)+' · Gỡ '+display_time(second)
  expect(card.locator('.has-schedule')).to_have_text(schedule_text)
  expect(card.locator(':scope > small')).to_have_text('Bản hiện tại giữ nguyên cho đến thời điểm thực thi.')
  confirm=card.locator('.confirm')
  expect(confirm.locator('p')).to_have_text('Hủy lịch xuất bản và gỡ đang chờ?')
  labels=['Hủy lịch','Xác nhận hủy lịch','Giữ lịch']
  assert card.get_by_role('button').all_inner_texts()==labels
  for label in labels:
   btn=card.get_by_role('button',name=label,exact=True)
   expect(btn).to_be_visible();expect(btn).to_be_enabled()
  assert card.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
  # Inline browser innerText may concatenate adjacent children without a
  # separator. Verify the complete ordered DOM leaves independently of that
  # layout-dependent separator; reject any extra text/element, even hidden.
  expected_leaves=['Đã lên lịch',schedule_text,'Bản hiện tại giữ nguyên cho đến thời điểm thực thi.','Hủy lịch','Hủy lịch xuất bản và gỡ đang chờ?','Xác nhận hủy lịch','Giữ lịch']
  exact=card.evaluate("""(e,expected)=>{
   const top=[...e.children],sub=top[4]?[...top[4].children]:[];
   const topOK=top.map(n=>n.tagName).join(',')==='B,P,SMALL,BUTTON,DIV';
   const subOK=sub.map(n=>n.tagName).join(',')==='P,BUTTON,BUTTON';
   const noRaw=n=>[...n.childNodes].every(c=>c.nodeType!==Node.TEXT_NODE||!c.textContent.trim());
   const containersOK=topOK&&subOK&&noRaw(e)&&noRaw(top[4]);
   const norm=s=>s.replace(/\\s+/g,' ').trim();
   const leaves=top.slice(0,4).concat(sub);
   return {topOK,subOK,containersOK,leafCount:leaves.length,leafExact:leaves.map((n,i)=>n.childElementCount===0&&norm(n.innerText)===expected[i]&&norm(n.textContent)===expected[i])};
  }""",expected_leaves)
  assert exact['topOK'] and exact['subOK'] and exact['containersOK'] and exact['leafCount']==7 and exact['leafExact']==[True]*7,exact
  p.mouse.move(0,0);card.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  p.evaluate('document.fonts.ready');box=card.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=720 and clip['y']+clip['height']<=600,(box,clip)
  assert card.evaluate("""e=>{const r=e.getBoundingClientRect();return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""")
  metrics=card.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,focusVisible:n.matches(':focus-visible')}};return {panel:info(e),heading:info(e.querySelector('b')),schedule:info(e.querySelector('.has-schedule')),warning:info(e.querySelector('.confirm p')),actions:[...e.querySelectorAll('button')].map(info)}}""")
  out='cms-cancel-schedule-720-actual.png';p.screenshot(path=out,clip=clip,animations='disabled')
  png=png_evidence(out);assert png['dimensions']==[clip['width'],clip['height']] and card.bounding_box()==box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':crop,'source_png':src_png,'actual_png':png,'viewport':list(canvas),'dpr':1,'route_template':'/admin/content/:id','fixture':'isolated synthetic published article, real stored future publish and unpublish in Asia/Bangkok','state':'actual inline cancel-confirmation open before any cancellation write','actual_panel':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'bounded generic scheduled state/confirmation only; source dedicated single-publish cancel panel versus actual inline dual-action schedule and control arrangement; no surrounding editor or whole-frame claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original)

# Genuine draft-save transport failure, only the generic alert. The
# neighboring pending-save status contains a slug and is never captured.
DRAFT_FAILURE_SOURCES={
 720:('882:8452','State-Content-Admin-Draft-save-failure-Desktop-720__882-8452.svg','a11edc765a4814c4a47e5f60bf3900dae7d2061f',(720,600),(48,112,624,188)),
 390:('882:8468','State-Content-Admin-Draft-save-failure-Mobile-390__882-8468.svg','c74c5297bf6d92adf76ca50f07583524f204d258',(390,700),(32,134,326,234)),
}
draft_failure_records=[]
def draft_failure_capture(browser,p,width):
 node,name,blob,canvas,coords=DRAFT_FAILURE_SOURCES[width]
 relative=pathlib.Path('figma/03-module-content/admin-structured-authoring')/name
 source=REPO/relative;data=source.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==canvas and svg.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  source_file=f'cms-draft-failure-{width}-source.png';q.screenshot(path=source_file,clip=source_crop,animations='disabled',omit_background=True)
  source_png=png_evidence(source_file);assert source_png['dimensions']==[w,h]
 finally:source_ctx.close()
 original=p.viewport_size;original_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})');original_route=p.url
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.viewport_size=={'width':canvas[0],'height':canvas[1]} and p.evaluate('devicePixelRatio')==1 and p.url==original_route
  fragment=urlsplit(urlsplit(p.url).fragment);assert fragment.path.startswith('/admin/content/') and not fragment.query
  alert=p.locator('.operation-error[role=alert]');expect(alert).to_have_count(1);expect(alert).to_be_visible()
  status=p.locator('.operation-error[role=status]');expect(status).to_be_visible()
  expect(status.get_by_role('button',name='Đọc lại kết quả lưu',exact=True)).to_be_enabled()
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  expected=['Không thể lưu bản nháp','Không nhận được phản hồi từ máy chủ. Kiểm tra kết nối mạng rồi thử lại.',
   'Bản đang nhập vẫn được giữ trong lúc xác nhận kết quả.','Chưa xác nhận được kết quả. Đọc lại trạng thái trước khi gửi lại thao tác.']
  for i,label in enumerate(expected):
   leaf=alert.locator(':scope > *').nth(i);expect(leaf).to_be_visible();expect(leaf).to_have_text(label)
  exact=alert.evaluate("""(e,expected)=>{
   const children=[...e.children],norm=s=>s.replace(/\\s+/g,' ').trim(),raw=n=>[...n.childNodes].every(x=>x.nodeType!==Node.TEXT_NODE||!x.textContent.trim());
   return {shape:children.map(n=>n.tagName).join(',')==='H2,P,P,P,DIV',raw:raw(e),
    leaves:children.slice(0,4).map((n,i)=>n.childElementCount===0&&norm(n.innerText)===expected[i]&&norm(n.textContent)===expected[i]),
    emptyActions:children.length===5&&children[4].classList.contains('recovery-actions')&&children[4].childElementCount===0&&raw(children[4])&&norm(children[4].innerText)===''&&norm(children[4].textContent)===''};
  }""",expected)
  assert exact=={'shape':True,'raw':True,'leaves':[True]*4,'emptyActions':True},exact
  assert alert.locator('a,button,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
  p.mouse.move(0,0);alert.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  p.evaluate('document.fonts.ready');box=alert.bounding_box();assert box and box['width']>24 and box['height']>24
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  padding={'left':box['x']-clip['x'],'top':box['y']-clip['y'],'right':clip['x']+clip['width']-box['x']-box['width'],'bottom':clip['y']+clip['height']-box['y']-box['height']}
  assert all(0<=v<1 for v in padding.values())
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1]
  # Bounded alert only, no overlap with its private slug-bearing sibling or
  # other editor controls. Rounded corners use actual interior samples.
  proof=alert.evaluate("""(e,c)=>{
   const r=e.getBoundingClientRect(),s=getComputedStyle(e),intersects=b=>b.width>0&&b.height>0&&c.x<b.right&&c.x+c.width>b.left&&c.y<b.bottom&&c.y+c.height>b.top;
   const siblings=[...e.parentElement.children].filter(n=>n!==e);
   const points=[[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]];
   const leafHits=[...e.children].slice(0,4).map(n=>{const b=n.getBoundingClientRect();return b.width>0&&b.height>0&&n.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))});
   return {radius10:s.borderRadius==='10px',foreignSibling:siblings.some(n=>intersects(n.getBoundingClientRect())),interior:points.map(point=>e.contains(document.elementFromPoint(...point))),leafHits,
    neutralCorners:[[r.x+2,r.y+2],[r.right-2,r.bottom-2]].map(point=>{const n=document.elementFromPoint(...point);return e.contains(n)||n===e.parentElement})};
  }""",clip)
  assert proof=={'radius10':True,'foreignSibling':False,'interior':[True]*5,'leafHits':[True]*4,'neutralCorners':[True]*2},proof
  # The integer clip includes at most fractional edges, still within the
  # same editor surface; no dynamic slug or form is inside this rectangle.
  metrics=alert.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight}};return {panel:info(e),heading:info(e.querySelector('h2')),paragraphs:[...e.querySelectorAll('p')].map(info)}}""")
  actual_file=f'cms-draft-failure-{width}-actual.png';p.screenshot(path=actual_file,clip=clip,animations='disabled')
  actual_png=png_evidence(actual_file);assert actual_png['dimensions']==[clip['width'],clip['height']] and alert.bounding_box()==box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':source_png,'actual_png':actual_png,
   'viewport':list(canvas),'dpr':1,'route_template':'/admin/content/:id','fixture':'owned synthetic draft with actual first successful save and deliberate subsequent failed transport PUT; local unsaved title retained and real stored revision unchanged',
   'state':'actual draft save failure alert before explicit authoritative readback, not a fabricated successful/failed server result','actual_pixel_clip':clip,'actual_edge_padding_css_px':padding,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,
   'scope':'only exact generic error heading/three paragraphs and empty recovery-actions wrapper, excluding separate slug-bearing pending status, editor inputs and action controls; source dedicated failure heading/subtitle and illustrative inset differs from truthful actual uncertain read-before-retry; no full frame',
   'revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original);p.evaluate('s=>window.scrollTo(s.x,s.y)',original_scroll)

# True pending draft-save spinner/status while the original real PUT is
# still held. Only the generic operation-progress panel is captured.
DRAFT_PENDING_SOURCES={
 720:('882:8516','State-Content-Admin-Draft-save-loading-Desktop-720__882-8516.svg','4b6864c09a13246345ea72d0021741d81cdb12ef',(720,550),(48,112,624,146)),
 390:('882:8529','State-Content-Admin-Draft-save-loading-Mobile-390__882-8529.svg','ba5d60cf69f98dc18b12d8ee44008f25cebbf51e',(390,600),(32,134,326,169)),
}
draft_pending_records=[]
def draft_pending_capture(browser,p,width):
 node,name,blob,canvas,coords=DRAFT_PENDING_SOURCES[width]
 relative=pathlib.Path('figma/03-module-content/admin-structured-authoring')/name
 source=REPO/relative;data=source.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==canvas and svg.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  source_file=f'cms-draft-pending-{width}-source.png';q.screenshot(path=source_file,clip=source_crop,animations='disabled',omit_background=True)
  source_png=png_evidence(source_file);assert source_png['dimensions']==[w,h]
 finally:source_ctx.close()
 original=p.viewport_size;original_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})');original_route=p.url
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.viewport_size=={'width':canvas[0],'height':canvas[1]} and p.evaluate('devicePixelRatio')==1 and p.url==original_route
  fragment=urlsplit(urlsplit(p.url).fragment);assert fragment.path.startswith('/admin/content/') and not fragment.query
  panel=p.locator('.operation-progress[role=status]');expect(panel).to_have_count(1);expect(panel).to_be_visible()
  expect(panel).to_have_text('Đang lưu bản nháp…')
  expect(panel).to_have_attribute('aria-live','polite')
  spinner=panel.locator(':scope > span.progress-dot');expect(spinner).to_have_count(1);expect(spinner).to_be_visible();expect(spinner).to_have_attribute('aria-hidden','true')
  expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_disabled();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_have_count(0)
  expect(p.locator('.operation-error')).to_have_count(0)
  strict=panel.evaluate("""e=>{
   const norm=s=>s.replace(/\\s+/g,' ').trim(),children=[...e.children],n=children[0];
   const text=[...e.childNodes].filter(x=>x.nodeType===Node.TEXT_NODE).map(x=>x.textContent).join('');
   return {oneSpinner:children.length===1&&n.tagName==='SPAN'&&n.classList.contains('progress-dot')&&n.getAttribute('aria-hidden')==='true'&&n.childElementCount===0&&norm(n.textContent)==='',
    exactText:norm(text)==='Đang lưu bản nháp…'&&norm(e.innerText)==='Đang lưu bản nháp…'&&norm(e.textContent)==='Đang lưu bản nháp…'};
  }""")
  assert strict=={'oneSpinner':True,'exactText':True},strict
  assert panel.locator('a,button,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
  p.mouse.move(0,0);panel.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  p.evaluate('document.fonts.ready');box=panel.bounding_box();assert box and box['width']>24 and box['height']>24
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  padding={'left':box['x']-clip['x'],'top':box['y']-clip['y'],'right':clip['x']+clip['width']-box['x']-box['width'],'bottom':clip['y']+clip['height']-box['y']-box['height']}
  assert all(0<=v<1 for v in padding.values())
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1]
  proof=panel.evaluate("""(e,c)=>{
   const r=e.getBoundingClientRect(),s=getComputedStyle(e),spin=e.querySelector('.progress-dot'),sr=spin.getBoundingClientRect(),range=document.createRange();
   const textNodes=[...e.childNodes].filter(n=>n.nodeType===Node.TEXT_NODE&&n.textContent.trim());
   if(!textNodes.length)return {safeTextNode:false};
   const first=textNodes[0],last=textNodes[textNodes.length-1];
   range.setStart(first,0);range.setEnd(last,last.length);const tr=range.getBoundingClientRect();
   const inside=b=>b.width>0&&b.height>0&&b.x>=r.x&&b.y>=r.y&&b.right<=r.right&&b.bottom<=r.bottom;
   const intersects=b=>b.width>0&&b.height>0&&c.x<b.right&&c.x+c.width>b.left&&c.y<b.bottom&&c.y+c.height>b.top;
   const points=[[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]];
   return {safeTextNode:true,radius10:s.borderRadius==='10px',foreignSibling:[...e.parentElement.children].filter(n=>n!==e).some(n=>intersects(n.getBoundingClientRect())),
    interior:points.map(point=>e.contains(document.elementFromPoint(...point))),
    spinnerVisible:inside(sr)&&spin.contains(document.elementFromPoint(sr.x+sr.width/2,sr.y+sr.height/2)),
    textVisible:inside(tr)&&e.contains(document.elementFromPoint(tr.x+tr.width/2,tr.y+tr.height/2)),
    neutralCorners:[[r.x+2,r.y+2],[r.right-2,r.bottom-2]].map(point=>{const n=document.elementFromPoint(...point);return e.contains(n)||n===e.parentElement})};
  }""",clip)
  assert proof=={'safeTextNode':True,'radius10':True,'foreignSibling':False,'interior':[True]*5,'spinnerVisible':True,'textVisible':True,'neutralCorners':[True]*2},proof
  metrics=panel.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight}};return {panel:info(e),spinner:info(e.querySelector('.progress-dot'))}}""")
  actual_file=f'cms-draft-pending-{width}-actual.png';p.screenshot(path=actual_file,clip=clip,animations='disabled')
  actual_png=png_evidence(actual_file);assert actual_png['dimensions']==[clip['width'],clip['height']] and panel.bounding_box()==box
  expect(panel).to_have_text('Đang lưu bản nháp…');expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_disabled();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_have_count(0)
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':source_png,'actual_png':actual_png,
   'viewport':list(canvas),'dpr':1,'route_template':'/admin/content/:id','fixture':'owned synthetic draft with one real revision-protected save PUT held before forwarding, stored draft/public authority unchanged',
   'state':'actual pending draft-save status before any response or write acknowledgement','actual_pixel_clip':clip,'actual_edge_padding_css_px':padding,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,
   'scope':'only generic progress role=status text and native aria-hidden spinner, source heading/note/progress bar/guidance versus actual indeterminate status; no percent, disabled action, private/editor content or whole frame',
   'revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original);p.evaluate('s=>window.scrollTo(s.x,s.y)',original_scroll)

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='Asia/Bangkok')
  anon=browser.new_context()
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  slug=f'cms-life-{key}-{width}';title=f'Local synthetic lifecycle {width}'
  doc={'slug':slug,'title':title,'summary':'Synthetic lifecycle only','kind':'article','tags':[],'blocks':[{'kind':'paragraph','value':'Local authored prose'}],'seo_title':'','seo_description':''}
  r=ctx.request.post(base+'/api/v1/admin/content',data=doc);assert r.status==200;created=r.json();id=created['id']
  p=ctx.new_page();p.set_default_timeout(15000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  def current():
   r=ctx.request.get(base+'/api/v1/admin/content');assert r.status==200
   return next(x for x in r.json() if x['id']==id)
  def public():return anon.request.get(base+'/api/v1/content/'+slug)
  def saved(msg):expect(p.get_by_role('status').filter(has_text=msg)).to_be_visible()
  def action(name):
   p.get_by_role('button',name=name,exact=True).click()
   p.get_by_role('button',name='Xác nhận',exact=True).click()
  p.goto(base+'/#/admin/content/'+id)
  expect(p.get_by_role('heading',name='Biên tập bài viết ý tưởng')).to_be_visible()
  # Hold one actual save request to observe true pending UI, then let request run.
  endpoint='**/api/v1/admin/content/'+id;held=[]
  def hold(route):
   if route.request.method=='PUT':held.append(route)
   else:route.continue_()
  pending_before=current();assert pending_before==created and public().status==404
  pending_detail_path=f'/api/v1/admin/content/{id}'
  detail_check=ctx.request.get(base+pending_detail_path);assert detail_check.status==200 and detail_check.json()==pending_before
  pending_writes=[]
  def observe_pending_save(request):
   path=urlsplit(request.url).path
   if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
    pending_writes.append((request.method,path,request.post_data_json))
  p.on('request',observe_pending_save)
  pending_payload={k:pending_before[k] for k in ('slug','title','summary','kind','tags','blocks','seo_title','seo_description','revision')}
  pending_payload['title']=title+' pending'
  expected_pending_write=('PUT',pending_detail_path,pending_payload)
  p.route(endpoint,hold);p.get_by_label('Tiêu đề',exact=True).fill(title+' pending')
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  saved('Đang lưu bản nháp');assert len(held)==1
  assert current()['title']==title
  assert current()==pending_before and public().status==404 and pending_writes==[expected_pending_write]
  held_request=held[0].request
  assert held_request.method=='PUT' and urlsplit(held_request.url).path==pending_detail_path and held_request.post_data_json==pending_payload
  expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_be_disabled();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_have_count(0)
  pending_native=draft_pending_capture(browser,p,width) if width in DRAFT_PENDING_SOURCES else None
  assert len(held)==1 and held[0].request==held_request and current()==pending_before and public().status==404
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' pending')
  saved('Đang lưu bản nháp')
  assert pending_writes==[expected_pending_write] and not errors
  # Resolve the same original request once while interception is active;
  # wait for the real response/ACK before removing interception.
  with p.expect_response(lambda response:response.request==held_request) as pending_ack:
   held.pop().continue_()
  assert not held and pending_ack.value.status==200 and pending_ack.value.request==held_request
  saved('Đã lưu bản nháp.');p.unroute(endpoint,hold)
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_enabled()
  expect(p.get_by_role('button',name='Đang lưu…',exact=True)).to_have_count(0);expect(p.locator('.operation-progress[role=status]')).to_have_count(0)
  assert current()['title']==title+' pending'
  pending_saved=pending_ack.value.json()
  assert pending_saved==current() and pending_saved['revision']==pending_before['revision']+1 and pending_saved['status']=='draft'
  assert all(pending_saved[k]==v for k,v in pending_payload.items() if k!='revision')
  assert pending_writes==[expected_pending_write] and public().status==404 and not errors
  p.remove_listener('request',observe_pending_save)
  if pending_native is not None:
   pending_native['functional']='PASS_SCOPED';pending_native['assertions']={'actual_one_real_held_draft_put_exact_payload':True,'native_loading_status_no_private_data':True,'unchanged_stored_draft_public404_before_ack':True,'same_original_put_resolved_once_real_ack200_next_revision':True,'no_extra_browser_writes_or_page_errors':True}
   draft_pending_records.append(pending_native)
  print('PASS W41 CMS draft-save pending',width,'actual one held revision PUT, native generic status while prior stored draft/public404 unchanged, same request exactly once real ACK200 next revision, no extra writes',flush=True)
  # Genuine browser-level failed fetch (no HTTP response). State unchanged
  # in this controlled interception; UI cannot infer the mutation result.
  def offline(route):
   if route.request.method in ['PUT','POST']:route.abort('internetdisconnected')
   else:route.continue_()
  def reject(route):
   if route.request.method in ['PUT','POST']:route.fulfill(status=503,json={'error':'Synthetic temporary server failure'})
   else:route.continue_()
  def expect_transport_copy():
   alert=p.locator('.operation-error[role=alert]')
   expect(alert).to_contain_text('Không nhận được phản hồi từ máy chủ. Kiểm tra kết nối mạng rồi thử lại.')
   expect(alert).to_contain_text('Chưa xác nhận được kết quả.')
   expect(alert).not_to_contain_text('Failed to fetch')
  failed_save_before=current()
  assert failed_save_before['title']==title+' pending' and failed_save_before['status']=='draft' and public().status==404
  detail_path=f'/api/v1/admin/content/{id}'
  failed_staff_detail=ctx.request.get(base+detail_path);assert failed_staff_detail.status==200 and failed_staff_detail.json()==failed_save_before
  failure_writes=[]
  def observe_failed_save(request):
   path=urlsplit(request.url).path
   if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
    failure_writes.append((request.method,path,request.post_data_json))
  p.on('request',observe_failed_save)
  expected_failed_payload={k:failed_save_before[k] for k in ('slug','title','summary','kind','tags','blocks','seo_title','seo_description','revision')}
  expected_failed_payload['title']=title+' retained'
  expected_failed_write=('PUT',detail_path,expected_failed_payload)
  p.route(endpoint,offline);p.get_by_label('Tiêu đề',exact=True).fill(title+' retained')
  with p.expect_event('requestfailed',predicate=lambda request:request.method=='PUT' and urlsplit(request.url).path==detail_path) as failed_request:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  assert failed_request.value.post_data_json==expected_failed_payload and failure_writes==[expected_failed_write]
  expect(p.get_by_role('heading',name='Không thể lưu bản nháp',exact=True)).to_be_visible()
  expect_transport_copy()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' retained')
  before_readback=current();assert before_readback['title']==title+' pending'
  assert before_readback==failed_save_before and public().status==404 and failure_writes==[expected_failed_write]
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  failure_native=draft_failure_capture(browser,p,width) if width in DRAFT_FAILURE_SOURCES else None
  assert current()==before_readback and public().status==404 and failure_writes==[expected_failed_write] and not errors
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' retained')
  expect_transport_copy()
  p.unroute(endpoint,offline)
  # A failed draft PUT has its own read-only recovery, not publication recovery.
  with p.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/admin/content' and not urlsplit(r.url).query) as readback:
   p.get_by_role('status').get_by_role('button',name='Đọc lại kết quả lưu',exact=True).click()
  assert readback.value.status==200
  assert [r for r in readback.value.json() if r['id']==id or r['slug']==slug]==[before_readback]
  saved('Đã đọc lại bản đã lưu; chưa thấy revision mới. Yêu cầu chưa được gửi lại.')
  after_readback=current();assert after_readback['revision']==before_readback['revision'] and after_readback['title']==before_readback['title']
  assert after_readback==before_readback and failure_writes==[expected_failed_write] and public().status==404
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' retained')
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==detail_path) as confirmed_save:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click();saved('Đã lưu bản nháp.')
  assert current()['title']==title+' retained'
  assert confirmed_save.value.status==200 and confirmed_save.value.request.post_data_json==expected_failed_payload
  actual_saved=confirmed_save.value.json()
  assert actual_saved==current() and actual_saved['revision']==before_readback['revision']+1 and actual_saved['status']=='draft'
  assert all(actual_saved[k]==v for k,v in expected_failed_payload.items() if k!='revision')
  assert failure_writes==[expected_failed_write,expected_failed_write] and public().status==404 and not errors
  p.remove_listener('request',observe_failed_save)
  if failure_native is not None:
   failure_native['functional']='PASS_SCOPED';failure_native['assertions']={'actual_one_failed_draft_put_exact_payload':True,'actual_local_title_and_stored_revision_unchanged':True,'strict_generic_alert_without_private_slug_or_controls':True,'readback_get200_no_retry_write':True,'one_explicit_later_save200_next_revision_public404':True,'no_extra_browser_writes_or_page_errors':True}
   draft_failure_records.append(failure_native)
  print('PASS W40 CMS draft-save failure',width,'actual failed PUT then unchanged stored revision/local title, generic alert only, real readback GET200 no replay and one explicit later save200, public remains404',flush=True)
  # Actual optimistic revision conflict preserves local edits, explicit discard reload.
  external=current();update={k:external[k] for k in ['slug','title','summary','kind','tags','blocks','seo_title','seo_description','revision']}
  update['title']=title+' external saved'
  p.get_by_label('Tiêu đề',exact=True).fill(title+' local unsaved')
  rr=ctx.request.put(base+'/api/v1/admin/content/'+id,data=update);assert rr.status==200
  external_saved=rr.json()
  assert external_saved['revision']==external['revision']+1 and external_saved['title']==update['title']
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==f'/api/v1/admin/content/{id}') as stale:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  assert stale.value.status==409 and stale.value.json()=={'error':'Nội dung đã thay đổi. Tải lại trước khi lưu.'}
  assert stale.value.request.post_data_json['revision']==external['revision']
  expect(p.get_by_role('heading',name='Không thể lưu bản nháp',exact=True)).to_be_visible()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  assert current()==external_saved
  p.get_by_role('button',name='Tải lại bản đã lưu',exact=True).click()
  expect(p.get_by_role('button',name='Giữ thay đổi',exact=True)).to_be_visible()
  p.get_by_role('button',name='Giữ thay đổi',exact=True).click()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Nội dung đã thay đổi. Tải lại trước khi lưu.')
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  assert current()==external_saved
  print('PASS true stale revision409',width,'actual external saved snapshot and local edits unchanged, Save locked before/after Keep; explicit reload still required',flush=True)
  p.get_by_role('button',name='Tải lại bản đã lưu',exact=True).click()
  p.get_by_role('button',name='Xác nhận tải lại',exact=True).click()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' external saved')
  # Failed publication transport: real public remains 404, write actions disabled
  # until an explicit readback of the actual stored state.
  ep=endpoint+'/publish';p.route(ep,offline);action('Xuất bản ngay')
  expect(p.get_by_role('heading',name='Không thể xuất bản',exact=True)).to_be_visible()
  expect_transport_copy()
  assert public().status==404 and current()['status']=='draft'
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.unroute(ep,offline)
  p.get_by_role('button',name='Đọc lại trạng thái',exact=True).click()
  saved('Đã đọc lại trạng thái hiện tại')
  # A distinct HTTP failure keeps the real status and diagnostic details.
  p.route(ep,reject);action('Xuất bản ngay')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Máy chủ chưa trả về kết quả thành công (HTTP 503).')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Synthetic temporary server failure')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Chưa xác nhận được kết quả.')
  assert public().status==404 and current()['status']=='draft'
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.unroute(ep,reject)
  def reject_projection(route):
   if route.request.method=='GET':route.fulfill(status=503,json={'error':'Synthetic refresh failure'})
   else:route.continue_()
  projection='**/api/v1/content';p.route(projection,reject_projection)
  p.get_by_role('button',name='Đọc lại trạng thái',exact=True).click()
  saved('Đã đọc lại trạng thái hiện tại')
  expect(p.get_by_role('status').filter(has_text='Chưa đọc lại được trạng thái công khai')).to_be_visible()
  expect(p.get_by_role('status').filter(has_text='Thao tác đã được ghi nhận')).to_have_count(0)
  assert public().status==404
  p.unroute(projection,reject_projection)
  p.get_by_role('button',name='Đọc lại trạng thái công khai',exact=True).click();saved('Đã đọc lại trạng thái công khai.')
  # Publish actually succeeds; only subsequent browser public-list read fails.
  p.route(projection,reject_projection)
  action('Xuất bản ngay');saved('Đã cập nhật trạng thái xuất bản.')
  expect(p.get_by_role('status').filter(has_text='Thao tác đã được ghi nhận')).to_be_visible()
  assert public().status==200 and public().json()['title']==title+' external saved'
  assert current()['status']=='published'
  p.unroute(projection,reject_projection);p.get_by_role('button',name='Đọc lại trạng thái công khai',exact=True).click()
  saved('Đã đọc lại trạng thái công khai.')
  # Invalid local action order cannot mutate the actual stored schedule.
  schedule_mutations=[]
  def observe_schedule_period(request):
   route=urlsplit(request.url).path
   if route.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):schedule_mutations.append((request.method,route))
  p.on('request',observe_schedule_period)
  schedule_path=f'/api/v1/admin/content/{id}/schedule'
  def staff_schedule_snapshot():
   response=ctx.request.get(base+'/api/v1/admin/content/'+id);assert response.status==200
   detail=response.json();assert current()==detail
   return detail
  def public_schedule_snapshot():
   response=public();assert response.status==200
   detail=response.json()
   listing=anon.request.get(base+'/api/v1/content');assert listing.status==200
   matches=[r for r in listing.json() if r['id']==id or r['slug']==slug]
   assert matches==[detail]
   return detail
  def unchanged_schedule_fields(before,after):
   mutable={'revision','updated_at','publish_at','unpublish_at','schedule_timezone','schedule_error'}
   assert {k:v for k,v in before.items() if k not in mutable}=={k:v for k,v in after.items() if k not in mutable}
   assert after['revision']==before['revision']+1 and after['schedule_error'] is None
  def utc_value(value):
   return datetime.datetime.fromisoformat(value).replace(tzinfo=ZoneInfo('Asia/Bangkok')).astimezone(datetime.timezone.utc)
  def wire_utc(value):
   return utc_value(value).isoformat(timespec='milliseconds').replace('+00:00','Z')
  def decoded_instant(value):
   return datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
  expected_live=public_schedule_snapshot()
  schedule_writes=[]
  def schedule_write(request):
   if request.method!='GET' and urlsplit(request.url).path==f'/api/v1/admin/content/{id}/schedule':schedule_writes.append(request.post_data_json)
  p.on('request',schedule_write)
  schedule_button=p.locator('.editor-toolbar').get_by_role('button',name='Lên lịch',exact=True)
  publish_time=p.get_by_label('Giờ xuất bản',exact=True);unpublish_time=p.locator('#schedule-unpublish-time')
  save_schedule=p.get_by_role('button',name='Lưu lịch',exact=True)
  reason='Thời điểm gỡ phải sau thời điểm xuất bản.'
  dialog=p.get_by_role('dialog',name='Lịch hành động chưa hợp lệ',exact=True)
  future=datetime.datetime.now(ZoneInfo('Asia/Bangkok'))+datetime.timedelta(days=2)
  first=future.strftime('%Y-%m-%dT%H:%M');second=(future+datetime.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
  def invalid_order(saved_row,write_count):
   schedule_button.click();publish_time.fill(second);unpublish_time.fill(first)
   # Inline validation is still field-linked before submission.
   expect(unpublish_time).to_have_attribute('aria-invalid','true')
   expect(unpublish_time).to_have_accessible_description(reason)
   expect(p.locator('#schedule-unpublish-error')).to_have_text(reason)
   save_schedule.click()
   expect(dialog).to_be_visible();expect(dialog.get_by_role('heading',name='Lịch hành động chưa hợp lệ',exact=True)).to_be_focused()
   alert=dialog.get_by_role('alert');expect(alert.get_by_text(reason,exact=True)).to_be_visible();expect(alert.get_by_text('Hệ thống chưa lưu lịch này.',exact=True)).to_be_visible()
   expect(dialog.get_by_text('Cần chỉnh lịch',exact=True)).to_be_visible()
   expect(dialog.locator('time').nth(0)).to_have_attribute('datetime',second)
   expect(dialog.locator('time').nth(1)).to_have_attribute('datetime',first)
   expect(dialog.locator('time').nth(0)).to_contain_text('Asia/Bangkok');expect(dialog.locator('time').nth(1)).to_contain_text('Asia/Bangkok')
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
   box=dialog.bounding_box();assert box and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width+1 and box['y']+box['height']<=901,box
   assert current()==saved_row and len(schedule_writes)==write_count
  before_invalid=current();assert before_invalid['publish_at'] is None and before_invalid['unpublish_at'] is None
  assert staff_schedule_snapshot()==before_invalid and public_schedule_snapshot()==expected_live
  invalid_order(before_invalid,0)
  native=None
  if width in SOURCES:
   native=actual_capture(browser,p,dialog,width,first,second)
   assert staff_schedule_snapshot()==before_invalid and public_schedule_snapshot()==expected_live and not schedule_mutations
  # Native keyboard confirmation state has an explicit safe draft discard action.
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Chỉnh lịch',exact=True)).to_be_focused()
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.keyboard.press('Enter');expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==before_invalid and len(schedule_writes)==0
  invalid_order(before_invalid,0);p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==before_invalid and len(schedule_writes)==0
  invalid_order(before_invalid,0)
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Chỉnh lịch',exact=True)).to_be_focused();p.keyboard.press('Enter')
  expect(dialog).to_have_count(0);expect(unpublish_time).to_be_focused()
  expect(publish_time).to_have_value(second);expect(unpublish_time).to_have_value(first)
  expect(unpublish_time).to_have_attribute('aria-invalid','true');expect(unpublish_time).to_have_accessible_description(reason)
  expect(p.locator('#schedule-unpublish-error')).to_be_visible()
  assert current()==before_invalid and len(schedule_writes)==0
  publish_time.fill(first);unpublish_time.fill(second)
  assert staff_schedule_snapshot()==before_invalid and public_schedule_snapshot()==expected_live and not schedule_mutations
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==schedule_path) as schedule_ack:
   save_schedule.click();saved('Đã cập nhật lịch.')
  assert schedule_ack.value.status==200
  expected_put={'revision':before_invalid['revision'],'publish_at':wire_utc(first),'unpublish_at':wire_utc(second),'schedule_timezone':'Asia/Bangkok'}
  assert schedule_ack.value.request.post_data_json==expected_put and schedule_writes==[expected_put]
  assert schedule_mutations==[('PUT',schedule_path)]
  row=current();assert len(schedule_writes)==1
  assert row['publish_at'] and row['unpublish_at'] and row['status']=='published'
  assert datetime.datetime.fromisoformat(row['publish_at'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%dT%H:%M')==first
  assert row==schedule_ack.value.json()==staff_schedule_snapshot()
  assert decoded_instant(row['publish_at'])==utc_value(first) and decoded_instant(row['unpublish_at'])==utc_value(second)
  assert row['schedule_timezone']=='Asia/Bangkok' and row['status']=='published'
  unchanged_schedule_fields(before_invalid,row);assert public_schedule_snapshot()==expected_live
  expect(p.locator('.schedule-state')).to_contain_text('Asia/Bangkok')
  # A later invalid proposed change must not cancel an existing authoritative schedule.
  invalid_order(row,1);dialog.get_by_role('button',name='Hủy',exact=True).click();expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==row and len(schedule_writes)==1
  schedule_button.click();expect(publish_time).to_have_value(first);expect(unpublish_time).to_have_value(second)
  scheduled_row=row
  p.get_by_role('button',name='Hủy lịch',exact=True).click()
  expect(p.locator('.schedule-state').get_by_text('Hủy lịch xuất bản và gỡ đang chờ?',exact=True)).to_be_visible()
  expect(p.get_by_role('button',name='Giữ lịch',exact=True)).to_be_visible()
  assert staff_schedule_snapshot()==scheduled_row and public_schedule_snapshot()==expected_live and schedule_writes==[expected_put] and schedule_mutations==[('PUT',schedule_path)]
  # Keep is a genuine decision, followed by re-opening the same pending schedule.
  cancel_record=None
  if width==720:cancel_record=cancel_capture(browser,p,first,second)
  assert staff_schedule_snapshot()==scheduled_row and public_schedule_snapshot()==expected_live and schedule_writes==[expected_put] and schedule_mutations==[('PUT',schedule_path)]
  schedule_state=p.locator('.schedule-state')
  schedule_state.get_by_role('button',name='Giữ lịch',exact=True).click()
  expect(schedule_state.locator('.confirm')).to_have_count(0)
  assert staff_schedule_snapshot()==scheduled_row and public_schedule_snapshot()==expected_live and schedule_writes==[expected_put] and schedule_mutations==[('PUT',schedule_path)]
  schedule_state.get_by_role('button',name='Hủy lịch',exact=True).click()
  expect(schedule_state.get_by_text('Hủy lịch xuất bản và gỡ đang chờ?',exact=True)).to_be_visible()
  expect(schedule_state.get_by_role('button',name='Giữ lịch',exact=True)).to_be_visible()
  assert staff_schedule_snapshot()==scheduled_row and public_schedule_snapshot()==expected_live and schedule_writes==[expected_put] and schedule_mutations==[('PUT',schedule_path)]
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==schedule_path) as cancel_ack:
   p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).click();saved('Đã hủy lịch.')
  row=current();assert len(schedule_writes)==2 and row['publish_at'] is None and row['unpublish_at'] is None and public().status==200
  assert cancel_ack.value.status==200
  expected_cancel={'revision':scheduled_row['revision'],'publish_at':None,'unpublish_at':None,'schedule_timezone':None}
  assert cancel_ack.value.request.post_data_json==expected_cancel and schedule_writes==[expected_put,expected_cancel]
  assert row==cancel_ack.value.json()==staff_schedule_snapshot();assert row['schedule_timezone'] is None and row['status']=='published'
  unchanged_schedule_fields(scheduled_row,row);assert public_schedule_snapshot()==expected_live
  assert schedule_mutations==[('PUT',schedule_path),('PUT',schedule_path)]
  if cancel_record is not None:
   cancel_record['functional']='PASS_SCOPED'
   cancel_record['assertions']={'real_cancel_prompt':True,'keep_and_reopen_no_write':True,'stored_schedule_and_public_unchanged_before_confirmation':True,'one_exact_cancel_put':True,'public_remains_published_and_unchanged':True}
   cancel_native.append(cancel_record)
  print('PASS W32 CMS cancel schedule',width,'real pending confirmation, Keep and reopen unchanged authority/no write, one exact confirmed cancel, public remains published',flush=True)
  p.remove_listener('request',observe_schedule_period)
  if native is not None:
   native['functional']='PASS_SCOPED';native['assertions']={'original_invalid_order_no_write':True,'stored_schedule_and_live_unchanged_before_confirmation':True,'real_keyboard_modal_guard_and_correction':True,'exact_utc_zone_schedule_and_cancel':True,'public_detail_and_discovery_unchanged':True,'exact_two_schedule_puts_only':True};native_evidence.append(native)
  print('PASS CNT-PUB-004/005/007',width,'exact real schedule and cancel PUT revisions, Asia/Bangkok wall clocks converted UTC, dirty/status/live_order unchanged, public detail/discovery unchanged, only two confirmed writes',flush=True)
  action('Ngừng xuất bản');saved('Đã cập nhật trạng thái xuất bản.')
  assert public().status==404 and current()['status']=='unpublished'
  action('Lưu trữ nội dung');saved('Đã cập nhật trạng thái xuất bản.')
  assert current()['status']=='archived' and public().status==404
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_have_count(0)
  assert p.locator('main').count()==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
  print('PASS',width,'actual pending, injected failure read-back, optimistic conflict, actual publish/refresh recovery, schedule order/modal/edit/Keep/timezone/cancel/archive',flush=True)
  ctx.close();anon.close()
 # CNT-CUR-003 / CNT-ADM-EDT-003: featured placement is independent of
 # saved working content and publication scheduling. A/B are synthetic
 # published articles; all setup/cleanup writes are explicit staff API.
 for width in (390,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
  anon=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  def staff_json(method,path,data=None):
   r=ctx.request.fetch(base+'/api/v1'+path,method=method,**({'data':data} if data is not None else {}))
   assert r.status==200,(method,path,r.status);return r.json()
  def guest_json(path):
   r=anon.request.get(base+'/api/v1'+path);assert r.status==200,(path,r.status);return r.json()
  def feature_path(row):return '/admin/content/'+row['id']
  def live_path(row):return '/content/'+row['slug']
  def read_staff(row):return staff_json('GET',feature_path(row))
  def create_curated(role):
   title=f'Synthetic curated {role} {key}-{width}';slug=f'curated-{role}-{key}-{width}'
   doc={'title':title,'slug':slug,'summary':'Synthetic local curated group','kind':'article','tags':[],
    'blocks':[{'kind':'paragraph','value':'Synthetic original '+role+' body '+key},
     {'kind':'paragraph','value':'Synthetic '+role+' independent second block '+key}],
    'seo_title':'','seo_description':''}
   draft=staff_json('POST','/admin/content',doc)
   live=staff_json('POST',feature_path(draft)+'/publish',{'revision':draft['revision']})
   assert live['status']=='published' and live['has_draft_changes'] is False and live['blocks']==doc['blocks']
   return live,doc
  def time_stamp(value):return datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
  def assert_rank_change(before,after,rank):
   assert after['id']==before['id'] and after['revision']==before['revision']+1 and after['featured_rank']==rank
   changed={'featured_rank','revision','live_order_at','updated_at'}
   assert {k:v for k,v in after.items() if k not in changed}=={k:v for k,v in before.items() if k not in changed}
   assert time_stamp(after['live_order_at'])>=time_stamp(before['live_order_at'])
   assert time_stamp(after['updated_at'])>=time_stamp(before['updated_at'])
   assert after['status']=='published'
  def set_rank(before,rank):
   row=staff_json('PUT',feature_path(before)+'/feature',{'revision':before['revision'],'featured_rank':rank})
   assert_rank_change(before,row,rank)
   return row
  # Do not change unrelated existing Curations to force a lead.
  assert not any(r['featured_rank'] is not None for r in guest_json('/content'))
  a,a_doc=create_curated('a')
  b,b_doc=create_curated('b')
  a=set_rank(a,1);b=set_rank(b,2)
  old_a=guest_json(live_path(a));old_b=guest_json(live_path(b))
  assert old_a['featured_rank']==1 and old_b['featured_rank']==2
  assert old_a['title']==a_doc['title'] and old_b['title']==b_doc['title']
  b_path=feature_path(b)
  working_doc={**b_doc,'title':b_doc['title']+' saved working draft',
   'blocks':[{'kind':'paragraph','value':'Synthetic revised private B body '+key},b_doc['blocks'][1]]}
  b=staff_json('PUT',b_path,{**working_doc,'revision':b['revision']})
  assert b['has_draft_changes'] is True and b['status']=='published' and guest_json(live_path(b))==old_b
  stored_time=(datetime.datetime.now(ZoneInfo('Asia/Bangkok'))+datetime.timedelta(days=7)).replace(second=0,microsecond=0)
  stored_local=stored_time.strftime('%Y-%m-%dT%H:%M')
  staged_local=(stored_time+datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
  b=staff_json('PUT',b_path+'/schedule',{'revision':b['revision'],'publish_at':None,
   'unpublish_at':stored_time.isoformat(),'schedule_timezone':'Asia/Bangkok'})
  assert b['publish_at'] is None and time_stamp(b['unpublish_at'])==stored_time and b['schedule_timezone']=='Asia/Bangkok'
  assert b['has_draft_changes'] is True and read_staff(b)==b
  p=ctx.new_page();guest=anon.new_page();p.set_default_timeout(12000);guest.set_default_timeout(12000)
  errors=[];writes=[]
  for current_page in (p,guest):current_page.on('pageerror',lambda e:errors.append(str(e)))
  readonly={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
  def observe(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly):
    writes.append((req.method,path,req.post_data_json))
  p.on('request',observe);guest.on('request',observe)
  def public_order(expected_rank,lead):
   a_live=guest_json(live_path(a));b_live=guest_json(live_path(b))
   assert a_live==old_a and b_live=={**old_b,'featured_rank':expected_rank}
   rows=guest_json('/content')
   ids=[r['id'] for r in rows]
   assert [r for r in rows if r['id']==a['id']]==[old_a]
   assert [r for r in rows if r['id']==b['id']]==[{**old_b,'featured_rank':expected_rank}]
   assert ids.index(lead['id'])<ids.index(b['id'] if lead['id']==a['id'] else a['id'])
   assert next(r for r in rows if r['featured_rank'] is not None)['id']==lead['id']
   def list_get(response):
    return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/content'
   with guest.expect_response(list_get) as response:
    if guest.url==base+'/#/content':guest.reload()
    else:guest.goto(base+'/#/content')
   assert response.value.status==200
   assert [r['id'] for r in response.value.json()]==ids
   expected_title=old_a['title'] if lead['id']==a['id'] else old_b['title']
   expect(guest.locator('.lead').get_by_role('heading',name=expected_title,exact=True)).to_be_visible()
   expect(guest.locator('.lead a')).to_have_attribute('href','#'+live_path(lead))
   expect(guest.get_by_text(working_doc['title'],exact=True)).to_have_count(0)
   assert read_staff(a)==a and read_staff(b)==b
  public_order(2,a);assert not writes
  p.goto(base+'/#'+b_path)
  title_field=p.get_by_label('Tiêu đề',exact=True)
  expect(title_field).to_have_value(working_doc['title'])
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  p.locator('details summary').filter(has_text='Vị trí nổi bật').click()
  rank=p.get_by_label('Thứ tự (0–10000)',exact=True)
  rank_save=p.get_by_role('button',name='Lưu vị trí',exact=True)
  expect(rank).to_have_value('2');expect(rank_save).to_be_enabled()
  next_doc={**working_doc,'title':working_doc['title']+' explicitly saved'}
  title_field.fill(next_doc['title'])
  expect(rank_save).to_be_disabled()
  assert not writes and read_staff(b)==b and guest_json(live_path(b))==old_b
  def matching(method,path):
   return lambda response:response.request.method==method and urlsplit(response.url).path=='/api/v1'+path
  with p.expect_response(matching('PUT',b_path)) as saved_response:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  assert saved_response.value.status==200
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  saved=saved_response.value.json()
  assert saved['revision']==b['revision']+1 and saved['title']==next_doc['title'] and saved['has_draft_changes'] is True
  assert {k:v for k,v in saved.items() if k not in ('title','revision','updated_at')}=={k:v for k,v in b.items() if k not in ('title','revision','updated_at')}
  assert writes==[('PUT','/api/v1'+b_path,{**next_doc,'revision':b['revision']})]
  b=saved;assert read_staff(b)==b and guest_json(live_path(b))==old_b
  # Draft save intentionally resets editor staging; now stage a different
  # valid time and open block 2, without saving schedule or changing prose.
  if not rank.is_visible():p.locator('details summary').filter(has_text='Vị trí nổi bật').click()
  expect(rank_save).to_be_enabled()
  p.locator('.editor-toolbar').get_by_role('button',name='Lên lịch',exact=True).click()
  off=p.locator('#schedule-unpublish-time')
  expect(off).to_have_value(stored_local)
  off.fill(staged_local)
  p.get_by_role('button',name='Sửa khối 2',exact=True).click()
  active=p.locator('#content-block-1.active-block')
  expect(active.locator('textarea')).to_have_value(next_doc['blocks'][1]['value'])
  rank.fill('0');expect(rank_save).to_be_enabled()
  before_rank=b
  with p.expect_response(matching('PUT',b_path+'/feature')) as rank_response:rank_save.click()
  assert rank_response.value.status==200
  b=rank_response.value.json();assert_rank_change(before_rank,b,0)
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật thứ tự nổi bật. Các thay đổi đang nhập vẫn được giữ.')).to_be_visible()
  expect(title_field).to_have_value(next_doc['title'])
  expect(active.locator('textarea')).to_be_visible()
  expect(active.locator('textarea')).to_have_value(next_doc['blocks'][1]['value'])
  expect(off).to_be_visible()
  expect(off).to_have_value(staged_local);expect(rank).to_have_value('0')
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  assert time_stamp(b['unpublish_at'])==stored_time and b['schedule_timezone']=='Asia/Bangkok'
  expected_writes=[('PUT','/api/v1'+b_path,{**next_doc,'revision':before_rank['revision']-1}),
   ('PUT','/api/v1'+b_path+'/feature',{'revision':before_rank['revision'],'featured_rank':0})]
  assert writes==expected_writes
  public_order(0,b)
  # Real curation view sorts both rows, and removing featured placement is
  # deliberately not an unpublish/schedule/draft operation.
  p.goto(base+'/#/admin/content/featured')
  expect(p.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  select=p.get_by_label('Vị trí',exact=True);expect(select).to_have_value('featured')
  rows=p.locator('.curation-cards li' if width==390 else '.placement-table tbody tr')
  pair=rows.filter(has=p.get_by_role('link',name=a['title'],exact=True)).or_(rows.filter(has=p.get_by_role('link',name=b['title'],exact=True)))
  expect(pair).to_have_count(2)
  expect(pair.nth(0).get_by_role('link',name=b['title'],exact=True)).to_be_visible()
  expect(pair.nth(0).locator('.position-number')).to_have_text('0')
  expect(pair.nth(1).get_by_role('link',name=a['title'],exact=True)).to_be_visible()
  expect(pair.nth(1).locator('.position-number')).to_have_text('1')
  target=pair.nth(0).get_by_role('button',name='Bỏ nổi bật',exact=True)
  before_remove=b
  with p.expect_response(matching('PUT',b_path+'/feature')) as removed:target.click()
  assert removed.value.status==200
  b=removed.value.json();assert_rank_change(before_remove,b,None)
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật.')).to_be_visible()
  expect(rows.get_by_role('link',name=b['title'],exact=True)).to_have_count(0)
  expect(rows.get_by_role('link',name=a['title'],exact=True)).to_be_visible()
  select.select_option('available')
  available=rows.filter(has=p.get_by_role('link',name=b['title'],exact=True))
  expect(available).to_have_count(1);expect(available.get_by_role('link',name=b['title'],exact=True)).to_be_visible()
  expect(available.locator('.position-number')).to_have_text('—')
  expect(available.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expected_writes.append(('PUT','/api/v1'+b_path+'/feature',{'revision':before_remove['revision'],'featured_rank':None}))
  public_order(None,a)
  assert writes==expected_writes and not errors,(width,errors)
  # Explicit fixture cleanup of A's rank, not a browser mutation.
  set_rank(a,None)
  print('PASS CNT-CUR-003/CNT-ADM-EDT-003',width,'actual editor draft guard, exact independent rank save with staged time/block and stored schedule preserved, public lead reorder and curation removal; live content unchanged, only explicit draft and rank writes',flush=True)
  ctx.close();anon.close()
 browser.close()
 assert len(native_evidence)==2 and {r['node'] for r in native_evidence}=={'882:8568','882:8589'}
 pathlib.Path('cms-schedule-conflict-native-evidence.json').write_text(json.dumps(native_evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 assert len(cancel_native)==1 and cancel_native[0]['node']=='864:6722'
 pathlib.Path('cms-cancel-schedule-native-evidence.json').write_text(json.dumps(cancel_native,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 assert len(draft_failure_records)==2 and {r['node'] for r in draft_failure_records}=={'882:8452','882:8468'}
 pathlib.Path('cms-draft-failure-native-evidence.json').write_text(json.dumps(draft_failure_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 assert len(draft_pending_records)==2 and {r['node'] for r in draft_pending_records}=={'882:8516','882:8529'}
 pathlib.Path('cms-draft-pending-native-evidence.json').write_text(json.dumps(draft_pending_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
