import os,json,re,pathlib
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r4');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];out=[];ev=[]
def rec(n,s,e,a):out.append(dict(id=n,status=s,expected=e,actual=str(a)[:4000]));print(n,s,str(a)[:1100],flush=True)
def body(p):return p.locator('body').inner_text()
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def click(p,t):p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(700)
def fields(p):return p.locator('input,textarea,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null])')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);staff=b.new_context(viewport={'width':1440,'height':1000});cust=b.new_context(viewport={'width':1440,'height':1000});p=staff.new_page();q=cust.new_page();p.set_default_timeout(6000);q.set_default_timeout(6000)
 def listen(r):
  if '/api/v1/' not in r.url or '/session' in r.url or r.request.method=='GET':return
  try:x=r.json()
  except:x=r.text()
  # no credentials in captured workflow
  ev.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=x))
 p.on('response',listen);q.on('response',listen)
 try:
  nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);click(p,'Đăng nhập')
  nav(q,'products/moc');q.get_by_role('button',name=re.compile('Thêm vào giỏ')).first.click();q.wait_for_timeout(800);nav(q,'checkout')
  for label,value in [('Họ tên','QA Issue Test'),('Số điện thoại','0901234567'),('Địa chỉ giao hàng','10 QA Test Street')]:q.get_by_label(label,exact=False).first.fill(value)
  if q.locator('input[type=email]').count():q.locator('input[type=email]').first.fill('qa-issue@example.invalid')
  for i in range(3):q.locator('select').nth(i).select_option(index=1);q.wait_for_timeout(750)
  click(q,'Tiếp tục thanh toán');q.get_by_role('radio',name=re.compile('Thanh toán khi nhận')).check();q.get_by_role('checkbox').last.check();click(q,'Kiểm tra đơn hàng');q.get_by_role('button',name=re.compile('đặt hàng',re.I)).first.click();q.wait_for_timeout(1100)
  order=re.search('GR-[A-Z0-9]+',body(q)).group(0);q.get_by_role('link',name='Xem chi tiết đơn hàng').click();q.wait_for_timeout(800);orderurl=q.url
  nav(p,'admin/orders');p.locator('a[href*="/admin/orders/"]').first.click();p.wait_for_timeout(700)
  for nm in ['Đã xác nhận','Đang vận chuyển','Đang giao','Hoàn thành']:
   btn=p.get_by_role('button',name=nm,exact=True)
   if btn.count():
    btn.first.click();p.wait_for_timeout(350)
    if p.get_by_role('button',name='Xác nhận',exact=True).count():click(p,'Xác nhận')
  q.goto(orderurl);q.wait_for_timeout(800)
  support=q.get_by_role('link',name='Hỗ trợ sau mua');support.click();q.wait_for_timeout(800);entry=q.url
  ids={}
  for kind in ['part','quality']:
   q.goto(entry);q.wait_for_timeout(650);q.locator('select').first.select_option(value=kind);q.wait_for_timeout(700);print('CASEFORM',kind,fields(q),body(q)[-1500:],q.get_by_role('button').all_text_contents(),flush=True)
   # identical purchased line and neutral reason for both explicitly distinct user intents
   if q.locator('input[type=number]').count():q.locator('input[type=number]').first.fill('1')
   if q.locator('textarea').count():q.locator('textarea').first.fill('QA synthetic assistance')
   if q.locator('input[type=file]').count():print('File input present; leave optional blank',flush=True)
   submit=q.get_by_role('button',name=re.compile('Gửi yêu cầu|Tạo yêu cầu',re.I))
   if not submit.count() or not submit.first.is_enabled():rec('G12-'+kind,'BLOCKED','supported customer issue submission with same SKU and qty','submission disabled; '+body(q)[-1000:]);continue
   submit.first.click();q.wait_for_timeout(1000);print('CASE CREATED',kind,q.url,body(q)[-1300:],flush=True)
   ids[kind]=q.url; q.screenshot(path=str(D/('case-public-'+kind+'.png')),full_page=True)
  nav(p,'admin/aftersales');p.get_by_label('Tìm kiếm').fill(order);p.wait_for_timeout(850);print('CASE LIST',body(p)[-1700:],flush=True);p.screenshot(path=str(D/'distinct-case-list.png'),full_page=True)
  links=p.locator('a[href*="/admin/aftersales/"]').evaluate_all('(es)=>Array.from(new Set(es.map(e=>e.getAttribute("href"))))');details=[]
  for link in links:
   p.goto(W+'/'+link);p.wait_for_timeout(850);details.append(body(p));p.screenshot(path=str(D/('case-detail-'+str(len(details))+'.png')),full_page=True)
  print('DETAILS',details,flush=True)
  list_resp=staff.request.get(A+'/admin/support-cases');print('PUBLIC STAFF CASE API',list_resp.status,list_resp.text()[:4000],flush=True)
  ev.append(dict(method='GET',path='/admin/support-cases',status=list_resp.status,response=list_resp.json() if list_resp.status==200 else list_resp.text()))
  intact=len(details)>=2 and any('Thiếu bộ phận' in s for s in details) and any('Vấn đề chất lượng' in s for s in details)
  rec('G12 AFS-ADM-002 / PART-001 / QLT-001','PASS' if intact else 'FAIL' if len(ids)==2 else 'BLOCKED','both cases persisted and staff displays distinct canonical intent with matching purchased item',{'order':order,'public_cases':ids,'details':[s[-2000:] for s in details]})
 except Exception as e:rec('G12 workflow','BLOCKED','complete ordinary downstream case workflow',str(e)+' CUSTOMER '+body(q)[-1000:]+' STAFF '+body(p)[-500:])
 (D/'aftersales.json').write_text(json.dumps({'release':'9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd','cases':out,'evidence':ev},indent=2,ensure_ascii=False))
