"""Actual Content Admin inventory, curation and semantic create chooser in disposable local services."""
import os,uuid,datetime,json,hashlib,time,math,struct
from xml.etree import ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
visual_gaps=[]
evidence=os.environ.get('GRIP_CONTENT_EVIDENCE_DIR')
observations=[]

# Native semantic chooser body only. The source panel contains only the
# three generic type actions and curation note, never the surrounding UI.
CHOOSER_SOURCES={
 720:('876:7502','Screen-Content-Admin-Create-content-Type-selection-Desktop-720__876-7502.svg','493cf226bf2b8a64fa3521ec0319c57473751ddf',(720,620),(24,92,672,496)),
 390:('876:7526','Screen-Content-Admin-Create-content-Type-selection-Mobile-390__876-7526.svg','3d1a6fc1c8002bf899bb75cc03ce8cc2163f2d33',(390,760),(16,112,358,624)),
}
CHOICES=[
 ('Bài viết ý tưởng','article','Câu chuyện, ngữ cảnh và sản phẩm liên quan.','Biên tập bài viết ý tưởng'),
 ('Hướng dẫn','guide','Giúp người đọc đưa ra một quyết định cụ thể.','Biên tập hướng dẫn'),
 ('Trang biên tập','landing','Tuyển chọn nội dung đã xuất bản và điểm đến phù hợp.','Biên tập trang biên tập'),
]
chooser_records=[]
def chooser_png(name):
 data=(Path(evidence or '.')/name).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=262144
 return {'file':name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':list(struct.unpack('>II',data[16:24])),'bytes':len(data)}
def chooser_source_capture(browser,width):
 node,name,blob,canvas,coords=CHOOSER_SOURCES[width]
 relative=Path('figma/03-module-content/admin-structured-authoring')/name
 file=Path(__file__).resolve().parents[2]/relative;data=file.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def matches(r):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,11.5)
 assert sum(matches(r) and r.get('fill')=='#F7F3ED' for r in rects)==1
 assert sum(matches(r) and r.get('stroke')=='#D9D0C5' for r in rects)==1
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  pg=ctx.new_page();pg.goto(file.as_uri())
  assert pg.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and pg.evaluate('devicePixelRatio')==1
  crop={'x':x,'y':y,'width':w,'height':h};out=f'cms-type-chooser-{width}-source.png'
  pg.screenshot(path=str(Path(evidence or '.')/out),clip=crop,animations='disabled',omit_background=True)
  png=chooser_png(out);assert png['dimensions']==[w,h]
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':crop,'source_png':png}
 finally:ctx.close()
def chooser_actual_capture(browser,p,width):
 source=chooser_source_capture(browser,width);canvas=source['source_canvas'];original=p.viewport_size
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.url==base+'/#/admin/content/new' and p.evaluate('devicePixelRatio')==1
  chooser=p.locator('.type-chooser');expect(chooser).to_be_visible()
  assert chooser.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['H1','P','DIV','P']
  expect(chooser.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
  expect(chooser.locator(':scope > .muted')).to_have_text('Chọn một kiểu để mở trình biên tập phù hợp.')
  expect(chooser.locator(':scope > .inventory-note')).to_have_text('Nổi bật là curation riêng, không phải loại nội dung.')
  cards=chooser.locator('.type-card');assert cards.count()==3 and chooser.get_by_role('link').count()==3
  allowed=['Chọn loại nội dung','Chọn một kiểu để mở trình biên tập phù hợp.']
  for i,(label,kind,desc,_) in enumerate(CHOICES):
   card=cards.nth(i);expect(card).to_be_visible()
   assert card.get_attribute('href')=='#/admin/content/new?kind='+kind and card.get_attribute('aria-label')=='Chọn '+label
   expect(card.locator('h2')).to_have_text(label);expect(card.locator('p')).to_have_text(desc);expect(card.locator('span')).to_have_text('Chọn')
   expect(card).not_to_be_focused();assert not card.evaluate("e=>e.matches(':focus-visible')")
   allowed.extend([label,desc,'Chọn'])
  allowed.append('Nổi bật là curation riêng, không phải loại nội dung.')
  assert ' '.join(chooser.inner_text().split())==' '.join(allowed)
  assert chooser.locator('img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button').count()==0
  p.mouse.move(0,0);chooser.scroll_into_view_if_needed();p.evaluate('document.fonts.ready')
  box=chooser.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1],(box,clip)
  # Prove the genuine scrolled panel is not covered by a sticky shell or
  # another overlay; only its generic body is within the captured rectangle.
  assert chooser.evaluate("""e=>{const r=e.getBoundingClientRect();return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  metrics=chooser.evaluate("""e=>{const box=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,focusVisible:n.matches(':focus-visible')}};return {panel:box(e),heading:box(e.querySelector('h1')),cards:[...e.querySelectorAll('.type-card')].map(c=>({card:box(c),action:box(c.querySelector('span')),label:box(c.querySelector('h2'))})),note:box(e.querySelector('.inventory-note'))}}""")
  out=f'cms-type-chooser-{width}-actual.png';p.screenshot(path=str(Path(evidence or '.')/out),clip=clip,animations='disabled')
  png=chooser_png(out);assert png['dimensions']==[clip['width'],clip['height']] and chooser.bounding_box()==box
  return {'node':source['node'],'source_evidence':source,'actual_png':png,'viewport':canvas,'dpr':1,'route_template':'/admin/content/new','fixture':'isolated local synthetic staff inventory; actual normal create-type chooser before selecting any type','state':'three generic type choices, neutral controls, no draft saved','actual_panel':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'generic chooser body only, no inventory rows, editor or surrounding shell; actual whole card is semantic link, reference illustrative action and copy may differ; relative component scope, no pixel/frame claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original)
  expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()



# Bounded archived inventory row in the real filtered list. The reference
# dedicated archive summary/actions differ from the current inline row; do
# not synthesize restore controls, a landing type, or absolute frame parity.
ARCHIVE_SOURCES={
 720:('876:7571','State-Content-Admin-Content-inventory-Archived-Desktop-720__876-7571.svg','e3c21940fac39ed399ded654ea17c5d39ab6fd7d',(720,560),(48,196,624,132)),
 390:('876:7611','State-Content-Admin-Content-inventory-Archived-Mobile-390__876-7611.svg','7c4517a6e8f7936a7e9bc2980b01d37b9ab52c73',(390,620),(24,210,342,108)),
}
archive_records=[]
def archive_capture(browser,p,width,archived):
 node,name,blob,canvas,coords=ARCHIVE_SOURCES[width]
 relative=Path('figma/03-module-content/admin-content-inventory-and-curation')/name
 file=Path(__file__).resolve().parents[2]/relative;data=file.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def match(r,coords,fill):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),r.get('fill'))==(*coords,fill)
 if width==720:
  assert sum(match(r,(48.5,196.5,623,131),'#FFFDF9') for r in rects)==1
  assert sum(match(r,(66,276,86,28),'#F1ECE4') for r in rects)==1
 else:
  assert sum(match(r,(16.5,112.5,357,455),'#F7F3ED') for r in rects)==1
  assert sum(match(r,(32,284,86,28),'#F1ECE4') for r in rects)==1
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=ctx.new_page();q.goto(file.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h};out=f'cms-archived-row-{width}-source.png'
  q.screenshot(path=str(Path(evidence or '.')/out),clip=source_crop,animations='disabled',omit_background=True)
  src_png=chooser_png(out);assert src_png['dimensions']==[w,h]
 finally:ctx.close()
 original=p.viewport_size;before_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  p.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert p.url==base+'/#/admin/content' and p.evaluate('devicePixelRatio')==1
  expect(p.get_by_role('combobox',name='Trạng thái',exact=True)).to_have_value('archived')
  expect(p.locator('.inventory-count')).to_have_text('1 nội dung')
  row=p.locator('.inventory-cards li');expect(row).to_have_count(1);expect(row).to_be_visible()
  assert archived['kind']=='article' and archived['status']=='archived'
  assert row.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['DIV','A']
  main=row.locator('.mobile-card-main')
  assert main.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['A','SMALL','DIV','SMALL']
  title=main.get_by_role('link',name=archived['title'],exact=True);expect(title).to_be_visible()
  expect(title).to_have_attribute('href','#/admin/content/'+archived['id'])
  expect(main.locator(':scope > small').first).to_have_text('Bài viết')
  expect(main.locator(':scope > div')).to_have_text('Đã lưu trữ')
  stamp=main.locator('time')
  expect(stamp).to_have_attribute('datetime',archived['updated_at'])
  expected_time=p.evaluate("""value=>new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'})""",archived['updated_at'])
  expect(stamp).to_have_text(expected_time);expect(main.locator(':scope > small').last).to_have_text('Cập nhật: '+expected_time)
  open_link=row.get_by_role('link',name='Mở '+archived['title'],exact=True)
  expect(open_link).to_have_text('Mở');expect(open_link).to_have_attribute('href','#/admin/content/'+archived['id']);expect(open_link).to_be_visible()
  assert row.get_by_role('link').count()==2 and row.locator('img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button').count()==0
  # Strict complete grammar and leaf values; any unexpected/hidden text or
  # descendant prevents capture. No actual identity is printed or exported in metadata.
  exact=row.evaluate("""(e,v)=>{
   const a=[...e.children],m=a[0]?[...a[0].children]:[],badge=m[2]?[...m[2].children]:[],time=m[3]?[...m[3].children]:[];
   const shapes=a.map(n=>n.tagName).join(',')==='DIV,A'&&m.map(n=>n.tagName).join(',')==='A,SMALL,DIV,SMALL'&&badge.map(n=>n.tagName).join(',')==='SPAN'&&time.map(n=>n.tagName).join(',')==='TIME';
   const noRaw=n=>[...n.childNodes].every(c=>c.nodeType!==Node.TEXT_NODE||!c.textContent.trim());
   const norm=s=>s.replace(/\\s+/g,' ').trim();
   const leaves=[m[0],m[1],badge[0],time[0],a[1]],expected=[v.title,'Bài viết','Đã lưu trữ',v.time,'Mở'];
   return {shapes,containers:shapes&&noRaw(e)&&noRaw(a[0])&&noRaw(m[2]),count:leaves.length,leafExact:shapes&&leaves.every((n,i)=>n.childElementCount===0&&norm(n.innerText)===norm(expected[i])&&norm(n.textContent)===norm(expected[i])),timestampPrefix:shapes&&norm(m[3].textContent)===norm('Cập nhật: '+v.time)&&norm(m[3].innerText)===norm('Cập nhật: '+v.time)};
  }""",{'title':archived['title'],'time':expected_time})
  assert exact['shapes'] and exact['containers'] and exact['count']==5 and exact['leafExact'] and exact['timestampPrefix'],exact
  p.mouse.move(0,0);row.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  p.evaluate('document.fonts.ready');box=row.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1],(box,clip)
  assert row.evaluate("""e=>{const r=e.getBoundingClientRect();return [[r.x+8,r.y+8],[r.right-8,r.y+8],[r.x+8,r.bottom-8],[r.right-8,r.bottom-8],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  metrics=row.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,focusVisible:n.matches(':focus-visible')}};return {row:info(e),title:info(e.querySelector('.item-title')),type:info(e.querySelector('.mobile-card-main>small')),badge:info(e.querySelector('.badge')),updated:info(e.querySelector('time')),action:info(e.querySelector('.open-link'))}}""")
  out=f'cms-archived-row-{width}-actual.png';p.screenshot(path=str(Path(evidence or '.')/out),clip=clip,animations='disabled')
  png=chooser_png(out);assert png['dimensions']==[clip['width'],clip['height']] and row.bounding_box()==box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':src_png,'actual_png':png,'viewport':canvas,'dpr':1,'route_template':'/admin/content','fixture':'isolated local synthetic archived article, actual status filter archived sole row','state':'actual archived inventory row summary, visible Mở canonical editor link','actual_row':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'bounded actual archived row only; source dedicated illustrative landing summary and separate restore actions excluded; actual article type/update/Mở and no restore, relative component only, no shell/full-frame claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original);p.evaluate('s=>window.scrollTo(s.x,s.y)',before_scroll)

# Actual initial empty staff inventory. Only the generic panel through its
# note is retained, omitting the artificial minimum-height trailing blank.
EMPTY_SOURCE=('864:4359','State-Content-Admin-Content-inventory-Empty-Desktop-720__864-4359.svg','4285d313b711e51b64c3c1ab133825491980e2ab',(720,560),(0,0,720,448))
def empty_capture(browser,p):
 node,name,blob,canvas,coords=EMPTY_SOURCE
 relative=Path('figma/03-module-content/admin-content-inventory-and-curation')/name
 file=Path(__file__).resolve().parents[2]/relative;data=file.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']=='0 0 720 560'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def match(r,x,y,w,h,radius,fill):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')),r.get('fill'))==(x,y,w,h,radius,fill)
 assert sum(match(r,32,146,656,148,12,'#F2EAE0') for r in rects)==1
 assert sum(match(r,32,344,160,40,8,'#24211D') for r in rects)==1
 ctx=browser.new_context(viewport={'width':720,'height':560},device_scale_factor=1,offline=True)
 try:
  q=ctx.new_page();q.goto(file.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':720,'height':560} and q.evaluate('devicePixelRatio')==1
  x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
  out='cms-empty-inventory-720-source.png'
  q.screenshot(path=str(Path(evidence or '.')/out),clip=source_crop,animations='disabled',omit_background=True)
  src_png=chooser_png(out);assert src_png['dimensions']==[w,h]
 finally:ctx.close()
 assert p.url==base+'/#/admin/content' and p.viewport_size=={'width':720,'height':560} and p.evaluate('devicePixelRatio')==1
 panel=p.locator('.inventory-empty.inventory-initial');expect(panel).to_be_visible()
 assert panel.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['H2','P','DIV','A','SMALL']
 expect(panel.locator('h2')).to_have_text('Chưa có nội dung nào')
 expect(panel.locator(':scope > p')).to_have_text('Bài viết ý tưởng · Hướng dẫn · Trang biên tập')
 expect(panel.locator('.inventory-empty-message strong')).to_have_text('Bắt đầu từ một nhu cầu của khách hàng')
 expect(panel.locator('.inventory-empty-message p')).to_have_text('Sau đó thêm cấu trúc, media và tham chiếu Catalog khi cần.')
 cta=panel.get_by_role('link',name='Tạo nội dung từ kho trống',exact=True)
 expect(cta).to_have_text('Tạo nội dung');expect(cta).to_have_attribute('href','#/admin/content/new')
 expect(cta).to_be_visible();expect(cta).not_to_be_focused()
 note=panel.locator(':scope > small');expect(note).to_have_text('Không tạo nội dung bằng template kỹ thuật.')
 assert panel.get_by_role('link').count()==1 and panel.locator('img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button').count()==0
 allowed=' '.join(['Chưa có nội dung nào','Bài viết ý tưởng · Hướng dẫn · Trang biên tập','Bắt đầu từ một nhu cầu của khách hàng','Sau đó thêm cấu trúc, media và tham chiếu Catalog khi cần.','Tạo nội dung','Không tạo nội dung bằng template kỹ thuật.'])
 assert ' '.join(panel.inner_text().split())==allowed
 p.mouse.move(0,0)
 panel.evaluate("e=>e.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'})")
 panel.evaluate("e=>window.scrollBy({top:e.getBoundingClientRect().top-72,behavior:'instant'})")
 p.evaluate('document.fonts.ready')
 box=panel.bounding_box();nb=note.bounding_box();assert box and nb
 clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(nb['y']+nb['height']+16)-math.floor(box['y'])}
 assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=720 and clip['y']+clip['height']<=560 and clip['y']+clip['height']<=math.ceil(box['y']+box['height']),(box,clip)
 assert panel.evaluate("""(e,c)=>{const r=e.getBoundingClientRect();const bottom=c.y+c.height;return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,bottom-12],[r.right-12,bottom-12],[r.x+r.width/2,r.y+(bottom-r.y)/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""",clip)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 metrics=panel.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,focusVisible:n.matches(':focus-visible')}};return {panel:info(e),heading:info(e.querySelector('h2')),intro:info(e.querySelector(':scope > p')),guidance:info(e.querySelector('.inventory-empty-message')),action:info(e.querySelector('a')),note:info(e.querySelector('small'))}}""")
 out='cms-empty-inventory-720-actual.png';p.screenshot(path=str(Path(evidence or '.')/out),clip=clip,animations='disabled')
 png=chooser_png(out);assert png['dimensions']==[clip['width'],clip['height']] and panel.bounding_box()==box and note.bounding_box()==nb
 return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':src_png,'actual_png':png,'viewport':list(canvas),'dpr':1,'route_template':'/admin/content','fixture':'isolated local staff session with actual empty inventory before fixture creation','state':'initial empty inventory, no filter/search, generic CTA and note','actual_panel':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'generic initial empty panel from top through note plus 16px, trailing minimum-height blank deliberately excluded; no staff shell, inventory data or whole-frame claim','revision':os.environ.get('GITHUB_SHA','local')}
def tab_to(page,locator):
 for _ in range(60):
  if locator.evaluate('e=>document.activeElement===e'):break
  page.keyboard.press('Tab')
 expect(locator).to_be_focused()

source_path='figma/03-module-content/admin-content-inventory-and-curation/State-Content-Admin-Content-inventory-Search-no-result-Mobile-390__864-4368.svg'
source_blob='dac83e9dfff5a92f557c0c9a514aa92d8ac6028a'
if evidence:
 Path(evidence).mkdir(parents=True,exist_ok=True)
 source=(Path(__file__).resolve().parents[2]/source_path).read_bytes()
 assert hashlib.sha1(f'blob {len(source)}\0'.encode()+source).hexdigest()==source_blob
 (Path(evidence)/'inventory-search-no-result-source-864-4368.svg').write_bytes(source)
def search_visual(panel,query,width,phase):
 # Actual relative source component, not full-screen pixel parity. Never
 # hide an absent element or relax a visual assertion to pass.
 geo=panel.evaluate(r"""root=>{
  const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
  const rgb=s=>{const a=s.match(/[\d.]+/g)?.map(Number);return a&&a.length>=3?a:null;};
  const luminance=a=>a.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((sum,x,i)=>sum+x*[.2126,.7152,.0722][i],0);
  function effectiveBackground(e){for(let p=e;p;p=p.parentElement)if(Number(getComputedStyle(p).opacity)!==1)return null;for(let p=e;p;p=p.parentElement){const c=getComputedStyle(p);if(c.backgroundImage!=='none'||Number(c.opacity)!==1)return null;const a=rgb(c.backgroundColor);if(!a)return null;if(a[3]===undefined||a[3]===1)return a;if(a[3]!==0)return null;}return null;}
  function item(e){if(!e)return null;const c=getComputedStyle(e),fg=rgb(c.color),bg=effectiveBackground(e);let contrast=null;if(fg&&bg&&(fg[3]===undefined||fg[3]===1)){const a=luminance(fg),b=luminance(bg);contrast=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);}
   return {text:e.textContent.trim(),rect:rect(e),fg:c.color,bg:c.backgroundColor,effectiveBg:bg,contrast,luminance:bg?luminance(bg):null,overflow:e.scrollWidth>e.clientWidth+1,clientWidth:e.clientWidth,scrollWidth:e.scrollWidth};}
  return {viewport:[innerWidth,innerHeight],dpr:devicePixelRatio,documentWidth:document.documentElement.scrollWidth,panel:item(root),heading:item(root.querySelector('h2')),query:item(root.querySelector('.inventory-search-query')),guidance:item(root.querySelector('.inventory-search-guidance')),clear:item(root.querySelector('button')),note:item(root.querySelector('.inventory-search-note'))};
 }""")
 missing=[k for k in ('heading','query','guidance','clear','note') if geo[k] is None]
 reasons=[]
 if missing:reasons.append('missing source hierarchy '+','.join(missing))
 if geo['query'] and geo['query']['text']!=f'Tìm kiếm: “{query}”':reasons.append('query echo not exact literal')
 if geo['guidance'] and geo['guidance']['text']!='Thử từ khóa khác hoặc xóa bộ lọc.':reasons.append('guidance text mismatch')
 if geo['note'] and geo['note']['text']!='Không tìm kiếm theo ID nội bộ.':reasons.append('source lookup note absent/mismatch')
 if geo['documentWidth']>width or geo['dpr']!=1 or geo['viewport'][0]!=width:reasons.append('responsive overflow or viewport/DPR mismatch')
 for k in ('heading','query','guidance','clear','note'):
  it=geo[k]
  if it and (it['contrast'] is None or it['contrast']<4.5):reasons.append(k+' contrast below 4.5 or not measurable')
  if it and (it['overflow'] or it['rect']['width']<=0 or it['rect']['height']<=0 or it['rect']['x']<geo['panel']['rect']['x']-1 or it['rect']['right']>geo['panel']['rect']['right']+1):reasons.append(k+' clipped or outside source panel')
 if not missing:
  ordered=[geo[k]['rect'] for k in ('heading','query','guidance','clear','note')]
  if any(a['bottom']>b['y']+1 for a,b in zip(ordered,ordered[1:])):reasons.append('source region order/spacing')
  if geo['guidance']['luminance'] is None or geo['panel']['luminance'] is None or geo['guidance']['luminance']>=geo['panel']['luminance'] or geo['guidance']['rect']['width']<geo['panel']['rect']['width']*.75 or geo['guidance']['rect']['height']<geo['clear']['rect']['height']*2:reasons.append('distinct inset guidance missing/too compressed')
 if geo['clear'] and (geo['clear']['rect']['height']<40 or geo['clear']['luminance'] is None or geo['panel']['luminance'] is None or geo['clear']['luminance']>=geo['panel']['luminance']):reasons.append('dark primary clear/touch target')
 if reasons:visual_gaps.append({'width':width,'phase':phase,'reasons':reasons})
 observation={'width':width,'phase':phase,'geometry':geo,'gaps':reasons}
 observations.append(observation)
 print('W16 864:4368 ACTUAL '+json.dumps(observation,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 staff=browser.new_context()
 assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 # Initial inventory is a separate real empty state, not search no-result.
 empty_api=staff.request.get(base+'/api/v1/admin/content');assert empty_api.status==200 and empty_api.json()==[]
 empty_page=staff.new_page();empty_page.set_viewport_size({'width':720,'height':560})
 empty_writes=[];empty_errors=[];catalog_reads=[];price_responses=[]
 PRICE='/api/v1/promotions/catalog-prices';CATALOG='/api/v1/catalog/products'
 QUERY={'page':['1'],'limit':['12'],'sort':['relevant']}
 def observe_empty_request(r):
  u=urlsplit(r.url)
  if r.method=='GET' and u.path==CATALOG:catalog_reads.append(parse_qs(u.query))
  if u.path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):empty_writes.append(r)
 def observe_empty_response(r):
  if r.request.method=='POST' and urlsplit(r.url).path==PRICE:price_responses.append(r)
 empty_page.on('request',observe_empty_request)
 empty_page.on('response',observe_empty_response)
 empty_page.on('pageerror',lambda e:empty_errors.append(str(e)))
 # ContentAdmin.load reads the real Catalog picker and quote projection once
 # on mount. Catalog prices is a POST with a READ ONLY backend transaction,
 # not a business mutation. Bind the sole allowed call to this exact GET DTO.
 with empty_page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==PRICE) as price:
  with empty_page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==CATALOG and parse_qs(urlsplit(r.url).query)==QUERY) as catalog_page:
   empty_page.goto(base+'/#/admin/content')
 assert catalog_page.value.status==200
 dto=catalog_page.value.json();models=dto['items']
 assert dto['page']==1 and dto['has_more'] is False and 0<len(models)<=12 and dto['total']==len(models)
 assert all(isinstance(m['id'],str) and m['id'] and isinstance(m['default_variant_id'],str) and m['default_variant_id'] and type(m['price_vnd']) is int and m['price_vnd']>0 for m in models)
 expected_pairs=[{'product_id':m['id'],'variant_id':m['default_variant_id']} for m in models]
 assert len({(m['id'],m['default_variant_id']) for m in models})==len(models)
 assert price.value.status==200 and price.value.request.post_data_json=={'items':expected_pairs}
 price_lines=price.value.json()['lines']
 assert len(price_lines)==len(models)
 assert all(line['product_id']==m['id'] and line['variant_id']==m['default_variant_id'] and line['quantity']==1 and line['base_unit_vnd']==m['price_vnd'] and type(line['effective_unit_vnd']) is int and 0<=line['effective_unit_vnd']<=m['price_vnd'] for line,m in zip(price_lines,models))
 expect(empty_page.locator('.inventory-initial').get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
 expect(empty_page.locator('.inventory-search-query')).to_have_count(0)
 empty_record=empty_capture(browser,empty_page)
 empty_cta=empty_page.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True)
 tab_to(empty_page,empty_cta);empty_page.keyboard.press('Enter')
 expect(empty_page).to_have_url(base+'/#/admin/content/new')
 expect(empty_page.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
 assert empty_page.locator('.type-card').count()==3
 back=empty_page.get_by_role('link',name='Hủy',exact=True)
 tab_to(empty_page,back);empty_page.keyboard.press('Enter')
 expect(empty_page).to_have_url(base+'/#/admin/content')
 expect(empty_page.locator('.inventory-initial').get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
 expect(empty_page.locator('.inventory-search-query')).to_have_count(0)
 empty_again=staff.request.get(base+'/api/v1/admin/content');assert empty_again.status==200 and empty_again.json()==[]
 def exact_price_request(r):
  return r.method=='POST' and urlsplit(r.url).path==PRICE and r.post_data_json=={'items':expected_pairs}
 exact_count=len(empty_writes)==1 and exact_price_request(empty_writes[0])
 exact_response=len(price_responses)==1 and price_responses[0].status==200 and exact_price_request(price_responses[0].request)
 diagnostics={'nonget_count':len(empty_writes),'exact_readonly_price_request':exact_count,'price_response_count':len(price_responses),'exact_readonly_price_response':exact_response,'catalog_read_count':len(catalog_reads),'exact_catalog_query':catalog_reads==[QUERY],'page_error_count':len(empty_errors)}
 assert exact_count and exact_response and catalog_reads==[QUERY] and not empty_errors,diagnostics
 empty_record['functional']='PASS_SCOPED'
 empty_record['assertions']={'real_staff_inventory_empty_before_and_after':True,'real_keyboard_create_chooser_and_back':True,'no_draft_creation_or_business_write':True,'sole_exact_readonly_catalog_price_projection':True,'no_page_errors':True}
 (Path(evidence or '.')/'cms-empty-inventory-native-evidence.json').write_text(json.dumps([empty_record],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('PASS W32 CMS initial empty inventory 720 actual real staff empty before and after keyboard CTA to chooser and Back, sole exact read-only Catalog prices projection, no draft or business writes',flush=True)
 empty_page.close()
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
 # CNT-CUR-002: the formerly featured second item must lose public
 # eligibility on the genuine unpublish transition, while the first remains.
 removed_live=action(draft('unpublished','landing'),'publish')
 r=staff.request.put(base+'/api/v1/admin/content/'+removed_live['id']+'/feature',data={'revision':removed_live['revision'],'featured_rank':2});assert r.status==200
 removed_featured=r.json()
 public_setup=browser.new_context()
 def setup_public(path,want=200):
  r=public_setup.request.get(base+'/api/v1'+path);assert r.status==want
  return r.json() if want==200 else None
 def setup_staff():
  r=staff.request.get(base+'/api/v1/admin/content');assert r.status==200
  return sorted(r.json(),key=lambda x:x['id'])
 posted_public=setup_public('/content/'+posted['slug']);removed_public=setup_public('/content/'+removed_featured['slug'])
 assert removed_featured['status']=='published' and removed_featured['featured_rank']==2 and removed_featured['revision']==removed_live['revision']+1
 assert posted_public['id']==posted['id'] and posted_public['featured_rank']==1
 assert removed_public['id']==removed_featured['id'] and removed_public['featured_rank']==2
 assert setup_public('/content')==[posted_public,removed_public]
 removed=action(removed_featured,'unpublish')
 assert removed['id']==removed_featured['id'] and removed['status']=='unpublished' and removed['revision']==removed_featured['revision']+1
 assert removed['featured_rank'] is None and removed['live_order_at'] is None
 setup_public('/content/'+removed['slug'],404)
 assert setup_public('/content')==[posted_public] and setup_public('/content/'+posted['slug'])==posted_public
 archived=action(draft('archived','article'),'archive')
 # Valid rank and current revision, wrong lifecycle only: the real backend
 # rejects every nonlive fixture and both canonical lists remain unchanged.
 denied_before=setup_staff();assert len(denied_before)==4
 for item in (drafted,removed,archived):
  assert item['status'] in ('draft','unpublished','archived') and item['featured_rank'] is None
  res=staff.request.put(base+'/api/v1/admin/content/'+item['id']+'/feature',data={'revision':item['revision'],'featured_rank':2})
  assert res.status==422 and res.json()=={'error':'Chỉ xếp thứ tự nội dung đang xuất bản.'}
  assert setup_staff()==denied_before and setup_public('/content')==[posted_public]
  setup_public('/content/'+item['slug'],404)
 assert setup_public('/content/'+posted['slug'])==posted_public
 public_setup.close()
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000},device_scale_factor=1,timezone_id='Asia/Bangkok')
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
  # Native archived row and canonical real Mở→terminal editor→Back.
  # Read-only before the old filter/search/curation assertions; restore the
  # archived filter so every original no-match check runs on the same state.
  def archive_staff_snapshot():
   r=ctx.request.get(base+'/api/v1/admin/content');assert r.status==200
   detail=ctx.request.get(base+'/api/v1/admin/content/'+archived['id']);assert detail.status==200
   return sorted(r.json(),key=lambda x:x['id']),detail.json()
  archive_before=archive_staff_snapshot();assert archive_before[1]==archived
  archive_writes=[]
  def observe_archive(r):
   if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):archive_writes.append(r.method)
  p.on('request',observe_archive)
  archive_native=archive_capture(browser,p,width,archived) if width in ARCHIVE_SOURCES else None
  assert archive_staff_snapshot()==archive_before and not archive_writes
  archived_row=cards.filter(has=p.get_by_role('link',name=archived['title'],exact=True))
  expect(archived_row).to_have_count(1)
  open_archived=archived_row.get_by_role('link',name='Mở '+archived['title'],exact=True)
  expect(open_archived).to_have_attribute('href','#/admin/content/'+archived['id'])
  open_archived.focus();expect(open_archived).to_be_focused();p.keyboard.press('Enter')
  expect(p).to_have_url(base+'/#/admin/content/'+archived['id'])
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(archived['title'])
  expect(p.locator('.editor-toolbar').get_by_text('Đã lưu trữ',exact=True)).to_be_visible()
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_have_count(0)
  back=p.get_by_role('link',name='← Kho nội dung',exact=True)
  expect(back).to_have_attribute('href','#/admin/content');back.focus();expect(back).to_be_focused();p.keyboard.press('Enter')
  expect(p).to_have_url(base+'/#/admin/content');expect(p.get_by_role('heading',name='Nội dung',exact=True)).to_be_visible()
  archive_filter=p.get_by_role('combobox',name='Trạng thái',exact=True)
  if width<=760 and not archive_filter.is_visible():p.locator('.filter-disclosure summary').click()
  archive_filter.select_option('archived');expect(cards).to_have_count(1)
  expect(cards.filter(has_text=archived['title'])).to_be_visible()
  assert archive_staff_snapshot()==archive_before and not archive_writes and not errors
  p.remove_listener('request',observe_archive)
  if archive_native is not None:
   archive_native['functional']='PASS_SCOPED'
   archive_native['assertions']={'actual_archived_filter_one_row':True,'real_keyboard_open_terminal_editor_back':True,'staff_exact_unchanged':True,'no_browser_write_or_error':True}
   archive_records.append(archive_native)
  print('PASS W34 CMS archived row',width,'actual archived filter one row, canonical keyboard Open terminal editor and Back, exact staff unchanged, no writes',flush=True)
  # Filter-only no-match stays distinct from a human-readable query.
  status=p.get_by_role('combobox',name='Trạng thái',exact=True);kind=p.get_by_role('combobox',name='Loại',exact=True)
  search=p.get_by_role('searchbox',name='Tìm theo tiêu đề hoặc slug',exact=True)
  def canonical():
   r=ctx.request.get(base+'/api/v1/admin/content');assert r.status==200
   return sorted(r.json(),key=lambda x:x['id'])
  before=canonical();writes=[]
  # CNT-SEO-003: normal public routes and discovery must exclude every
  # non-live lifecycle state, not only a fabricated unknown slug.
  before_guest=canonical();staff_by_id={row['id']:row for row in before_guest}
  assert len(staff_by_id)==4
  fixture_rows=[staff_by_id[obj['id']] for obj in (posted,drafted,removed,archived)]
  assert [row['status'] for row in fixture_rows]==['published','draft','unpublished','archived']
  assert datetime.datetime.fromisoformat(fixture_rows[1]['publish_at'].replace('Z','+00:00'))>datetime.datetime.now(datetime.timezone.utc)
  for item in fixture_rows:
   check=ctx.request.get(base+'/api/v1/admin/content/'+item['id']);assert check.status==200 and check.json()==item
  public_guest=browser.new_context(viewport={'width':width,'height':1000},device_scale_factor=1)
  g=public_guest.new_page();g.set_default_timeout(10000);guest_errors=[];guest_writes=[]
  g.on('pageerror',lambda exc:guest_errors.append(str(exc)))
  g.on('request',lambda req:guest_writes.append(req.method) if req.method not in ('GET','HEAD','OPTIONS') and urlsplit(req.url).path.startswith('/api/v1/') else None)
  try:
   positive=fixture_rows[0];positive_path='/api/v1/content/'+positive['slug']
   response=public_guest.request.get(base+positive_path);assert response.status==200
   public_positive=response.json();assert public_positive['id']==positive['id'] and all(public_positive[k]==positive[k] for k in ('slug','kind','title','summary','tags','blocks','seo_title','seo_description','featured_rank'))
   for item in fixture_rows[1:]:
    denied=public_guest.request.get(base+'/api/v1/content/'+item['slug']);assert denied.status==404
   def listing(response):
    return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/content'
   def assert_public_list(response):
    assert response.status==200
    rows=response.json();assert isinstance(rows,list)
    assert rows==[public_positive]
    assert len({r['id'] for r in rows})==len(rows) and len({r['slug'] for r in rows})==len(rows)
    assert [r for r in rows if r['id']==positive['id'] or r['slug']==positive['slug']]==[public_positive]
    for item in fixture_rows[1:]:assert not any(r['id']==item['id'] or r['slug']==item['slug'] for r in rows)
   def public_hub():
    expect(g.get_by_role('heading',name='Ý tưởng & cảm hứng',exact=True)).to_be_visible()
    lead=g.locator('.lead-copy');expect(lead.get_by_role('heading',name=positive['title'],exact=True)).to_be_visible()
    expect(lead.get_by_role('link')).to_have_count(1);expect(lead.get_by_role('link')).to_have_attribute('href','#/content/'+positive['slug'])
    region=g.get_by_role('region',name='Danh sách nội dung')
    link=region.get_by_role('link',name=positive['title'],exact=True);expect(link).to_be_visible();expect(link).to_have_attribute('href','#/content/'+positive['slug'])
    for item in fixture_rows[1:]:
     expect(g.get_by_text(item['title'],exact=True)).to_have_count(0)
     expect(g.locator('a[href="#/content/'+item['slug']+'"]')).to_have_count(0)
    return link
   with g.expect_response(listing) as initial_list:g.goto(base+'/#/content')
   assert_public_list(initial_list.value);public_hub()
   for item in fixture_rows[1:]:
    with g.expect_response(listing) as unavailable_list:g.goto(base+'/#/content/'+item['slug'])
    assert_public_list(unavailable_list.value)
    expect(g.get_by_role('heading',name='Nội dung không khả dụng',exact=True)).to_be_visible()
    expect(g.locator('.content-reading')).to_have_count(0)
    expect(g.get_by_text(item['title'],exact=True)).to_have_count(0)
    expect(g.get_by_text(item['blocks'][0]['value'],exact=True)).to_have_count(0)
    back=g.get_by_role('link',name='Trở lại Ý tưởng',exact=True);expect(back).to_have_attribute('href','#/content');expect(back).to_be_visible()
    back.focus();expect(back).to_be_focused()
    with g.expect_response(listing) as return_list:g.keyboard.press('Enter')
    assert_public_list(return_list.value);public_hub()
   positive_link=public_hub();positive_link.focus();expect(positive_link).to_be_focused()
   with g.expect_response(listing) as detail_list:g.keyboard.press('Enter')
   assert_public_list(detail_list.value);expect(g).to_have_url(base+'/#/content/'+positive['slug'])
   expect(g.get_by_role('heading',name=positive['title'],exact=True)).to_be_visible()
   expect(g.get_by_text(positive['blocks'][0]['value'],exact=True)).to_be_visible()
   assert public_guest.request.get(base+positive_path).json()==public_positive
   assert_public_list(public_guest.request.get(base+'/api/v1/content'))
   assert not guest_writes and not guest_errors
   assert canonical()==before_guest
   for item in fixture_rows:
    check=ctx.request.get(base+'/api/v1/admin/content/'+item['id']);assert check.status==200 and check.json()==item
   print('PASS CNT-SEO-003',width,'actual normal guest routes for draft/future, unpublished, archived unavailable and detail404/discovery excluded; real Ideas positive article link/body, exact staff/public state unchanged, no guest writes',flush=True)
  finally:public_guest.close()
  def observe_write(req):
   if req.method not in ('GET','HEAD','OPTIONS') and urlsplit(req.url).path.startswith('/api/v1/'):writes.append((req.method,urlsplit(req.url).path))
  p.on('request',observe_write)
  kind.select_option('guide')
  panel=p.locator('.inventory-empty');expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(search).to_have_value('');expect(panel.locator('.inventory-search-query')).to_have_count(0)
  expect(p.locator('.inventory-count')).to_have_text('0 nội dung')
  panel.get_by_role('button',name='Xóa bộ lọc',exact=True).focus();p.keyboard.press('Enter')
  expect(status).to_have_value('active');expect(kind).to_have_value('');expect(cards).to_have_count(3)
  # Exact reference query against a genuinely existing published record.
  status.select_option('published');expect(cards).to_have_count(1);expect(cards.filter(has_text=posted['title'])).to_be_visible()
  for term in (posted['title'],posted['slug']):
   search.fill(term);expect(cards).to_have_count(1);expect(cards.filter(has_text=posted['title'])).to_be_visible();expect(panel).to_have_count(0)
  if width==390:p.set_viewport_size({'width':390,'height':620})
  exact_query='đèn ngoài trời';search.fill(exact_query)
  expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(p.locator('.inventory-count')).to_have_text('0 nội dung');expect(search).to_have_value(exact_query)
  p.mouse.move(0,0)
  if width==390:
   assert p.viewport_size=={'width':390,'height':620}
  if evidence:
   panel.screenshot(path=str(Path(evidence)/f'inventory-search-no-result-{width}.png'),animations='disabled')
  search_visual(panel,exact_query,width,'exact-query')
  clear=panel.get_by_role('button',name='Xóa bộ lọc',exact=True);expect(clear).to_be_visible();clear.focus();expect(clear).to_be_focused();p.keyboard.press('Enter')
  expect(search).to_have_value('');expect(status).to_have_value('active');expect(cards).to_have_count(3);expect(cards.filter(has_text=posted['title'])).to_be_visible()
  assert canonical()==before and not writes
  # Treat markup-looking search input as literal and wrap a long word.
  long_query='Đèn <em data-qa-search-injection>an toàn</em> '+('x'*240);search.fill(long_query)
  expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(search).to_have_value(long_query);expect(panel.locator('[data-qa-search-injection]')).to_have_count(0);expect(p.locator('.inventory-count')).to_have_text('0 nội dung')
  search_visual(panel,long_query,width,'long-literal')
  clear.focus();p.keyboard.press('Enter');expect(search).to_have_value('');expect(status).to_have_value('active');expect(cards).to_have_count(3)
  search.fill('   ');expect(cards).to_have_count(3);expect(panel).to_have_count(0);search.fill('')
  assert canonical()==before and not writes;p.remove_listener('request',observe_write)
  if width==390:p.set_viewport_size({'width':390,'height':1000})
  print('PASS W16 exact/long search and distinct filter-only reset, canonical inventory unchanged, zero UI writes',width,flush=True)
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
  # Actual filters offer only published rows; no stale curation or rank
  # control may expose the three genuine nonlive items.
  cur_before=canonical();cur_public=ctx.request.get(base+'/api/v1/content');assert cur_public.status==200 and len(cur_public.json())==1 and cur_public.json()[0]['id']==posted['id']
  cur_public_before=cur_public.json();cur_writes=[]
  def observe_cur(r):
   if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):cur_writes.append(r.method)
  p.on('request',observe_cur)
  placement=p.get_by_role('combobox',name='Vị trí',exact=True)
  def only_posted():
   expect(curation.get_by_role('link',name=posted['title'],exact=True)).to_have_count(1)
   expect(curation.get_by_role('link')).to_have_count(1)
   for item in (drafted,removed,archived):
    expect(curation.get_by_role('link',name=item['title'],exact=True)).to_have_count(0)
    expect(p.get_by_role('spinbutton',name='Thứ tự '+item['title'],exact=True)).to_have_count(0)
  expect(placement).to_have_value('featured');only_posted()
  placement.select_option('all');only_posted()
  placement.select_option('available')
  expect(p.get_by_role('heading',name='Chưa có nội dung phù hợp.',exact=True)).to_be_visible()
  expect(p.get_by_role('button',name='Tất cả đã xuất bản',exact=True)).to_be_visible()
  expect(curation).to_have_count(0);expect(p.get_by_role('spinbutton')).to_have_count(0)
  placement.select_option('featured');only_posted()
  cur_after=ctx.request.get(base+'/api/v1/content')
  assert cur_after.status==200 and cur_after.json()==cur_public_before and canonical()==cur_before and not cur_writes and not errors
  p.remove_listener('request',observe_cur)
  print('PASS CNT-CUR-002',width,'real formerly rank2 unpublished and nonlive rank attempts rejected, Admin curation featured/all only published and available empty, guest featured lead only published, exact canonical lists unchanged/no extra writes',flush=True)
  rank=curation.get_by_role('spinbutton',name='Thứ tự '+posted['title'],exact=True)
  rank.fill(str(width//10));curation.get_by_role('button',name='Lưu vị trí',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật')).to_be_visible()
  live=ctx.request.get(base+'/api/v1/content/'+posted['slug']);assert live.status==200 and live.json()['featured_rank']==width//10
  goto_inventory();p.get_by_role('link',name='Tạo nội dung',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
  # Compare the real normal chooser before choosing a type. Preserve the old
  # pointer loop below; also prove genuine keyboard choice for every kind,
  # no draft saved or created and no staff inventory changes.
  chooser_before=canonical();chooser_writes=[]
  def observe_chooser(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/'):chooser_writes.append(request.method)
  p.on('request',observe_chooser)
  native=chooser_actual_capture(browser,p,width) if width in CHOOSER_SOURCES else None
  for label,kind,_,heading in CHOICES:
   link=p.get_by_role('link',name='Chọn '+label,exact=True);expect(link).to_be_visible();link.focus();expect(link).to_be_focused();p.keyboard.press('Enter')
   expect(p).to_have_url(base+'/#/admin/content/new?kind='+kind)
   expect(p.get_by_role('heading',name=heading,exact=True)).to_be_visible()
   expect(p.get_by_role('combobox',name='Loại nội dung',exact=True)).to_have_value(kind)
   expect(p.get_by_role('button',name='Lưu bản nháp',exact=True).first).to_be_visible()
   assert canonical()==chooser_before and not chooser_writes
   p.get_by_role('link',name='Kho nội dung').click();p.get_by_role('link',name='Tạo nội dung',exact=True).click()
   expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
  for label,kind in [('Bài viết ý tưởng','article'),('Hướng dẫn','guide'),('Trang biên tập','landing')]:
   p.get_by_role('link',name='Chọn '+label,exact=True).click()
   expect(p.get_by_role('combobox',name='Loại nội dung',exact=True)).to_have_value(kind)
   p.get_by_role('link',name='Kho nội dung').click();p.get_by_role('link',name='Tạo nội dung',exact=True).click()
  assert canonical()==chooser_before and not chooser_writes
  p.remove_listener('request',observe_chooser)
  if native is not None:
   native['functional']='PASS_SCOPED';native['assertions']={'three_semantic_choices_exact':True,'genuine_keyboard_each_kind_and_back':True,'original_pointer_paths_preserved':True,'staff_inventory_unchanged':True,'no_save_or_other_browser_mutation':True};chooser_records.append(native)
  print('PASS W31 CMS type chooser',width,'three real semantic links, keyboard Enter each correct editor and Back, original pointer route, no draft saved or mutation',flush=True)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  print('PASS',width,'inventory desktop/mobile, lifecycle/schedule truth, filters, published curation rank, type choices',flush=True)
  ctx.close()
 # CNT-PUB-008: one real due-time failure fixture, separate from the existing
 # inventory counts above. Staff setup uses only supported disposable API calls.
 guest=browser.new_context()
 def staff_json(method,path,data=None):
  r=staff.request.fetch(base+'/api/v1'+path,method=method,**({'data':data} if data is not None else {}))
  assert r.status==200,(method,path,r.status);return r.json()
 def guest_json(path):
  r=guest.request.get(base+'/api/v1'+path);assert r.status==200,(path,r.status);return r.json()
 active_category=next(r for r in staff_json('GET','/admin/references') if r['kind']=='category' and r['name']=='Ghế băng')
 assert active_category['active'] and {'key':'bench','label':'Ghế băng'} in guest_json('/content-categories')
 original=action(draft('schedule-original','article'),'publish')
 assert original['status']=='published' and not original['has_draft_changes']
 target='/admin/content/'+original['id'];public_path='/content/'+original['slug']
 old_public=guest_json(public_path)
 def discovery_row():
  rows=[r for r in guest_json('/content') if r['id']==original['id']]
  assert len(rows)==1
  return rows[0]
 old_discovery=discovery_row()
 assert old_public['title']==original['title'] and old_public['blocks']==original['blocks']
 working={k:original[k] for k in ('slug','title','summary','kind','tags','blocks','seo_title','seo_description')}
 working.update(title='Synthetic failed scheduled replacement '+key,summary='Synthetic replacement must remain private after scheduling fails',
  blocks=[{'kind':'heading','value':'Replacement heading'},{'kind':'category','value':'bench'}])
 edited=staff_json('PUT',target,{**working,'revision':original['revision']})
 assert edited['status']=='published' and edited['has_draft_changes'] and edited['title']==working['title'] and edited['blocks']==working['blocks']
 assert guest_json(public_path)==old_public and discovery_row()==old_discovery
 due=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=8)
 queued=staff_json('PUT',target+'/schedule',{'revision':edited['revision'],'publish_at':due.isoformat(),'unpublish_at':None,'schedule_timezone':'Asia/Bangkok'})
 assert queued['status']=='published' and queued['has_draft_changes'] and queued['publish_at'] and not queued['schedule_error']
 error='Danh mục tham chiếu không còn khả dụng.'
 try:
  retired=staff_json('PUT','/admin/references/'+active_category['id'],{**active_category,'active':False})
  assert not retired['active'] and datetime.datetime.now(datetime.timezone.utc)<due,'test must invalidate an active reference before due time'
  assert {'key':'bench','label':'Ghế băng'} not in guest_json('/content-categories')
  deadline=time.monotonic()+20
  failed=staff_json('GET',target)
  while not failed['schedule_error'] and time.monotonic()<deadline:
   time.sleep(.25)
   failed=staff_json('GET',target)
  assert datetime.datetime.now(datetime.timezone.utc)>=due and failed['schedule_error']==error and failed['revision']==queued['revision']+1
  assert failed['status']=='published' and failed['has_draft_changes'] and failed['title']==working['title'] and failed['blocks']==working['blocks']
  assert failed['publish_at'] is None and failed['unpublish_at'] is None and failed['schedule_timezone'] is None
  assert failed['live_order_at']==original['live_order_at'] and failed['featured_rank']==original['featured_rank']
  assert guest_json(public_path)==old_public and discovery_row()==old_discovery
 finally:
  # Restore only this disposable fixture category even if a test assertion fails.
  current=next(r for r in staff_json('GET','/admin/references') if r['id']==active_category['id'])
  if not current['active']:
   restored=staff_json('PUT','/admin/references/'+current['id'],{**current,'active':True});assert restored['active']
 assert {'key':'bench','label':'Ghế băng'} in guest_json('/content-categories')
 assert staff_json('GET',target)==failed and guest_json(public_path)==old_public and discovery_row()==old_discovery
 inventory_before=sorted(staff_json('GET','/admin/content'),key=lambda r:r['id'])
 assert [r for r in inventory_before if r['id']==failed['id']]==[failed]
 # Verify the actual failed schedule state through fresh Admin browser sessions;
 # observer starts after session creation, not during the explicit fixture mutations.
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000},device_scale_factor=1,timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(10000);errors=[];writes=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  def observe_failed_state(req):
   path=urlsplit(req.url).path
   # Catalog promotion projection is a read-only POST, not a mutation.
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path=='/api/v1/promotions/catalog-prices'):
    writes.append((req.method,path))
  p.on('request',observe_failed_state)
  p.goto(base+'/#/admin/content')
  expect(p.get_by_role('heading',name='Nội dung',exact=True)).to_be_visible()
  if width<=760:
   expect(p.locator('.inventory-cards')).to_be_visible()
   expect(p.locator('.desktop-table')).not_to_be_visible()
   cards=p.locator('.inventory-cards li')
   p.locator('.filter-disclosure summary').click()
  else:
   expect(p.locator('.desktop-table')).to_be_visible()
   expect(p.locator('.inventory-cards')).not_to_be_visible()
   cards=p.locator('.desktop-table tbody tr')
  expect(p.get_by_role('combobox',name='Trạng thái',exact=True)).to_have_value('active')
  schedule=p.get_by_role('combobox',name='Trạng thái lịch',exact=True)
  expect(schedule).to_have_value('')
  schedule.select_option('failed')
  expect(p.locator('.inventory-count')).to_have_text('1 nội dung')
  expect(cards).to_have_count(1)
  row=cards.filter(has=p.get_by_role('link',name=working['title'],exact=True))
  expect(row).to_have_count(1)
  expect(row.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expect(row.get_by_text('Có bản nháp mới',exact=True)).to_be_visible()
  expect(row.locator('.schedule-failed')).to_have_text('Lỗi lịch · Mở để kiểm tra')
  expect(row.locator('.schedule-failed')).to_be_visible()
  schedule.select_option('pending')
  expect(cards).to_have_count(1)
  expect(cards.filter(has=p.get_by_role('link',name=drafted['title'],exact=True))).to_be_visible()
  expect(row).to_have_count(0)
  schedule.select_option('none')
  expect(cards).to_have_count(2)
  expect(cards.filter(has=p.get_by_role('link',name=posted['title'],exact=True))).to_be_visible()
  expect(cards.filter(has=p.get_by_role('link',name=removed['title'],exact=True))).to_be_visible()
  expect(row).to_have_count(0)
  schedule.select_option('failed');expect(row).to_be_visible()
  row.get_by_role('link',name='Mở '+working['title'],exact=True).click()
  expect(p).to_have_url(base+'/#/admin/content/'+failed['id'])
  publication=p.locator('.publication-card')
  expect(publication.get_by_role('alert').filter(has_text=error)).to_have_text(error)
  expect(publication.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expect(publication.get_by_text('Bản đã lưu có thay đổi chưa xuất bản.',exact=True)).to_be_visible()
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  expect(p.locator('.version-card').first).to_contain_text(original['title'])
  expect(p.locator('.version-card').first).to_contain_text(original['summary'])
  expect(p.locator('.version-card').nth(1)).to_contain_text(working['title'])
  expect(p.locator('.version-card').nth(1)).to_contain_text(working['summary'])
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(working['title'])
  expect(publication.locator('.schedule-state')).to_have_count(0)
  if not publication.locator('#publication-schedule').evaluate('el=>el.open'):publication.locator('#schedule-summary').click()
  expect(publication.locator('#schedule-publish-time')).to_be_visible()
  expect(publication.locator('#schedule-publish-time')).to_have_value('')
  expect(publication.locator('#schedule-unpublish-time')).to_have_value('')
  expect(publication.get_by_role('button',name='Lưu lịch',exact=True)).to_be_disabled()
  expect(publication.get_by_role('alert').filter(has_text=error)).to_be_visible()
  assert staff_json('GET',target)==failed and sorted(staff_json('GET','/admin/content'),key=lambda r:r['id'])==inventory_before
  assert guest_json(public_path)==old_public and discovery_row()==old_discovery
  assert not writes and not errors,(writes,errors)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS CNT-PUB-008',width,'real due-time invalid-reference failure retained, exact failed/pending/none inventory filters and editor actionable alert, prior live and saved draft distinguished, no retry or browser mutations',flush=True)
  ctx.close()
 guest.close()
 assert len(archive_records)==2 and {r['node'] for r in archive_records}=={'876:7571','876:7611'}
 (Path(evidence or '.')/'cms-archived-row-native-evidence.json').write_text(json.dumps(archive_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 browser.close()
if evidence:
 (Path(evidence)/'inventory-search-no-result-evidence.json').write_text(json.dumps({'source_node':'864:4368','source_path':source_path,'source_blob':source_blob,'source_viewport':[390,620],'route':'#/admin/content','fixture':'synthetic published/draft/unpublished/archived inventory; fixed no-match query đèn ngoài trời; fresh local services','comparison_scope':'inventory-search-empty component, not whole-page parity','actual_images':{str(width):f'inventory-search-no-result-{width}.png' for width in (390,720,1440)},'observations':observations},ensure_ascii=False,indent=2),encoding='utf-8')
assert not visual_gaps, 'W16 source-relative search-no-result gaps: '+json.dumps(visual_gaps,ensure_ascii=False)
print('PASS W16 864:4368 relative query hierarchy, dark clear, contrast, safe long literal and responsive controls',flush=True)

assert len(chooser_records)==2 and {row['node'] for row in chooser_records}=={'876:7502','876:7526'}
(Path(evidence or '.')/'cms-type-chooser-native-evidence.json').write_text(json.dumps(chooser_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
