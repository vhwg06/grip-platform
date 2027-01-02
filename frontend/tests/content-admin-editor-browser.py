"""Real isolated Content authoring; no real data/action/outbound contact."""
import os,uuid,hashlib,json,math,struct
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit,quote,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
evidence=os.environ.get('GRIP_CONTENT_ADMIN_EVIDENCE_DIR')
if evidence:Path(evidence).mkdir(parents=True,exist_ok=True)

# Two real publication lifecycle states; only their bounded version status
# panel is exported, never the surrounding editor, private fields or shell.

# Healthy public article commerce guidance only: two generic leaves, not the
# sample product cards or the customer Save/Cart interaction below.
GUIDANCE_SOURCES={
 1440:('864:3949','State-Content-Idea-Article-With-product-references-Desktop-1440__864-3949.svg','eddd83ff75d856060f73288f528385d7a6e16f12',(1440,1314),(64,500,700,80)),
 390:('864:3986','State-Content-Idea-Article-With-product-references-Mobile-390__864-3986.svg','e6269fab36e8e8c2d5723ef1e075bb737bdad5a8',(390,1764),(24,574,342,76)),
}
guidance_records=[]
def guidance_capture(browser,page,width):
 node,name,blob,canvas,coords=GUIDANCE_SOURCES[width]
 relative=Path('figma/03-module-content/public-reading-and-shopping-guidance')/name
 source_path=Path(__file__).resolve().parents[2]/relative;data=source_path.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source_path.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  out=f'cms-article-commerce-guidance-{width}-source.png';q.screenshot(path=out,clip=source_crop,animations='disabled',omit_background=True)
  sp=version_png(out);assert sp['dimensions']==[w,h]
 finally:source_ctx.close()
 original=page.viewport_size;initial_scroll=page.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  page.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert page.evaluate('devicePixelRatio')==1 and '/#/content/' in page.url
  section=page.locator('.commerce-section').nth(0)
  heading=section.locator(':scope > h2');note=section.locator(':scope > p.commerce-note')
  expect(heading).to_be_visible();expect(heading).to_have_text('Sản phẩm trong câu chuyện')
  expect(note).to_be_visible();expect(note).to_have_text('Giá và tình trạng hiện tại từ Catalog; ưu đãi hiển thị khi khả dụng.')
  expect(section.locator('.catalog-card')).to_have_count(1)
  assert section.evaluate("""e=>{const children=[...e.children],norm=s=>s.replace(/\\s+/g,' ').trim();
   return children.map(n=>n.tagName).join(',')==='H2,P,DIV'&&children[2].classList.contains('commerce-layout')&&
   [...e.childNodes].every(n=>n.nodeType!==Node.TEXT_NODE||!n.textContent.trim())&&
   children.slice(0,2).every((n,i)=>n.childElementCount===0&&norm(n.innerText)===['Sản phẩm trong câu chuyện','Giá và tình trạng hiện tại từ Catalog; ưu đãi hiển thị khi khả dụng.'][i]&&norm(n.textContent)===norm(n.innerText))}""")
  page.mouse.move(0,0);heading.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  page.evaluate('document.fonts.ready')
  hb=heading.bounding_box();nb=note.bounding_box();sb=section.bounding_box();card=section.locator('.ref-card').bounding_box();assert hb and nb and sb and card
  left=math.floor(sb['x']);top=math.floor(hb['y']);right=math.ceil(sb['x']+min(w,sb['width']));bottom=math.ceil(nb['y']+nb['height']+16)
  clip={'x':left,'y':top,'width':right-left,'height':bottom-top}
  assert left>=0 and top>=0 and right<=canvas[0] and bottom<=canvas[1] and bottom<=card['y'],(clip,card)
  # Ensure the full rendered text ranges fit, not merely their full-width
  # parent boxes; no media, neighboring product or clipped helper enters crop.
  assert section.evaluate("""(e,clip)=>{const r=clip.x+clip.width,b=clip.y+clip.height;
   const exact=[...e.children].slice(0,2).every(n=>{const range=document.createRange();range.selectNodeContents(n);
     return [...range.getClientRects()].every(t=>t.x>=clip.x&&t.y>=clip.y&&t.right<=r&&t.bottom<=b)});
   return exact&&[[clip.x+2,clip.y+2],[r-2,clip.y+2],[clip.x+2,b-2],[r-2,b-2],[(clip.x+r)/2,(clip.y+b)/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)));
  }""",clip)
  metrics=section.evaluate("""e=>{const measure=n=>{const b=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:b.x,y:b.y,width:b.width,height:b.height},font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,fg:s.color}};return {heading:measure(e.children[0]),note:measure(e.children[1])}}""")
  out=f'cms-article-commerce-guidance-{width}-actual.png';page.screenshot(path=out,clip=clip,animations='disabled');ap=version_png(out)
  assert ap['dimensions']==[clip['width'],clip['height']]
  assert heading.bounding_box()==hb and note.bounding_box()==nb and section.locator('.ref-card').bounding_box()==card
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':sp,'actual_png':ap,'viewport':list(canvas),'dpr':1,'route_template':'/content/<synthetic-article>','fixture':'anonymous actual healthy published article referencing own available single SKU','state':'healthy article canonical commerce heading and current Catalog guidance','actual_pixel_clip':clip,'scroll':page.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'generic complete heading and explanatory note only, crop before first product card, no product card/action/customer/outer frame; source wording and actual note wrap may differ','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  page.set_viewport_size(original);page.evaluate('s=>window.scrollTo(s.x,s.y)',initial_scroll)


# W42: only the generic privacy notice of a genuinely saved private draft.
# Source panel crops exclude the separate Back/Publish and all private body.
PRIVATE_PREVIEW_SOURCES={
 1440:('864:6713','Screen-Content-Admin-Preview-Draft-Desktop-1440__864-6713.svg','51b4b68ec13c64a739f3275bcb92a9e284b06c8a',(1440,1500),(40,108,560,54)),
 390:('864:6714','Screen-Content-Admin-Preview-Draft-Mobile-390__864-6714.svg','092471bb6da0daaeab00321f74ff07752d46a84a',(390,1800),(32,128,326,54)),
}
private_preview_records=[]
def private_preview_capture(browser,page,width,preview_route):
 node,name,blob,canvas,coords=PRIVATE_PREVIEW_SOURCES[width]
 relative=Path('figma/03-module-content/admin-preview-and-publication-lifecycle')/name
 source_path=Path(__file__).resolve().parents[2]/relative;data=source_path.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source_path.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  out=f'cms-private-preview-notice-{width}-source.png';q.screenshot(path=out,clip=source_crop,animations='disabled',omit_background=True)
  sp=version_png(out);assert sp['dimensions']==[w,h]
 finally:source_ctx.close()
 original=page.viewport_size;initial_scroll=page.evaluate('()=>({x:scrollX,y:scrollY})')
 capture_writes=[]
 def observe_capture(r):
  if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):capture_writes.append(r.method)
 page.on('request',observe_capture)
 try:
  page.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert page.evaluate('devicePixelRatio')==1 and page.url==base+'/#'+preview_route
  notice=page.locator('.content-reading > p.mode')
  expect(notice).to_have_count(1);expect(notice).to_be_visible()
  copy='Bản xem trước riêng tư · Chưa thay đổi trang công khai'
  expect(notice).to_have_text(copy)
  assert notice.evaluate("""(e,copy)=>e.tagName==='P'&&e.parentElement.tagName==='ARTICLE'&&e.parentElement.classList.contains('content-reading')&&
   e.parentElement.firstElementChild===e&&e.childElementCount===0&&e.childNodes.length===1&&e.firstChild.nodeType===Node.TEXT_NODE&&
   e.innerText.trim()===copy&&e.textContent.trim()===copy""",copy)
  expect(page.get_by_role('link',name='Quay lại bản nháp')).to_be_visible()
  page.mouse.move(0,0);notice.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  page.evaluate('document.fonts.ready')
  box=notice.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1]
  # Text range and actual valid rounded-box interiors must all hit the exact
  # leaf; mathematical transparent corners may hit only its exact neutral article.
  assert notice.evaluate("""(e,clip)=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e),parent=e.parentElement;
   const x=r.x,y=r.y,R=r.right,B=r.bottom,mx=(x+R)/2,my=(y+B)/2,rad=12;
   const overlap=n=>{const b=n.getBoundingClientRect();return b.width>0&&b.height>0&&b.x<clip.x+clip.width&&b.right>clip.x&&b.y<clip.y+clip.height&&b.bottom>clip.y};
   const range=document.createRange();range.selectNodeContents(e);const texts=[...range.getClientRects()];
   const textOK=texts.length>0&&texts.every(t=>t.x>=clip.x&&t.y>=clip.y&&t.right<=clip.x+clip.width&&t.bottom<=clip.y+clip.height&&document.elementFromPoint(t.x+t.width/2,t.y+t.height/2)===e);
   const inner=[[mx,my],[mx,y+2],[mx,B-2],[x+2,my],[R-2,my],[x+rad+1,y+2],[R-rad-1,B-2],[x+2,y+rad+1],[R-2,B-rad-1]];
   const corners=[[x+2,y+2],[R-2,y+2],[x+2,B-2],[R-2,B-2]];
   return [s.borderTopLeftRadius,s.borderTopRightRadius,s.borderBottomLeftRadius,s.borderBottomRightRadius].every(v=>v==='12px')&&r.width>2*rad+4&&r.height>2*rad+4&&textOK&&
    inner.every(([a,b])=>document.elementFromPoint(a,b)===e)&&corners.every(([a,b])=>[e,parent].includes(document.elementFromPoint(a,b)))&&
    [...parent.children].filter(n=>n!==e).every(n=>!overlap(n))&&
    [...document.querySelectorAll('a,button,input,textarea,select,img,video,iframe,svg')].every(n=>!overlap(n));
  }""",clip)
  metrics=notice.evaluate("""e=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,padding:s.padding}}""")
  out=f'cms-private-preview-notice-{width}-actual.png';page.screenshot(path=out,clip=clip,animations='disabled');ap=version_png(out)
  assert ap['dimensions']==[clip['width'],clip['height']] and notice.bounding_box()==box and capture_writes==[]
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':sp,'actual_png':ap,'viewport':list(canvas),'dpr':1,'route_template':'/admin/content/<synthetic-id>/preview','fixture':'authenticated staff genuine saved dirty draft of independently published synthetic article','state':'actual private draft preview generic privacy notice, old live unchanged','actual_css_box':box,'actual_pixel_clip':clip,'scroll':page.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'complete generic privacy notice only, no draft title/body/media, separate Back/Publish/identity or full frame; source heading and separate short note vs actual one combined text leaf','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  page.set_viewport_size(original);page.evaluate('s=>window.scrollTo(s.x,s.y)',initial_scroll)
  page.remove_listener('request',observe_capture)
  assert capture_writes==[]

VERSION_SOURCES={
 'synced':('864:7077','State-Content-Admin-Published-No-changes-Desktop-720__864-7077.svg','32d2532411c4fad351a108b9a8d217aa036cc812',(24,92,672,258),(48.5,196.5,623,153)),
 'dirty':('864:6124','State-Content-Admin-Published-+-draft-changes-Desktop-720__864-6124.svg','91492de4556db9f3ab84cf332c9242d728bc1acc',(24,92,672,354),(48.5,196.5,299,249)),
}
# Same real typed-reference withdrawal state, not a category substitute or
# a fabricated product failure. Export only the generic warning leaf.
DEGRADED_SOURCES={
 1440:('864:4012','State-Content-Idea-Article-Product-reference-degraded-Desktop-1440__864-4012.svg','19100646922914c5cf2338619efc47adc1a83b63',(1440,964),(700,442,580,96)),
 390:('864:4032','State-Content-Idea-Article-Product-reference-degraded-Mobile-390__864-4032.svg','2cae4ec50b73f984590707215eb66ba3bba8258c',(390,1144),(24,576,342,90)),
}
degraded_records=[]
def degraded_capture(browser,page,width):
 node,name,blob,canvas,coords=DEGRADED_SOURCES[width]
 relative=Path('figma/03-module-content/public-reading-and-shopping-guidance')/name
 source_path=Path(__file__).resolve().parents[2]/relative
 data=source_path.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
 source_ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  q=source_ctx.new_page();q.goto(source_path.as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and q.evaluate('devicePixelRatio')==1
  out=f'cms-degraded-product-{width}-source.png';q.screenshot(path=out,clip=source_crop,animations='disabled',omit_background=True)
  sp=version_png(out);assert sp['dimensions']==[w,h]
 finally:source_ctx.close()
 original=page.viewport_size;initial_scroll=page.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  page.set_viewport_size({'width':canvas[0],'height':canvas[1]})
  assert page.evaluate('devicePixelRatio')==1 and '/#/content/' in page.url
  single=page.locator('.commerce-section').nth(0)
  warning=single.locator('.degraded')
  expect(warning).to_be_visible()
  primary='Gợi ý sản phẩm hiện không khả dụng.'
  if width==1440:
   # The actual archive fixture has a genuine later narrative paragraph.
   # Validate both known leaves, no hidden/unexpected content, same generic box.
   expect(warning.locator(':scope > .article-product-unavailable-title')).to_have_text(primary)
   expect(warning.locator(':scope > .article-product-unavailable-note')).to_have_text('Nội dung chính vẫn tiếp tục bên dưới.')
   expect(warning.locator(':scope > .article-product-unavailable-note')).to_be_visible()
   assert warning.evaluate("""e=>{const leaves=[...e.children],expected=['Gợi ý sản phẩm hiện không khả dụng.','Nội dung chính vẫn tiếp tục bên dưới.'];
    return e.tagName==='DIV'&&e.classList.contains('article-product-unavailable')&&e.classList.contains('continues')&&!e.hasAttribute('role')&&
    leaves.length===2&&leaves.every((n,i)=>n.tagName==='P'&&n.childElementCount===0&&n.innerText.trim()===expected[i]&&n.textContent.trim()===expected[i])&&
    [...e.childNodes].every(n=>n.nodeType!==Node.TEXT_NODE||!n.textContent.trim())}""")
  else:
   # Preserve the original mobile grammar and exact primary text.
   expect(warning).to_have_text(primary)
   assert warning.evaluate("""e=>e.tagName==='P'&&e.childElementCount===0&&!e.hasAttribute('role')&&e.innerText.trim()==='Gợi ý sản phẩm hiện không khả dụng.'&&e.textContent.trim()==='Gợi ý sản phẩm hiện không khả dụng.'""")
  expect(single.locator('.catalog-card, button, a')).to_have_count(0)
  page.mouse.move(0,0);warning.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  page.evaluate('document.fonts.ready')
  box=warning.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=canvas[0] and clip['y']+clip['height']<=canvas[1],(box,clip)
  if width==1440:
   assert box['width']==580 and box['height']==96,(box,clip)
   assert warning.evaluate("""e=>{const r=e.getBoundingClientRect(),parent=e.parentElement.getBoundingClientRect(),css=getComputedStyle(e);return r.x===parent.x&&css.backgroundColor==='rgb(241, 236, 228)'&&css.borderRadius==='10px'&&[[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""")
  else:
   assert warning.evaluate("""e=>{const r=e.getBoundingClientRect();return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e===document.elementFromPoint(x,y))}""")
  m=warning.evaluate("""e=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight,padding:s.padding}}""")
  out=f'cms-degraded-product-{width}-actual.png';page.screenshot(path=out,clip=clip,animations='disabled');ap=version_png(out)
  assert ap['dimensions']==[clip['width'],clip['height']]
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':sp,'actual_png':ap,'viewport':list(canvas),'dpr':1,'route_template':'/content/<synthetic-article>','fixture':'isolated published synthetic article referencing own genuinely terminal archived Catalog product','state':'actual public unavailable single product reference, body and separate eligible mixed control retained','actual_css_box':box,'actual_pixel_clip':clip,'scroll':page.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':m,'scope':'generic warning card only; desktop true later narrative reassurance and bounded start-aligned component, mobile original primary leaf; source paired right-column composition differs; no hero/product cards/item/related or surrounding frame','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  page.set_viewport_size(original);page.evaluate('s=>window.scrollTo(s.x,s.y)',initial_scroll)


version_records=[]
def version_png(file):
 data=Path(file).read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=262144
 return {'file':file,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':list(struct.unpack('>II',data[16:24])),'bytes':len(data)}
def version_capture(browser,p,state,old_title,new_title,summary):
 node,name,blob,coords,card_rect=VERSION_SOURCES[state];canvas=(720,700)
 relative=Path('figma/03-module-content/admin-structured-authoring')/name
 data=(Path(__file__).resolve().parents[2]/relative).read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data)
 assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']=='0 0 720 700'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 def match(r,coords,fill):
  return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),r.get('fill'))==(*coords,fill)
 assert sum(match(r,(24.5,92.5,671,573),'#F7F3ED') for r in rects)==1
 assert sum(match(r,card_rect,'#FFFDF9') for r in rects)==1
 if state=='dirty':assert sum(match(r,(372.5,196.5,299,249),'#FFFDF9') for r in rects)==1
 src=browser.new_context(viewport={'width':720,'height':700},device_scale_factor=1,offline=True)
 try:
  q=src.new_page();q.goto((Path(__file__).resolve().parents[2]/relative).as_uri())
  assert q.locator('svg').first.bounding_box()=={'x':0,'y':0,'width':720,'height':700} and q.evaluate('devicePixelRatio')==1
  x,y,w,h=coords;source_crop={'x':x,'y':y,'width':w,'height':h}
  out=f'cms-version-{state}-720-source.png';q.screenshot(path=out,clip=source_crop,animations='disabled',omit_background=True)
  sp=version_png(out);assert sp['dimensions']==[w,h]
 finally:src.close()
 original=p.viewport_size;before_scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 nonget=[]
 def observe_capture(r):
  if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):nonget.append(r.method)
 p.on('request',observe_capture)
 try:
  p.set_viewport_size({'width':720,'height':700})
  assert p.evaluate('devicePixelRatio')==1 and p.url.startswith(base+'/#/admin/content/')
  panel=p.locator('.version-state');expect(panel).to_be_visible()
  heading='Đã xuất bản · Không có thay đổi' if state=='synced' else 'Bản nháp sau khi xuất bản'
  intro='Bản đã lưu đang đồng bộ với bản công khai. Chỉnh sửa và lưu bản nháp không tự xuất bản thay đổi.' if state=='synced' else 'Bản đang live giữ nguyên cho đến khi xuất bản thay đổi.'
  expect(panel.locator('h2')).to_have_text(heading);expect(panel.locator(':scope > p')).to_have_text(intro)
  expect(panel.locator('h2')).to_be_visible();expect(panel.locator(':scope > p')).to_be_visible()
  assert panel.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,button,time').count()==0
  if state=='dirty':
   cards=panel.locator('.version-card');assert cards.count()==2
   card_texts=[['Đang live',old_title,summary,'Bản đang công khai trên cửa hàng.'],['Bản nháp đã lưu',new_title,summary,'Chưa hiển thị công khai.']]
   for i,values in enumerate(card_texts):
    card=cards.nth(i);expect(card).to_be_visible()
    assert card.evaluate('e=>Array.from(e.children,c=>c.tagName)')==['SPAN','H3','P','SMALL']
    for j,value in enumerate(values):
     leaf=card.locator(':scope > *').nth(j);expect(leaf).to_have_text(value);expect(leaf).to_be_visible()
   expected=[heading,intro,*card_texts[0],*card_texts[1]]
  else:
   expect(panel.locator('.version-card')).to_have_count(0)
   expected=[heading,intro]
  # Full ordered leaf grammar, no unknown/hidden descendant or text. Avoid
  # layout-dependent concatenation of inline children and omit raw values.
  exact=panel.evaluate("""(e,arg)=>{
   const top=[...e.children],dirty=arg.dirty,expected=arg.expected;
   const topOK=top.map(n=>n.tagName).join(',')===(dirty?'H2,P,DIV':'H2,P');
   const grid=dirty&&top[2]?[...top[2].children]:[];
   const cardsOK=!dirty||(grid.length===2&&grid.every(n=>n.tagName==='DIV'&&n.classList.contains('version-card')&&[...n.children].map(c=>c.tagName).join(',')==='SPAN,H3,P,SMALL'));
   const noRaw=n=>[...n.childNodes].every(c=>c.nodeType!==Node.TEXT_NODE||!c.textContent.trim());
   const containersOK=topOK&&cardsOK&&noRaw(e)&&(!dirty||(noRaw(top[2])&&grid.every(noRaw)));
   const leaves=top.slice(0,2).concat(grid.flatMap(n=>[...n.children]));
   const norm=s=>s.replace(/\\s+/g,' ').trim();
   return {topOK,cardsOK,containersOK,leafCount:leaves.length,leafExact:leaves.map((n,i)=>n.childElementCount===0&&norm(n.innerText)===expected[i]&&norm(n.textContent)===expected[i])};
  }""",{'dirty':state=='dirty','expected':expected})
  assert exact['topOK'] and exact['cardsOK'] and exact['containersOK'] and exact['leafCount']==len(expected) and exact['leafExact']==[True]*len(expected),exact
  p.mouse.move(0,0);panel.evaluate("e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
  p.evaluate('document.fonts.ready');box=panel.bounding_box();assert box
  clip={'x':math.floor(box['x']),'y':math.floor(box['y']),'width':math.ceil(box['x']+box['width'])-math.floor(box['x']),'height':math.ceil(box['y']+box['height'])-math.floor(box['y'])}
  assert clip['x']>=0 and clip['y']>=0 and clip['x']+clip['width']<=720 and clip['y']+clip['height']<=700,(box,clip)
  assert panel.evaluate("""e=>{const r=e.getBoundingClientRect();return [[r.x+12,r.y+12],[r.right-12,r.y+12],[r.x+12,r.bottom-12],[r.right-12,r.bottom-12],[r.x+r.width/2,r.y+r.height/2]].every(([x,y])=>e.contains(document.elementFromPoint(x,y)))}""")
  metrics=panel.evaluate("""e=>{const info=n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,weight:s.fontWeight,line:s.lineHeight}};return {panel:info(e),heading:info(e.querySelector('h2')),intro:info(e.querySelector(':scope > p')),cards:[...e.querySelectorAll('.version-card')].map(n=>({card:info(n),badge:info(n.querySelector('span')),title:info(n.querySelector('h3')),note:info(n.querySelector('small'))}))}}""")
  out=f'cms-version-{state}-720-actual.png';p.screenshot(path=out,clip=clip,animations='disabled')
  png=version_png(out);assert png['dimensions']==[clip['width'],clip['height']] and panel.bounding_box()==box
  return {'node':node,'source_file':str(relative),'source_blob':blob,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':list(canvas),'source_crop':source_crop,'source_png':sp,'actual_png':png,'viewport':list(canvas),'dpr':1,'route_template':'/admin/content/:id','fixture':'isolated local synthetic editor guide, actual published original and explicit title-only draft save','state':'actual published saved dirty draft, prior live unchanged' if state=='dirty' else 'actual published/no saved changes','actual_panel':box,'actual_pixel_clip':clip,'scroll':p.evaluate('()=>({x:scrollX,y:scrollY})'),'metrics':metrics,'scope':'bounded version state only; source single live card absent from synced actual; dirty source two side-by-side cards and illustrative timestamp/labels vs actual stacked cards controlled synthetic title/summary with no timestamp; no lower actions/editor/whole-frame claim','revision':os.environ.get('GITHUB_SHA','local')}
 finally:
  p.set_viewport_size(original);p.evaluate('s=>window.scrollTo(s.x,s.y)',before_scroll)
  p.remove_listener('request',observe_capture)
  assert not nonget,{'capture_nonget_count':len(nonget)}

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(12000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  title=f'Synthetic editor guide {key}-{width}';slug=f'editor-guide-{key}-{width}'
  p.goto(base+'/#/admin/content/new?kind=guide')
  expect(p.get_by_role('heading',name='Biên tập hướng dẫn',exact=True)).to_be_visible()
  expect(p.get_by_role('combobox',name='Loại nội dung')).to_have_value('guide')
  p.get_by_label('Tiêu đề',exact=True).fill(title)
  p.get_by_label('Slug (đường dẫn công khai)').fill(slug)
  p.get_by_label('Giới thiệu',exact=True).fill('Synthetic local guide summary')
  p.get_by_role('checkbox',name='Không gian nhỏ',exact=True).check()
  p.get_by_label('Tiêu đề SEO',exact=True).fill('Synthetic SEO '+key)
  p.locator('.block textarea').fill('Authored first paragraph')
  def add(kind):
   p.get_by_role('combobox',name='Loại khối',exact=True).select_option(kind)
   p.get_by_role('button',name='Thêm khối',exact=True).click()
  add('heading');p.locator('.active-block textarea').fill('Authored second heading')
  expect(p.locator('.block textarea')).to_have_count(1)
  p.get_by_role('button',name='Di chuyển khối 2 lên',exact=True).click()
  expect(p.locator('.block').first).to_have_class(__import__('re').compile('active-block'))
  expect(p.locator('.block').first.locator('textarea')).to_have_value('Authored second heading')
  add('media');p.get_by_label('Tài nguyên ảnh',exact=True).fill('/assets/storefront/21a9cbcb40e42432.webp')
  p.get_by_label('Mô tả thay thế',exact=True).fill('Authored local synthetic photo')
  add('product');p.get_by_role('combobox',name='Sản phẩm',exact=True).select_option('moc')
  add('category');p.get_by_role('combobox',name='Danh mục',exact=True).select_option('bench')
  add('business');p.locator('.active-block textarea').fill('Synthetic planning CTA')
  # Verify deletion confirmation does not delete until explicit confirmation.
  p.get_by_role('button',name='Xóa khối 6',exact=True).click()
  expect(p.get_by_role('button',name='Giữ lại',exact=True)).to_be_focused()
  p.get_by_role('button',name='Giữ lại',exact=True).click()
  assert p.locator('.block').count()==6
  p.get_by_role('button',name='Xóa khối 6',exact=True).click()
  p.get_by_role('button',name='Bỏ khối',exact=True).click()
  expect(p.locator('.block')).to_have_count(5)
  add('business');p.locator('.active-block textarea').fill('Synthetic planning CTA')
  assert p.locator('.block textarea').count()==1
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_enabled()
  expect(p.locator('.active-block')).to_have_count(0)
  saved=p.url
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.get_by_role('heading',name=title,exact=True)).to_be_visible()
  expect(p.get_by_role('link',name='Khám phá ghế băng →',exact=True)).to_have_attribute('href','#/catalog?category=bench')
  expect(p.get_by_role('link',name='Synthetic planning CTA →',exact=True)).to_have_attribute('href','#/business')
  anon=browser.new_context()
  assert anon.request.get(base+'/api/v1/content/'+slug).status==404
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  live=anon.request.get(base+'/api/v1/content/'+slug);assert live.status==200
  assert live.json()['title']==title and [b['kind'] for b in live.json()['blocks']]==['heading','paragraph','media','product','category','business']
  expect(p.get_by_role('heading',name='Đã xuất bản · Không có thay đổi',exact=True)).to_be_visible()
  version_records_this=[]
  # Exact real no-change snapshot before the title edit, then exact saved
  # dirty snapshot while the old public record and discovery stay unchanged.
  editor_path=urlsplit(p.url).fragment
  assert editor_path.startswith('/admin/content/') and editor_path.count('/')==3 and '?' not in editor_path
  def current_staff_version():
   r=ctx.request.get(base+'/api/v1'+editor_path);assert r.status==200;return r.json()
  def current_public_version():
   r=anon.request.get(base+'/api/v1/content/'+slug);assert r.status==200;return r.json()
  def current_discovery_version():
   r=anon.request.get(base+'/api/v1/content');assert r.status==200;return r.json()
  sync_staff=current_staff_version();sync_public=current_public_version();sync_discovery=current_discovery_version()
  assert sync_staff['status']=='published' and sync_staff['has_draft_changes'] is False and sync_staff['title']==title and sync_staff['summary']=='Synthetic local guide summary'
  assert sync_public==live.json() and sync_staff['blocks']==sync_public['blocks']
  assert [r for r in sync_discovery if r['id']==sync_public['id'] or r['slug']==slug]==[sync_public]
  if width==720:
   version_records_this.append(version_capture(browser,p,'synced',title,title,'Synthetic local guide summary'))
   assert current_staff_version()==sync_staff and current_public_version()==sync_public and current_discovery_version()==sync_discovery
  p.get_by_label('Tiêu đề',exact=True).fill(title+' draft revised')
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  expect(p.locator('.version-card').first).to_contain_text(title)
  expect(p.locator('.version-card').nth(1)).to_contain_text(title+' draft revised')
  assert anon.request.get(base+'/api/v1/content/'+slug).json()['title']==title
  dirty_staff=current_staff_version()
  assert dirty_staff['status']=='published' and dirty_staff['has_draft_changes'] is True and dirty_staff['revision']==sync_staff['revision']+1 and dirty_staff['title']==title+' draft revised'
  assert all(dirty_staff[k]==sync_staff[k] for k in ('id','slug','summary','kind','tags','blocks','seo_title','seo_description','live_order_at','featured_rank'))
  assert current_public_version()==sync_public and current_discovery_version()==sync_discovery
  if width==720:
   version_records_this.append(version_capture(browser,p,'dirty',title,title+' draft revised','Synthetic local guide summary'))
   assert current_staff_version()==dirty_staff and current_public_version()==sync_public and current_discovery_version()==sync_discovery
   for record in version_records_this:
    record['functional']='PASS_SCOPED'
    record['assertions']={'real_publish_no_changes':True,'real_saved_title_only_dirty_revision':True,'old_public_detail_and_discovery_unchanged':True,'exact_staff_snapshots_unchanged_during_capture':True,'no_capture_mutation':True}
    version_records.append(record)
  print('PASS W33 CMS version states',width,'real publish no-change, saved title-only dirty exact revision, old public detail/discovery immutable, capture no mutation',flush=True)
  p.get_by_role('button',name='Sửa khối 1',exact=True).click()
  expect(p.locator('.active-block textarea')).to_have_value('Authored second heading')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  toolbar=p.locator('.editor-toolbar').bounding_box()
  assert toolbar and toolbar['y']>=-1 and toolbar['y']<100,toolbar
  if evidence:
   p.screenshot(path=str(Path(evidence)/f'editor-sticky-{width}.png'))
   p.evaluate('window.scrollTo(0,0)')
   p.screenshot(path=str(Path(evidence)/f'editor-{width}.png'),full_page=True)
  print('PASS',width,'focused editor, reorder/focus, removal confirmation, publish guards, live versus draft, private preview',flush=True)
  # CNT-BLK-001/002: add one missing canonical semantic type through the normal editor.
  # Markup-looking author text is deliberately harmless; it must remain literal.
  prior=live.json();literal='Synthetic ghi chú <em data-grip-qa-literal>nội dung</em>'
  add('callout')
  callout_editor=p.locator('.active-block')
  expect(callout_editor).to_contain_text('Ghi chú')
  callout_editor.locator('textarea').fill(literal)
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==prior
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.locator('aside.callout')).to_have_text(literal)
  expect(p.locator('[data-grip-qa-literal]')).to_have_count(0)
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==prior
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  after=anon.request.get(base+'/api/v1/content/'+slug);assert after.status==200
  assert after.json()['title']==title+' draft revised'
  assert after.json()['blocks']==prior['blocks']+[{'kind':'callout','value':literal}]
  guest=anon.new_page();guest.set_viewport_size({'width':width,'height':900})
  guest_errors=[];guest.on('pageerror',lambda e:guest_errors.append(str(e)))
  guest.goto(base+'/#/content/'+slug)
  expect(guest.get_by_role('heading',name=title+' draft revised',exact=True)).to_be_visible()
  expect(guest.locator('aside.callout')).to_have_text(literal)
  expect(guest.locator('[data-grip-qa-literal]')).to_have_count(0)
  assert not errors and not guest_errors,(errors,guest_errors)
  guest.close()
  print('PASS CNT-BLK-001/002',width,'semantic callout authored, saved, private-previewed and published via normal editor; exact ordered public blocks and literal text',flush=True)
  # CNT-CAT-005: intentionally contradictory synthetic editorial prose remains
  # content text; the typed product reference must use current commerce authority.
  guidance='Tránh sao chép giá, tình trạng hàng hoặc ưu đãi vào văn bản. Dùng khối Sản phẩm hoặc Nhóm sản phẩm để lấy thông tin Catalog hiện tại.'
  expect(p.locator('small').filter(has_text=guidance)).to_be_visible()
  def commerce_authority():
   detail=anon.request.get(base+'/api/v1/catalog/products/moc');assert detail.status==200
   dto=detail.json();m=dto['model'];variant=next(v for v in dto['variants'] if v['id']==m['default_variant_id'])
   assert m['id']=='moc' and m['slug']=='moc' and variant['price_vnd']==m['price_vnd']
   item={'product_id':m['id'],'variant_id':variant['id']}
   offers=anon.request.post(base+'/api/v1/promotions/catalog-prices',data={'items':[item]});assert offers.status==200
   lines=offers.json()['lines'];assert len(lines)==1
   line=lines[0];assert line['product_id']==item['product_id'] and line['variant_id']==item['variant_id']
   assert line['base_unit_vnd']==variant['price_vnd']
   eligibility=anon.request.post(base+'/api/v1/cart/eligibility',data={**item,'requested_qty':1});assert eligibility.status==200
   return {'model':{k:m[k] for k in ('id','slug','name','default_variant_id','price_vnd','variant_count')},
    'variants':[{k:v.get(k) for k in ('id','sku','price_vnd','available')} for v in dto['variants']],
    'offer':line,'eligibility':eligibility.json()}
  before=commerce_authority()
  model=before['model'];chosen=next(v for v in before['variants'] if v['id']==model['default_variant_id'])
  assert chosen['sku'] and before['eligibility']['eligible'] is True,'synthetic fixture must be purchasable before false out-of-stock prose'
  assert model['variant_count']>1 and len(before['variants'])>1,'multi-variant Mộc card must navigate to PDP for the eligibility observation'
  offer=before['offer']
  current_price=offer['effective_unit_vnd'] if offer.get('automatic') and 0<=offer['effective_unit_vnd']<model['price_vnd'] else model['price_vnd']
  assert current_price!=1
  def price_vnd_text(price):return f'{price:,}'.replace(',','.')+'₫'
  price_text=price_vnd_text(current_price)
  false_prose='Giả lập QA, không phải thông tin bán hàng: Mộc 1₫, hết hàng, ưu đãi 99%.'
  published_before=after.json();content_path='/api/v1/admin/content/'+published_before['id']
  observed=[]
  readonly_posts={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
  def observe_authority(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly_posts):
    observed.append((req.method,path))
  ctx.on('request',observe_authority);anon.on('request',observe_authority)
  p.get_by_role('button',name='Sửa khối 2',exact=True).click()
  p.locator('.active-block textarea').fill(false_prose)
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==published_before
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.get_by_text(false_prose,exact=True)).to_be_visible()
  assert anon.request.get(base+'/api/v1/content/'+slug).json()==published_before
  p.get_by_role('link',name='Quay lại bản nháp').click()
  p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
  expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  editorial=anon.request.get(base+'/api/v1/content/'+slug);assert editorial.status==200
  expected_blocks=list(published_before['blocks']);expected_blocks[1]={'kind':'paragraph','value':false_prose}
  assert editorial.json()['blocks']==expected_blocks
  assert any(b=={'kind':'product','value':model['id']} for b in editorial.json()['blocks'])
  assert commerce_authority()==before
  guest=anon.new_page();guest.set_viewport_size({'width':width,'height':900})
  guest_errors=[];guest.on('pageerror',lambda e:guest_errors.append(str(e)))
  guest.goto(base+'/#/content/'+slug)
  expect(guest.get_by_text(false_prose,exact=True)).to_be_visible()
  expect(guest.locator('.commerce-note')).to_have_text('Giá và tình trạng hiện tại từ Catalog; ưu đãi hiển thị khi khả dụng.')
  card=guest.locator('.refs .catalog-card')
  expect(card).to_have_count(1)
  expect(card.locator('h3 a')).to_have_text(model['name'])
  expect(card.locator('h3 a')).to_have_attribute('href','#/products/'+model['slug'])
  expect(card.locator('.copy > strong')).to_have_text(price_text)
  if current_price<model['price_vnd']:
   savings=price_vnd_text(model['price_vnd']-current_price)
   expect(card.locator('.offer')).to_have_text(price_vnd_text(model['price_vnd'])+' · Tiết kiệm '+savings)
  else:expect(card.locator('.offer')).to_have_count(0)
  def requested_current_default(response):
   if urlsplit(response.url).path!='/api/v1/cart/eligibility' or response.request.method!='POST':return False
   data=response.request.post_data_json
   return isinstance(data,dict) and data=={'product_id':model['id'],'variant_id':chosen['id'],'requested_qty':1}
  def requested_current_offer(response):
   if urlsplit(response.url).path!='/api/v1/promotions/catalog-prices' or response.request.method!='POST':return False
   data=response.request.post_data_json
   return isinstance(data,dict) and data=={'items':[{'product_id':model['id'],'variant_id':chosen['id']}]}
  with guest.expect_response(requested_current_default) as actual_eligibility, guest.expect_response(requested_current_offer) as actual_offer:
   card.locator('h3 a').click()
  assert actual_eligibility.value.status==200 and actual_eligibility.value.json()==before['eligibility']
  assert actual_offer.value.status==200 and actual_offer.value.json()['lines']==[before['offer']]
  expect(guest.get_by_role('heading',name=model['name'],exact=True)).to_be_visible()
  expect(guest.locator('.summary .sku b, .mobile-sku b')).to_have_text(chosen['sku'])
  expect(guest.locator('.price-proof .price')).to_have_text(price_text)
  if current_price<model['price_vnd']:
   expect(guest.locator('.promoprice')).to_have_text(price_vnd_text(model['price_vnd'])+' · '+offer['automatic']['name']+' · Tiết kiệm '+savings)
  else:expect(guest.locator('.promoprice')).to_have_count(0)
  expect(guest.locator('.purchase-cta')).to_be_enabled()
  assert commerce_authority()==before
  assert observed==[('PUT',content_path),('POST',content_path+'/publish')],observed
  assert not errors and not guest_errors,(errors,guest_errors)
  guest.close();ctx.remove_listener('request',observe_authority);anon.remove_listener('request',observe_authority)
  print('PASS CNT-CAT-005',width,'normal semantic guidance and literal editorial price/stock/promo prose; exact Catalog model/default SKU/price, current offer display and eligibility preserved; only editorial save/publish writes',flush=True)
  anon.close();ctx.close()
 # CNT-BLK-001 / CNT-CAT-002 / CNT-REL-001/002: one separate real parent
 # authored through the human-readable product-set and related pickers.
 # Setup mutations are explicit isolated fixture API calls, before observation.
 ctx=browser.new_context(viewport={'width':390,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
 assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 anon=browser.new_context()
 def staff_json(method,path,data=None):
  r=ctx.request.fetch(base+'/api/v1'+path,method=method,**({'data':data} if data is not None else {}))
  assert r.status==200,(method,path,r.status);return r.json()
 def guest_json(path):
  r=anon.request.get(base+'/api/v1'+path);assert r.status==200,(path,r.status);return r.json()
 def catalog_projection():
  rows=[]
  for slug in ('moc','noma'):
   dto=guest_json('/catalog/products/'+slug)
   assert dto['model']['id']==slug and dto['model']['slug']==slug and dto['model']['name']
   rows.append({'model':dto['model'],'variants':dto['variants']})
  return rows
 catalog_before=catalog_projection()
 moc,noma=[r['model'] for r in catalog_before]
 common='Synthetic related picker '+key
 child_title=common+' published child';decoy_title=common+' private decoy'
 child_slug='related-child-'+key;decoy_slug='related-private-'+key
 child_body='Synthetic separate child body '+key;parent_body='Synthetic independent parent body '+key
 def fixture_article(title,slug,body):
  return staff_json('POST','/admin/content',{'title':title,'slug':slug,'kind':'article','summary':'Synthetic local reference fixture','tags':[],
   'blocks':[{'kind':'paragraph','value':body}],'seo_title':'','seo_description':''})
 child=fixture_article(child_title,child_slug,child_body)
 child=staff_json('POST','/admin/content/'+child['id']+'/publish',{'revision':child['revision']})
 decoy=fixture_article(decoy_title,decoy_slug,'Synthetic hidden decoy body '+key)
 assert child['status']=='published' and decoy['status']=='draft'
 child_path='/admin/content/'+child['id'];decoy_path='/admin/content/'+decoy['id']
 child_before=staff_json('GET',child_path);decoy_before=staff_json('GET',decoy_path)
 public_child=guest_json('/content/'+child_slug)
 assert public_child['blocks']==[{'kind':'paragraph','value':child_body}]
 assert anon.request.get(base+'/api/v1/content/'+decoy_slug).status==404
 assert all(r['id']!=decoy['id'] for r in guest_json('/content'))
 # Actual authoring is through the UI; observer permits only read-only projection
 # POSTs and verifies the exact parent create/publish sequence afterwards.
 writes=[];errors=[]
 def observe_picker(req):
  path=urlsplit(req.url).path
  if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in ('/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility')):
   writes.append((req.method,path))
 ctx.on('request',observe_picker);anon.on('request',observe_picker)
 p=ctx.new_page();p.set_default_timeout(12000);p.on('pageerror',lambda e:errors.append(str(e)))
 parent_title='Synthetic parent picker '+key;parent_slug='related-parent-'+key
 p.goto(base+'/#/admin/content/new?kind=article')
 expect(p.get_by_role('heading',name='Biên tập bài viết ý tưởng',exact=True)).to_be_visible()
 p.get_by_label('Tiêu đề',exact=True).fill(parent_title)
 p.get_by_label('Slug (đường dẫn công khai)').fill(parent_slug)
 p.get_by_label('Giới thiệu',exact=True).fill('Synthetic parent summary')
 p.locator('.block textarea').fill(parent_body)
 def add_picker(kind):
  p.get_by_role('combobox',name='Loại khối',exact=True).select_option(kind)
  p.get_by_role('button',name='Thêm khối',exact=True).click()
 add_picker('products')
 active=p.locator('.active-block')
 expect(active).to_contain_text('Nhóm sản phẩm')
 product_search=active.get_by_role('searchbox',name='Lọc sản phẩm theo tên',exact=True)
 moc_box=active.get_by_role('checkbox',name=moc['name'],exact=True);noma_box=active.get_by_role('checkbox',name=noma['name'],exact=True)
 product_search.fill(moc['name']);expect(moc_box).to_be_visible();expect(noma_box).to_have_count(0)
 moc_box.check();expect(moc_box).to_be_checked()
 product_search.fill(noma['name'])
 expect(moc_box).to_be_visible();expect(moc_box).to_be_checked();expect(noma_box).to_be_visible()
 noma_box.check();expect(noma_box).to_be_checked()
 product_search.fill('');expect(moc_box).to_be_checked();expect(noma_box).to_be_checked()
 add_picker('related')
 expect(active).to_contain_text('Nội dung liên quan')
 related_search=active.get_by_role('searchbox',name='Lọc nội dung theo tiêu đề hoặc đường dẫn',exact=True)
 related=active.get_by_role('combobox',name='Nội dung liên quan',exact=True)
 related_search.fill(decoy_title)
 expect(active.get_by_role('status').filter(has_text='Không tìm thấy nội dung phù hợp. Thử từ khóa khác.')).to_be_visible()
 expect(related.locator('option')).to_have_text(['Chọn nội dung'])
 related_search.fill(common)
 expect(related.locator('option')).to_have_text(['Chọn nội dung',child_title])
 # Pick visible title, not internal identifiers; the canonical ID is read back.
 related.select_option(label=child_title);expect(related).to_have_value(child['id'])
 related_search.fill(decoy_title)
 expect(related).to_have_value(child['id'])
 expect(related.locator('option')).to_have_text(['Chọn nội dung',child_title])
 expected=[{'kind':'paragraph','value':parent_body},{'kind':'products','value':'moc,noma'},{'kind':'related','value':child['id']}]
 p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
 expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
 parents=[r for r in staff_json('GET','/admin/content') if r['slug']==parent_slug]
 assert len(parents)==1
 parent=staff_json('GET','/admin/content/'+parents[0]['id'])
 parent_path='/api/v1/admin/content/'+parent['id'];assert parent['status']=='draft' and parent['title']==parent_title and parent['blocks']==expected
 assert anon.request.get(base+'/api/v1/content/'+parent_slug).status==404
 def assert_parent_projection(page):
  cards=page.locator('.refs .catalog-card')
  expect(cards).to_have_count(2)
  for i,model in enumerate((moc,noma)):
   expect(cards.nth(i)).to_be_visible()
   expect(cards.nth(i).locator('h3 a')).to_have_text(model['name'])
   expect(cards.nth(i).locator('h3 a')).to_have_attribute('href','#/products/'+model['slug'])
  section=page.locator('.related-grid')
  expect(section.locator('.editorial-card')).to_have_count(1)
  link=section.get_by_role('link',name=child_title,exact=True)
  expect(link).to_be_visible()
  expect(link).to_have_attribute('href','#/content/'+child_slug)
  expect(page.get_by_text(child_body,exact=True)).to_have_count(0)
  expect(page.get_by_text(decoy_title,exact=True)).to_have_count(0)
  expect(page.get_by_text(parent_body,exact=True)).to_be_visible()
  return link
 p.get_by_role('link',name='Xem trước bản đã lưu').click()
 expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
 expect(p.get_by_role('heading',name=parent_title,exact=True)).to_be_visible()
 assert_parent_projection(p)
 assert anon.request.get(base+'/api/v1/content/'+parent_slug).status==404
 p.get_by_role('link',name='Quay lại bản nháp').click()
 p.get_by_role('button',name='Xuất bản ngay',exact=True).click()
 expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
 p.get_by_role('button',name='Xác nhận',exact=True).click()
 expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
 public_parent=guest_json('/content/'+parent_slug)
 assert public_parent['id']==parent['id'] and public_parent['title']==parent_title and public_parent['blocks']==expected
 # Once public, reload the real editor so the published options are fresh;
 # the now-public parent itself must still be excluded from its related picker.
 assert [r['id'] for r in guest_json('/content') if r['slug']==parent_slug]==[parent['id']]
 p.reload()
 expect(p.get_by_role('heading',name='Đã xuất bản · Không có thay đổi',exact=True)).to_be_visible()
 p.get_by_role('button',name='Sửa khối 3',exact=True).click()
 expect(related).to_have_value(child['id'])
 expect(related.locator('option').filter(has_text=child_title)).to_be_attached()
 related_search.fill(parent_title)
 expect(related).to_have_value(child['id'])
 expect(related.locator('option')).to_have_text(['Chọn nội dung',child_title])
 for width in (390,1440):
  guest=anon.new_page();guest.set_viewport_size({'width':width,'height':900})
  guest.on('pageerror',lambda e:errors.append(str(e)))
  guest.goto(base+'/#/content/'+parent_slug)
  expect(guest.get_by_role('heading',name=parent_title,exact=True)).to_be_visible()
  link=assert_parent_projection(guest)
  link.click()
  expect(guest).to_have_url(base+'/#/content/'+child_slug)
  expect(guest.get_by_role('heading',name=child_title,exact=True)).to_be_visible()
  expect(guest.get_by_text(child_body,exact=True)).to_be_visible()
  expect(guest.get_by_text(parent_body,exact=True)).to_have_count(0)
  guest.close()
 assert guest_json('/content/'+parent_slug)==public_parent
 assert guest_json('/content/'+child_slug)==public_child
 assert staff_json('GET',child_path)==child_before and staff_json('GET',decoy_path)==decoy_before
 assert anon.request.get(base+'/api/v1/content/'+decoy_slug).status==404 and all(r['id']!=decoy['id'] for r in guest_json('/content'))
 assert catalog_projection()==catalog_before
 assert writes==[('POST','/api/v1/admin/content'),('POST',parent_path+'/publish')],writes
 assert not errors,errors
 print('PASS CNT-BLK-001/CAT-002/REL-001/REL-002','390 semantic product set and published-only related picker, exact ordered DTO and private preview; 390/1440 public canonical cards and independent child; no unintended writes',flush=True)
 anon.close();ctx.close()
 # CNT-REL-003: public read-time eligibility follows the referenced
 # content's publication lifecycle without rewriting the parent snapshot.
 # A separate parent and two published children avoid disturbing the
 # normal authoring journey above. All fixture mutations are staff API.
 ctx=browser.new_context(timezone_id='Asia/Bangkok')
 assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 anon=browser.new_context()
 def lifecycle_article(role,blocks):
  row=staff_json('POST','/admin/content',{'title':'Synthetic related lifecycle '+role+' '+key,
   'slug':'rel-lifecycle-'+role+'-'+key,'kind':'article','summary':'Synthetic isolated related lifecycle fixture',
   'tags':[],'blocks':blocks,'seo_title':'','seo_description':''})
  assert row['status']=='draft' and row['blocks']==blocks
  live=staff_json('POST','/admin/content/'+row['id']+'/publish',{'revision':row['revision']})
  assert live['id']==row['id'] and live['status']=='published' and live['revision']==row['revision']+1
  assert live['blocks']==blocks and live['has_draft_changes'] is False
  return live
 target_body='Synthetic withdrawal target body '+key
 control_body='Synthetic surviving related body '+key
 life_parent_body='Synthetic related lifecycle parent body '+key
 target=lifecycle_article('target',[{'kind':'paragraph','value':target_body}])
 control=lifecycle_article('control',[{'kind':'paragraph','value':control_body}])
 life_blocks=[{'kind':'paragraph','value':life_parent_body},{'kind':'related','value':target['id']},
  {'kind':'related','value':control['id']}]
 life_parent=lifecycle_article('parent',life_blocks)
 assert len({target['id'],control['id'],life_parent['id']})==3
 def content_path(row):return '/content/'+row['slug']
 def staff_path(row):return '/admin/content/'+row['id']
 target_public=guest_json(content_path(target))
 control_public=guest_json(content_path(control))
 life_parent_public=guest_json(content_path(life_parent))
 assert life_parent_public['blocks']==life_blocks
 assert target_public['blocks']==target['blocks'] and control_public['blocks']==control['blocks']
 def public_members(rows,eligible):
  for dto in (life_parent_public,control_public):
   assert [r for r in rows if r['id']==dto['id'] or r['slug']==dto['slug']]==[dto]
  assert [r for r in rows if r['id']==target_public['id'] or r['slug']==target_public['slug']]==([target_public] if eligible else [])
 def stable_related_state(eligible):
  assert staff_json('GET',staff_path(life_parent))==life_parent
  assert staff_json('GET',staff_path(control))==control
  assert staff_json('GET',staff_path(target))==target
  assert guest_json(content_path(life_parent))==life_parent_public
  assert guest_json(content_path(control))==control_public
  if eligible:
   assert guest_json(content_path(target))==target_public
  else:
   assert anon.request.get(base+'/api/v1'+content_path(target)).status==404
  public_members(guest_json('/content'),eligible)
 def transition_related(previous,operation,status):
  current=staff_json('POST',staff_path(previous)+'/'+operation,{'revision':previous['revision']})
  assert current['id']==previous['id'] and current['status']==status and current['revision']==previous['revision']+1
  assert all(current[k]==previous[k] for k in ('slug','title','kind','summary','tags','blocks','seo_title','seo_description'))
  assert current['has_draft_changes'] is (status!='published')
  return current
 def check_related_browser(phase,eligible):
  stable_related_state(eligible)
  for width in (390,1440):
   guest_ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
   try:
    page=guest_ctx.new_page();page.set_default_timeout(12000)
    guest_errors=[];guest_writes=[]
    page.on('pageerror',lambda error:guest_errors.append(str(error)))
    def observe_guest(req):
     path=urlsplit(req.url).path
     if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS'):
      guest_writes.append((req.method,path))
    guest_ctx.on('request',observe_guest)
    def expect_current_list(response):
     return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/content'
    def navigate_current(action):
     with page.expect_response(expect_current_list) as response:action()
     assert response.value.status==200
     public_members(response.value.json(),eligible)
    def check_width():
     assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),(phase,width)
    def check_parent():
     expect(page.get_by_role('heading',name=life_parent['title'],exact=True)).to_be_visible()
     expect(page.get_by_text(life_parent_body,exact=True)).to_be_visible()
     cards=page.locator('.related-grid .editorial-card')
     expected=[target,control] if eligible else [control]
     expect(cards).to_have_count(len(expected))
     for i,row in enumerate(expected):
      expect(cards.nth(i)).to_be_visible()
      link=cards.nth(i).get_by_role('link',name=row['title'],exact=True)
      expect(link).to_be_visible()
      expect(link).to_have_attribute('href','#'+content_path(row))
     expect(page.get_by_text(target_body,exact=True)).to_have_count(0)
     expect(page.get_by_text(control_body,exact=True)).to_have_count(0)
     if not eligible:
      expect(page.get_by_role('link',name=target['title'],exact=True)).to_have_count(0)
      expect(page.locator('a[href="#'+content_path(target)+'"]')).to_have_count(0)
     check_width()
    parent_url=base+'/#'+content_path(life_parent)
    navigate_current(lambda:page.goto(parent_url));check_parent()
    control_link=page.locator('.related-grid').get_by_role('link',name=control['title'],exact=True)
    navigate_current(control_link.click)
    expect(page).to_have_url(base+'/#'+content_path(control))
    expect(page.get_by_role('heading',name=control['title'],exact=True)).to_be_visible()
    expect(page.get_by_text(control_body,exact=True)).to_be_visible()
    expect(page.get_by_text(life_parent_body,exact=True)).to_have_count(0)
    expect(page.get_by_text(target_body,exact=True)).to_have_count(0)
    check_width()
    if eligible:
     navigate_current(lambda:page.goto(parent_url));check_parent()
     target_link=page.locator('.related-grid').get_by_role('link',name=target['title'],exact=True)
     navigate_current(target_link.click)
     expect(page).to_have_url(base+'/#'+content_path(target))
     expect(page.get_by_role('heading',name=target['title'],exact=True)).to_be_visible()
     expect(page.get_by_text(target_body,exact=True)).to_be_visible()
     expect(page.get_by_text(life_parent_body,exact=True)).to_have_count(0)
     expect(page.get_by_text(control_body,exact=True)).to_have_count(0)
    else:
     navigate_current(lambda:page.goto(base+'/#'+content_path(target)))
     expect(page.get_by_role('heading',name='Nội dung không khả dụng',exact=True)).to_be_visible()
     back=page.get_by_role('link',name='Trở lại Ý tưởng',exact=True)
     expect(back).to_be_visible();expect(back).to_have_attribute('href','#/content')
     expect(page.get_by_text(target_body,exact=True)).to_have_count(0)
     expect(page.get_by_text(target['title'],exact=True)).to_have_count(0)
    check_width()
    assert not guest_errors and not guest_writes,(phase,width,guest_errors,guest_writes)
   finally:guest_ctx.close()
  stable_related_state(eligible)
 check_related_browser('initial published',True)
 target=transition_related(target,'unpublish','unpublished')
 check_related_browser('withdrawn',False)
 target=transition_related(target,'publish','published')
 check_related_browser('republished',True)
 target=transition_related(target,'archive','archived')
 check_related_browser('archived',False)
 print('PASS CNT-REL-003','390/1440 real public eligibility at initial, unpublish, republish and archive; authored related order and surviving control, unavailable direct route, immutable parent/control, no guest writes',flush=True)
 anon.close();ctx.close()
 # CNT-CAT-004: actual Catalog withdrawal after publication must degrade
 # only the affected typed references. Use a newly created synthetic model
 # and a still-eligible control; never archive seeded shared Catalog data.
 ctx=browser.new_context(timezone_id='Asia/Bangkok')
 assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 anon=browser.new_context()
 target_id='cnt-withdraw-'+key
 target_name='Synthetic Catalog withdrawal '+key
 model_path='/admin/products/'+target_id
 category=next(r['name'] for r in staff_json('GET','/admin/references') if r['kind']=='category' and r['active'])
 draft_model={'id':target_id,'name':target_name,'category':category,'description':'Synthetic local Catalog withdrawal fixture',
  'price_vnd':0,'stock':0,'status':'draft','variants':[]}
 created=ctx.request.post(base+'/api/v1/admin/products',data=draft_model)
 assert created.status==201
 model=created.json();assert model['id']==target_id and model['status']=='draft'
 target_slug=model['slug'];assert target_slug and target_slug!=target_id
 staff_json('PUT',model_path+'/dimensions',{'revision':0,'dimensions':[]})
 pre=staff_json('POST',model_path+'/combinations/preview',{})
 made=staff_json('POST',model_path+'/combinations/generate',{'revision':pre['revision'],'selected':[pre['rows'][0]['selection']]})
 variant_id=made['results'][0]['variant_id']
 gallery=staff_json('GET',model_path+'/gallery')
 media=staff_json('PUT',model_path+'/gallery',{'revision':gallery['revision'],'media':[{'id':str(uuid.uuid4()),
  'path':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic local Catalog image','primary_image':True}]})
 assert media['previous_schema_revision']==made['revision']
 staff_json('PUT',model_path+'/typed-variants/'+variant_id,{'revision':media['schema_revision'],
  'price_vnd':1234567,'stock':2,'active':True,'default_variant_id':variant_id})
 assert staff_json('GET',model_path+'/readiness')['ready'] is True
 def current_model():
  return next(r for r in staff_json('GET','/admin/products') if r['id']==target_id)
 saved=current_model()
 model_body={**draft_model,'slug':target_slug,'image':saved['image'],'default_variant_id':variant_id,'preserve_variants':True}
 model=staff_json('PUT',model_path,{**model_body,'revision':saved['revision'],'status':'published'})
 assert model['status']=='published' and model['id']==target_id and model['slug']==target_slug
 target_catalog=guest_json('/catalog/products/'+target_slug)
 control_catalog=guest_json('/catalog/products/noma')
 assert target_catalog['model']['id']==target_id and target_catalog['model']['default_variant_id']==variant_id
 assert target_catalog['model']['price_vnd']==1234567 and control_catalog['model']['id']=='noma'
 def current_quote(doc):
  m=doc['model'];item={'product_id':m['id'],'variant_id':m['default_variant_id']}
  r=anon.request.post(base+'/api/v1/promotions/catalog-prices',data={'items':[item]});assert r.status==200
  lines=r.json()['lines'];assert len(lines)==1
  line=lines[0];assert all(line[k]==item[k] for k in item)
  assert line['base_unit_vnd']==m['price_vnd']
  effective=line['effective_unit_vnd'] if line.get('automatic') and 0<=line['effective_unit_vnd']<m['price_vnd'] else m['price_vnd']
  return line,price_vnd_text(effective)
 target_offer,target_price=current_quote(target_catalog)
 control_offer,control_price=current_quote(control_catalog)
 assert target_price!=control_price
 def catalog_members(eligible):
  hits=guest_json('/catalog/products?q='+key)
  assert [r['id'] for r in hits['items']]==([target_id] if eligible else [])
  assert hits['total']==(1 if eligible else 0)
  if eligible:
   assert guest_json('/catalog/products/'+target_slug)==target_catalog
   assert current_quote(target_catalog)==(target_offer,target_price)
  else:assert anon.request.get(base+'/api/v1/catalog/products/'+target_slug).status==404
  assert guest_json('/catalog/products/noma')==control_catalog
  assert current_quote(control_catalog)==(control_offer,control_price)
 content_body='Synthetic live Catalog withdrawal story '+key
 separator='Synthetic independent product group '+key
 blocks=[{'kind':'paragraph','value':content_body},{'kind':'product','value':target_id},
  {'kind':'paragraph','value':separator},{'kind':'products','value':target_id+',noma'}]
 content_title='Synthetic typed Catalog withdrawal '+key;content_slug='cnt-catalog-withdraw-'+key
 content_doc={'title':content_title,'slug':content_slug,'kind':'article','summary':'Synthetic published Catalog reference fixture',
  'tags':[],'blocks':blocks,'seo_title':'','seo_description':''}
 row=staff_json('POST','/admin/content',content_doc)
 admin_path='/admin/content/'+row['id'];public_path='/content/'+content_slug
 row=staff_json('POST',admin_path+'/publish',{'revision':row['revision']})
 assert row['status']=='published' and row['has_draft_changes'] is False
 live_snapshot=guest_json(public_path);assert live_snapshot['blocks']==blocks and live_snapshot['title']==content_title
 draft_doc={**content_doc,'title':content_title+' saved draft','summary':'Synthetic changed editorial draft'}
 working_snapshot=staff_json('PUT',admin_path,{**draft_doc,'revision':row['revision']})
 assert working_snapshot['status']=='published' and working_snapshot['has_draft_changes'] is True
 assert working_snapshot['revision']==row['revision']+1 and working_snapshot['blocks']==blocks
 assert working_snapshot['title']==draft_doc['title'] and guest_json(public_path)==live_snapshot
 # CNT-PUB-LND-002 / CNT-MED-002: one separate published landing refers
 # to the exact same own Catalog model. No editorial write during Catalog drift.
 landing_body='Synthetic local landing shopping guidance '+key
 landing_doc={'title':'Synthetic typed Catalog landing '+key,'slug':'cnt-catalog-landing-'+key,
  'kind':'landing','summary':'Synthetic published landing reference fixture','tags':[],
  'blocks':[{'kind':'paragraph','value':landing_body},{'kind':'product','value':target_id}],'seo_title':'','seo_description':''}
 landing_row=staff_json('POST','/admin/content',landing_doc)
 landing_staff_path='/admin/content/'+landing_row['id'];landing_public_path='/content/'+landing_row['slug']
 landing_staff=staff_json('POST',landing_staff_path+'/publish',{'revision':landing_row['revision']})
 assert landing_staff['status']=='published' and landing_staff['revision']==landing_row['revision']+1
 assert landing_staff['has_draft_changes'] is False and landing_staff['blocks']==landing_doc['blocks']
 landing_live=guest_json(landing_public_path)
 assert landing_live['id']==landing_staff['id'] and landing_live['kind']=='landing' and landing_live['blocks']==landing_doc['blocks']
 # Negative control for the desktop reassurance: an actual Article whose
 # unavailable reference is terminal, with no later narrative to promise.
 terminal_doc={**landing_doc,'kind':'article','title':'Synthetic final Catalog reference '+key,'slug':'cnt-final-reference-'+key,
  'blocks':[{'kind':'paragraph','value':'Synthetic preceding article body '+key},{'kind':'product','value':target_id}]}
 terminal_row=staff_json('POST','/admin/content',terminal_doc);terminal_staff_path='/admin/content/'+terminal_row['id']
 terminal_public_path='/content/'+terminal_row['slug']
 terminal_staff=staff_json('POST',terminal_staff_path+'/publish',{'revision':terminal_row['revision']})
 assert terminal_staff['status']=='published' and terminal_staff['revision']==terminal_row['revision']+1 and terminal_staff['has_draft_changes'] is False
 terminal_live=guest_json(terminal_public_path)
 assert terminal_live['id']==terminal_staff['id'] and terminal_live['kind']=='article' and terminal_live['blocks']==terminal_doc['blocks']
 # The real public detail uses this same current discovery collection. Keep
 # the entire editorial projection and unique parent identity stable through
 # the independent Catalog archive, not just the direct detail JSON.
 withdrawal_discovery=guest_json('/content')
 assert [r for r in withdrawal_discovery if r['id']==live_snapshot['id'] or r['slug']==content_slug]==[live_snapshot]
 assert len({r['id'] for r in withdrawal_discovery})==len(withdrawal_discovery) and len({r['slug'] for r in withdrawal_discovery})==len(withdrawal_discovery)
 def exact_discovery_response(response):
  assert response.status==200
  rows=response.json()
  assert rows==withdrawal_discovery and [r for r in rows if r['id']==live_snapshot['id'] or r['slug']==content_slug]==[live_snapshot]
  assert len({r['id'] for r in rows})==len(rows) and len({r['slug'] for r in rows})==len(rows)
 def is_discovery_response(response):
  u=urlsplit(response.url)
  return response.request.method=='GET' and u.path=='/api/v1/content' and not u.query
 readonly_posts={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
 def capture_browser(ctx,page):
  errors=[];writes=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  def observe(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly_posts):
    writes.append((req.method,path))
  ctx.on('request',observe)
  return errors,writes
 def stable_withdrawal():
  assert staff_json('GET',admin_path)==working_snapshot and guest_json(public_path)==live_snapshot
  assert guest_json('/content')==withdrawal_discovery
 def assert_card(card,doc,price):
  m=doc['model'];expect(card).to_be_visible()
  expect(card.locator('h3 a')).to_have_text(m['name'])
  expect(card.locator('h3 a')).to_have_attribute('href','#/products/'+m['slug'])
  expect(card.locator('.copy > strong')).to_have_text(price)
 missing_single='Khối 2 (Sản phẩm): sản phẩm tham chiếu không còn khả dụng; chọn sản phẩm còn khả dụng hoặc bỏ khối này.'
 missing_group='Khối 4 (Nhóm sản phẩm): sản phẩm tham chiếu không còn khả dụng; thay thế hoặc bỏ sản phẩm không còn khả dụng.'
 def check_withdrawal(eligible):
  catalog_members(eligible);stable_withdrawal()
  for width in (390,1440):
   guest_ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
   try:
    page=guest_ctx.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(guest_ctx,page)
    with page.expect_response(is_discovery_response) as detail_collection:
     page.goto(base+'/#'+public_path)
    exact_discovery_response(detail_collection.value)
    expect(page.get_by_role('heading',name=content_title,exact=True)).to_be_visible()
    expect(page.get_by_text(content_body,exact=True)).to_be_visible()
    expect(page.get_by_text(separator,exact=True)).to_be_visible()
    expect(page.get_by_text(draft_doc['title'],exact=True)).to_have_count(0)
    sections=page.locator('.commerce-section');expect(sections).to_have_count(2)
    single=sections.nth(0);group=sections.nth(1)
    if eligible:
     expect(single.locator('.catalog-card')).to_have_count(1)
     assert_card(single.locator('.catalog-card'),target_catalog,target_price)
     expect(group.locator('.catalog-card')).to_have_count(2)
     assert_card(group.locator('.catalog-card').nth(0),target_catalog,target_price)
     assert_card(group.locator('.catalog-card').nth(1),control_catalog,control_price)
     expect(sections.locator('.degraded')).to_have_count(0)
    else:
     if width==1440:
      expect(single.locator('.degraded .article-product-unavailable-title')).to_have_text('Gợi ý sản phẩm hiện không khả dụng.')
      expect(single.locator('.degraded .article-product-unavailable-note')).to_have_text('Nội dung chính vẫn tiếp tục bên dưới.')
      expect(single.locator('.degraded .article-product-unavailable-note')).to_be_visible()
     else:
      expect(single.locator('.degraded')).to_have_text('Gợi ý sản phẩm hiện không khả dụng.')
     expect(single.locator('.degraded')).to_be_visible()
     expect(single.locator('.catalog-card, button, a')).to_have_count(0)
     expect(group.locator('.catalog-card')).to_have_count(1)
     assert_card(group.locator('.catalog-card'),control_catalog,control_price)
     expect(page.locator('a[href="#/products/'+target_slug+'"]')).to_have_count(0)
     for i in (0,1):
      expect(sections.nth(i)).not_to_contain_text(target_name)
      expect(sections.nth(i)).not_to_contain_text(target_id)
      expect(sections.nth(i)).not_to_contain_text(target_price)
     expect(sections.locator('.warning')).to_have_count(0)
     degraded_records.append(degraded_capture(browser,page,width))
     stable_landing();catalog_members(False)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),width
    # A genuine public discovery query still exposes exactly this unchanged
    # published article after the Catalog reference becomes unavailable.
    with page.expect_response(is_discovery_response) as hub_collection:
     page.goto(base+'/#/content?q='+quote(content_title))
    exact_discovery_response(hub_collection.value)
    results=page.get_by_role('region',name='Danh sách nội dung')
    link=results.get_by_role('link',name=content_title,exact=True)
    expect(link).to_have_count(1);expect(link).to_be_visible()
    expect(link).to_have_attribute('href','#'+public_path)
    expect(results.get_by_role('link',name=draft_doc['title'],exact=True)).to_have_count(0)
    expect(results.locator('.editorial-card')).to_have_count(1)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),width
    assert not errors and not writes,(width,eligible,errors,writes)
   finally:guest_ctx.close()
   # A fresh staff editor, with a real saved dirty draft, distinguishes a
   # reference-readiness blocker from a disabled unchanged-publication control.
   editor_ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
   try:
    assert editor_ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
    page=editor_ctx.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(editor_ctx,page)
    page.goto(base+'/#'+admin_path)
    expect(page.get_by_label('Tiêu đề',exact=True)).to_have_value(draft_doc['title'])
    publish=page.get_by_role('button',name='Xuất bản ngay',exact=True)
    if eligible:
     expect(publish).to_be_enabled()
     expect(page.get_by_text(missing_single,exact=True)).to_have_count(0)
     expect(page.get_by_text(missing_group,exact=True)).to_have_count(0)
    else:
     expect(page.get_by_text(missing_single,exact=True)).to_be_visible()
     expect(page.get_by_text(missing_group,exact=True)).to_be_visible()
     expect(publish).to_be_disabled()
     page.get_by_role('link',name='Xem trước bản đã lưu').click()
     expect(page.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
     expect(page.get_by_role('heading',name=draft_doc['title'],exact=True)).to_be_visible()
     preview=page.locator('.commerce-section');expect(preview).to_have_count(2)
     for i in (0,1):
      expect(preview.nth(i).locator('.warning')).to_have_text('Sản phẩm tham chiếu không khả dụng: '+target_id)
      expect(preview.nth(i).locator('.warning')).to_be_visible()
     expect(preview.nth(0).locator('.catalog-card')).to_have_count(0)
     expect(preview.nth(1).locator('.catalog-card')).to_have_count(1)
     assert_card(preview.nth(1).locator('.catalog-card'),control_catalog,control_price)
    assert not errors and not writes,(width,eligible,errors,writes)
   finally:editor_ctx.close()
  stable_withdrawal();catalog_members(eligible)
 check_withdrawal(True)
 # Observe current product media, pricing and single-SKU advisory before and
 # after genuine staff Catalog drift; the exact authored reference stays live.
 def stable_landing():
  stable_withdrawal()
  assert staff_json('GET',landing_staff_path)==landing_staff and guest_json(landing_public_path)==landing_live
  assert [r for r in withdrawal_discovery if r['id']==landing_live['id'] or r['slug']==landing_live['slug']]==[landing_live]
  assert staff_json('GET',terminal_staff_path)==terminal_staff and guest_json(terminal_public_path)==terminal_live
  assert [r for r in withdrawal_discovery if r['id']==terminal_live['id'] or r['slug']==terminal_live['slug']]==[terminal_live]
 original_gallery=staff_json('GET',model_path+'/gallery')
 assert original_gallery['media']==target_catalog['gallery'] and len(original_gallery['media'])==1
 original_photo=original_gallery['media'][0]
 assert original_photo['primary_image'] is True and original_photo['path']==target_catalog['model']['image']
 assert target_catalog['model']['variant_count']==1 and [v['id'] for v in target_catalog['variants']]==[variant_id]
 changed_photo={**original_photo,'path':'/assets/storefront/6039d518e979b1df.webp','alt':'Synthetic updated Catalog gallery alt'}
 assert changed_photo['path']!=original_photo['path'] and changed_photo['alt']!=original_photo['alt']
 assert (Path(__file__).resolve().parents[1]/'public'/changed_photo['path'].lstrip('/')).is_file()
 pair={'product_id':target_id,'variant_id':variant_id}
 advisory_body={**pair,'requested_qty':1}
 def target_advisory(expected):
  resp=anon.request.post(base+'/api/v1/cart/eligibility',data=advisory_body)
  assert resp.status==200 and resp.json()==expected
 def target_eligibility_response(response):
  return response.request.method=='POST' and urlsplit(response.url).path=='/api/v1/cart/eligibility' and response.request.post_data_json==advisory_body
 def current_offer_response(response):
  if response.request.method!='POST' or urlsplit(response.url).path!='/api/v1/promotions/catalog-prices':return False
  body=response.request.post_data_json
  return isinstance(body,dict) and pair in body.get('items',[])
 def price_display(card,doc,offer,price):
  assert_card(card,doc,price)
  regular=doc['model']['price_vnd']
  if offer.get('automatic') and 0<=offer['effective_unit_vnd']<regular:
   expect(card.locator('.offer')).to_have_text(price_vnd_text(regular)+' · Tiết kiệm '+price_vnd_text(regular-offer['effective_unit_vnd']))
  else:expect(card.locator('.offer')).to_have_count(0)
 def assert_loaded_image(img,path,alt):
  expect(img).to_be_visible();expect(img).to_have_attribute('src',path);expect(img).to_have_attribute('alt',alt)
  img.scroll_into_view_if_needed()
  assert img.evaluate('e=>e.decode().then(()=>e.complete&&e.naturalWidth>0)')
 def check_catalog_drift(doc,photo,offer,price,advisory):
  stable_landing();target_advisory(advisory)
  assert guest_json('/catalog/products/'+target_slug)==doc
  assert current_quote(doc)==(offer,price)
  assert guest_json('/catalog/products/noma')==control_catalog and current_quote(control_catalog)==(control_offer,control_price)
  identity=doc['model']
  assert (identity['id'],identity['slug'],identity['default_variant_id'],identity['variant_count'])==(target_id,target_slug,variant_id,1)
  assert identity['image']==photo['path'] and doc['gallery']==[photo]
  for width in (390,1440):
   for path,content,body in ((public_path,live_snapshot,content_body),(landing_public_path,landing_live,landing_body)):
    fresh=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
    try:
     page=fresh.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(fresh,page)
     with page.expect_response(is_discovery_response) as list_response, page.expect_response(target_eligibility_response) as card_advisory, page.expect_response(current_offer_response) as card_prices:
      page.goto(base+'/#'+path)
     exact_discovery_response(list_response.value)
     assert card_advisory.value.status==200 and card_advisory.value.json()==advisory
     assert card_prices.value.status==200 and [line for line in card_prices.value.json()['lines'] if line['product_id']==target_id and line['variant_id']==variant_id]==[offer]
     expect(page.get_by_role('heading',name=content['title'],exact=True)).to_be_visible()
     expect(page.get_by_text(body,exact=True)).to_be_visible()
     single=page.locator('.commerce-section').nth(0)
     expect(single.locator('.degraded')).to_have_count(0)
     card=single.locator('.catalog-card');expect(card).to_have_count(1);price_display(card,doc,offer,price)
     assert_loaded_image(card.locator('.photo img'),photo['path'],identity['name'])
     direct=card.locator('button.direct');expect(direct).to_be_visible()
     if advisory['eligible']:
      expect(direct).to_be_enabled();expect(direct).to_have_text('Thêm vào giỏ')
     else:
      expect(direct).to_be_disabled();expect(direct).to_have_text('Tạm hết hàng.')
      # Honest canonical PDP navigation, not a cart or saved-list mutation.
      link=card.locator('h3 a');expect(link).to_be_visible();link.focus();expect(link).to_be_focused()
      def detail_response(response):
       return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/catalog/products/'+target_slug
      with page.expect_response(detail_response) as current_detail:
       page.keyboard.press('Enter')
      assert current_detail.value.status==200 and current_detail.value.json()==doc
      expect(page).to_have_url(base+'/#/products/'+target_slug)
      expect(page.get_by_role('heading',name=identity['name'],exact=True)).to_be_visible()
      assert_loaded_image(page.locator('.hero-photo img'),photo['path'],photo['alt'])
     assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),width
     assert not errors and not writes,(width,errors,writes)
    finally:fresh.close()
  stable_landing()
 healthy={'eligible':True,'reason':None};out_of_stock={'eligible':False,'reason':'out_of_stock'}
 check_catalog_drift(target_catalog,original_photo,target_offer,target_price,healthy)
 def change_own_catalog(photo,price,stock):
  prior_gallery=staff_json('GET',model_path+'/gallery')
  edited=staff_json('PUT',model_path+'/gallery',{'revision':prior_gallery['revision'],'media':[photo]})
  assert edited['revision']==prior_gallery['revision']+1 and edited['media']==[photo]
  staff_json('PUT',model_path+'/typed-variants/'+variant_id,{'revision':edited['schema_revision'],
   'price_vnd':price,'stock':stock,'active':True,'default_variant_id':variant_id})
  assert staff_json('GET',model_path+'/readiness')['ready'] is True
  assert staff_json('GET',model_path+'/gallery')['media']==[photo]
  assert current_model()['status']=='published'
  dto=guest_json('/catalog/products/'+target_slug)
  assert dto['model']=={**target_catalog['model'],'image':photo['path'],'price_vnd':price}
  assert dto['gallery']==[photo]
  assert len(dto['variants'])==1 and dto['variants'][0]['id']==variant_id and dto['variants'][0]['price_vnd']==price
  assert dto['variants'][0]['image']==photo['path']
  # Public Detail exposes no stock/revision field. Only the intended model
  # price/image, exact same variant price/image and product gallery may differ.
  expected_variant={**target_catalog['variants'][0],'price_vnd':price,'image':photo['path']}
  assert dto['variants']==[expected_variant]
  assert dto=={**target_catalog,'model':{**target_catalog['model'],'image':photo['path'],'price_vnd':price},'variants':[expected_variant],'gallery':[photo]}
  stable_landing()
  return dto
 changed_catalog=change_own_catalog(changed_photo,1765432,0)
 changed_offer,changed_price=current_quote(changed_catalog)
 assert changed_price!=target_price
 check_catalog_drift(changed_catalog,changed_photo,changed_offer,changed_price,out_of_stock)
 restored_catalog=change_own_catalog(original_photo,1234567,2)
 assert restored_catalog==target_catalog
 target_advisory(healthy);catalog_members(True);stable_landing()
 print('PASS CNT-PUB-LND-002/CNT-MED-002','390/1440 actual published article and landing re-read current typed Catalog identity/gallery image/alt, price and single-SKU eligibility after real revision-protected media/price/stock drift; canonical keyboard PDP image/alt, unchanged staff/public editorial and discovery, no guest writes; original Catalog restored before terminal archive',flush=True)
 # CNT-PUB-ART-003: the genuine reading card uses canonical Catalog,
 # Engagement and Cart owners, not a new editorial purchase workflow.
 # Native evidence is anonymous and strictly generic; never capture customer UI.
 def current_article(page):
  with page.expect_response(is_discovery_response) as observed:
   page.goto(base+'/#'+public_path)
  exact_discovery_response(observed.value)
  expect(page.get_by_role('heading',name=content_title,exact=True)).to_be_visible()
  expect(page.get_by_text(content_body,exact=True)).to_be_visible()
  single=page.locator('.commerce-section').nth(0)
  card=single.locator('.catalog-card');expect(card).to_have_count(1)
  price_display(card,target_catalog,target_offer,target_price)
  return card
 for width in (390,1440):
  guest_ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
  try:
   page=guest_ctx.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(guest_ctx,page)
   with page.expect_response(target_eligibility_response) as initial_advisory:card=current_article(page)
   assert initial_advisory.value.status==200 and initial_advisory.value.json()==healthy
   expect(card.locator('.direct')).to_be_enabled()
   guidance_records.append(guidance_capture(browser,page,width))
   assert not errors and not writes
   stable_landing();catalog_members(True)
  finally:guest_ctx.close()
  customer=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
  try:
   page=customer.new_page();page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   # Actual CI-provisioned local owner. Do not observe, log or capture credentials.
   page.goto(base+'/#/account/sign-in')
   page.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL'])
   page.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD'])
   with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/api/v1/auth/login') as logged_in:
    page.get_by_role('button',name='Đăng nhập',exact=True).click()
   assert logged_in.value.status==200
   page.wait_for_url(base+'/#/account')
   owner=logged_in.value.json();assert owner['id'] and owner['email']==os.environ['QA_CUSTOMER_EMAIL']
   def customer_get(path):
    resp=customer.request.get(base+'/api/v1'+path);assert resp.status==200
    return resp.json()
   assert customer_get('/me')==owner
   lists_before=customer_get('/engagement/lists');orders_before=customer_get('/orders')
   def cart_state():
    return page.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[],\"orders\":[],\"requests\":[]}')")
   before_cart=cart_state();assert before_cart['cart']==[]
   default=next(r for r in lists_before if r['id']=='default')
   assert target_id not in default['items'] and not any(r['product_id']==target_id for r in default['selections'])
   expected_lists=[{**r,'items':sorted([*r['items'],target_id]),'selections':sorted([*r['selections'],pair],key=lambda p:(p['product_id'],p['variant_id']))} if r['id']=='default' else r for r in lists_before]
   own_path='/api/v1/engagement/lists/default/items/'+target_id
   resolve_path='/api/v1/catalog/products/'+target_slug+'/resolve'
   detail_path='/api/v1/catalog/products/'+target_slug
   typed_dimensions=target_catalog['variants'][0]['typed_selection'] or {}
   quote_body={'items':[{**pair,'quantity':1}],'coupon_code':None}
   changes=[];unexpected=[];reads=[]
   def exact_saved(method):
    return lambda r:r.request.method==method and urlsplit(r.url).path==own_path and parse_qs(urlsplit(r.url).query)=={'variant_id':[variant_id]}
   def exact_resolve(r):
    return r.request.method=='POST' and urlsplit(r.url).path==resolve_path and r.request.post_data_json=={'dimensions':typed_dimensions}
   def exact_detail(r):
    return r.request.method=='GET' and urlsplit(r.url).path==detail_path and not urlsplit(r.url).query
   def exact_cart_quote(r):
    return r.request.method=='POST' and urlsplit(r.url).path=='/api/v1/promotions/quote' and r.request.post_data_json==quote_body
   def observe_owner(req):
    u=urlsplit(req.url);p=u.path
    if not p.startswith('/api/v1/') or req.method in ('GET','HEAD','OPTIONS'):return
    if req.method in ('PUT','DELETE') and p==own_path and parse_qs(u.query)=={'variant_id':[variant_id]}:
     changes.append(req.method);return
    if req.method=='POST':
     body=req.post_data_json
     if p=='/api/v1/promotions/catalog-prices' and isinstance(body,dict) and set(body)=={'items'} and isinstance(body['items'],list) and all(isinstance(item,dict) and set(item)=={'product_id','variant_id'} and all(isinstance(v,str) and v for v in item.values()) for item in body['items']):
      reads.append('catalog-prices');return
     if p=='/api/v1/cart/eligibility' and isinstance(body,dict) and set(body)=={'product_id','variant_id','requested_qty'} and ((body['product_id']==target_id and body['variant_id']==variant_id and body['requested_qty'] in (1,2)) or (body['product_id']==control_catalog['model']['id'] and body['variant_id']==control_catalog['model']['default_variant_id'] and body['requested_qty']==1)):
      reads.append('eligibility');return
     if p==resolve_path and body=={'dimensions':typed_dimensions}:reads.append('resolve');return
     if p=='/api/v1/promotions/quote' and body==quote_body:reads.append('quote');return
    unexpected.append((req.method,p))
   customer.on('request',observe_owner)
   with page.expect_response(target_eligibility_response) as available:card=current_article(page)
   assert available.value.status==200 and available.value.json()==healthy
   expect(card.locator('.direct')).to_be_enabled()
   assert customer_get('/engagement/lists')==lists_before and cart_state()==before_cart and not changes and not unexpected
   trigger=card.locator('.contextual-save .trigger');expect(trigger).to_have_attribute('aria-pressed','false')
   expect(trigger).to_be_visible();expect(trigger).to_be_enabled();trigger.focus();expect(trigger).to_be_focused()
   with page.expect_response(exact_saved('PUT')) as saved:page.keyboard.press('Enter')
   assert saved.value.status==204
   expect(trigger).to_have_attribute('aria-pressed','true')
   assert customer_get('/engagement/lists')==expected_lists and changes==['PUT'] and not unexpected
   assert cart_state()==before_cart and customer_get('/orders')==orders_before
   assert page.url==base+'/#'+public_path;stable_landing();catalog_members(True)
   # Actual direct Add goes through live Catalog detail/resolve and current
   # qty1 advisory, then commits one Cart-owned local line without Order.
   direct=card.locator('.direct');direct.focus();expect(direct).to_be_focused()
   with page.expect_response(exact_detail) as resolved_detail, page.expect_response(exact_resolve) as resolved, page.expect_response(target_eligibility_response) as add_advisory, page.expect_response(exact_cart_quote) as preview_quote:
    page.keyboard.press('Enter')
   assert resolved_detail.value.status==200 and resolved_detail.value.json()==target_catalog
   assert resolved.value.status==200 and resolved.value.json()['variant']==target_catalog['variants'][0]
   assert add_advisory.value.status==200 and add_advisory.value.json()==healthy
   assert preview_quote.value.status==200
   def exact_pricing(response):
    q=response.json();assert response.status==200 and len(q['lines'])==1
    line=q['lines'][0]
    assert all(line[k]==pair[k] for k in pair) and line['quantity']==1 and line['base_unit_vnd']==target_catalog['model']['price_vnd']
    assert q['coupon'] is None and q['coupon_discount_vnd']==0 and q['regular_merchandise_vnd']==target_catalog['model']['price_vnd']
    assert q['total_vnd']==q['regular_merchandise_vnd']-q['automatic_discount_vnd']
    return q
   pricing=exact_pricing(preview_quote.value)
   preview=page.get_by_role('dialog',name='Giỏ hàng',exact=True);expect(preview).to_be_visible()
   expect(preview.locator('.preview-line')).to_have_count(1)
   pr=preview.locator('.preview-line');expect(pr).to_have_attribute('data-variant-id',variant_id)
   expect(pr.get_by_role('heading',name=target_name,exact=True)).to_be_visible();expect(pr.locator('output')).to_have_text('1')
   expect(preview.locator('.count')).to_have_text('1 sản phẩm')
   actual=cart_state();assert len(actual['cart'])==1
   line=actual['cart'][0];assert all(line[k]==v for k,v in {'id':target_id,'variantId':variant_id,'name':target_name,'quantity':1,'price':target_catalog['model']['price_vnd'],'image':original_photo['path']}.items())
   variant=target_catalog['variants'][0]
   assert line['variant']==variant['label'] and line['configuration']==variant['label'] and line.get('pack')==(variant['pack'] or None) and line.get('packDetails')==variant['pack_details']
   assert actual['orders']==before_cart['orders'] and actual['requests']==before_cart['requests']
   expect(page.get_by_role('link',name='Giỏ hàng, 1 sản phẩm',exact=True)).to_be_visible()
   assert customer_get('/engagement/lists')==expected_lists and customer_get('/orders')==orders_before
   quote_total=page.evaluate("v=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(v)",pricing['total_vnd'])
   expect(pr.locator('.price').last).to_have_text(quote_total)
   open_cart=preview.get_by_role('link',name='Xem giỏ hàng',exact=True);expect(open_cart).to_have_attribute('href','#/cart')
   open_cart.focus();expect(open_cart).to_be_focused()
   with page.expect_response(exact_cart_quote) as cart_quote:page.keyboard.press('Enter')
   cart_pricing=exact_pricing(cart_quote.value);assert cart_pricing==pricing
   expect(page).to_have_url(base+'/#/cart')
   expect(page.locator('.cartline')).to_have_count(1)
   cartline=page.locator('.cartline');expect(cartline.locator('.line-copy strong')).to_have_text(target_name)
   expect(cartline.locator('.qty output')).to_have_text('1')
   expect(cartline.locator('.line-total strong')).to_have_text(quote_total)
   assert cart_state()==actual and customer_get('/orders')==orders_before and changes==['PUT'] and not unexpected
   # Cleanup via the normal Cart owner, not manually editing local storage.
   remove=cartline.get_by_role('button',name='Xóa '+target_name,exact=True);remove.focus();expect(remove).to_be_focused();page.keyboard.press('Enter')
   expect(page.get_by_role('heading',name='Giỏ hàng đang trống',exact=True)).to_be_visible()
   assert cart_state()==before_cart and customer_get('/orders')==orders_before
   card=current_article(page);link=card.locator('h3 a');expect(link).to_have_attribute('href','#/products/'+target_slug)
   link.focus();expect(link).to_be_focused()
   with page.expect_response(exact_detail) as navigated:page.keyboard.press('Enter')
   assert navigated.value.status==200 and navigated.value.json()==target_catalog
   expect(page).to_have_url(base+'/#/products/'+target_slug)
   expect(page.get_by_role('heading',name=target_name,exact=True)).to_be_visible()
   assert_loaded_image(page.locator('.hero-photo img'),original_photo['path'],original_photo['alt'])
   card=current_article(page);trigger=card.locator('.contextual-save .trigger')
   expect(trigger).to_have_attribute('aria-pressed','true')
   trigger.focus();expect(trigger).to_be_focused()
   with page.expect_response(exact_saved('DELETE')) as unsaved:page.keyboard.press('Enter')
   assert unsaved.value.status==204;expect(trigger).to_have_attribute('aria-pressed','false')
   assert customer_get('/engagement/lists')==lists_before and customer_get('/orders')==orders_before and cart_state()==before_cart
   assert customer_get('/me')==owner and changes==['PUT','DELETE'] and not unexpected and not errors
   assert reads.count('resolve')==1 and reads.count('quote')>=2
   stable_landing();catalog_members(True);target_advisory(healthy)
   print('PASS CNT-PUB-ART-003',width,'actual signed-in Article card canonical Catalog detail/resolve/current price/qty1 availability; Engagement exact own Save/unsave, Cart-owned one line/preview/actual Cart/remove and keyboard PDP; immutable editorial/Catalog/orders/non-target owner state, no checkout/order/payment',flush=True)
  finally:customer.close()
 assert len(guidance_records)==2 and {r['node'] for r in guidance_records}=={'864:3949','864:3986'}
 for record in guidance_records:
  record['functional']='PASS_SCOPED'
  record['assertions']={'actual_available_article_reference':True,'generic_heading_and_catalog_guidance_only':True,'no_guest_capture_mutation':True,'actual_signed_in_canonical_owner_actions_separately_verified':True}
 Path('cms-article-commerce-guidance-native-evidence.json').write_text(json.dumps(guidance_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 # Normal revision-protected terminal Catalog archive; the reference remains
 # in editorial snapshots and is suppressed only by current eligibility.
 prior=current_model();assert prior['status']=='published'
 archived=staff_json('PUT',model_path,{**model_body,**{k:prior[k] for k in ('name','slug','category','description','price_vnd','stock','image','default_variant_id')},
  'revision':prior['revision'],'status':'archived'})
 assert archived['id']==target_id and archived['slug']==target_slug and archived['status']=='archived'
 assert archived['revision']==prior['revision']+1
 assert current_model()==archived
 check_withdrawal(False)
 assert current_model()==archived
 stable_landing()
 # Same genuine current reference failure, no claim of a following story when
 # there is no later prose, and no changed layout/copy on non-Article or mobile.
 for width in (390,1440):
  for path,doc,body in ((terminal_public_path,terminal_live,terminal_doc['blocks'][0]['value']),(landing_public_path,landing_live,landing_body)):
   guest_ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
   try:
    page=guest_ctx.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(guest_ctx,page)
    with page.expect_response(is_discovery_response) as read:
     page.goto(base+'/#'+path)
    exact_discovery_response(read.value)
    expect(page.get_by_role('heading',name=doc['title'],exact=True)).to_be_visible()
    expect(page.get_by_text(body,exact=True)).to_be_visible()
    warning=page.locator('.commerce-section .degraded')
    expect(warning).to_be_visible();expect(warning).to_have_text('Gợi ý sản phẩm hiện không khả dụng.')
    expect(page.locator('.article-product-unavailable-note')).to_have_count(0)
    expect(page.locator('.commerce-section .catalog-card, .commerce-section button, .commerce-section a')).to_have_count(0)
    if width==1440 and doc['kind']=='article':
     expect(warning.locator('.article-product-unavailable-title')).to_have_text('Gợi ý sản phẩm hiện không khả dụng.')
     assert warning.evaluate("e=>e.tagName==='DIV'&&e.childElementCount===1&&e.getBoundingClientRect().width===580&&!e.classList.contains('continues')")
    else:
     assert warning.evaluate("e=>e.tagName==='P'&&e.childElementCount===0&&!e.classList.contains('article-product-unavailable')")
    assert not errors and not writes,(width,doc['kind'],errors,writes)
   finally:guest_ctx.close()
  stable_landing();catalog_members(False)
 # A local deliberate transport outage, not a fabricated ready projection:
 # hold actual Catalog GETs until the genuine pending status is exposed, then
 # abort those reads and use the real retry against the archived catalog.
 guest_ctx=browser.new_context(viewport={'width':1440,'height':964},device_scale_factor=1,timezone_id='Asia/Bangkok')
 try:
  page=guest_ctx.new_page();page.set_default_timeout(12000);errors,writes=capture_browser(guest_ctx,page)
  hold=[];aborted=[];failed_catalog=[];release=[False];catalog_pattern='**/api/v1/catalog/products?*'
  def is_catalog_read(request):
   return request.method=='GET' and urlsplit(request.url).path=='/api/v1/catalog/products'
  page.on('requestfailed',lambda request:failed_catalog.append(request) if is_catalog_read(request) else None)
  def abort_catalog(route):
   request=route.request
   assert is_catalog_read(request) and request not in aborted
   aborted.append(request)
   with page.expect_event('requestfailed',predicate=lambda failed:failed==request):
    route.abort()
  def hold_catalog(route):
   assert is_catalog_read(route.request)
   if release[0]:abort_catalog(route)
   else:hold.append(route)
  page.route(catalog_pattern,hold_catalog)
  with page.expect_response(is_discovery_response) as read:
   page.goto(base+'/#'+public_path,wait_until='domcontentloaded')
  exact_discovery_response(read.value)
  expect(page.get_by_role('heading',name=content_title,exact=True)).to_be_visible()
  first_section=page.locator('.commerce-section').nth(0)
  pending=first_section.locator('.degraded[role=status]')
  expect(pending).to_have_text('Đang tải gợi ý sản phẩm…')
  expect(pending).to_be_visible();assert hold
  expect(first_section.locator('.article-product-unavailable, .article-product-unavailable-note, .catalog-card')).to_have_count(0)
  # Resolve each actual held route exactly once while interception is still
  # installed. A matching GET arriving during release is also aborted once.
  # Removing the handler first can auto-resolve outstanding browser routes.
  assert len({route.request for route in hold})==len(hold) and not failed_catalog and not aborted
  release[0]=True
  for route in hold:abort_catalog(route)
  failure=first_section.locator('.degraded[role=alert]')
  expect(failure).to_have_text('Chưa tải được gợi ý sản phẩm.')
  expect(failure).to_be_visible()
  expect(first_section.locator('.article-product-unavailable, .article-product-unavailable-note, .catalog-card')).to_have_count(0)
  retry=first_section.get_by_role('button',name='Thử lại sản phẩm',exact=True)
  expect(retry).to_be_visible();expect(retry).to_be_enabled()
  assert aborted and len(failed_catalog)==len(aborted) and set(failed_catalog)==set(aborted)
  page.unroute(catalog_pattern,hold_catalog)
  assert len(failed_catalog)==len(aborted) and set(failed_catalog)==set(aborted)
  failure_count=len(failed_catalog)
  with page.expect_response(lambda response:is_catalog_read(response.request) and parse_qs(urlsplit(response.url).query)=={'page':['1'],'limit':['12'],'sort':['relevant']}) as retry_read:
   retry.click()
  assert retry_read.value.status==200 and retry_read.value.request not in aborted
  assert all(item['id']!=target_id for item in retry_read.value.json()['items'])
  expect(first_section.locator('.article-product-unavailable-title')).to_have_text('Gợi ý sản phẩm hiện không khả dụng.')
  expect(first_section.locator('.article-product-unavailable-note')).to_have_text('Nội dung chính vẫn tiếp tục bên dưới.')
  expect(first_section.locator('.article-product-unavailable-note')).to_be_visible()
  expect(first_section.locator('[role=status],[role=alert],button,a,.catalog-card')).to_have_count(0)
  expect(page.get_by_text(separator,exact=True)).to_be_visible()
  assert_card(page.locator('.commerce-section').nth(1).locator('.catalog-card'),control_catalog,control_price)
  assert len(failed_catalog)==failure_count and len(aborted)==failure_count and not errors and not writes
 finally:guest_ctx.close()
 stable_landing();catalog_members(False)
 print('PASS W38 CMS true desktop unavailable correction','desktop 580x96 truthful later narrative only; terminal Article and Landing controls, mobile unchanged; actual pending/failure/retry distinguish ready archived warning and surviving body/control; immutable authority/no browser mutations',flush=True)
 assert len(degraded_records)==2 and {r['node'] for r in degraded_records}=={'864:4012','864:4032'}
 for record in degraded_records:
  record['functional']='PASS_SCOPED'
  record['assertions']={'real_catalog_terminal_archive':True,'public_single_product_warning_no_stale_card':True,'mixed_eligible_control_and_body_retained':True,'editorial_staff_public_discovery_unchanged':True,'no_browser_mutations':True,'desktop_bounded_truthful_reassurance_and_terminal_negative':True,'mobile_and_landing_original_single_leaf':True,'pending_failure_retry_distinct':True}
 Path('cms-degraded-product-native-evidence.json').write_text(json.dumps(degraded_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('PASS W36 CMS degraded product warning','native 1440/390 true archived product reference, exact warning only; unchanged editorial and surviving control',flush=True)
 print('PASS CNT-CAT-004','390/1440 real Catalog archive; public single degradation and retained mixed control, exact live route and discovery collection/readable parent card before/after, exact editor blockers and private preview warnings, unchanged editorial live/draft, no browser writes',flush=True)
 anon.close();ctx.close()
 # CNT-SEO-001 / CNT-ADM-EDT-006: an occupied public slug must reject
 # save without losing unsaved edits, but correction to an unused slug
 # permits a new explicit save. Publication alone changes the public route.
 for width in (390,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
  anon=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  key_slug=f'{key}-{width}'
  def collision_article(role):
   doc={'title':f'Synthetic slug owner {role} {key_slug}','slug':f'slug-owner-{role}-{key_slug}',
    'summary':'Synthetic local slug fixture','kind':'article','tags':[],
    'blocks':[{'kind':'paragraph','value':f'Synthetic original {role} body {key_slug}'}],
    'seo_title':'','seo_description':''}
   created=staff_json('POST','/admin/content',doc)
   row=staff_json('POST','/admin/content/'+created['id']+'/publish',{'revision':created['revision']})
   assert row['status']=='published' and row['has_draft_changes'] is False
   return row,doc
  a,a_doc=collision_article('a')
  b,b_doc=collision_article('b')
  assert a['id']!=b['id'] and a['slug']!=b['slug']
  a_path='/admin/content/'+a['id'];b_path='/admin/content/'+b['id']
  a_public='/content/'+a['slug'];b_public='/content/'+b['slug']
  old_a=guest_json(a_public);old_b=guest_json(b_public)
  assert old_a['id']==a['id'] and old_b['id']==b['id']
  assert old_a['blocks']==a_doc['blocks'] and old_b['blocks']==b_doc['blocks']
  new_slug=f'slug-corrected-{key_slug}'
  new_public='/content/'+new_slug
  changed_title=f'Synthetic corrected draft title {key_slug}'
  changed_summary=f'Synthetic corrected summary {key_slug}'
  changed_body=f'Synthetic corrected draft body {key_slug}'
  desired={**a_doc,'slug':new_slug,'title':changed_title,'summary':changed_summary,
   'blocks':[{'kind':'paragraph','value':changed_body}]}
  occupied={**desired,'slug':b['slug']}
  def assert_discovery(a_expected):
   rows=guest_json('/content')
   assert [r for r in rows if r['id']==a['id'] or r['slug'] in (a['slug'],new_slug)]==[a_expected]
   assert [r for r in rows if r['id']==b['id'] or r['slug']==b['slug']]==[old_b]
  def old_live_unchanged():
   assert guest_json(a_public)==old_a and guest_json(b_public)==old_b
   assert anon.request.get(base+'/api/v1'+new_public).status==404
   assert_discovery(old_a)
   assert staff_json('GET',b_path)==b
  old_live_unchanged()
  p=ctx.new_page();guest=anon.new_page()
  p.set_default_timeout(12000);guest.set_default_timeout(12000)
  errors=[];writes=[]
  for current_page in (p,guest):current_page.on('pageerror',lambda e:errors.append(str(e)))
  readonly_posts={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
  def observe(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly_posts):
    writes.append((req.method,path,req.post_data_json))
  p.on('request',observe);guest.on('request',observe)
  def public_page(path,doc=None):
   def list_get(response):return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/content'
   with guest.expect_response(list_get) as list_response:
    if guest.url==base+'/#'+path:guest.reload()
    else:guest.goto(base+'/#'+path)
   assert list_response.value.status==200
   if doc is None:
    expect(guest.get_by_role('heading',name='Nội dung không khả dụng',exact=True)).to_be_visible()
    expect(guest.get_by_role('link',name='Trở lại Ý tưởng',exact=True)).to_be_visible()
    expect(guest.get_by_text(changed_body,exact=True)).to_have_count(0)
   else:
    expect(guest.get_by_role('heading',name=doc['title'],exact=True)).to_be_visible()
    expect(guest.get_by_text(doc['blocks'][0]['value'],exact=True)).to_be_visible()
  def matches(method,path):
   return lambda response:response.request.method==method and urlsplit(response.url).path=='/api/v1'+path
  p.goto(base+'/#'+a_path)
  title_field=p.get_by_label('Tiêu đề',exact=True)
  slug_field=p.get_by_label('Slug (đường dẫn công khai)',exact=True)
  summary_field=p.get_by_label('Giới thiệu',exact=True)
  expect(title_field).to_have_value(a['title']);expect(slug_field).to_have_value(a['slug'])
  p.get_by_role('button',name='Sửa khối 1',exact=True).click()
  active=p.locator('.active-block textarea')
  expect(active).to_have_value(a_doc['blocks'][0]['value'])
  title_field.fill(changed_title);summary_field.fill(changed_summary);active.fill(changed_body)
  slug_field.fill(b['slug'])
  save=p.get_by_role('button',name='Lưu bản nháp',exact=True)
  expect(save).to_be_enabled()
  with p.expect_response(matches('PUT',a_path)) as rejected:save.click()
  assert rejected.value.status==409 and rejected.value.json()=={'error':'Slug đã thuộc về nội dung khác.'}
  alert=p.locator('.operation-error[role=alert]')
  expect(alert.get_by_text('Slug đã thuộc về nội dung khác.',exact=True)).to_be_visible()
  def assert_local(slug):
   expect(title_field).to_have_value(changed_title)
   expect(summary_field).to_have_value(changed_summary)
   expect(slug_field).to_have_value(slug)
   expect(active).to_be_visible();expect(active).to_have_value(changed_body)
  assert_local(b['slug'])
  expected=[('PUT','/api/v1'+a_path,{**occupied,'revision':a['revision']})]
  assert writes==expected and staff_json('GET',a_path)==a
  old_live_unchanged();public_page(a_public,old_a);public_page(b_public,old_b);public_page(new_public)
  assert writes==expected and not errors
  # Correction must not discard/reload the current editor or retry automatically.
  slug_field.fill(new_slug);assert_local(new_slug)
  assert writes==expected and staff_json('GET',a_path)==a
  old_live_unchanged()
  print('PROBE CNT-SEO-001/CNT-ADM-EDT-006',width,'actual occupied slug409 exact reason, unsaved entered fields retained, both snapshots unchanged; corrected unique slug and explicit save enabled:',save.is_enabled(),flush=True)
  expect(save).to_be_enabled()
  with p.expect_response(matches('PUT',a_path)) as saved_response:save.click()
  assert saved_response.value.status==200
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  saved=saved_response.value.json()
  assert saved['id']==a['id'] and saved['revision']==a['revision']+1 and saved['status']=='published'
  assert saved['has_draft_changes'] is True and all(saved[k]==v for k,v in desired.items())
  assert staff_json('GET',a_path)==saved
  expected.append(('PUT','/api/v1'+a_path,{**desired,'revision':a['revision']}))
  assert writes==expected
  old_live_unchanged()
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
  expect(p.get_by_role('heading',name=changed_title,exact=True)).to_be_visible()
  expect(p.get_by_text(changed_body,exact=True)).to_be_visible()
  expect(p.get_by_text(changed_summary,exact=True)).to_be_visible()
  old_live_unchanged();public_page(a_public,old_a);public_page(new_public)
  # Actual same saved dirty draft, private preview route and complete generic
  # privacy notice; the public identity and old live record are unchanged.
  assert p.url==base+'/#'+a_path+'/preview'
  private_staff=staff_json('GET','/admin/content');private_public=guest_json('/content')
  assert staff_json('GET',a_path)==saved and writes==expected and not errors
  record=private_preview_capture(browser,p,width,a_path+'/preview')
  assert staff_json('GET','/admin/content')==private_staff and guest_json('/content')==private_public
  old_live_unchanged();assert staff_json('GET',a_path)==saved and writes==expected and not errors
  # Genuine keyboard traversal and Enter on the actual canonical Back link,
  # without activating any other action. The separate old pointer flow remains.
  back=p.get_by_role('link',name='Quay lại bản nháp')
  expect(back).to_have_attribute('href','#'+a_path)
  for _ in range(60):
   if back.evaluate('e=>document.activeElement===e'):break
   p.keyboard.press('Tab')
  expect(back).to_be_focused();p.keyboard.press('Enter')
  expect(title_field).to_have_value(changed_title);expect(slug_field).to_have_value(new_slug)
  assert p.url==base+'/#'+a_path and staff_json('GET',a_path)==saved
  assert staff_json('GET','/admin/content')==private_staff and guest_json('/content')==private_public
  old_live_unchanged();assert writes==expected and not errors
  p.get_by_role('link',name='Xem trước bản đã lưu').click()
  expect(p.get_by_role('heading',name=changed_title,exact=True)).to_be_visible()
  expect(p.get_by_text(changed_body,exact=True)).to_be_visible()
  expect(p.locator('.content-reading > p.mode')).to_have_text('Bản xem trước riêng tư · Chưa thay đổi trang công khai')
  assert p.url==base+'/#'+a_path+'/preview' and staff_json('GET',a_path)==saved
  old_live_unchanged();assert writes==expected and not errors
  record['functional']='PASS_SCOPED'
  record['assertions']={'actual_saved_dirty_preview':True,'old_public_detail_and_discovery_unchanged':True,'new_private_slug_public404':True,'keyboard_canonical_back_no_write':True,'exact_staff_and_public_authority_unchanged':True}
  private_preview_records.append(record)
  print('PASS W42 private draft preview notice',width,'actual saved dirty staff preview, generic status only, canonical keyboard Back, exact stored and prior public authority unchanged, no extra write',flush=True)
  p.get_by_role('link',name='Quay lại bản nháp').click()
  expect(title_field).to_have_value(changed_title);expect(slug_field).to_have_value(new_slug)
  assert writes==expected
  publish=p.get_by_role('button',name='Xuất bản ngay',exact=True)
  publish.click();expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  assert writes==expected;old_live_unchanged()
  with p.expect_response(matches('POST',a_path+'/publish')) as published:
   p.get_by_role('button',name='Xác nhận',exact=True).click()
  assert published.value.status==200
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật trạng thái xuất bản.')).to_be_visible()
  live=published.value.json()
  assert live['id']==a['id'] and live['revision']==saved['revision']+1 and live['status']=='published'
  assert live['has_draft_changes'] is False and all(live[k]==v for k,v in desired.items())
  assert staff_json('GET',a_path)==live and staff_json('GET',b_path)==b
  expected.append(('POST','/api/v1'+a_path+'/publish',{'revision':saved['revision']}))
  new_live=guest_json(new_public)
  assert new_live['id']==a['id'] and all(new_live[k]==v for k,v in desired.items())
  assert anon.request.get(base+'/api/v1'+a_public).status==404
  assert guest_json(b_public)==old_b;assert_discovery(new_live)
  public_page(new_public,new_live);public_page(a_public);public_page(b_public,old_b)
  assert writes==expected and not errors,(width,errors)
  print('PASS CNT-SEO-001/CNT-ADM-EDT-006',width,'actual occupied slug409, same editor correction and explicit save, private preview and immutable old public until confirmed publish, new live old unavailable, occupied owner unchanged',flush=True)
  ctx.close();anon.close()
 browser.close()
 assert len(version_records)==2 and {r['node'] for r in version_records}=={'864:7077','864:6124'}
 Path('cms-version-native-evidence.json').write_text(json.dumps(version_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 assert len(private_preview_records)==2 and {r['node'] for r in private_preview_records}=={'864:6713','864:6714'}
 Path('cms-private-preview-notice-native-evidence.json').write_text(json.dumps(private_preview_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
