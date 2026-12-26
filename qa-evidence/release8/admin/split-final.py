import os,json,pathlib,re
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r5-split');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];out=[];ev=[]
def body(p):return p.locator('body').inner_text()
def rec(n,ok,e,a):out.append(dict(id=n,status='PASS' if ok else 'FAIL',expected=e,actual=str(a)[:4000]));print(n,ok,str(a)[:500],flush=True)
def button(p,name):return p.get_by_role('button',name=name,exact=True)
def click(p,name,n=0):button(p,name).nth(n).click();p.wait_for_timeout(700)
def groups(p):
 s=body(p);start=s.index('Nhóm giao nhận');m=s[start:];one=m.index('Nhóm 1');two=m.index('Nhóm 2');return [m[one:two],m[two:]]
def save(p,n):p.screenshot(path=str(D/(n+'.png')),full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);ctx=b.new_context(viewport={'width':1440,'height':1000});p=ctx.new_page();p.set_default_timeout(8000);p.goto(W+'/#/admin/orders');p.wait_for_timeout(700);p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);click(p,'Đăng nhập');p.wait_for_timeout(1400)
 def observe(r):
  if '/api/v1/admin/' not in r.url or '/session' in r.url:return
  try:j=r.json()
  except:j=r.text()
  if '/orders' in r.url or 'fulfillment' in r.url:ev.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=j))
 p.on('response',observe)
 try:
  p.goto(W+'/#/admin/orders');p.wait_for_timeout(900);orders=ctx.request.get(A+'/admin/orders').json();r=next(x for x in orders if x['customer_name']=='QA Split Fixture');code=r['code'];id=r['id'];url=W+'/#/admin/orders/'+id
  p.goto(url);p.wait_for_timeout(1000)
  def exact(p):
   g1,g2=groups(p);return all(t in g1 for t in ['Gỗ tự nhiên','MOC-NATURAL','× 1']) and 'MOC-DARK' not in g1 and all(t in g2 for t in ['Gỗ tối','MOC-DARK','× 1']) and 'MOC-NATURAL' not in g2
  rec('G09-SPLIT-01 desktop',exact(p),'each group exact historical SKU, label, qty from checkout snapshot, no cross-sibling confusion',groups(p));save(p,'split-desktop')
  p.set_viewport_size({'width':390,'height':844});p.reload();p.wait_for_timeout(1000);rec('G09-SPLIT-01 mobile',exact(p) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'),'same source rows without overflow',groups(p));save(p,'split-mobile');p.set_viewport_size({'width':1440,'height':1000})
  # Old actual open confirmation, independent tab completes just the first group.
  old=ctx.new_page();old.on('response',observe);old.goto(url);old.wait_for_timeout(850);assert button(old,'Hủy đơn hàng').count();click(old,'Hủy đơn hàng');save(old,'stale-open-cancel');print('STALE DIALOG',body(old)[-1400:],button(old,'Xác nhận').count(),flush=True)
  fresh=ctx.new_page();fresh.on('response',observe);fresh.goto(url);fresh.wait_for_timeout(1000)
  if button(fresh,'Đã xác nhận').count():click(fresh,'Đã xác nhận');click(fresh,'Xác nhận')
  click(fresh,'Đang vận chuyển',0);click(fresh,'Xác nhận');click(fresh,'Hoàn thành',0);click(fresh,'Xác nhận');fresh.reload();fresh.wait_for_timeout(900);state1=groups(fresh);save(fresh,'mixed-state-desktop')
  before=ctx.request.get(A+'/admin/orders').json();before=next(x for x in before if x['id']==id);beforef=ctx.request.get(A+'/admin/orders/'+id+'/fulfillment').json()
  rec('G09-SPLIT-02 mixed fresh desktop','Hoàn thành' in state1[0] and 'Đang chuẩn bị' in state1[1] and before.get('can_cancel') is False and button(fresh,'Hủy đơn hàng').count()==0,'one delivered one preparing, can_cancel false, no unwarranted action',{'groups':state1,'order':before.get('status'),'can_cancel':before.get('can_cancel')})
  fresh.set_viewport_size({'width':390,'height':844});fresh.reload();fresh.wait_for_timeout(900);rec('G09-SPLIT-02 mixed fresh mobile',button(fresh,'Hủy đơn hàng').count()==0 and exact(fresh),'no invalid cancel, group rows same',groups(fresh));save(fresh,'mixed-state-mobile')
  # Submit previously-open actual dialog with no fabricated state; observe domain's stale refusal and latest UI.
  start=len(ev);click(old,'Xác nhận');old.wait_for_timeout(950);staleResponses=[e for e in ev[start:] if e['method']!='GET'];print('STALE RESPONSE',staleResponses,flush=True);save(old,'stale-cancel-result')
  after=next(x for x in ctx.request.get(A+'/admin/orders').json() if x['id']==id);afterf=ctx.request.get(A+'/admin/orders/'+id+'/fulfillment').json()
  rec('G09-SPLIT-02 stale confirm',any(e['status']>=400 for e in staleResponses) and before==after and button(old,'Hủy đơn hàng').count()==0 and 'Hoàn thành' in groups(old)[0] and 'Đang chuẩn bị' in groups(old)[1],'stale submit refused, actual reload state shown, no order mutation',[staleResponses,before==after,groups(old),body(old)[:700]])
  fresh.reload();fresh.wait_for_timeout(900);new=groups(fresh);rec('G09-SPLIT-02 group history unchanged',state1==new and beforef==afterf,'group state and history unchanged by denied stale cancellation',[state1,new,beforef==afterf]);save(fresh,'mixed-final')
 except Exception as e:out.append(dict(id='split harness',status='BLOCKED',expected='complete fixture exercise',actual=str(e)+' '+body(p)[-1000:]));print('BLOCKED',str(e),flush=True)
 (D/'split-final.json').write_text(json.dumps({'release':'c77dfa8019f375379ccb747024e72a135740a651','tree':'caabac7e3790442d0ba5cda558d1a6a2f7bc450a','cases':out,'evidence':ev},ensure_ascii=False,indent=2))
