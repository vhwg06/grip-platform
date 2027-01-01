"""ENG-SAV-004: actual owner rename, nonowner denial, and native panel acceptance.

The Figma source states 1004:10499 / 1004:10519 show the input value
"Góc đọc". The real synthetic fixture uses that exact value before rename.
Cancel is retained as a supported safety action, although not drawn in source.
All mutations are confined to the disposable loopback fixture.
"""
import os,json
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

W=os.environ['QA_WEB_URL'].rstrip('/'); A=os.environ['QA_API_URL']
u=urlsplit(W)
assert u.scheme=='http' and u.hostname=='127.0.0.1' and u.port and W==f'http://127.0.0.1:{u.port}' and A==W+'/api/v1'
EP='/engagement/lists'
BASE='Góc đọc'; PAIR={'product_id':'moc','variant_id':'dark'}
failures=[]; results=[]
def req(ctx,method,path,payload=None,want=200):
 opts={'method':method}
 if payload is not None:opts['data']=payload
 r=ctx.fetch(A+path,**opts);assert r.status==want,('unexpected API status',method,r.status,want)
 return r.json() if r.status not in (204,401,404,409,422) else None
def login(p,role):
 p.goto(W+'/#/account/sign-in')
 p.get_by_label('Email',exact=True).fill(os.environ['QA_'+role+'_EMAIL'])
 p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_'+role+'_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click()
 p.wait_for_url('**/#/account')
def lists(ctx):return req(ctx,'GET',EP)
def create(ctx,name,pid,vid):
 row=req(ctx,'POST',EP,{'name':name},201)
 assert row['name']==name and not row['is_default'] and row['share_ref'] is None
 req(ctx,'PUT',EP+'/'+row['id']+'/items/'+pid+'?variant_id='+vid,want=204)
 return row['id']
def renamed(before,ident,title):
 out=deepcopy(before);next(row for row in out if row['id']==ident)['name']=title
 # List result is ordered by name-independent creation order; compare by identity.
 return {r['id']:r for r in out}
def by_id(rows):return {r['id']:r for r in rows}
def cart(p):return p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
def rect(e,parent=None):
 r=e.bounding_box();assert r
 if parent:
  q=parent.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def mark(width,check,ok,actual=None):
 if not ok:failures.append({'width':width,'check':check,'actual':actual})
def geometry(width,p,field,submit,panel):
 # Native SVG rectangles: 640×200 x.5 rx9.5, input420×42
 # x16 y68, CTA140×40 x468 y69; mobile350×184,
 # input322×38 x14 y62, CTA88×40 x14 y122. Browser uses outer boxes.
 desired={'panel':(640,200),'input':(16,68,420,42),'cta':(468,69,140,40)} if width==1440 else {'panel':(350,184),'input':(14,62,322,38),'cta':(14,122,88,40)}
 pr=rect(panel);ir=rect(field,panel);br=rect(submit,panel)
 actual={'panel':(pr['width'],pr['height']),'input':tuple(ir[k] for k in ('x','y','width','height')),'cta':tuple(br[k] for k in ('x','y','width','height'))}
 for key,wanted in desired.items():mark(width,'native '+key,actual[key]==wanted,actual[key])
 styles=panel.evaluate("(e)=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderColor,c.borderRadius]}")
 ist=field.evaluate("(e)=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderColor,c.borderRadius]}")
 bst=submit.evaluate("(e)=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderColor,c.borderRadius]}")
 mark(width,'native panel color/radius',styles==['rgb(241, 236, 228)','rgb(217, 208, 197)','10px'],styles)
 mark(width,'native input color/radius',ist==['rgb(255, 253, 249)','rgb(217, 208, 197)','8px'],ist)
 mark(width,'native CTA color/radius',bst==['rgb(128, 95, 36)','rgb(128, 95, 36)','9px'],bst)
 mark(width,'native CTA label',submit.inner_text()==('Lưu thay đổi' if width==1440 else 'Lưu'),submit.inner_text())
 assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
 p.evaluate('document.fonts.ready')
 panel.screenshot(path=f'rename-{width}-panel.png',animations='disabled')
 results.append({'width':width,'height':p.viewport_size['height'],'dpr':p.evaluate('devicePixelRatio'),'source':'1004:10499' if width==1440 else '1004:10519','state':'actual owner named-list rename, exact prefilled Góc đọc','rectangles':actual,'styles':{'panel':styles,'input':ist,'cta':bst}})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 c=b.new_context(viewport={'width':1440,'height':980},device_scale_factor=1);p=c.new_page();p.set_default_timeout(15000)
 other=b.new_context();q=other.new_page();q.set_default_timeout(15000)
 login(p,'CUSTOMER');login(q,'OTHER');api=c.request;foreign=other.request
 assert req(api,'GET','/me')['id']!=req(foreign,'GET','/me')['id']
 initial_other=by_id(lists(foreign))
 for pid,vid in [('moc','dark'),('noma','natural')]:
  req(api,'PUT',EP+'/default/items/'+pid+'?variant_id='+vid,want=204)
 first_id=create(api,BASE,'moc','dark')
 stable=create(api,'Danh sách giữ lại','noma','natural')
 direct=create(api,'Đổi tên bằng API','moc','natural')
 catalog={pid:req(api,'GET','/catalog/products/'+pid) for pid in ('moc','noma')}
 before=lists(api)
 req(foreign,'PATCH',EP+'/'+direct,{'name':'Không thuộc quyền'},404)
 req(api,'PATCH',EP+'/default',{'name':'Không được phép'},409)
 for name in ('','  ','Đã lưu','x'*81):req(api,'PATCH',EP+'/'+direct,{'name':name},422)
 assert by_id(lists(api))==by_id(before) and by_id(lists(foreign))==initial_other
 req(api,'PATCH',EP+'/'+direct,{'name':'  Tên API mới  '},204)
 assert by_id(lists(api))==renamed(before,direct,'Tên API mới')
 assert {pid:req(api,'GET','/catalog/products/'+pid) for pid in catalog}==catalog
 print('PASS ENG-SAV-004 authenticated API positive name-only PATCH, trim, invalid/default/nonowner rejection, exact list and Catalog preservation',flush=True)
 p.goto(W+'/#/saved?list=default&manage=1')
 expect(p.get_by_role('button',name='Đóng quản lý',exact=True)).to_be_visible()
 expect(p.get_by_role('button',name='Đổi tên',exact=True)).to_have_count(0)
 p.locator('.hub-cards article').filter(has=p.get_by_role('heading',name='Ghế băng Mộc',exact=True)).get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click()
 expect(p.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
 saved_cart=cart(p);assert len(saved_cart)==1 and (saved_cart[0]['id'],saved_cart[0]['variantId'],saved_cart[0]['quantity'])==('moc','dark',1)
 assert cart(q)==[]
 writes=[];errors=[]
 def record(r):
  path=urlsplit(r.url).path
  if r.method in ('POST','PUT','PATCH','DELETE') and path.startswith('/api/v1/engagement/'):
   writes.append((r.method,path,r.post_data_json))
 p.on('request',record);p.on('pageerror',lambda e:errors.append(str(e)))
 for width,height,product in [(1440,980,'Ghế băng Mộc'),(390,844,'Ghế băng Noma')]:
  ident=first_id if width==1440 else create(api,BASE,'noma','natural')
  if width==390:assert ident!=first_id
  p.set_viewport_size({'width':width,'height':height})
  route=W+'/#/saved?list='+ident+'&manage=1';p.goto(route);p.reload()
  trigger=p.locator('.list-management').get_by_role('button',name='Đổi tên',exact=True);expect(trigger).to_be_enabled()
  expect(p.locator('.hub-cards article').get_by_role('heading',name=product,exact=True)).to_be_visible()
  rail=p.get_by_role('navigation',name='Danh sách').locator('a[href="#/saved?list='+ident+'"]')
  expect(rail).to_have_attribute('aria-current','page');expect(rail).to_contain_text(BASE)
  before=lists(api);start=len(writes)
  def open_rename(keyboard=False):
   if keyboard:trigger.focus();p.keyboard.press('Enter')
   else:trigger.click()
   field=p.get_by_label('Tên danh sách',exact=True);expect(field).to_be_visible();expect(field).to_have_value(BASE)
   # The old generic form is allowed only for diagnostic capture; dialog
   # absence is an explicit failing oracle, never considered acceptance.
   dialog=p.get_by_role('dialog',name='Đổi tên danh sách',exact=True)
   form=p.locator('form').filter(has=field)
   mark(width,'accessible rename dialog',dialog.count()==1,dialog.count())
   try:expect(field).to_be_focused(timeout=1000);focused=True
   except AssertionError:focused=False
   mark(width,'initial focus',focused)
   return field,form,dialog if dialog.count()==1 else form
  field,form,panel=open_rename(True)
  submit=form.locator('button[type=submit]');cancel=form.get_by_role('button',name='Hủy',exact=True);expect(cancel).to_be_visible()
  geometry(width,p,field,submit,panel)
  field.fill('Không lưu bằng Escape');p.keyboard.press('Escape')
  closed=not field.is_visible();mark(width,'Escape closes rename without write',closed)
  if not closed:cancel.click() # Diagnostic cleanup for continuing positive baseline.
  expect(field).to_have_count(0)
  mark(width,'Escape restores opener focus',trigger.evaluate('(e)=>document.activeElement===e'))
  assert writes[start:]==[] and by_id(lists(api))==by_id(before)
  field,form,panel=open_rename()
  field.fill('Không lưu bằng Hủy');form.get_by_role('button',name='Hủy',exact=True).click();expect(field).to_have_count(0)
  mark(width,'Cancel restores opener focus',trigger.evaluate('(e)=>document.activeElement===e'))
  assert writes[start:]==[] and by_id(lists(api))==by_id(before)
  field,form,panel=open_rename()
  for invalid,message in [('', 'Vui lòng nhập tên danh sách.'),('Đã lưu','Tên “Đã lưu” dành cho danh sách mặc định. Chọn tên khác.'),('x'*81,'Tên danh sách không được dài quá 80 ký tự.')]:
   field.fill(invalid);form.locator('button[type=submit]').click()
   expect(p.get_by_role('alert')).to_have_text(message)
   expect(field).to_be_focused();expect(field).to_have_attribute('aria-invalid','true')
   assert writes[start:]==[] and by_id(lists(api))==by_id(before)
  name='Góc đọc mới '+str(width);field.fill('  '+name+'  ')
  with p.expect_response(lambda r:r.request.method=='PATCH' and urlsplit(r.url).path=='/api/v1'+EP+'/'+ident) as ack:
   if width==390:field.press('Enter')
   else:form.locator('button[type=submit]').click()
  assert ack.value.status==204 and ack.value.request.post_data_json=={'name':name}
  expect(field).to_have_count(0);expect(rail).to_contain_text(name);expect(rail).to_have_attribute('aria-current','page')
  expect(p.locator('.list-head h2')).to_contain_text(name)
  expect(trigger).to_be_focused()
  assert p.url==route
  expected=renamed(before,ident,name)
  assert by_id(lists(api))==expected and by_id(lists(foreign))==initial_other
  assert writes[start:]==[('PATCH','/api/v1'+EP+'/'+ident,{'name':name})]
  p.reload();expect(rail).to_contain_text(name);expect(rail).to_have_attribute('aria-current','page')
  expect(p.locator('.hub-cards article').get_by_role('heading',name=product,exact=True)).to_be_visible()
  assert by_id(lists(api))==expected and cart(p)==saved_cart and cart(q)==[]
  assert {pid:req(api,'GET','/catalog/products/'+pid) for pid in catalog}==catalog
  assert not errors
  print(f'PASS ENG-SAV-004 actual owner rename {width}: exact single PATCH, invalid/cancel no writes, route/persisted ID and all memberships/Catalog/Cart/other account preserved',flush=True)
 c.close();other.close();b.close()
Path('rename-browser-results.json').write_text(json.dumps({'results':results,'failures':failures},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'native_and_ux_failures':failures},ensure_ascii=False),flush=True)
assert not failures,'ENG-SAV-004 native panel and UX acceptance failed; see exact per-width metrics'
print('PASS ENG-SAV-004 native rename panel geometry/color and keyboard/focus',flush=True)
