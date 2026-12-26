import os,json,pathlib,re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r5-split');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];F=json.loads(os.environ['QA_FIXTURE_JSON']);trace=[];cases=[];captured=[]
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
  if '/orders/' in path and r.status==200 and r.request.method=='GET':
   try:captured.append((role,path,r.json()))
   except:pass
 p.on('response',cap)
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(600)
def body(p):return p.locator('body').inner_text()
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(350)
def click(p,t):p.get_by_text(t,exact=True).last.click();p.wait_for_timeout(350)
def ss(p,k):p.screenshot(path=str(D/(k+'.png')),full_page=True)
def login(p,role):
 if role=='customer':
  go(p,'/account');p.get_by_label('Email',exact=True).fill(os.environ['QA_CUSTOMER_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_CUSTOMER_PASSWORD'])
 else:
  go(p,'/admin/orders');p.get_by_label('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD'])
 btn(p,'Đăng nhập');p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=20000);p.wait_for_timeout(700)
def state(role='customer'):
 oo=next(x[2] for x in reversed(captured) if x[0]==role and isinstance(x[2],dict) and 'checkout_snapshot' in x[2])
 gg=next(x[2] for x in reversed(captured) if x[0]==role and isinstance(x[2],dict) and 'groups' in x[2])
 return oo,gg
def groups_visible(p,gg,o,tag):
 text=body(p)
 parts=re.split(r'Nhóm \d+ ·',text)
 d=[]
 for i,g in enumerate(gg['groups']):
  block=parts[i+1].split('Lịch sử đơn hàng')[0] if len(parts)>i+1 else ''
  if i==len(gg['groups'])-1:block=block.split('Sản phẩm đã mua')[0].split('Tóm tắt đơn hàng')[0]
  for a in g['allocations']:
   line=next(l for l in o['items'] if l['line_id']==a['line_id'])
   want=[line['sku'],line['variant_label'],f'× {a["quantity"]}']
   ok=all(x in block for x in want)
   d.append({'group':i+1,'expected':want,'visible_group':block.strip()[:850],'ok':ok})
 note(tag,'PASS' if len(d)==2 and all(x['ok'] for x in d) else 'FAIL',d)
with sync_playwright() as P:
 B=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);print('Chromium',B.version,F['release'],F['origin'],flush=True)
 C=B.new_context(viewport={'width':1440,'height':900});p=C.new_page();p.set_default_timeout(6000);watch(p,'customer')
 S=B.new_context(viewport={'width':1440,'height':900});ap=S.new_page();ap.set_default_timeout(6000);watch(ap,'staff')
 try:
  login(p,'customer');go(p,'/orders/'+F['order_id']);o,g=state();ss(p,'initial-desktop')
  groups_visible(p,g,o,'G09-SPLIT-01-desktop')
  p.get_by_role('button',name='Đổi lịch giao nhận',exact=True).nth(1).click();p.get_by_label('Lịch mới').select_option(index=2);btn(p,'Xác nhận đổi lịch');p.wait_for_timeout(500)
  g1=next(x[2] for x in reversed(captured) if x[0]=='customer' and 'groups' in x[2]);ss(p,'reschedule-group2')
  note('G09-isolated-reschedule','PASS' if g1['groups'][0]==g['groups'][0] and g1['groups'][1]['slot']=='2026-12-30' else 'FAIL',[(x['status'],x['slot'],x['version']) for x in g1['groups']])
  login(ap,'staff');go(ap,'/admin/orders');ap.get_by_text(F['order_reference'],exact=True).click();ap.wait_for_timeout(600);btn(ap,'Đã xác nhận');btn(ap,'Xác nhận');ap.get_by_role('button',name='Đang vận chuyển',exact=True).first.click();btn(ap,'Xác nhận');ap.get_by_role('button',name='Hoàn thành',exact=True).first.click();btn(ap,'Xác nhận');ss(ap,'mixed-staff-setup')
  p.reload();p.wait_for_timeout(850);o2,g2=state();ss(p,'mixed-desktop');groups_visible(p,g2,o2,'G09-SPLIT-01-mixed-desktop')
  note('G09-mixed-cancel-lock','PASS' if not o2['can_cancel'] and p.get_by_role('button',name='Hủy đơn hàng',exact=True).count()==0 and g2['groups'][0]['status']=='completed' and g2['groups'][1]['status']=='preparing' else 'FAIL',{'can_cancel':o2['can_cancel'],'group_states':[(x['status'],x['slot']) for x in g2['groups']],'cancel_btn':p.get_by_role('button',name='Hủy đơn hàng',exact=True).count()})
  p.set_viewport_size({'width':390,'height':844});p.reload();p.wait_for_timeout(750);ss(p,'mixed-mobile');groups_visible(p,g2,o2,'G09-SPLIT-01-mixed-mobile')
  assert p.get_by_role('button',name='Đổi lịch giao nhận',exact=True).count()==1
  click(p,'Đổi lịch giao nhận');p.get_by_label('Lịch mới').select_option(label='2026-12-31');btn(p,'Xác nhận đổi lịch');p.wait_for_timeout(550);o3,g3=state();ss(p,'eligible-group2-reschedule-mobile')
  note('G09-mixed-reschedule','PASS' if g3['groups'][0]==g2['groups'][0] and g3['groups'][1]['slot']=='2026-12-31' else 'FAIL',[(x['status'],x['slot'],x['version']) for x in g3['groups']])
  note('G09-snapshot','PASS' if o['checkout_snapshot']==o3['checkout_snapshot'] and o['items']==o3['items'] else 'FAIL',{'snapshot_equal':o['checkout_snapshot']==o3['checkout_snapshot'],'items_equal':o['items']==o3['items'],'total':o3['total_vnd']})
  go(p,'/orders/track');p.get_by_label('Mã đơn hàng').fill(F['order_reference']);p.get_by_label('Số điện thoại đặt hàng').fill(o['phone']);btn(p,'Tra cứu');p.wait_for_timeout(500);ss(p,'tracking-mobile');t=body(p);note('G09-tracking','PASS' if '2026-12-28' in t and '2026-12-31' in t and 'Hoàn thành' in t and 'Đang chuẩn bị' in t else 'FAIL',t)
  (D/'allocation-evidence.json').write_text(json.dumps({'case_fixture':{'release':F['release'],'origin':F['origin'],'reference':F['order_reference']},'purchased_lines':[{k:l.get(k) for k in ('line_id','sku','variant_label','quantity','variant_id')} for l in o['items']],'original':g,'first_reschedule':g1,'mixed':g2,'last':g3,'purchase_snapshot_unchanged':o['checkout_snapshot']==o3['checkout_snapshot']},ensure_ascii=False,indent=2))
 except Exception as e:note('split-harness','BLOCKED',str(e));ss(p,'harness-customer');ss(ap,'harness-staff')
 B.close()
