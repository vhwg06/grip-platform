"""Owner local share-panel presence/layout and enable/revoke only.
Never inspect href/token, copy to clipboard, open a share link, or use a recipient."""
import os,json,pathlib,hashlib,math
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1';rows=[]
def rect(loc,relative=None):
 r=loc.bounding_box();assert r
 if relative:
  q=relative.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def fits(p):assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
REPO=pathlib.Path(__file__).resolve().parents[2]
PRIVATE_SOURCES={
 1440:('1001:9466','State-Share-settings-Private-by-default-Desktop-720__1001-9466.svg','46e3b221d9143917f153efea0ec419505eaf49ad',(720,520)),
 390:('1001:9468','State-Share-settings-Private-by-default-Mobile-390__1001-9468.svg','329dfc9bf2f0d4de2b14f47a22a03adc36ab119a',(390,620)),
}
def native_png(path):
 data=path.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def private_source(browser,w):
 node,name,blob,canvas=PRIVATE_SOURCES[w]
 path=REPO/'figma/08-module-engagement/public-saved-lists-preserve-and-organize-purchas'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
  assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
  out=pathlib.Path(f'saved-private-share-{w}-source.png');page.screenshot(path=str(out),animations='disabled',omit_background=True)
  rendered=native_png(out);assert rendered['dimensions']==list(canvas)
  return {'node':node,'source_blob':blob,'source_file':str(path.relative_to(REPO)),'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':{'x':0,'y':0,'width':canvas[0],'height':canvas[1]},'source_png':rendered}
 finally:ctx.close()
def private_authority(c,ident):
 # Only synthetic owner readback before enable/after revoke. No token, link,
 # or clipboard access; verify target's share reference is absent, never read it when enabled.
 response=c.request.get(A+'/engagement/lists');assert response.status==200
 lists=response.json();assert isinstance(lists,list)
 matches=[v for v in lists if v['id']==ident];assert len(matches)==1
 target=matches[0];assert target['name']=='Góc đọc' and target['is_default'] is False and target['share_ref'] is None
 assert target['items']==[] and target['selections']==[]
 return [{k:v[k] for k in ('id','name','is_default','items','selections')} for v in lists]
def capture_private(p,c,ident,w,source,authority,trigger,writes):
 private=p.get_by_role('region',name='Chia sẻ danh sách',exact=True);expect(private).to_be_visible();expect(trigger).to_be_focused();expect(trigger).to_have_attribute('aria-expanded','true')
 assert p.viewport_size=={'width':w,'height':900} and p.evaluate('devicePixelRatio')==1 and p.url==W+'/#/saved?list='+ident+'&manage=1'
 heading=private.get_by_role('heading',name='Chia sẻ danh sách',exact=True)
 intro=private.get_by_text('Danh sách riêng tư. Hiện chỉ mình bạn xem được.',exact=True)
 explanation=private.locator('.share-explanation');note=explanation.get_by_text('Bạn có thể tắt liên kết bất kỳ lúc nào.',exact=True)
 enable=private.get_by_role('button',name='Bật chia sẻ chỉ đọc',exact=True);close=private.get_by_role('button',name='Đóng',exact=True)
 for loc in (heading,intro,explanation,enable,close):expect(loc).to_be_visible()
 expect(explanation.get_by_text('Chia sẻ chỉ mở quyền xem danh sách.',exact=True)).to_be_visible()
 expect(note).to_have_count(1)
 # Exact private-only text/tag allowlist, including harmless clipped mobile note.
 # Reject any hidden/visible link, source data field, media or extra control.
 assert private.evaluate("""e=>{
 const leaves=[...e.querySelectorAll('*')].filter(n=>n.children.length===0)
 const expected=['Chia sẻ danh sách','Danh sách riêng tư. Hiện chỉ mình bạn xem được.','Chia sẻ chỉ mở quyền xem danh sách.','Bạn có thể tắt liên kết bất kỳ lúc nào.','Bật chia sẻ chỉ đọc','Đóng'];
 return JSON.stringify(leaves.map(n=>n.textContent.trim()))===JSON.stringify(expected)&&JSON.stringify(leaves.map(n=>n.tagName))===JSON.stringify(['H3','P','P','SMALL','BUTTON','BUTTON'])
 }""")
 assert private.locator(':scope > *').count()==5 and private.locator('button').count()==2
 assert private.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas,[href],[src],[contenteditable=true]').count()==0
 expect(enable).to_be_enabled();expect(close).to_be_enabled()
 assert not private.evaluate('e=>e.contains(document.activeElement)||!!e.querySelector(":focus-visible")')
 assert writes==[] and private_authority(c,ident)==authority
 p.evaluate('document.fonts.ready')
 private.evaluate("(e)=>window.scrollTo({top:Math.max(0,e.getBoundingClientRect().top+scrollY-80),behavior:'instant'})")
 def metrics(loc):
  return loc.evaluate("""e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,line:s.lineHeight,weight:s.fontWeight,focusVisible:e.matches(':focus-visible')}}""")
 panel_geo=metrics(private);box=panel_geo['rect'];assert [box['width'],box['height']]==list(source['source_canvas'])
 left,top=math.floor(box['x']),math.floor(box['y']);right,bottom=math.ceil(box['x']+box['width']),math.ceil(box['y']+box['height'])
 clip={'x':left,'y':top,'width':right-left,'height':bottom-top}
 padding={'left':box['x']-left,'top':box['y']-top,'right':right-box['x']-box['width'],'bottom':bottom-box['y']-box['height']}
 assert left>=0 and top>=0 and right<=w and bottom<=900 and all(0<=v<1 for v in padding.values()),clip
 for loc in (heading,intro,explanation.get_by_text('Chia sẻ chỉ mở quyền xem danh sách.',exact=True),enable,close):
  assert loc.evaluate('e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}')
 assert private.evaluate("e=>{const r=e.getBoundingClientRect();return [r.y+3,r.y+r.height-3].every(y=>e.contains(document.elementFromPoint(r.x+r.width/2,y)))}")
 scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 measured={'panel':panel_geo,'heading':metrics(heading),'intro':metrics(intro),'explanation':metrics(explanation),'enable':metrics(enable),'close':metrics(close)}
 out=pathlib.Path(f'saved-private-share-{w}-actual.png');p.screenshot(path=str(out),clip=clip,animations='disabled')
 actual=native_png(out);assert actual['dimensions']==[clip['width'],clip['height']]
 assert metrics(private)==panel_geo and p.evaluate('()=>({x:scrollX,y:scrollY})')==scroll
 expect(trigger).to_be_focused();assert not private.evaluate('e=>e.contains(document.activeElement)||!!e.querySelector(":focus-visible")')
 assert writes==[] and private_authority(c,ident)==authority
 return {'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':'/saved?list=<synthetic-list>&manage=1','fixture':'isolated signed-in synthetic owner private named Góc đọc, empty list','state':'actual private share settings, neutral controls before enabling sharing','viewport':[w,900],'dpr':1,'actual_panel':box,'actual_pixel_clip':clip,'actual_edge_padding_css_px':padding,'scroll':scroll,'metrics':measured,'scope':'bounded generic private-settings panel only; source CTA wording, mobile explanation placement and actual safe Close control residual; no other page, enabled state, token, link or clipboard capture; no whole-frame claim','revision':os.environ.get('GITHUB_SHA','local'),'functional':'PASS_SCOPED','assertions':{'actual_owner_private_empty':True,'genuine_keyboard_opener_focus_outside':True,'private_generic_only_no_link_or_copy':True,'exact_authority_unchanged_no_capture_writes':True}}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);sources={w:private_source(b,w) for w in (1440,390)};private_evidence=[];c=b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1);p=c.new_page();p.set_default_timeout(15000);errors=[];share_writes=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:share_writes.append(r.method) if r.method=='PUT' and '/engagement/lists/' in r.url and r.url.endswith('/share') else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 r=c.request.post(A+'/engagement/lists',data={'name':'Góc đọc'});assert r.status==201;ident=r.json()['id']
 p.goto(W+'/#/saved?list='+ident+'&manage=1')
 trigger=p.get_by_role('button',name='Chia sẻ',exact=True);expect(trigger).to_be_enabled()
 for w in (1440,390):
  p.set_viewport_size({'width':w,'height':900})
  authority=private_authority(c,ident);capture_writes=[]
  def capture_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/engagement/'):capture_writes.append(True)
  p.on('request',capture_write);capture_start=len(share_writes)
  trigger.click()
  private=p.get_by_role('region',name='Chia sẻ danh sách',exact=True);expect(private).to_be_visible()
  expect(private.get_by_text('Danh sách riêng tư. Hiện chỉ mình bạn xem được.',exact=True)).to_be_visible();expect(private.get_by_text('Chia sẻ chỉ mở quyền xem danh sách.',exact=True)).to_be_visible()
  enable=private.get_by_role('button',name='Bật chia sẻ chỉ đọc',exact=True);close=private.get_by_role('button',name='Đóng',exact=True)
  expect(private.get_by_role('button',name='Sao chép liên kết',exact=True)).to_have_count(0);expect(private.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)).to_have_count(0)
  assert (rect(private)['width'],rect(private)['height'])==((720,520) if w==1440 else (390,620))
  assert rect(enable)['width']>=224 and rect(enable)['height']==44;fits(p)
  rows.append({'width':w,'state':'private','reference':'1001:9466' if w==1440 else '1001:9468','panel':rect(private),'heading':rect(private.locator('h3'),private),'explanation':rect(private.locator('.share-explanation'),private),'enable':rect(enable,private),'copy_present':False,'access_present':False})
  close.focus();p.keyboard.press('Enter');expect(private).to_have_count(0);expect(trigger).to_be_focused()
  # Genuine keyboard reopen, keep focus on the expanded trigger outside the panel.
  try:
   p.keyboard.press('Enter');expect(private).to_be_visible();expect(trigger).to_be_focused()
   private_evidence.append(capture_private(p,c,ident,w,sources[w],authority,trigger,capture_writes))
   close.focus();p.keyboard.press('Enter');expect(private).to_have_count(0);expect(trigger).to_be_focused()
   assert capture_writes==[] and len(share_writes)==capture_start and private_authority(c,ident)==authority
  finally:p.remove_listener('request',capture_write)
  trigger.click();start=len(share_writes);enable.click()
  expect(p.get_by_text('Đã bật chia sẻ.',exact=False)).to_be_visible();assert len(share_writes)==start+1
  expect(p.get_by_text('Danh sách đang cho phép xem bằng liên kết.',exact=True)).to_be_visible()
  trigger.click();enabled=p.get_by_role('region',name='Đã bật chia sẻ',exact=True);expect(enabled).to_be_visible()
  expect(enabled.get_by_text('Người có liên kết có thể xem danh sách.',exact=True)).to_be_visible()
  expect(enabled.get_by_text('Họ không thể đổi tên, thêm hoặc xóa sản phẩm.',exact=True)).to_be_visible()
  copy=enabled.get_by_role('button',name='Sao chép liên kết',exact=True)
  access=enabled.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)
  revoke=enabled.get_by_role('button',name='Thu hồi liên kết',exact=True)
  expect(copy).to_be_visible();expect(copy).to_be_enabled();expect(access).to_be_visible();expect(revoke).to_be_visible()
  # Presence and focus only: do NOT read href, link, token, clipboard, or click copy/access.
  copy.focus();expect(copy).to_be_focused();p.keyboard.press('Tab');expect(revoke).to_be_focused()
  assert len(share_writes)==start+1
  assert (rect(enabled)['width'],rect(enabled)['height'])==((720,520) if w==1440 else (390,620))
  assert rect(copy)['height']==rect(revoke)['height']==44;fits(p)
  rows.append({'width':w,'state':'enabled','reference':'1001:9467' if w==1440 else '1001:9469','panel':rect(enabled),'heading':rect(enabled.locator('h3'),enabled),'explanation':rect(enabled.locator('.share-explanation'),enabled),'copy_control':rect(copy,enabled),'revoke':rect(revoke,enabled),'read_only_control_present':True,'copy_control_focused_only':True,'link_or_clipboard_read':False,'enable_put_count':1})
  p.keyboard.press('Enter');expect(p.get_by_text('Đã thu hồi liên kết.',exact=True)).to_be_visible();assert len(share_writes)==start+2
  expect(p.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
  trigger.click();expect(private).to_be_visible();expect(private.get_by_role('button',name='Sao chép liên kết',exact=True)).to_have_count(0);expect(private.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)).to_have_count(0)
  private.get_by_role('button',name='Đóng',exact=True).click();expect(trigger).to_be_focused()
  rows.append({'width':w,'state':'revoked','revoke_put_count':1,'private_controls_restored':True,'focus_return':True,'no_access_or_copy_action':True})
 assert not errors,errors
 assert len(private_evidence)==2 and {m['node'] for m in private_evidence}=={'1001:9466','1001:9468'}
 pathlib.Path('saved-private-share-native-evidence.json').write_text(json.dumps(private_evidence,ensure_ascii=False,indent=2)+'\n')
 c.close();b.close()
print(json.dumps(rows,ensure_ascii=False,indent=2));pathlib.Path('saved-share-r30-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
