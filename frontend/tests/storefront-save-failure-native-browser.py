"""ENG-SAV-006/ENG-CAT-003: native listing/PDP Save failures 1015:11293–11296.

Actual synthetic signed-in Noma default and selected Mộc dark with quantity 2, real loopback browser
offline transition, authoritative no-effect readback, keyboard Escape/Retry.
Relative source component UI/UX acceptance, not a pixel or whole-page test.
"""
import os,json,hashlib,base64,struct
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect

W=os.environ['QA_WEB_URL'].rstrip('/');A=os.environ['QA_API_URL'];u=urlsplit(W)
assert u.scheme=='http' and u.hostname=='127.0.0.1' and u.port and W==f'http://127.0.0.1:{u.port}' and A==W+'/api/v1'
EP='/engagement/lists';NOMA={'product_id':'noma','variant_id':'natural'}
REPO=Path(__file__).resolve().parents[2]
SOURCE={
 ('listing',1440):('1015:11293','State-Save-Failure-Desktop__1015-11293.svg','9c8d99ca4b2fd1d3bfa73fef3605814c085f4d12',320,220,126),
 ('listing',390):('1015:11294','State-Save-Failure-Mobile__1015-11294.svg','363a21a7e20753ac7e4b62c32744a50ac082e315',342,180,112),
 ('pdp',1440):('1015:11295','State-Product-Detail-Save-Failure-Desktop__1015-11295.svg','72e85535547ceb3da5d4a82cb98c0608890036c3',320,230,126),
 ('pdp',390):('1015:11296','State-Product-Detail-Save-Failure-Mobile__1015-11296.svg','b9c1e56f2928882151d385f3b6a0702d0a303d1b',350,180,112),
}
rows=[]

def emit_native_evidence(node,kind,path):
 # Diagnostic branch only: no page/identity/token data. The native generic
 # failure panel has only the exact five tested source texts. No whole page.
 assert node in ('1015:11295','1015:11296') and kind in ('source','actual')
 data=path.read_bytes();assert 24<=len(data)<=1000000 and data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR'
 width,height=struct.unpack('!II',data[16:24]);assert (width,height)==((320,230) if node=='1015:11295' else (350,180))
 digest=hashlib.sha256(data).hexdigest();encoded=base64.b64encode(data).decode('ascii');chunks=[encoded[i:i+6000] for i in range(0,len(encoded),6000)]
 for i,chunk in enumerate(chunks,1):
  print(f'NATIVE_COMPONENT_CAPTURE node={node} kind={kind} dims={width}x{height} sha256={digest} chunk={i}/{len(chunks)} png_base64={chunk}',flush=True)

def read(ctx,path):
 r=ctx.get(A+path);assert r.status==200,('unexpected local API read status',r.status)
 return r.json()

def lists(ctx):return {r['id']:r for r in read(ctx,EP)}
def cart(p):return p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
def source_capture(browser,width,surface):
 node,name,blob,w,h,cta_y=SOURCE[(surface,width)]
 f=REPO/'figma/08-module-engagement'/name;data=f.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native reference blob'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==(w,h)
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 assert any(r.get('fill')=='#F8E9E6' and r.get('rx')=='9.5' for r in rects)
 assert any(r.get('stroke')=='#EDC9C4' for r in rects)
 assert any(r.get('fill')=='#805F24' and r.get('width')=='109' and r.get('height')=='39' and r.get('x')=='16.5' and float(r['y'])==cta_y+.5 for r in rects)
 ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,offline=True)
 p=ctx.new_page();p.goto(f.as_uri());svg=p.locator('svg');assert svg.bounding_box()=={'x':0,'y':0,'width':w,'height':h}
 out=Path(f'{width}-{surface}-save-failure-source.png');svg.screenshot(path=str(out),animations='disabled',omit_background=True);ctx.close()
 if surface=='pdp':emit_native_evidence(node,'source',out)
 return dict(node=node,source_blob=blob,source_canvas=[w,h],source_sha256=hashlib.sha256(data).hexdigest(),source_raster_sha256=hashlib.sha256(out.read_bytes()).hexdigest())

def measure(p,dialog,width,source,surface,native=True):
 # Atomic DOM-relative geometry; native source has outlined text rather than
 # font metadata. Compare meaningful layout/roles, not glyph raster boxes.
 m=dialog.evaluate('''e=>{const r=e.getBoundingClientRect();const data=n=>{const q=n.getBoundingClientRect(),s=getComputedStyle(n);return{x:q.x-r.x,y:q.y-r.y,w:q.width,h:q.height,text:n.innerText,color:s.color,bg:s.backgroundColor,border:s.borderColor,radius:s.borderRadius,visible:!!q.width&&!!q.height&&s.display!=='none'&&s.visibility!=='hidden'}};return{anchor:{x:r.x,y:r.y,w:r.width,h:r.height},panel:data(e),eyebrow:data(e.querySelector('small')),title:data(e.querySelector('h3')),helper:data(e.querySelector('p.reason')),retry:data(e.querySelector('button')),footer:data(e.querySelector('footer')),viewport:[innerWidth,innerHeight],dpr:devicePixelRatio,fit:e.scrollWidth<=e.clientWidth&&e.scrollHeight<=e.clientHeight,bodyFit:document.body.scrollWidth<=innerWidth}}''')
 v=m['viewport']; panel=m['panel'];a=m['anchor'];retry=m['retry']
 assert m['dpr']==1 and m['fit'] and m['bodyFit'],m
 assert 0<=a['x'] and 0<=a['y'] and a['x']+a['w']<=v[0] and a['y']+a['h']<=v[1],m
 assert (panel['bg'],panel['border'],panel['radius'])==('rgb(248, 233, 230)','rgb(237, 201, 196)','10px'),m
 assert m['eyebrow']['color']=='rgb(166, 61, 50)' and m['title']['color']=='rgb(36, 33, 29)',m
 assert m['helper']['color']==m['footer']['color']=='rgb(111, 103, 94)',m
 assert retry['bg']=='rgb(128, 95, 36)' and retry['radius']=='8px',m
 assert (retry['w'],retry['h'])==(110,40),m
 children=[m[k] for k in ('eyebrow','title','helper','retry','footer')]
 assert all(k['visible'] and k['x']==16 and k['y']>=0 and k['x']+k['w']<=panel['w'] and k['y']+k['h']<=panel['h'] for k in children),m
 assert all(x['y']+x['h']<=y['y'] for x,y in zip(children,children[1:])),m
 if native:
  node,_,_,w,h,y=SOURCE[(surface,width)]
  assert (panel['w'],panel['h'])==(w,h),m
  assert (retry['x'],retry['y'])==(16,y),m
  out=Path(f'{width}-{surface}-save-failure-actual.png')
  p.evaluate('document.fonts.ready');dialog.screenshot(path=str(out),animations='disabled')
  if surface=='pdp':
   assert ' '.join(dialog.inner_text().split())=='KHÔNG THỂ LƯU Chưa thể lưu sản phẩm. Sản phẩm vẫn ở đây. Hãy thử lại. Thử lại Không rời khỏi sản phẩm.','diagnostic capture is not limited to generic failure copy'
   assert dialog.locator('img,canvas,video,iframe,svg').count()==0,'unexpected media in diagnostic panel'
   emit_native_evidence(node,'actual',out)
  rows.append(dict(source,actual=m,actual_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),scope='source-relative native panel, not whole-page or pixels'))
 else:
  # Short/narrow real viewport has no source canvas; only UX fit is tested.
  assert v==[320,568] and panel['w']<=304,m
  rows.append(dict(node=None,actual=m,scope='responsive 320px stress only; not Figma coverage'))

def login(p,role):
 p.goto(W+'/#/account/sign-in')
 p.get_by_label('Email',exact=True).fill(os.environ['QA_'+role+'_EMAIL'])
 p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_'+role+'_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')

with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 identities={}
 for surface,width,role in [('listing',1440,'CUSTOMER'),('listing',390,'OTHER'),('pdp',1440,'CUSTOMER'),('pdp',390,'OTHER')]:
  route,pid,vid=('/search?q=Noma','noma','natural') if surface=='listing' else ('/products/moc','moc','dark')
  ROUTE=W+'/#'+route;PID=pid;VID=vid;PAIR={'product_id':PID,'variant_id':VID};SAVE='/api/v1'+EP+'/default/items/'+PID
  source=source_capture(b,width,surface)
  ctx=b.new_context(viewport={'width':width,'height':900},device_scale_factor=1);p=ctx.new_page();p.set_default_timeout(15000)
  login(p,role);actor=read(ctx.request,'/me')['id']
  if surface=='listing':
   assert actor not in identities.values();identities[role]=actor
  else:assert identities[role]==actor
  detail=read(ctx.request,'/catalog/products/'+PID);assert detail['model']['id']==PID and detail['model']['default_variant_id']=='natural'
  sku='NOMA-NATURAL' if surface=='listing' else 'MOC-DARK'
  variant=next(v for v in detail['variants'] if v['id']==VID);assert variant['sku']==sku and variant['price_vnd']>0
  before=lists(ctx.request)
  assert before['default']['selections']==([] if surface=='listing' else [NOMA]) and before['default']['items']==([] if surface=='listing' else ['noma'])
  p.goto(ROUTE)
  if surface=='listing':
   card=p.locator('article.catalog-card').filter(has=p.get_by_role('heading',name='Ghế băng Noma',exact=True))
   expect(card).to_have_count(1);expect(card.get_by_role('link',name='Ghế băng Noma',exact=True)).to_have_attribute('href','#/products/noma')
   scope=card.locator('.contextual-save.listing')
  else:
   p.get_by_label('Gỗ tối',exact=True).check()
   expect(p.get_by_text('Mã sản phẩm: MOC-DARK',exact=True)).to_be_visible()
   p.get_by_label('Số lượng',exact=True).fill('2')
   scope=p.locator('.contextual-save.pdp');expect(scope).to_have_count(1)
  def assert_current_selection():
   if surface=='pdp':
    expect(p.get_by_label('Gỗ tối',exact=True)).to_be_checked()
    expect(p.get_by_text('Mã sản phẩm: MOC-DARK',exact=True)).to_be_visible()
    expect(p.get_by_label('Số lượng',exact=True)).to_have_value('2')
   assert p.url==ROUTE
  assert_current_selection()
  trigger=scope.get_by_role('button',name='Lưu sản phẩm',exact=True)
  expect(trigger).to_have_attribute('aria-pressed','false');expect(trigger).to_be_enabled();cart_before=cart(p)
  requests=[];successful=[];failures=[];errs=[]
  def record(r):
   u=urlsplit(r.url)
   if u.path.startswith('/api/v1/engagement/') and r.method in ('PUT','POST','PATCH','DELETE'):
    requests.append((r.method,u.path,parse_qs(u.query,keep_blank_values=True)))
  def ack(r):
   req=r.request;u=urlsplit(r.url)
   if u.path.startswith('/api/v1/engagement/') and req.method in ('PUT','POST','PATCH','DELETE') and r.ok:
    successful.append((req.method,u.path,parse_qs(u.query,keep_blank_values=True),r.status))
  def failed(r):
   u=urlsplit(r.url)
   if u.path.startswith('/api/v1/'):
    # Deliberate offline operation may fail actor verification before a PUT.
    failures.append((r.method,u.path))
  p.on('request',record);p.on('response',ack);p.on('requestfailed',failed);p.on('pageerror',lambda e:errs.append(str(e)))
  dialog=scope.get_by_role('dialog',name='Chưa thể lưu sản phẩm',exact=True)
  def open_failed():
   n=len(failures);ctx.set_offline(True)
   # The actual browser is disconnected, not an injected server response.
   scope.locator('.trigger').click();expect(dialog).to_be_visible();expect(dialog).to_be_focused()
   assert len(failures)>n,'expected an observed authentic network failure'
   expect(scope.locator('.trigger')).to_have_attribute('aria-pressed','false')
   expect(dialog.get_by_text('KHÔNG THỂ LƯU',exact=True)).to_be_visible()
   expect(dialog.get_by_role('heading',name='Chưa thể lưu sản phẩm.',exact=True)).to_be_visible()
   expect(dialog.get_by_text('Sản phẩm vẫn ở đây. Hãy thử lại.',exact=True)).to_be_visible()
   expect(dialog.get_by_text('Không rời khỏi sản phẩm.',exact=True)).to_be_visible()
   expect(dialog.get_by_role('button',name='Thử lại',exact=True)).to_be_enabled()
   expect(dialog.get_by_role('button')).to_have_count(1);expect(dialog.get_by_role('link')).to_have_count(0)
   assert_current_selection();assert cart(p)==cart_before and successful==[]
   # Restore only browser networking while the real failure state stays
   # open. Server readback proves no membership change before explicit retry.
   ctx.set_offline(False);expect(dialog).to_be_visible()
   assert lists(ctx.request)==before and successful==[]
  open_failed();measure(p,dialog,width,source,surface)
  if surface=='listing' and width==390:
   p.set_viewport_size({'width':320,'height':568})
   p.wait_for_function('''()=>{const e=document.querySelector('.contextual-save.listing .save-state.failed');if(!e)return false;const b=e.getBoundingClientRect();return b.left>=0&&b.top>=0&&b.right<=innerWidth&&b.bottom<=innerHeight}''')
   measure(p,dialog,width,source,surface,native=False)
   p.set_viewport_size({'width':390,'height':900})
  p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(scope.locator('.trigger')).to_be_focused()
  assert lists(ctx.request)==before and successful==[] and p.url==ROUTE and cart(p)==cart_before
  assert_current_selection()
  open_failed()
  retry=dialog.get_by_role('button',name='Thử lại',exact=True)
  p.keyboard.press('Tab');expect(retry).to_be_focused()
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==SAVE and parse_qs(urlsplit(r.url).query,keep_blank_values=True)=={'variant_id':[VID]}) as written:
   p.keyboard.press('Enter')
  assert written.value.status==204
  expect(dialog).to_have_count(0);expect(scope.locator('.trigger')).to_have_attribute('aria-pressed','true');expect(scope.locator('.trigger')).to_be_focused()
  assert_current_selection()
  expected=deepcopy(before);expected['default']['selections']=sorted(before['default']['selections']+[PAIR],key=lambda r:(r['product_id'],r['variant_id']))
  expected['default']['items']=sorted(set(before['default']['items']+[PID]))
  assert lists(ctx.request)==expected
  assert successful==[('PUT',SAVE,{'variant_id':[VID]},204)]
  assert all(r==('PUT',SAVE,{'variant_id':[VID]}) for r in requests),requests
  assert read(ctx.request,'/catalog/products/'+PID)==detail and p.url==ROUTE and cart(p)==cart_before
  assert not errs
  rows.append(dict(viewport=width,surface=surface,scenario='actual failure → no-effect readback → Escape → real failure → explicit keyboard Retry',route=route,fixture=f'distinct synthetic account, {sku} exact selection'+(' quantity2; earlier Noma membership preserved' if surface=='pdp' else ''),failed_api_requests=len(failures),successful_exact_puts=1,owner_before_unchanged=True,owner_after_exact=True,cart_unchanged=True,escape_and_retry_focus_restored=True))
  print(f'PASS {surface} Save recoverable failure {width}: native control geometry/color/hierarchy, actual offline failures with unchanged authority, keyboard Escape and one exact successful Retry, membership/Cart/route',flush=True)
  ctx.close()
 b.close()
Path('storefront-save-failure-native-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
