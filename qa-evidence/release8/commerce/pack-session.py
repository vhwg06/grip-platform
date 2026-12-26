import os,sys,json,pathlib,time,re
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r5-pack');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];P=sync_playwright().start();B=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);C=B.new_context(viewport={'width':1440,'height':900});pg=C.new_page();pg.set_default_timeout(5000);trace=[];cases=[];quotes=[];orders=[]
def watch(p,who):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append(dict(role=who,method=r.request.method,path=path,status=r.status))
  if r.request.method=='POST' and path.endswith('/checkout/quote'):
   try:quotes.append((r.status,r.request.post_data_json,r.json().get('snapshot')))
   except:pass
  if r.request.method=='POST' and path.endswith('/orders'):
   try:orders.append((r.status,r.json()))
   except:pass
 p.on('response',cap)
watch(pg,'staff')
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(550)
def show(p):print(p.locator('body').inner_text()[:7000]);print('CTRLS',p.locator('input,select,textarea').evaluate_all("xs=>xs.map(x=>[x.tagName,x.type,x.labels?.[0]?.innerText,x.type==='password'?'[redacted]':x.value])"))
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(350)
def click(p,t):p.get_by_text(t,exact=True).last.click();p.wait_for_timeout(350)
def ss(p,s):p.screenshot(path=str(D/(s+'.png')),full_page=True)
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
print('READY',B.version,flush=True)
for ln in sys.stdin:
 try:
  if ln.strip()=='QUIT':break
  exec(ln,globals())
 except Exception as e:print(repr(e))
 sys.stdout.flush()
B.close()
