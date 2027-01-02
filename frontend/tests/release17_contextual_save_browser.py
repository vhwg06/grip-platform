"""Developer regression against the local running product. No outbound sharing, email or order."""
import os,json,pathlib,hashlib,math
from urllib.parse import urlsplit,parse_qs
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect
base=os.environ['QA_WEB_URL'];assert base.startswith('http://127.0.0.1:');rows=[]
# Original bounded native PDP guest auth prompts only. Captures stop before the
# actual credential form is opened; the existing login/return regression remains.
REPO=pathlib.Path(__file__).resolve().parents[2]
SOURCE={
 1440:('1005:10615','State-Product-Detail-Save-Signed-out-Desktop__1005-10615.svg','5c581bf9a4251d4f05b4eb2946a331099f36f1a4',(320,230),(16,126,164,40)),
 390:('1005:10629','State-Product-Detail-Save-Signed-out-Mobile__1005-10629.svg','076224e5b8da3c598a5f28ca5a21471d30975bd1',(350,144),(16,72,160,40)),
}
LISTING_SOURCE={
 1440:('1005:10589','State-Save-Signed-out-Desktop__1005-10589.svg','74d8c10d9b98af2671488cf88715b117f2b95c73',(320,220),(16,126,164,40)),
 390:('1005:10603','State-Save-Signed-out-Mobile__1005-10603.svg','1564bd445a8115e7977e359db870fc4e4a012f3b',(342,144),(16,72,160,40)),
}
native_evidence=[];listing_native_evidence=[]
def png_evidence(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def source_capture(browser,width,surface='pdp'):
 node,name,blob,canvas,cta=(SOURCE if surface=='pdp' else LISTING_SOURCE)[width]
 path=REPO/'figma/08-module-engagement'/name
 # Resolve only the exact pinned repository reference, never a generated lookalike.
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected guest Save reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 specs=[('panel',(0,0,*canvas),'#F1ECE4','#D9D0C5',9.5),('cta',cta,'#805F24','#805F24',7.5)]
 for part,(x,y,w,h),fill,stroke,radius in specs:
  def matches(r):return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,radius)
  assert sum(matches(r) and r.get('fill')==fill for r in rects)==1,part
  assert sum(matches(r) and r.get('stroke')==stroke for r in rects)==1,part
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 crop={'x':0,'y':0,'width':canvas[0],'height':canvas[1]};out=pathlib.Path(f'{surface}-auth-{width}-source.png')
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==list(canvas)
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_cta':list(cta)}
def cart_snapshot(page):
 return page.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
def capture_auth(p,auth,cta,trigger,source,width,surface='pdp'):
 route='/products/moc' if surface=='pdp' else '/search?q=Noma'
 assert p.viewport_size=={'width':width,'height':900} and p.evaluate('devicePixelRatio')==1 and p.url==base+'/#'+route
 expect(auth).to_be_visible();expect(auth).to_be_focused();expect(cta).to_be_enabled();expect(cta).not_to_be_focused()
 expect(trigger).to_have_attribute('aria-pressed','false');expect(trigger).to_have_attribute('aria-expanded','true')
 assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
 expected='CHƯA ĐĂNG NHẬP Đăng nhập để lưu '+('Lưu sản phẩm sau khi đăng nhập. ' if width==1440 else '')+'Đăng nhập để lưu '+('Quay lại đúng trang sản phẩm.' if surface=='pdp' else 'Giữ lại sản phẩm đang xem.')
 assert ' '.join(auth.inner_text().split())==expected
 assert auth.get_by_role('button').all_text_contents()==['Đăng nhập để lưu']
 assert auth.locator('a,img,svg,input,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
 p.evaluate('document.fonts.ready')
 box=auth.bounding_box();control=cta.bounding_box();assert box and control
 assert [box['width'],box['height']]==source['source_png']['dimensions']
 relative=[control['x']-box['x'],control['y']-box['y'],control['width'],control['height']]
 assert relative==source['source_cta'],relative
 assert box['x']>=0 and box['x']+box['width']<=width and box['y']>=0 and box['y']+box['height']<=900
 def colors(loc):return loc.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,outline:s.outlineStyle}}')
 styles={'panel':colors(auth),'cta':colors(cta)}
 assert styles['panel']['bg']=='rgb(241, 236, 228)' and styles['panel']['border']=='rgb(217, 208, 197)'
 assert styles['cta']['bg']=='rgb(128, 95, 36)' and styles['cta']['fg']=='rgb(255, 253, 249)' and styles['cta']['outline']=='none'
 out=pathlib.Path(f'{surface}-auth-{width}-actual.png')
 if surface=='pdp':
  # Existing actual native PDP panel lands at integer viewport pixels.
  assert all(v==int(v) for v in box.values()),box
  clip={k:int(v) for k,v in box.items()}
 else:
  # Listing anchor can be fractional. Enclose the full actual native panel
  # without resampling or excluding any contents; <1 CSS px per edge only.
  x,y=math.floor(box['x']),math.floor(box['y'])
  right,bottom=math.ceil(box['x']+box['width']),math.ceil(box['y']+box['height'])
  clip={'x':x,'y':y,'width':right-x,'height':bottom-y}
  assert x>=0 and y>=0 and right<=width and bottom<=900
 padding={'left':box['x']-clip['x'],'top':box['y']-clip['y'],'right':clip['x']+clip['width']-box['x']-box['width'],'bottom':clip['y']+clip['height']-box['y']-box['height']}
 assert all(0<=v<1 for v in padding.values()),padding
 p.screenshot(path=str(out),clip=clip,animations='disabled');actual=png_evidence(out)
 if surface=='pdp':assert actual['dimensions']==source['source_png']['dimensions']
 else:assert actual['dimensions']==[clip['width'],clip['height']]
 expect(auth).to_be_focused();expect(cta).not_to_be_focused();assert not cta.evaluate('(e)=>e.matches(":focus-visible")')
 assert auth.bounding_box()==box
 evidence={'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':route,'fixture':('synthetic public guest on published Mộc default natural variant PDP; actual authentication requested only after capture' if surface=='pdp' else 'synthetic public guest on Noma default natural variant search result; actual authentication requested only after capture'),'state':'signed-out Save auth prompt open, dialog focused, CTA neutral','viewport':[width,900],'dpr':1,'actual_panel':box,'actual_pixel_clip':clip,'actual_cta':relative,'styles':styles,'scope':'native guest auth prompt only; no underlying page, credential form or post-auth data; relative role/control/geometry comparison, not whole-page or pixel parity','revision':os.environ.get('GITHUB_SHA','local')}
 if surface=='listing':evidence['actual_edge_padding_css_px']=padding
 return evidence
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 sources={w:source_capture(b,w) for w in (1440,390)}
 listing_sources={w:source_capture(b,w,'listing') for w in (1440,390)}
 for w in (1440,390):
  for surface,route,product in [('pdp','/products/moc','moc'),('listing','/search?q=Noma','noma')]:
   c=b.new_context(viewport={'width':w,'height':900},device_scale_factor=1);p=c.new_page();p.set_default_timeout(10000);writes=[];mutations=[]
   p.on('request',lambda r:writes.append(r.url.split('/api/v1')[-1]) if r.method=='PUT' and '/engagement/lists/default/items/' in r.url else None)
   p.on('request',lambda r:mutations.append((r.method,urlsplit(r.url).path)) if r.method not in ('GET','HEAD','OPTIONS') and any(seg in urlsplit(r.url).path for seg in ('/engagement/lists','/orders','/cart')) and not urlsplit(r.url).path.endswith('/cart/eligibility') else None)
   p.goto(base+'/#'+route)
   scope=p.locator('.contextual-save.'+surface).first
   if surface=='listing':expect(scope.locator('xpath=ancestor::article[1]').locator('h3 a')).to_have_attribute('href','#/products/noma')
   trigger=scope.locator('.trigger');before_cart=cart_snapshot(p);trigger.click()
   auth=scope.get_by_role('dialog',name='Đăng nhập để lưu');expect(auth).to_be_visible();assert p.url.endswith('#'+route)
   dims=auth.bounding_box();expected_w=(350 if surface=='pdp' else 342) if w==390 else 320
   expected_h=144 if w==390 else 230 if surface=='pdp' else 220
   assert dims['width']==expected_w and dims['height']==expected_h,dims
   assert dims['x']>=0 and dims['x']+dims['width']<=w and dims['y']>=0 and dims['y']+dims['height']<=900
   auth.screenshot(path=f'{w}-{surface}-auth.png')
   if surface=='pdp':
    # The original pointer opening must work; actual Escape returns to Save,
    # then keyboard Enter opens the same guest state for neutral native evidence.
    expect(auth).to_be_focused();expect(trigger).to_have_attribute('aria-pressed','false')
    assert not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Escape');expect(auth).to_have_count(0);expect(trigger).to_be_focused()
    assert p.url.endswith('#'+route) and not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Enter');expect(auth).to_be_visible();expect(auth).to_be_focused()
    cta=auth.get_by_role('button',name='Đăng nhập để lưu',exact=True)
    native=capture_auth(p,auth,cta,trigger,sources[w],w)
    assert not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Tab');expect(cta).to_be_focused();assert cta.evaluate('(e)=>e.matches(":focus-visible")')
    p.keyboard.press('Enter')
    expect(p.locator('input[type=email]')).to_be_visible()
    assert not writes and not mutations and cart_snapshot(p)==before_cart
   else:
    # Real guest Noma listing: preserve original pointer-open above; Escape
    # restores the same Save control, Enter reopens it for neutral audit.
    expect(auth).to_be_focused();expect(trigger).to_have_attribute('aria-pressed','false')
    assert not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Escape');expect(auth).to_have_count(0);expect(trigger).to_be_focused()
    assert p.url.endswith('#'+route) and not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Enter');expect(auth).to_be_visible();expect(auth).to_be_focused()
    cta=auth.get_by_role('button',name='Đăng nhập để lưu',exact=True)
    listing_native=capture_auth(p,auth,cta,trigger,listing_sources[w],w,'listing')
    assert not writes and not mutations and cart_snapshot(p)==before_cart
    p.keyboard.press('Tab');expect(cta).to_be_focused();assert cta.evaluate('(e)=>e.matches(":focus-visible")')
    p.keyboard.press('Enter');expect(p.locator('input[type=email]')).to_be_visible()
    assert not writes and not mutations and cart_snapshot(p)==before_cart
   p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD'])
   if surface=='pdp':
    with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path=='/api/v1/engagement/lists/default/items/moc' and parse_qs(urlsplit(r.url).query)=={'variant_id':['natural']}) as saved:
     p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#'+route)
    assert saved.value.status==204
   else:
    with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path=='/api/v1/engagement/lists/default/items/noma' and parse_qs(urlsplit(r.url).query)=={'variant_id':['natural']}) as listing_saved:
     p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#'+route)
    assert listing_saved.value.status==204
   back=scope.get_by_role('dialog',name='Quay lại sản phẩm')
   expect(back).to_be_visible();expect(trigger).to_have_attribute('aria-pressed','true');assert len(writes)==1 and '/'+product+'?variant_id=' in writes[0],writes
   if surface=='pdp':
    assert p.url==base+'/#/products/moc' and writes==['/engagement/lists/default/items/moc?variant_id=natural']
    response=c.request.get(base+'/api/v1/engagement/lists');assert response.status==200
    default=next(r for r in response.json() if r['id']=='default');assert default['selections'].count({'product_id':'moc','variant_id':'natural'})==1
   else:
    assert p.url==base+'/#/search?q=Noma' and writes==['/engagement/lists/default/items/noma?variant_id=natural']
    response=c.request.get(base+'/api/v1/engagement/lists');assert response.status==200
    default=next(r for r in response.json() if r['id']=='default');assert default['selections'].count({'product_id':'noma','variant_id':'natural'})==1
   back.screenshot(path=f'{w}-{surface}-return.png');ret=back.bounding_box();assert ret['width']==expected_w and ret['height']==expected_h,ret
   back.get_by_role('link',name='Đổi danh sách').click();expect(p.get_by_role('button',name='Đóng quản lý')).to_be_visible()
   p.goto(base+'/#'+route);expect(trigger).to_have_attribute('aria-pressed','true')
   initial_puts=writes.copy();trigger.click();expect(trigger).to_have_attribute('aria-pressed','false')
   # Local browser disconnection only. The user's real network and backend are unchanged.
   c.set_offline(True);trigger.click();err=scope.get_by_role('dialog',name='Chưa thể lưu sản phẩm');expect(err).to_be_visible();expect(trigger).to_have_attribute('aria-pressed','false');assert p.url.endswith('#'+route)
   err.screenshot(path=f'{w}-{surface}-failure.png');err_dims=err.bounding_box();assert err_dims['height']==(180 if w==390 else expected_h),err_dims;c.set_offline(False);err.get_by_role('button',name='Thử lại').click()
   expect(trigger).to_have_attribute('aria-pressed','true');expect(err).to_have_count(0);expect(trigger).to_be_focused();assert writes==initial_puts*2,writes
   trigger.click();expect(trigger).to_have_attribute('aria-pressed','false')
   if surface=='pdp':
    native.update({'actual_pointer_open':True,'escape_trigger_focus_restored':True,'keyboard_enter_reopen':True,'capture_cta_focus_visible':False,'keyboard_tab_enter_auth':True,'no_saved_cart_order_mutations_before_auth':True,'exact_return_natural_variant_put_204':True,'default_membership_exact_pair':True,'old_list_manager_and_retry_regression':True});native_evidence.append(native)
   else:
    listing_native.update({'actual_pointer_open':True,'escape_trigger_focus_restored':True,'keyboard_enter_reopen':True,'capture_cta_focus_visible':False,'keyboard_tab_enter_auth':True,'no_saved_cart_order_mutations_before_auth':True,'exact_return_noma_natural_variant_put_204':True,'default_membership_exact_pair':True,'old_list_manager_and_retry_regression':True});listing_native_evidence.append(listing_native)
   rows.append(dict(width=w,surface=surface,route=route,auth= dims,returned=ret,failure=err_dims,exact_auth_puts=initial_puts,auth_and_retry_puts=writes,asserted='auth → return to actual route → exactly one save → list manager; offline Save leaves unsaved state unchanged, explicit retry saves exactly once'));c.close()
 b.close()
print(json.dumps(rows,ensure_ascii=False));pathlib.Path('contextual-results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
assert len(native_evidence)==2 and {n['node'] for n in native_evidence}=={'1005:10615','1005:10629'}
pathlib.Path('pdp-auth-native-evidence.json').write_text(json.dumps(native_evidence,ensure_ascii=False,indent=2)+'\n')
assert len(listing_native_evidence)==2 and {n['node'] for n in listing_native_evidence}=={'1005:10589','1005:10603'}
pathlib.Path('listing-auth-native-evidence.json').write_text(json.dumps(listing_native_evidence,ensure_ascii=False,indent=2)+'\n')
