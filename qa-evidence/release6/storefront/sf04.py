import os,json,time,re,platform
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r3');url=os.environ['QA_WEB_URL'];cases=[]
def case(k,s,d):
 r=dict(case=k,status=s,observed=d);cases.append(r);print(r,flush=True);(o/'sf04.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def go(p,path):p.goto(url+'/#'+path);p.wait_for_timeout(350)
def body(p):return p.locator('body').inner_text()
def snap(p,n):p.screenshot(path=str(o/(n+'.png')),full_page=True)
def setup(b,w):
 c=b.new_context(viewport={'width':w,'height':844 if w==390 else 900});p=c.new_page();p.set_default_timeout(5000);go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(250);return c,p
def correct(t):return 'Gỗ tối' in t and '6.380.000' in t and '2 sản phẩm' in t
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);(o/'env.txt').write_text(b.version+' '+platform.system()+' '+platform.machine())
 for w in [390,1440]:
  for i in range(5):
   c,p=setup(b,w);net=[];p.on('response',lambda r:net.append([r.status,r.request.method,r.url.split('/api/v1/')[-1].split('?')[0]]) if '/api/v1/' in r.url else None)
   target=f'{w}-rapid-{i}';start=time.monotonic();p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();mid=round((time.monotonic()-start)*1000);pending=p.get_by_role('button',name='Đang thêm…').count()
   try:p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click(timeout=2500)
   except Exception as e:print('cart prevented',str(e)[:180],flush=True)
   end=round((time.monotonic()-start)*1000);p.wait_for_timeout(2000);t=body(p);first=p.url;choice='cart' if '#/cart' in first else 'other'
   if choice=='other':
    snap(p,target+'-other')
    if 'Đã thêm vào giỏ hàng' in t:p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click();p.wait_for_timeout(400);t=body(p)
   snap(p,target);case(target,'PASS' if correct(t) else 'FAIL',{'pending_seen':pending,'add_ms':mid,'cart_ms':end,'route':p.url,'body':t[-750:],'network':net[-12:]});p.reload();p.wait_for_timeout(500);case(target+'-reload','PASS' if correct(body(p)) else 'FAIL',body(p)[-380:]);c.close()
  for route in ['account','content']:
   c,p=setup(b,w);key=f'{w}-navigate-{route}'
   p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();pending=p.get_by_role('button',name='Đang thêm…').count()
   if w==390 and route=='content':
    # direct visible menu trigger when available; do not synthesize route
    menu=p.get_by_role('button',name=re.compile('menu|trình đơn|danh mục|điều hướng',re.I))
    if menu.count():menu.first.click()
   if route=='account':lk=p.get_by_role('link',name='Tài khoản',exact=True)
   else:lk=p.get_by_role('link',name='Về GRIP',exact=True)
   if lk.count()==0 or not lk.first.is_visible():
    case(key,'BLOCKED','No immediately visible target link on observed mobile navigation');c.close();continue
   lk.first.click();p.wait_for_timeout(1500);snap(p,key+'-route');go(p,'/cart');case(key,'PASS' if correct(body(p)) else 'FAIL',{'pending_seen':pending,'cart':body(p)[-500:]});c.close()
  # Single simulated local transport failure only after fresh selection, then real retry.
  c,p=setup(b,w);key=f'{w}-failed-add';failed=[]
  def stop(route):
   if not failed:failed.append('resolve');route.abort('failed')
   else:route.continue_()
  p.route('**/catalog/products/moc/resolve',stop)
  p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.wait_for_timeout(1200);t=body(p);q=p.get_by_role('spinbutton').input_value();same='MOC-DARK' in t;qok=q=='2';feedback=bool(re.search('lỗi|không thể|thử lại|thất bại|kết nối',t,re.I));snap(p,key)
  case(key,'PASS' if failed and same and qok and feedback else 'FAIL',{'fault_injected':bool(failed),'quantity':q,'selection':same,'body':t[-900:]})
  p.unroute('**/catalog/products/moc/resolve',stop)
  add=p.get_by_role('button',name='Thêm vào giỏ',exact=True)
  if add.is_enabled():
   add.click();p.wait_for_timeout(1500);go(p,'/cart');case(key+'-retry','PASS' if correct(body(p)) else 'FAIL',body(p)[-500:]);snap(p,key+'-retry')
  else:case(key+'-retry','BLOCKED','Add disabled after fault; visible retry control needs separate handling')
  c.close()
 b.close()
