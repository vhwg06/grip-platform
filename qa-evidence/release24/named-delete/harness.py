from playwright.sync_api import sync_playwright
import os,re,json,hashlib,traceback
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r24-list-delete'); W=os.environ['QA_WEB_URL']
class App:
 def __init__(s,b,role=None,route='/account'):
  s.ctx=b.new_context(viewport={'width':1440,'height':900});s.p=s.ctx.new_page();s.p.set_default_timeout(12000);s.net=[];s.p.on('response',lambda r:s.net.append([r.request.method,r.status,r.url.split('/api/v1/')[-1]]) if '/api/v1/' in r.url else None)
  if role:
   s.goto(route);s.p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);s.p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);s.click('Đăng nhập');s.p.locator('input[type=password]').first.wait_for(state='hidden',timeout=18000)
 def goto(s,p):s.p.goto(W+'/#'+p);s.p.wait_for_timeout(750)
 def btn(s,t):return s.p.get_by_role('button',name=t,exact=True)
 def click(s,t):s.btn(t).first.click();s.p.wait_for_timeout(650)
 def fill(s,l,t):s.p.get_by_label(l).first.fill(t)
 def wait(s,t):s.p.get_by_text(t,exact=False).filter(visible=True).first.wait_for(timeout=18000)
 def body(s):return s.p.locator('body').inner_text()
 def confirm(s):
  if s.btn('Xác nhận').count():s.click('Xác nhận')
 def links(s):return [(e.inner_text(),e.get_attribute('href')) for e in s.p.get_by_role('link').all() if e.is_visible()]
 def reload(s):s.p.reload();s.p.wait_for_timeout(1000)
cases=[]; observations={}
def ck(k,ok,detail=''):
 row=[k,'PASS' if ok else 'FAIL',detail];cases.append(row);print('CASE',json.dumps(row,ensure_ascii=False),flush=True);(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def safe(v):
 return re.sub(r'[a-fA-F0-9-]{24,}','SYN-ID',str(v))
def note(k,v):
 observations[k]=v;print(k,json.dumps(v,ensure_ascii=False),flush=True);(D/'observations.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2))
def shoot(a,k):
 path=D/(k+'.png');a.p.screenshot(path=str(path),full_page=True,animations='disabled')
 note(k,{'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'viewport':a.p.viewport_size,'scrollWidth':a.p.evaluate('document.documentElement.scrollWidth')})
def observed_get(a,pat):
 paths=[z[2] for z in a.net if z[0]=='GET' and re.fullmatch(pat,z[2])]
 if not paths:raise Exception('No observed GET '+pat)
 return a.p.evaluate("async p=>{let r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1])
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);a=App(b,'CUSTOMER');other=App(b,'OTHER')
 def setsize(w):a.p.set_viewport_size({'width':w,'height':900});a.p.wait_for_timeout(350)
 def buttons():
  return a.p.locator('button:visible').evaluate_all("es=>es.map(e=>[e.innerText,e.getAttribute('aria-label'),e.disabled])")
 def visible_text(label):return a.p.get_by_text(label,exact=True).filter(visible=True).first
 def selected_product(slug,variant):
  a.goto('/products/'+slug)
  if variant:
   el=a.p.get_by_label(variant,exact=True)
   if el.count() and el.first.is_visible():el.first.check();a.p.wait_for_timeout(350)
  a.btn('Lưu sản phẩm').wait_for();a.click('Lưu sản phẩm');a.wait('Đã lưu')
 def hub():
  a.goto('/account/saved');a.btn('+ Tạo danh sách').wait_for();a.p.wait_for_timeout(650)
 def create(name):
  hub();a.click('+ Tạo danh sách');a.p.locator('input[type=text]:visible').first.fill(name)
  if a.btn('Lưu').count():a.click('Lưu')
  elif a.btn('Tạo danh sách').count():a.click('Tạo danh sách')
  else:raise Exception('Unknown list create control '+safe(buttons()))
  a.wait(name)
 def open_list(name):
  hub();l=a.p.get_by_role('link',name=re.compile('^'+re.escape(name)+r'\s+\d+ sản phẩm'))
  if l.count():l.first.click();a.p.wait_for_timeout(650)
  elif name=='Đã lưu':a.click('Xem danh sách')
  else:raise Exception('No actual named list link')
  if a.btn('Xem danh sách').count() and not a.btn('Đóng quản lý').count():a.click('Xem danh sách')
  a.p.wait_for_timeout(900)
 def card(product):
  t=a.p.get_by_text(product,exact=True).filter(visible=True).first
  return t.evaluate_handle("""e=>{let n=e;while(n&&n!==document.body){if(n.querySelector('select')&&Array.from(n.querySelectorAll('button')).some(b=>b.innerText==='Thêm vào giỏ hàng'))return n;n=n.parentElement}return e.parentElement}""").as_element()
 def api_summary(since=0):
  return [[m,c,safe(p)] for m,c,p in a.net[since:] if m in ['POST','PUT','PATCH','DELETE']]
 def delete_trigger():
  if a.btn('Xem danh sách').count() and not a.btn('Xóa danh sách').count():a.click('Xem danh sách')
  z=a.btn('Xóa danh sách')
  if z.count() and z.first.is_visible():z.first.click();a.p.wait_for_timeout(600);return
  candidates=[x for x in a.p.get_by_role('button').all() if x.is_visible() and re.search('quản lý|tùy chọn|thao tác|thêm',x.get_attribute('aria-label') or '',re.I)]
  for x in candidates:
   if re.search('danh sách',x.get_attribute('aria-label') or '',re.I):
    x.click();a.p.wait_for_timeout(350)
    if a.btn('Xóa danh sách').count():a.click('Xóa danh sách');return
  raise Exception('No actual delete control: '+safe(buttons()))
 def cart_snapshot():
  setsize(1440);a.goto('/cart');a.wait('Ghế băng Mộc');a.p.wait_for_timeout(600);return a.body()
 try:
  selected_product('moc','Gỗ tối');selected_product('noma',None)
  create('QA R24 Remove Me');create('QA R24 Retain Me')
  open_list('Đã lưu');note('default-controls',buttons());note('default-before-assign',safe(a.body()));shoot(a,'default-before-assign')
  assert 'Ghế băng Mộc' in a.body() and 'Ghế băng Noma' in a.body(),'Actual two saved products absent'
  for product,name in [('Ghế băng Mộc','QA R24 Remove Me'),('Ghế băng Noma','QA R24 Retain Me')]:
   x=card(product);sel=x.query_selector('select');assert sel,'Missing actual list assignment control'
   sel.select_option(label=name);a.p.wait_for_timeout(850)
  note('default-after-assign',safe(a.body()))
  ck('mandatory default list has no delete control',not a.btn('Xóa danh sách').count())
  # Add ordinary saved target to cart, not an order.
  x=card('Ghế băng Mộc');btn=next(z for z in x.query_selector_all('button') if z.inner_text().strip()=='Thêm vào giỏ hàng');btn.click();a.p.wait_for_timeout(800)
  c0=cart_snapshot();note('cart-before-digest',digest(c0));shoot(a,'cart-before')
  open_list('QA R24 Retain Me');keep=a.body();note('retained-list-before',safe(keep));shoot(a,'retained-list-before')
  ck('retained named list actual Noma only','Ghế băng Noma' in keep and 'Ghế băng Mộc' not in keep)
  open_list('QA R24 Remove Me');rm=a.body();note('delete-target-before',safe(rm));note('delete-target-controls',buttons());shoot(a,'target-before')
  ck('deletable named list actual Mộc exact variant','Ghế băng Mộc' in rm and 'Gỗ tối' in rm and 'Ghế băng Noma' not in rm)
  # Cancel on desktop then mobile, only then intended isolated list delete.
  n=len(a.net);delete_trigger();d=a.p.get_by_role('dialog');note('desktop-confirm',safe(d.inner_text() if d.count() else a.body()));note('desktop-confirm-controls',buttons());shoot(a,'desktop-delete-confirm')
  if a.btn('Hủy').count():a.click('Hủy')
  else:raise Exception('No ordinary cancel offered')
  ck('desktop cancellation zero DELETE',not any(x[0]=='DELETE' for x in a.net[n:]));a.reload();ck('desktop cancel retains exact list and variant','QA R24 Remove Me' in a.body() and 'Ghế băng Mộc' in a.body())
  setsize(390);a.p.wait_for_timeout(500);n=len(a.net);delete_trigger();d=a.p.get_by_role('dialog');note('mobile-confirm',safe(d.inner_text() if d.count() else a.body()));shoot(a,'mobile-delete-confirm')
  if a.btn('Hủy').count():a.click('Hủy')
  else:raise Exception('No ordinary mobile cancel')
  ck('mobile cancellation zero DELETE',not any(x[0]=='DELETE' for x in a.net[n:]));a.reload()
  n=len(a.net);delete_trigger();d=a.p.get_by_role('dialog');txt=d.inner_text() if d.count() else a.body();note('intended-confirm-text',safe(txt))
  assert 'Xóa danh sách “QA R24 Remove Me”?' in txt,'Exact intended target not visible in confirmation, stop'
  choices=[x for x in ['Xóa danh sách','Xóa','Xác nhận'] if (d.get_by_role('button',name=x,exact=True).count() if d.count() else a.btn(x).count())]
  assert choices,'No explicit expected deletion confirm'
  if d.count():d.get_by_role('button',name=choices[0],exact=True).click()
  else:a.btn(choices[0]).last.click()
  a.p.wait_for_timeout(900);note('delete-http',api_summary(n));shoot(a,'after-intended-delete')
  hub();ck('named list removed after fresh hub reload','QA R24 Remove Me' not in a.body() and 'QA R24 Retain Me' in a.body())
  open_list('QA R24 Retain Me');ck('independent retained list exact selection survives','Ghế băng Noma' in a.body() and 'Ghế băng Mộc' not in a.body());shoot(a,'retained-list-after')
  open_list('Đã lưu');ck('default saved products and selected variant survive','Ghế băng Mộc' in a.body() and 'Gỗ tối' in a.body() and 'Ghế băng Noma' in a.body());shoot(a,'default-after')
  c1=cart_snapshot();note('cart-after-digest',digest(c1));ck('cart exact visible readback unchanged',c1==c0);shoot(a,'cart-after')
  other.goto('/account/saved');other.p.wait_for_timeout(650);ck('other ordinary own saved hub not exposing owner lists','QA R24 Remove Me' not in other.body() and 'QA R24 Retain Me' not in other.body())
  a.goto('/products/moc');a.wait('Ghế băng Mộc');ck('Catalog product still available',a.btn('Thêm vào giỏ').count()>0)
 except Exception as e:
  note('blocked_or_error',safe(str(e))[:1400]);note('current-visible',safe(a.body())[:5000]);note('current-controls',buttons());traceback.print_exc()
 b.close()
