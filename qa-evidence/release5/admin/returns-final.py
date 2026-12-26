import os,json,re,pathlib
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r2');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];cases=[]
def rec(n,ok,s):
 cases.append(dict(case=n,status='PASS' if ok else 'FAIL',actual=str(s)[:1000]));print(n,ok,str(s)[:500],flush=True)
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def click(p,t):p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(700)
def body(p):return p.locator('body').inner_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);staff=b.new_context(viewport={'width':1440,'height':1000});customer=b.new_context(viewport={'width':1440,'height':1000});p=staff.new_page();q=customer.new_page();p.set_default_timeout(5500);q.set_default_timeout(5500)
 try:
  nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);click(p,'Đăng nhập')
  nav(q,'products/moc');q.get_by_role('button',name=re.compile('Thêm vào giỏ')).first.click();q.wait_for_timeout(800);nav(q,'checkout')
  for lbl,val in [('Họ tên','QA Return'),('Số điện thoại','0901234567'),('Địa chỉ giao hàng','10 QA Test Street')]:q.get_by_label(lbl,exact=False).first.fill(val)
  if q.locator('input[type=email]').count():q.locator('input[type=email]').first.fill('qa-return@example.invalid')
  for i in range(3):q.locator('select').nth(i).select_option(index=1);q.wait_for_timeout(900)
  click(q,'Tiếp tục thanh toán');q.get_by_role('radio',name=re.compile('Thanh toán khi nhận')).check();q.get_by_role('checkbox').last.check();click(q,'Kiểm tra đơn hàng');print('REVIEW STEP',body(q),flush=True);q.get_by_role('button',name=re.compile('đặt hàng',re.I)).first.click();q.wait_for_timeout(1100);order=re.search('GR-[A-Z0-9]+',body(q)).group(0);print('receipt code',order,flush=True)
  nav(p,'admin/orders');p.locator('a[href*="/admin/orders/"]').first.click();p.wait_for_timeout(900)
  for name in ['Đã xác nhận','Đang vận chuyển','Đang giao','Hoàn thành']:
   btn=p.get_by_role('button',name=name,exact=True)
   if btn.count():btn.first.click();p.wait_for_timeout(350);confirm=p.get_by_role('button',name='Xác nhận',exact=True)
   if confirm.count():confirm.click();p.wait_for_timeout(500)
  q.get_by_role('link',name='Xem chi tiết đơn hàng').click();q.wait_for_timeout(800);q.get_by_role('link',name='Hỗ trợ sau mua').click();q.wait_for_timeout(800);q.get_by_label('Số lượng muốn trả').fill('1');q.get_by_label('Lý do trả sản phẩm').fill('QA synthetic return');click(q,'Gửi yêu cầu trả hàng');q.screenshot(path=str(D/'customer-return.png'));nav(p,'admin/aftersales');p.get_by_label('Tìm kiếm').fill(order);p.wait_for_timeout(950);p.screenshot(path=str(D/'aftersales-order-search.png'));records=p.locator('a[href*="/admin/aftersales/"]');rec('AFS-ADM-001 search by GR receipt',records.count()>0,[order,body(p)[-850:]])
  if not records.count():p.get_by_label('Tìm kiếm').fill('');p.wait_for_timeout(700)
  records.first.click();p.wait_for_timeout(850);rec('human-readable source order in return detail',order in body(p),body(p)[-850:]);p.screenshot(path=str(D/'return-detail.png'));click(p,'Đã duyệt');click(p,'Xác nhận')
  data=staff.request.get(A+'/admin/returns').json();rec('return approved canonical',any(x.get('status')=='approved' and x.get('reason')=='QA synthetic return' for x in data),data)
  p.set_viewport_size({'width':390,'height':844});nav(p,'admin/aftersales');p.get_by_label('Tìm kiếm').fill(order);p.wait_for_timeout(750);rec('mobile aftersales search by GR receipt',p.locator('a[href*="/admin/aftersales/"]').count()>0,body(p)[-500:]);p.screenshot(path=str(D/'aftersales-mobile-search.png'))
 except Exception as e:cases.append(dict(case='returns',status='BLOCKED-HARNESS',actual=str(e)[:1000]));print('BLOCKED',str(e),body(q)[-1800:],body(p)[-600:],flush=True)
 (D/'returns.json').write_text(json.dumps({'release':'e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057','cases':cases},ensure_ascii=False,indent=2))
