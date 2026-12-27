import os,json,pathlib,uuid,re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r11-extended');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[];trace=[];quotes=[];placed=[]
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(500)
def body(p):return p.locator('body').inner_text()
def ss(p,k):p.screenshot(path=str(D/(k+'.png')),full_page=True)
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(300)
def click(p,t):p.get_by_text(t,exact=True).filter(visible=True).last.click();p.wait_for_timeout(300)
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
  if r.request.method=='POST':
   if path.endswith('/checkout/quote'):
    try:quotes.append({'role':role,'request':r.request.post_data_json,'response':r.json(),'status':r.status})
    except:pass
   if path.endswith('/orders'):
    try:placed.append((role,r.request,r.status,r.json()))
    except:pass
 p.on('response',cap)
def prepare(p,finish='Gỗ tự nhiên',coupon=None):
 go(p,'/products/moc');p.get_by_label(finish,exact=True).check();p.get_by_label('Số lượng',exact=True).fill('1');btn(p,'Thêm vào giỏ');p.wait_for_timeout(650);go(p,'/cart')
 if coupon:
  p.locator('summary').filter(has_text='Mã khuyến mãi').click();p.get_by_placeholder('Nhập mã khuyến mãi').fill(coupon);btn(p,'Áp dụng')
 go(p,'/checkout');p.get_by_label('Họ tên').fill('QA Synthetic Buyer');p.get_by_label('Số điện thoại').fill('0900000021');p.get_by_label('Địa chỉ giao hàng').fill('QA Synthetic Address');p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(450);p.get_by_label('Hình thức nhận hàng').select_option(index=1);p.get_by_label('Lịch khả dụng').select_option(index=1);btn(p,'Tiếp tục thanh toán');p.get_by_label('Thanh toán khi nhận hàng').check();p.locator('input[type=checkbox]').check();btn(p,'Kiểm tra đơn hàng');return quotes[-1]
def fresh(b,role,width=390):
 p=b.new_context(viewport={'width':width,'height':844 if width==390 else 900}).new_page();p.set_default_timeout(8000);watch(p,role);return p
import sys
P=sync_playwright().start();b=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);s=fresh(b,'staff',1440);go(s,'/admin/orders');s.get_by_label('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);s.get_by_label('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD']);btn(s,'Đăng nhập');s.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=20000)
def show(p):
 print(body(p)[:8000]);print('CTRLS',p.locator('input,select,textarea').evaluate_all("xs=>xs.map(x=>[x.tagName,x.type,x.labels?.[0]?.innerText,x.type==='password'?'[redacted]':x.value])"),flush=True)
print('READY',b.version,flush=True)
for ln in sys.stdin:
 try:
  if ln.strip()=='QUIT':break
  exec(ln,globals())
 except Exception as e:print(repr(e))
 sys.stdout.flush()
b.close()

