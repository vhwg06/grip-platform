import os,json,pathlib
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r4');web=os.environ['QA_WEB_URL'];cases=[]
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases-sf04-g01.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(450)
def body(p):return p.locator('body').inner_text()
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(350)
def click(p,t):p.get_by_text(t,exact=True).last.click();p.wait_for_timeout(300)
def shot(p,t):p.screenshot(path=str(D/(t+'.png')),full_page=True)
def product(p,label='Gỗ tự nhiên',n=1,add=True):
 go(p,'/products/moc');p.get_by_label(label,exact=True).check();p.get_by_label('Số lượng',exact=True).fill(str(n));p.wait_for_timeout(400)
 if add:btn(p,'Thêm vào giỏ');p.wait_for_timeout(500)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in [390,1440]:
  try:
   c=b.new_context(viewport={'width':w,'height':844 if w==390 else 900});p=c.new_page();p.set_default_timeout(5000);product(p);product(p,'Gỗ tối',2,False)
   held=[];pattern='**/api/v1/catalog/products/moc/resolve';p.route(pattern,lambda r:held.append(r));p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.wait_for_timeout(180);go(p,'/cart');x=body(p);pending='Gỗ tối · Số lượng: 2' in x and '3.190.000' in x and p.get_by_role('button',name='Tiếp tục đặt hàng').is_disabled();go(p,'/checkout');blocked='Giỏ hàng chưa được xác nhận đầy đủ' in body(p) and p.get_by_label('Họ tên').count()==0;shot(p,str(w)+'-sf04-pending-block');held[0].abort('failed');p.wait_for_timeout(500);failed='Thử lại' in body(p) and 'Bỏ yêu cầu' in body(p);p.unroute(pattern);btn(p,'Thử lại');p.wait_for_timeout(700);go(p,'/cart');final=body(p);shot(p,str(w)+'-sf04-confirmed');note(str(w)+'-SF04','PASS' if pending and blocked and failed and '9.570.000' in final and 'Gỗ tối' in final else 'FAIL',{'held_pending':pending,'checkout_blocked':blocked,'failure_retry':failed,'confirmed_body':final})
   c.close()
  except Exception as ex:note(str(w)+'-sf04-harness','BLOCKED',str(ex))
 try:
  c=b.new_context(viewport={'width':1440,'height':900});p=c.new_page();p.set_default_timeout(5000);go(p,'/account');p.get_by_label('Email',exact=True).fill(os.environ['QA_CUSTOMER_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_CUSTOMER_PASSWORD']);btn(p,'Đăng nhập');p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=15000)
  click(p,'Quản lý địa chỉ');click(p,'Thêm địa chỉ');p.get_by_label('Tên địa chỉ').fill('QA R7 A');p.get_by_label('Người nhận và liên hệ').fill('QA A Recipient');p.get_by_label('Địa chỉ',exact=True).fill('QA R7 Site A');btn(p,'Lưu địa chỉ');p.wait_for_timeout(450);click(p,'Thêm địa chỉ');p.get_by_label('Tên địa chỉ').fill('QA R7 B');p.get_by_label('Người nhận và liên hệ').fill('QA B Recipient');p.get_by_label('Địa chỉ',exact=True).fill('QA R7 Site B');p.get_by_label('Đặt làm mặc định').uncheck();btn(p,'Lưu địa chỉ');p.wait_for_timeout(450);product(p);go(p,'/checkout');p.get_by_label('Chọn địa chỉ đã lưu').select_option(index=2);click(p,'Dùng địa chỉ này');copied=p.get_by_label('Địa chỉ giao hàng').input_value()=='QA R7 Site B';p.get_by_label('Địa chỉ giao hàng').fill('QA R7 Draft C');p.get_by_label('Họ tên').fill('QA R7 Buyer');p.get_by_label('Số điện thoại').fill('0901234567');p.get_by_label('Khu vực nhận hàng').select_option(label='Hà Nội');p.wait_for_timeout(450);p.get_by_label('Hình thức nhận hàng').select_option(index=1);p.get_by_label('Lịch khả dụng').select_option(index=1);btn(p,'Tiếp tục thanh toán');p.get_by_label('Thanh toán khi nhận hàng').check();p.locator('input[type=checkbox]').check();btn(p,'Kiểm tra đơn hàng');btn(p,'Xác nhận đặt hàng');click(p,'Xem chi tiết đơn hàng');history=p.url;go(p,'/account');click(p,'Quản lý địa chỉ');unchanged='QA R7 Site B' in body(p) and 'QA R7 Draft C' not in body(p);shot(p,'g01-address-unchanged');p.get_by_text('Xóa',exact=True).last.click();btn(p,'Xóa địa chỉ');p.goto(history);p.wait_for_timeout(550);final=body(p);shot(p,'g01-history');note('G01-spot','PASS' if copied and unchanged and 'QA R7 Draft C' in final else 'FAIL',{'B_copied':copied,'B_unchanged_after_order':unchanged,'history_after_saved_delete':final})
 except Exception as ex:note('G01-harness','BLOCKED',str(ex))
 b.close()
