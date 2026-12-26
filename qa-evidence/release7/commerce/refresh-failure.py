import os,json,pathlib,time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r4');web=os.environ['QA_WEB_URL'];cases=[];trace=[]
def note(k,status,detail):
 cases.append({'id':k,'status':status,'detail':detail});(D/'cases-refresh-failure.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));print(k,status,detail,flush=True)
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(500)
def body(p):return p.locator('body').inner_text()
def click(p,s):p.get_by_text(s,exact=True).last.click();p.wait_for_timeout(300)
def btn(p,s):p.get_by_role('button',name=s,exact=True).last.click();p.wait_for_timeout(300)
def snap(p,k):p.screenshot(path=str(D/(k+'.png')),full_page=True)
def login_staff(p):
 go(p,'/admin/orders');p.get_by_label('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD']);btn(p,'Đăng nhập');p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=16000);p.wait_for_timeout(900);print('staff logged in',body(p)[:650],flush=True)
def track(p,role):
 p.on('response',lambda r:trace.append({'role':role,'method':r.request.method,'path':urlparse(r.url).path,'status':r.status}) if '/api/v1/' in r.url else None)
def order(p):
 placed=[]
 def cap(r):
  if r.request.method=='POST' and r.url.endswith('/orders') and r.status==201:placed.append(r.json())
 p.on('response',cap);go(p,'/products/moc');p.get_by_label('Gỗ tự nhiên',exact=True).check();btn(p,'Thêm vào giỏ');p.wait_for_timeout(450)
 go(p,'/checkout');p.get_by_label('Họ tên').fill('QA R7 reschedule');p.get_by_label('Số điện thoại').fill('0901234567');p.get_by_label('Địa chỉ giao hàng').fill('Synthetic QA Street');p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(450);p.get_by_label('Hình thức nhận hàng').select_option(index=1);p.get_by_label('Lịch khả dụng').select_option(index=1);btn(p,'Tiếp tục thanh toán');p.get_by_label('Thanh toán khi nhận hàng').check();p.locator('input[type=checkbox]').check();btn(p,'Kiểm tra đơn hàng');btn(p,'Xác nhận đặt hàng');p.get_by_text('Xem chi tiết đơn hàng',exact=True).wait_for();click(p,'Xem chi tiết đơn hàng');p.wait_for_timeout(450);p.remove_listener('response',cap);return placed[0]
def staff_open(s,o):
 go(s,'/admin/orders');s.reload();s.wait_for_timeout(1300);s.get_by_role('textbox',name='Tìm kiếm').wait_for(timeout=10000) if s.get_by_role('textbox',name='Tìm kiếm').count() else s.wait_for_timeout(1200);print('staff list',body(s)[-850:],flush=True);s.get_by_text(o['code'],exact=True).click(timeout=12000);s.wait_for_timeout(550)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);sc=b.new_context(viewport={'width':1440,'height':900});s=sc.new_page();s.set_default_timeout(5000);track(s,'staff');login_staff(s)
 for width in [390]:
  try:
   c=b.new_context(viewport={'width':width,'height':844 if width==390 else 900});p=c.new_page();p.set_default_timeout(5000);track(p,'customer-'+str(width));o=order(p);orderpath='/api/v1/orders/'+o['id'];slot=[x for x in body(p).splitlines() if 'Lịch hiện tại' in x][0]
   click(p,'Đổi lịch giao nhận');p.get_by_label('Lịch mới').select_option(index=1);snap(p,str(width)+'-reschedule-open')
   staff_open(s,o);btn(s,'Đã xác nhận');btn(s,'Xác nhận');btn(s,'Đang vận chuyển');btn(s,'Xác nhận');s.wait_for_timeout(350);snap(s,str(width)+'-staff-in-transit')
   start=len(trace); interruptions=[]; pattern='**'+orderpath; p.route(pattern,lambda rt:(interruptions.append(rt.request.method),rt.abort('failed')) if rt.request.method=='GET' and not interruptions else rt.continue_());btn(p,'Xác nhận đổi lịch');p.wait_for_timeout(1800);failed=body(p);snap(p,str(width)+'-refresh-network-failed');count0=len(trace);p.wait_for_timeout(2000);later=len(trace)-count0;note(str(width)+'-refresh-failed-no-loop','PASS' if len(interruptions)==1 and later<=2 else 'FAIL',{'interrupted':interruptions,'body':failed,'extra_responses':later});p.unroute(pattern);retryStart=len(trace);click(p,'Tải lại thông tin');p.wait_for_timeout(1000);after=body(p);snap(p,str(width)+'-refresh-user-retry');recent=trace[start:];statuses=[x for x in recent if x['role']=='customer-'+str(width) and x['method']=='POST'];gets=[x for x in trace[retryStart:] if x['role']=='customer-'+str(width) and x['method']=='GET' and orderpath in x['path']];count0=len(trace);p.wait_for_timeout(1800);later=len(trace)-count0
   delivered='Chờ xác nhận' not in after and 'Đang vận chuyển' in after;blocked='Đổi lịch giao nhận' not in after and 'Hủy đơn hàng' not in after;preserved=slot in after;conflict=any(x['status']==409 for x in statuses)
   note(str(width)+'-refresh-actual-retry','PASS' if all([delivered,blocked,preserved,conflict,later<=4]) else 'FAIL',{'original_slot':slot,'body_after':after,'post_statuses':statuses,'refresh_gets':gets,'additional_requests_after_1_4s':later,'fresh_order_header_and_group':delivered,'actions_removed':blocked,'slot_preserved':preserved});c.close()
  except Exception as ex:note(str(width)+'-reschedule-harness','BLOCKED',str(ex)+'; staff body '+body(s)[-800:])
 b.close()
(D/'trace-refresh-failure.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2))
