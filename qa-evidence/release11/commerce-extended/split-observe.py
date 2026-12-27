import os,json,pathlib
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r11-extended-split'); web=os.environ['QA_WEB_URL']; trace=[]; observations=[]
fixture=json.loads(os.environ['QA_FIXTURE_JSON']); print('FIXTURE', {k:fixture[k] for k in ('profile','release','order_id','reference','groups') if k in fixture},flush=True)
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append(dict(role=role,path=path,status=r.status,method=r.request.method))
  if r.request.method=='GET' and ('/orders/' in path or path.endswith('/orders')):
   try: observations.append(dict(role=role,path=path,status=r.status,data=r.json()))
   except:pass
 p.on('response',cap)
def go(p,path):p.goto(web.rstrip('/')+'/#'+path);p.wait_for_timeout(900)
def login(p,role):
 go(p,'/admin/orders' if role=='STAFF' else '/account');p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=20000)
with sync_playwright() as P:
 b=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);
 for role,width in [('CUSTOMER',390),('STAFF',1440)]:
  p=b.new_context(viewport={'width':width,'height':900}).new_page();watch(p,role);login(p,role);go(p,('/admin/orders/' if role=='STAFF' else '/orders/')+fixture['order_id']);p.wait_for_timeout(700);body=p.locator('body').inner_text();print(role,body,flush=True);p.screenshot(path=str(D/(role+'.png')),full_page=True);observations.append(dict(role=role,ui=body))
 b.close()
(D/'observed.json').write_text(json.dumps({'fixture':{k:fixture[k] for k in ('profile','release','order_id','reference','groups') if k in fixture},'trace':trace,'observations':observations},ensure_ascii=False,indent=2))
