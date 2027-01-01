"""Actual Saved create/owner empty states on an isolated loopback fixture.
Source tier: corroborated derived components, mobile source includes own illustrative header.
No share, checkout, order or review action."""
import os,json,pathlib,hashlib
from urllib.parse import urlsplit,quote
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1';rows=[]
# Native default-empty component source pair; the mobile export includes a
# 64px illustrative GRIP/Menu header outside the live saved-list body.
REPO=pathlib.Path(__file__).resolve().parents[2]
SOURCE={
 1440:('1004:10478','State-Saved-Lists-Empty-default-list-Desktop__1004-10478.svg','b70ea387492b4ee6a2f8d6286bb30d1b71b6fb66',(720,520),0,(40,382,184,40)),
 390:('1004:10486','State-Saved-Lists-Empty-default-list-Mobile__1004-10486.svg','bf859a8f7110f6c970fc0a37a6d7fe035e257a91',(390,620),64,(20,472,174,40)),
}
native_evidence=[]
def png_evidence(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=1024*1024
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def source_capture(browser,width):
 node,name,blob,canvas,top,cta=SOURCE[width];path=REPO/'figma/08-module-engagement/public-saved-lists-preserve-and-organize-purchas'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native default empty reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 for part,(x,y,w,h),fill,stroke,radius in [('panel',(0,0,*canvas),'#FFFDF9','#D9D0C5',13.5),('cta',cta,'#805F24','#805F24',8.5)]:
  def matches(r):return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,radius)
  assert sum(matches(r) and r.get('fill')==fill for r in rects)==1,part
  assert sum(matches(r) and r.get('stroke')==stroke for r in rects)==1,part
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 crop={'x':0,'y':top,'width':canvas[0],'height':canvas[1]-top}
 out=pathlib.Path(f'default-empty-{width}-source.png')
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==[crop['width'],crop['height']]
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_cta_body':[cta[0],cta[1]-top,cta[2],cta[3]],'source_shell_excluded':bool(top)}
def default_authority(ctx):
 response=ctx.get(A+'/engagement/lists');assert response.status==200
 all_lists=response.json();default=next(r for r in all_lists if r['id']=='default')
 assert default['is_default'] and default['selections']==[] and default['items']==[] and default['share_ref'] is None
 return all_lists
def capture_default(width,p,panel,cta,source):
 assert p.viewport_size=={'width':width,'height':900} and p.evaluate('devicePixelRatio')==1
 assert p.url==W+'/#/saved?list=default&manage=1'
 expect(cta).not_to_be_focused()
 assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
 cta_box=rect(cta,panel);assert [cta_box[k] for k in ('x','y','width','height')]==source['source_cta_body']
 box=rect(panel);assert [box['width'],box['height']]==source['source_png']['dimensions']
 def colors(loc):return loc.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius}}')
 panel_style=colors(panel);cta_style=colors(cta)
 assert panel_style['bg']=='rgb(255, 253, 249)' and panel_style['border']=='rgb(217, 208, 197)'
 assert cta_style['bg']=='rgb(128, 95, 36)' and cta_style['fg']=='rgb(255, 253, 249)'
 p.evaluate('document.fonts.ready');out=pathlib.Path(f'default-empty-{width}-actual.png')
 panel.screenshot(path=str(out),animations='disabled');actual=png_evidence(out)
 assert actual['dimensions']==source['source_png']['dimensions']
 return {'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':'/saved?list=default&manage=1','fixture':'synthetic signed-in owner default empty private list; named lists not part of this component scope','state':'default empty, CTA not focused','viewport':[width,900],'dpr':1,'actual_panel':box,'actual_cta':cta_box,'panel_style':panel_style,'cta_style':cta_style,'scope':'default empty body only; illustrative mobile source GRIP/Menu header and its top border excluded; source mobile helper/privacy shorter than actual safety copy; not pixel/full-page verdict','revision':os.environ.get('GITHUB_SHA','local')}
# Native named-list-create source pair: the reference shows the exact valid
# value Góc đọc with enabled gold Create, not the initial blank disabled state.
CREATE_SOURCE={
 1440:('1004:10560','State-Saved-Lists-Create-named-list-Desktop-720__1004-10560.svg','2b8fdd7041401e859137023d292f22174604a6b5',(720,520),0,(40,194,440,44),(40,382,110,40),(166,382,154,40)),
 390:('1004:10572','State-Saved-Lists-Create-named-list-Mobile-390__1004-10572.svg','fa5a3c29e9d54fce496ae563ddec43e429350af6',(390,620),64,(20,238,350,40),(20,454,100,40),(136,454,150,40)),
}
native_create_evidence=[]
def create_source_capture(browser,width):
 node,name,blob,canvas,top,field,cancel,submit=CREATE_SOURCE[width]
 path=REPO/'figma/08-module-engagement/public-saved-lists-preserve-and-organize-purchas'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native create reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 specs=[('panel',(0,0,*canvas),'#FFFDF9','#D9D0C5',13.5),('input',field,'#F1ECE4','#D9D0C5',8.5),('cancel',cancel,'#F1ECE4','#D9D0C5',8.5),('submit',submit,'#805F24','#805F24',8.5)]
 for part,(x,y,w,h),fill,stroke,radius in specs:
  def matches(r):return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,radius)
  assert sum(matches(r) and r.get('fill')==fill for r in rects)==1,part
  assert sum(matches(r) and r.get('stroke')==stroke for r in rects)==1,part
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 crop={'x':0,'y':top,'width':canvas[0],'height':canvas[1]-top};out=pathlib.Path(f'saved-create-{width}-source.png')
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==[crop['width'],crop['height']]
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_control_body':{part:[box[0],box[1]-top,box[2],box[3]] for part,box,*_ in specs[1:]},'source_shell_excluded':bool(top)}
def capture_create(width,p,dialog,field,cancel,submit,source):
 assert p.viewport_size=={'width':width,'height':900} and p.evaluate('devicePixelRatio')==1
 assert p.url==W+'/#/saved?list=default&manage=1'
 expect(field).to_have_value('Góc đọc');expect(submit).to_be_enabled()
 for control in (field,cancel,submit):
  expect(control).not_to_be_focused();assert not control.evaluate('(e)=>e.matches(":focus-visible")')
 box=rect(dialog);assert [box['width'],box['height']]==source['source_png']['dimensions']
 controls={'input':field,'cancel':cancel,'submit':submit}
 actual={part:[bounds[k] for k in ('x','y','width','height')] for part,bounds in ((part,rect(control,dialog)) for part,control in controls.items())}
 expected={part:list(bounds) for part,bounds in source['source_control_body'].items()}
 # Exact prior main #1095 desktop input sits 1px above the outlined SVG.
 if width==1440:expected['input'][1]-=1
 assert actual==expected,(actual,expected)
 def colors(loc):return loc.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius}}')
 panel_style=colors(dialog);control_styles={part:colors(control) for part,control in controls.items()}
 assert panel_style['bg']=='rgb(255, 253, 249)' and panel_style['border']=='rgb(217, 208, 197)'
 for part in ('input','cancel'):
  assert control_styles[part]['bg']=='rgb(241, 236, 228)' and control_styles[part]['border']=='rgb(217, 208, 197)'
 assert control_styles['submit']['bg']=='rgb(128, 95, 36)' and control_styles['submit']['fg']=='rgb(255, 253, 249)'
 p.evaluate('document.fonts.ready');out=pathlib.Path(f'saved-create-{width}-actual.png')
 dialog.screenshot(path=str(out),animations='disabled');rendered=png_evidence(out)
 assert rendered['dimensions']==source['source_png']['dimensions']
 return {'node':source['node'],'source_evidence':source,'actual_png':rendered,'route_template':'/saved?list=default&manage=1','fixture':'synthetic signed-in owner, actual unused input Góc đọc, Create enabled; no named list created yet; same unsubmitted dialog at both widths','state':'create dialog filled, neutral focus','viewport':[width,900],'dpr':1,'actual_dialog':box,'actual_controls':actual,'panel_style':panel_style,'control_styles':control_styles,'scope':'filled native create dialog body; desktop input y minus 1px versus source; illustrative mobile source header and top border excluded and mobile helper shorter; not pixel/full-page verdict','revision':os.environ.get('GITHUB_SHA','local')}
# Named-empty source pair both show the real Phòng khách list, not the
# earlier Góc đọc desktop fixture. Capture that same mobile-created list
# across widths; never create a second list just to match a screenshot.
NAMED_SOURCE={
 1440:('1013:11188','State-Saved-Lists-Empty-named-list-Desktop-720__1013-11188.svg','e9207b5a60b4fbec2a4b0f6a93c50f873c7af587',(720,520),0,(40,382,184,40)),
 390:('1013:11196','State-Saved-Lists-Empty-named-list-Mobile-390__1013-11196.svg','0ee5a706711943e30f1edb3a0337b589718a90d1',(390,620),64,(20,472,174,40)),
}
native_named_evidence=[]
def named_source_capture(browser,width):
 node,name,blob,canvas,top,cta=NAMED_SOURCE[width]
 path=REPO/'figma/08-module-engagement/public-saved-lists-preserve-and-organize-purchas'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native named-empty reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 for part,(x,y,w,h),fill,stroke,radius in [('panel',(0,0,*canvas),'#FFFDF9','#D9D0C5',13.5),('cta',cta,'#805F24','#805F24',8.5)]:
  def matches(r):return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,radius)
  assert sum(matches(r) and r.get('fill')==fill for r in rects)==1,part
  assert sum(matches(r) and r.get('stroke')==stroke for r in rects)==1,part
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 crop={'x':0,'y':top,'width':canvas[0],'height':canvas[1]-top};out=pathlib.Path(f'named-empty-{width}-source.png')
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==[crop['width'],crop['height']]
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_cta_body':[cta[0],cta[1]-top,cta[2],cta[3]],'source_shell_excluded':bool(top)}
def named_authority(ctx,ident):
 response=ctx.get(A+'/engagement/lists');assert response.status==200
 all_lists=response.json();named=next(r for r in all_lists if r['id']==ident)
 assert named['name']=='Phòng khách' and not named['is_default'] and named['selections']==[] and named['items']==[] and named['share_ref'] is None
 return all_lists
def capture_named(width,p,region,cta,source,ident):
 assert p.viewport_size=={'width':width,'height':900} and p.evaluate('devicePixelRatio')==1
 assert p.url==W+'/#/saved?list='+quote(ident,safe='')
 rail=p.get_by_role('navigation',name='Danh sách').locator('a[href="#/saved?list='+quote(ident,safe='')+'"]')
 expect(rail).to_have_attribute('aria-current','page')
 expect(region.get_by_role('heading',name='Phòng khách',exact=True)).to_be_visible()
 expect(region.get_by_text('DANH SÁCH CÓ TÊN',exact=True)).to_be_visible()
 expect(region.get_by_text('Chưa có sản phẩm trong danh sách này',exact=True)).to_be_visible()
 expect(region.get_by_text('Thêm sản phẩm từ cửa hàng vào danh sách “Phòng khách”.',exact=True)).to_be_visible()
 expect(region.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
 expect(cta).not_to_be_focused();assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
 cta_box=rect(cta,region);assert [cta_box[k] for k in ('x','y','width','height')]==source['source_cta_body']
 box=rect(region);assert [box['width'],box['height']]==source['source_png']['dimensions']
 def colors(loc):return loc.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius}}')
 panel_style=colors(region);cta_style=colors(cta)
 assert panel_style['bg']=='rgb(255, 253, 249)' and panel_style['border']=='rgb(217, 208, 197)'
 assert cta_style['bg']=='rgb(128, 95, 36)' and cta_style['fg']=='rgb(255, 253, 249)'
 p.evaluate('document.fonts.ready');out=pathlib.Path(f'named-empty-{width}-actual.png')
 region.screenshot(path=str(out),animations='disabled');actual=png_evidence(out)
 assert actual['dimensions']==source['source_png']['dimensions']
 return {'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':'/saved?list=<synthetic-list>','fixture':'synthetic signed-in owner, real newly created Phòng khách named private empty list; same created list at both widths','state':'named private empty body, CTA not focused','viewport':[width,900],'dpr':1,'actual_panel':box,'actual_cta':cta_box,'panel_style':panel_style,'cta_style':cta_style,'scope':'named empty body only; illustrative mobile source GRIP/Menu header and its top border excluded; mobile source helper/privacy shorter than actual safety copy; not pixel/full-page verdict','revision':os.environ.get('GITHUB_SHA','local')}
def rect(loc,parent=None):
 r=loc.bounding_box();assert r
 if parent:
  q=parent.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def owner_lists(ctx):return ctx.get(A+'/engagement/lists').json()
def fits(p):assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);sources={width:source_capture(b,width) for width in (1440,390)};create_sources={width:create_source_capture(b,width) for width in (1440,390)};named_sources={width:named_source_capture(b,width) for width in (1440,390)};c=b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1);p=c.new_page();p.set_default_timeout(15000);writes=[];errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:writes.append((r.method,r.url.split('/api/v1',1)[-1])) if '/api/v1/engagement/lists' in r.url and r.method not in ('GET','HEAD','OPTIONS') else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 created=[]
 for width in (1440,390):
  p.set_viewport_size({'width':width,'height':900});p.goto(W+'/#/saved?list=default&manage=1')
  panel=p.get_by_role('region',name='Danh sách đã lưu',exact=True);expect(panel).to_be_visible()
  expect(panel.get_by_text('DANH SÁCH MẶC ĐỊNH',exact=True)).to_be_visible();expect(panel.get_by_text('Chưa có sản phẩm đã lưu',exact=True)).to_be_visible()
  expect(panel.get_by_text('Danh sách riêng tư theo mặc định.',exact=True)).to_be_visible()
  cta=panel.get_by_role('link',name='Khám phá sản phẩm',exact=True);expect(cta).to_have_attribute('href','#/catalog')
  expected_size=(720,520) if width==1440 else (390,556)
  assert (rect(panel)['width'],rect(panel)['height'])==expected_size
  assert rect(cta)['height']==40;fits(p)
  rows.append({'width':width,'state':'empty_default','source':'1004:10478' if width==1440 else '1004:10486','panel':rect(panel),'heading':rect(panel.locator('h2'),panel),'eyebrow':rect(panel.locator('.state-eyebrow'),panel),'privacy':rect(panel.locator('.state-privacy'),panel),'cta':rect(cta,panel)})
  before_default=default_authority(c.request);default_start=len(writes)
  # The route may retain navigation focus. Establish the reference's default
  # unfocused CTA through real keyboard traversal to the preceding owner
  # management control, which is outside the captured default-empty body.
  share_control=p.locator('.list-management').get_by_role('button',name='Chia sẻ',exact=True)
  expect(share_control).to_be_visible();expect(share_control).to_be_enabled()
  cta.focus();expect(cta).to_be_focused();p.keyboard.press('Shift+Tab')
  expect(share_control).to_be_focused();expect(cta).not_to_be_focused()
  assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
  native_row=capture_default(width,p,panel,cta,sources[width])
  expect(share_control).to_be_focused();expect(cta).not_to_be_focused()
  assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
  native_row.update({'capture_focus_target':'Chia sẻ (outside body crop)','capture_cta_focused':False,'capture_cta_focus_visible':False,'capture_keyboard_shift_tab':True})
  with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/catalog/products') as opened_catalog:
   p.keyboard.press('Tab');expect(cta).to_be_focused();p.keyboard.press('Enter')
  p.wait_for_url('**/#/catalog')
  catalog_response=opened_catalog.value;assert catalog_response.ok
  total=catalog_response.json()['total'];expect(p.locator('.toolbar p')).to_have_text(str(total)+' sản phẩm')
  assert len(writes)==default_start and default_authority(c.request)==before_default
  native_row.update({'catalog_keyboard_enter':True,'cta_keyboard_focus_restored':True,'actual_catalog_get':True,'default_empty_authority_unchanged':True,'no_engagement_writes':True});native_evidence.append(native_row)
  p.goto(W+'/#/saved?list=default&manage=1')
  expect(panel).to_be_visible();expect(panel.get_by_text('Chưa có sản phẩm đã lưu',exact=True)).to_be_visible()
  expect(panel.get_by_text('Danh sách riêng tư theo mặc định.',exact=True)).to_be_visible()
  assert default_authority(c.request)==before_default and len(writes)==default_start
  trigger=p.get_by_role('button',name='+ Tạo danh sách',exact=True);expect(trigger).to_be_enabled();trigger.focus();p.keyboard.press('Enter')
  dialog=p.get_by_role('dialog',name='Tạo danh sách mới',exact=True);expect(dialog).to_be_visible();field=dialog.get_by_label('Tên danh sách',exact=True);expect(field).to_be_focused()
  expect(dialog.get_by_text('Riêng tư theo mặc định',exact=True)).to_be_visible()
  cancel=dialog.get_by_role('button',name='Hủy',exact=True);submit=dialog.get_by_role('button',name='Tạo danh sách',exact=True);expect(submit).to_be_disabled()
  assert dialog.get_by_role('button').all_text_contents()==['Hủy','Tạo danh sách']
  assert (rect(dialog)['width'],rect(dialog)['height'])==expected_size
  assert rect(field)['height']==(44 if width==1440 else 40)
  assert rect(cancel)['height']==rect(submit)['height']==40;fits(p)
  rows.append({'width':width,'state':'create','source':'1004:10560' if width==1440 else '1004:10572','panel':rect(dialog),'heading':rect(dialog.get_by_role('heading'),dialog),'eyebrow':rect(dialog.locator('.state-eyebrow'),dialog),'input':rect(field,dialog),'privacy':rect(dialog.locator('.state-privacy'),dialog),'cancel':rect(cancel,dialog),'submit':rect(submit,dialog),'initial_focus':'Tên danh sách'})
  p.screenshot(path=f'{width}-create.png',full_page=True)
  starts=len(writes);before_create=default_authority(c.request)
  # Capture both widths before the first named-list creation: the source's
  # valid name Góc đọc must still be unused for this owner at both widths.
  create_rows=[]
  if width==1440:
   assert len(before_create)==1 and not any(r['name'].casefold()=='Góc đọc'.casefold() for r in before_create)
   expect(field).to_have_value('');field.fill('Góc đọc');expect(field).to_have_value('Góc đọc');expect(submit).to_be_enabled();expect(field).to_be_focused()
   expect(share_control).to_be_visible();expect(share_control).to_be_enabled()
   p.keyboard.press('Shift+Tab');expect(share_control).to_be_focused()
   for capture_width in (1440,390):
    p.set_viewport_size({'width':capture_width,'height':900})
    expect(dialog).to_be_visible();expect(field).to_have_value('Góc đọc');expect(submit).to_be_enabled()
    expect(share_control).to_be_visible();expect(share_control).to_be_enabled();expect(share_control).to_be_focused()
    create_native=capture_create(capture_width,p,dialog,field,cancel,submit,create_sources[capture_width])
    expect(share_control).to_be_focused()
    for control in (field,cancel,submit):
     expect(control).not_to_be_focused();assert not control.evaluate('(e)=>e.matches(":focus-visible")')
    assert len(writes)==starts and default_authority(c.request)==before_create
    create_native.update({'blank_disabled_before_fill':True,'valid_unused_name_before_any_create':True,'capture_focus_target':'Chia sẻ (outside dialog crop)','capture_controls_focus_visible':False,'capture_keyboard_shift_tab':True,'same_unsubmitted_dialog_both_widths':True,'no_engagement_writes_during_capture':True})
    create_rows.append(create_native)
   p.set_viewport_size({'width':width,'height':900})
   expect(dialog).to_be_visible();expect(field).to_have_value('Góc đọc');expect(submit).to_be_enabled()
   expect(share_control).to_be_focused();p.keyboard.press('Tab');expect(field).to_be_focused()
  field.fill('QA Hủy');p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused();assert len(writes)==starts
  assert default_authority(c.request)==before_create
  for create_native in create_rows:
   create_native.update({'field_keyboard_focus_restored':True,'escape_cancel_no_write':True,'authority_unchanged_after_escape':True,'opener_focus_restored':True});native_create_evidence.append(create_native)
  trigger.click();expect(field).to_be_focused();field.fill('QA Hủy');cancel.click();expect(dialog).to_have_count(0);expect(trigger).to_be_focused();assert len(writes)==starts
  trigger.click();name='Góc đọc' if width==1440 else 'Phòng khách';field.fill(name);expect(submit).to_be_enabled()
  p.keyboard.press('Tab');expect(cancel).to_be_focused();p.keyboard.press('Tab');expect(submit).to_be_focused();p.keyboard.press('Enter')
  p.wait_for_url('**/#/saved?list=*');region=p.get_by_role('region',name=name,exact=True);expect(region).to_be_visible()
  expect(region.get_by_text('DANH SÁCH CÓ TÊN',exact=True)).to_be_visible();expect(region.get_by_text('Chưa có sản phẩm trong danh sách này',exact=True)).to_be_visible()
  expect(region.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
  row=next(x for x in owner_lists(c.request) if x['name']==name);assert row['selections']==[] and row['share_ref'] is None;created.append(row['id'])
  assert writes[starts:]==[('POST','/engagement/lists')]
  cta=region.get_by_role('link',name='Khám phá sản phẩm',exact=True);assert (rect(region)['width'],rect(region)['height'])==expected_size
  rows.append({'width':width,'state':'empty_named','source':'1013:11188' if width==1440 else '1013:11196','source_title_matches':name=='Phòng khách','scope':'legacy geometry only; separate exact named list evidence','panel':rect(region),'heading':rect(region.locator('h2'),region),'privacy':rect(region.locator('.state-privacy'),region),'cta':rect(cta,region),'escape_and_cancel_zero_POST':True,'focus_return':True,'explicit_create_exact_one_POST':True,'private_empty':True})
  p.screenshot(path=f'{width}-empty-named.png',full_page=True)
  if width==390:
   # Both source exports depict Phòng khách. Re-use this actual mobile-created
   # list and preserve the earlier Góc đọc list and all owner authority.
   ident=row['id'];assert name=='Phòng khách' and len(created)==2 and created[1]==ident
   named_before=named_authority(c.request,ident);named_start=len(writes)
   assert len(named_before)==3 and any(r['id']==created[0] and r['name']=='Góc đọc' for r in named_before)
   manage_control=p.locator('.list-head').get_by_role('button',name='Xem danh sách',exact=True)
   expect(manage_control).to_be_visible();expect(manage_control).to_be_enabled();expect(manage_control).to_have_attribute('aria-expanded','false')
   cta.focus();expect(cta).to_be_focused();p.keyboard.press('Shift+Tab');expect(manage_control).to_be_focused()
   captures=[]
   for capture_width in (390,1440):
    p.set_viewport_size({'width':capture_width,'height':900})
    expect(manage_control).to_be_visible();expect(manage_control).to_be_enabled();expect(manage_control).to_be_focused();expect(manage_control).to_have_attribute('aria-expanded','false')
    native=capture_named(capture_width,p,region,cta,named_sources[capture_width],ident)
    expect(manage_control).to_be_focused();expect(cta).not_to_be_focused();assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
    assert named_authority(c.request,ident)==named_before and len(writes)==named_start
    native.update({'capture_focus_target':'Xem danh sách (outside body crop)','capture_cta_focused':False,'capture_cta_focus_visible':False,'capture_keyboard_shift_tab':True,'same_created_list_both_widths':True,'no_engagement_writes_during_capture':True})
    captures.append(native)
   p.set_viewport_size({'width':width,'height':900})
   expect(region).to_be_visible();expect(manage_control).to_be_focused();expect(manage_control).to_have_attribute('aria-expanded','false')
   with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/catalog/products') as opened_named_catalog:
    p.keyboard.press('Tab');expect(cta).to_be_focused();p.keyboard.press('Enter')
   p.wait_for_url('**/#/catalog');catalog_response=opened_named_catalog.value;assert catalog_response.ok
   total=catalog_response.json()['total'];expect(p.locator('.toolbar p')).to_have_text(str(total)+' sản phẩm')
   assert named_authority(c.request,ident)==named_before and len(writes)==named_start
   for native in captures:
    native.update({'cta_keyboard_focus_restored':True,'catalog_keyboard_enter':True,'actual_catalog_get':True,'all_saved_authority_unchanged':True,'no_engagement_writes':True});native_named_evidence.append(native)
  else:
   cta.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/catalog')
 # Preserve independently tested R26 delete behavior; only a fake named list is removed.
 p.goto(W+'/#/saved?list='+created[0]+'&manage=1')
 trigger=p.locator('.list-management').get_by_role('button',name='Xóa danh sách',exact=True);expect(trigger).to_be_enabled();trigger.click()
 dialog=p.get_by_role('dialog',name='Xóa danh sách “Góc đọc”?',exact=True);expect(dialog).to_be_visible();cancel=dialog.get_by_role('button',name='Hủy',exact=True);expect(cancel).to_be_focused()
 p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
 assert len(writes)==2
 trigger.click();dialog.get_by_role('button',name='Xóa danh sách',exact=True).click();p.wait_for_url('**/#/saved');after=owner_lists(c.request)
 assert len(after)==2 and any(x['id']=='default' and x['selections']==[] for x in after) and any(x['id']==created[1] and x['selections']==[] for x in after)
 assert writes==[('POST','/engagement/lists'),('POST','/engagement/lists'),('DELETE','/engagement/lists/'+created[0])] and not errors
 rows.append({'state':'delete regression','default_empty_unchanged':True,'other_named_empty_unchanged':True,'exact_one_delete':True,'escape_restores_focus':True})
 c.close();b.close()
print(json.dumps(rows,ensure_ascii=False,indent=2));pathlib.Path('saved-create-r30-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
pathlib.Path('default-empty-native-evidence.json').write_text(json.dumps(native_evidence,ensure_ascii=False,indent=2)+'\n')
pathlib.Path('saved-create-native-evidence.json').write_text(json.dumps(native_create_evidence,ensure_ascii=False,indent=2)+'\n')
pathlib.Path('named-empty-native-evidence.json').write_text(json.dumps(native_named_evidence,ensure_ascii=False,indent=2)+'\n')
