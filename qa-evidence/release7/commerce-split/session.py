import os,sys,json,pathlib
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r4-split');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];F=json.loads(os.environ['QA_FIXTURE_JSON']); print('FIXTURE FIELDS',list(F.keys()),flush=True)
P=sync_playwright().start();B=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);C=B.new_context(viewport={'width':1440,'height':900});pg=C.new_page();pg.set_default_timeout(5000);trace=[];cases=[];responses=[]
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
  if '/orders/' in path and r.request.method=='GET' and r.status==200:
   try:responses.append({'role':role,'path':path,'status':r.status,'json':r.json()})
   except:pass
 p.on('response',cap)
watch(pg,'customer')
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(600)
def show(p):print(p.locator('body').inner_text()[:6500]);print('controls',p.locator('input,select,textarea').evaluate_all("xs=>xs.map(x=>[x.tagName,x.type,x.labels?.[0]?.innerText,x.type==='password'?'[redacted]':x.value])"))
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(350)
def click(p,t):p.get_by_text(t,exact=True).last.click();p.wait_for_timeout(350)
def ss(p,k):p.screenshot(path=str(D/(k+'.png')),full_page=True)
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def login(p,role):
 if role=='customer':
  go(p,'/account');p.get_by_label('Email',exact=True).fill(os.environ['QA_CUSTOMER_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_CUSTOMER_PASSWORD'])
 else:
  go(p,'/admin/orders');p.get_by_label('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD'])
 btn(p,'Đăng nhập');p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=20000);p.wait_for_timeout(600)
print('READY',B.version,flush=True)
for ln in sys.stdin:
 try:
  if ln.strip()=='QUIT':break
  exec(ln,globals())
 except Exception as e:print(repr(e))
 sys.stdout.flush()
B.close()
