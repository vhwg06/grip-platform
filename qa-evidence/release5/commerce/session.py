import os,sys,json,time,pathlib,uuid
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r2'); web=os.environ['QA_WEB_URL']; api=os.environ['QA_API_URL']; P=sync_playwright().start(); B=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']); C=B.new_context(viewport={'width':1440,'height':900}); pg=C.new_page(); pg.set_default_timeout(4000)
calls=[]; orders=[]; quotes=[]; evidence=[]
def capture(r):
 p=urlparse(r.url).path
 if '/api/v1/' not in p:return
 calls.append(dict(method=r.request.method,path=p,status=r.status))
 if r.request.method=='POST' and p.endswith('/checkout/quote'):
  try:quotes.append((r.request.post_data_json,r.status,r.json()))
  except:pass
 if r.request.method=='POST' and p.endswith('/orders'):
  try:orders.append((r.request,r.status,r.json()))
  except:pass
pg.on('response', capture)
def go(p):pg.goto(web.rstrip('/')+'/'+p.lstrip('/'));pg.wait_for_timeout(400)
def show():print(pg.locator('body').inner_text()[:6000]);print('CTRLS',pg.locator('input,select,textarea').evaluate_all("xs=>xs.map(x=>[x.tagName,x.type,x.labels?.[0]?.innerText,x.type==='password'?'[redacted]':x.type==='checkbox'?x.checked:x.value])"))
def click(s):pg.get_by_text(s,exact=True).last.click();pg.wait_for_timeout(250)
def btn(s):pg.get_by_role('button',name=s,exact=True).last.click();pg.wait_for_timeout(250)
def ss(s):pg.screenshot(path=str(D/(s+'.png')),full_page=True)
def note(id,ok,details):
 evidence.append(dict(id=id,status=ok,viewport=pg.viewport_size,details=details));(D/'cases.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2));(D/'http-trace.json').write_text(json.dumps(calls,ensure_ascii=False,indent=2));print(id,ok,details)
def prod(variant='Gỗ tự nhiên',n=1):
 go('#/products/moc');pg.get_by_label(variant,exact=True).check();pg.get_by_label('Số lượng',exact=True).fill(str(n));btn('Thêm vào giỏ')
def buyer(name='QA test',zone='TP. Hồ Chí Minh',service=1,address='123 QA Street'):
 pg.get_by_label('Họ tên').fill(name);pg.get_by_label('Số điện thoại').fill('0901234567');pg.locator('select').nth(0).select_option(label=zone);pg.wait_for_timeout(350);pg.locator('select').nth(1).select_option(index=service);pg.locator('select').nth(2).select_option(index=1);
 if address:pg.get_by_label('Địa chỉ giao hàng').fill(address)
def payment(s='Thanh toán khi nhận hàng'):
 pg.get_by_label(s,exact=False).check();pg.locator('input[type=checkbox]').check();btn('Kiểm tra đơn hàng')
print('READY',B.version,pg.evaluate('navigator.platform'),flush=True)
for ln in sys.stdin:
 try:
  if ln.strip()=='QUIT':break
  exec(ln,globals())
 except Exception as e: print(repr(e))
 sys.stdout.flush()
B.close()
