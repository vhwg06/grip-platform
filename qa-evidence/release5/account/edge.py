from playwright.sync_api import sync_playwright
import os,sys,re,json,traceback
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r2')
W=os.environ['QA_WEB_URL']; w=int(sys.argv[1]); results=[]
def ck(k,ok,details=''):
 results.append([w,k,'PASS' if ok else 'FAIL',str(details)[:300]]);print('CASE',results[-1],flush=True)
def wait(a,t):a.p.get_by_text(t,exact=False).first.wait_for(timeout=7000)
class App:
 def __init__(s,b,role=None,route='/account'):
  s.ctx=b.new_context(viewport={'width':w,'height':920});s.p=s.ctx.new_page();s.p.set_default_timeout(5000);s.net=[]
  s.p.on('response',lambda r:s.net.append([r.request.method,r.status,r.url.split('/api/v1/')[-1]]) if '/api/v1/' in r.url else None)
  if role:
   s.goto(route);s.p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);s.p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);s.click('Đăng nhập');s.p.locator('input[type=password]').first.wait_for(state='hidden',timeout=15000)
 def goto(s,p):s.p.goto(W+'/#'+p);s.p.wait_for_timeout(350)
 def body(s):return s.p.locator('body').inner_text()
 def btn(s,t):return s.p.get_by_role('button',name=t,exact=True)
 def click(s,t):s.btn(t).first.click();s.p.wait_for_timeout(400)
 def fill(s,l,t):s.p.get_by_label(l).first.fill(t)
 def dump(s,t):
  print(t,s.p.url,s.body()[:3200],flush=True)
  print('CONTROLS',s.p.locator('button, input, textarea, select').evaluate_all("(es)=>es.filter(x=>x.offsetWidth||x.offsetHeight).map(x=>[x.tagName,x.type,x.innerText?.slice(0,50),x.labels?.[0]?.innerText?.slice(0,60)])"),flush=True)
  s.p.screenshot(path=str(D/(t+'-'+str(w)+'.png')),full_page=True)
 def reload(s):s.p.reload();s.p.wait_for_timeout(500)
 def confirm(s):
  if s.btn('Xác nhận').count():s.click('Xác nhận')
def run(k,f):
 try:f()
 except Exception as e:
  print('HARNESS',k,str(e)[:280],flush=True);results.append([w,k,'INCOMPLETE',str(e)[:280]])
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);print('RUNTIME',b.version,w,W,flush=True)
 a=App(b,'CUSTOMER');o=App(b,'OTHER');s=App(b,'STAFF','/admin');n=App(b)
 def acct():
  a.goto('/account');ck('ACC-PUB-003 task hub','Thông tin giao hàng' in a.body())
  a.goto('/account/personal');a.click('Chỉnh sửa thông tin');a.fill('Họ tên','QA Retest '+str(w));a.fill('Số điện thoại','0901234111');a.click('Lưu thay đổi');a.reload();ck('ACC-PUB-005 profile persists','QA Retest' in a.body())
  a.goto('/account/delivery');a.click('Thêm địa chỉ');a.fill('Tên địa chỉ','QA North');a.fill('Người nhận và liên hệ','QA Synthetic 0901234111');a.p.get_by_label('Địa chỉ',exact=True).fill('125 Test Avenue');a.p.get_by_label('Đặt làm mặc định').check();a.click('Lưu địa chỉ');a.reload();ck('ACC-DEL-002 address persisted','QA North' in a.body() and 'Mặc định' in a.body())
 def mem():
  a.goto('/account/membership');a.click('Tạo hồ sơ doanh nghiệp');a.fill('Tên doanh nghiệp mới','QA Studio');a.click('Tạo doanh nghiệp');wait(a,'QA Studio');ck('MEM-I02 owner','Chủ sở hữu' in a.body())
  a.fill('Email người nhận',os.environ['QA_OTHER_EMAIL']);a.click('Mời thành viên');wait(a,os.environ['QA_OTHER_EMAIL'])
  a.fill('Email người nhận',os.environ['QA_OTHER_EMAIL'].upper());a.click('Mời thành viên');a.dump('DUPLICATE')
  status=[r[1] for r in a.net if r[0]=='POST' and r[2].endswith('/invitations')];body=a.body();ck('QA-MEM-01 duplicate feedback',status[-2:]==[201,409] and 'Đã tạo lời mời trong ứng dụng.' not in body and body.lower().count(os.environ['QA_OTHER_EMAIL'].lower())==1,[status[-2:],body[-300:]])
  o.goto('/account/membership');wait(o,'QA Studio');o.click('Chấp nhận');wait(o,'QA Studio');ck('MEM-I05 regular member lacks invitation action',o.btn('Mời thành viên').count()==0)
 def saved():
  a.goto('/account/saved');a.click('Tạo danh sách');a.fill('Tên danh sách','QA r2 list');a.click('Lưu');wait(a,'QA r2 list');a.click('Đổi tên');a.fill('Tên danh sách','QA r2 renamed');a.click('Lưu');wait(a,'QA r2 renamed');ck('ENG-SAV-003/004 create rename',True)
  a.click('Chia sẻ');a.click('Bật chia sẻ chỉ đọc');a.click('Chia sẻ');href=a.p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href');n.p.goto(W+'/'+href);wait(n,'QA r2 renamed');ck('ENG-SHR-003 anonymous read only',n.btn('Xóa danh sách').count()==0)
  a.click('Thu hồi liên kết');a.confirm();n.reload();ck('ENG-SHR-006 revoked share no longer available','QA r2 renamed' not in n.body())
 def biz():
  a.goto('/business/new?type=planning')
  for k,v in [('Nhu cầu chính','QA Workspace r2'),('Yêu cầu chi tiết','Synthetic consultation'),('Không gian / mục đích sử dụng','QA lounge'),('Số lượng / quy mô','5'),('Ngân sách dự kiến','30000000'),('Liên hệ ưu tiên','In-app only')]:a.fill(k,v)
  a.click('Gửi yêu cầu');wait(a,'Đã tiếp nhận yêu cầu');ck('BUS-I01 submit',True)
  s.goto('/admin/business');s.p.get_by_role('link',name='Mở yêu cầu',exact=True).first.click();s.p.wait_for_timeout(350)
  s.fill('Ghi chú','QA planning');s.fill('Kết quả','QA reviewed items');s.click('Lưu buổi tư vấn');s.dump('STAFF_CONSULT')
  ck('QA-BUS-01 staff localized',not re.search(r'\b(?:async|consulting)\b',s.body(),re.I) and 'Tin nhắn' in s.body(),s.body()[0:250])
  s.fill('Tóm tắt đề xuất','QA v1');s.p.get_by_label('Số lượng').fill('2');s.click('Thêm vào đề xuất');s.click('Lưu đề xuất nháp');s.click('Chia sẻ đề xuất');s.confirm()
  s.p.get_by_label('Phiên bản đề xuất').select_option(index=1);s.fill('Hiệu lực đến','2027-12-20T10:30');s.click('Lưu báo giá nháp');s.click('Phát hành báo giá');s.confirm()
  a.goto('/business');opts=[e for e in a.p.get_by_role('link').all() if '#/business/request/' in (e.get_attribute('href') or '')];opts[0].click();a.p.wait_for_timeout(450);a.dump('CLIENT_QUOTE')
  ck('QA-BUS-01 client localized','Tin nhắn' in a.body() and not re.search(r'\b(?:async|consulting)\b',a.body(),re.I))
  ck('BUS quote issued','× 2' in a.body() and 'Có hiệu lực' in a.body())
  a.click('Yêu cầu điều chỉnh');a.fill('Nội dung cần điều chỉnh','QA please change to 3');a.click('Gửi yêu cầu điều chỉnh');wait(a,'Đã yêu cầu điều chỉnh');ck('BUS-I03 original quote superseded','Đã thay thế' in a.body() and '× 2' in a.body())
  s.reload();s.fill('Tóm tắt đề xuất','QA v2');s.fill('Số lượng','3');s.click('Thêm vào đề xuất');s.click('Lưu đề xuất nháp');s.click('Chia sẻ đề xuất');s.confirm()
  a.reload();a.dump('CLIENT_V2');ck('BUS-I03 v1 and v2 separately retained','Phiên bản 1' in a.body() and 'Phiên bản 2' in a.body() and '× 2' in a.body() and '× 3' in a.body())
  sel=s.p.get_by_label('Phiên bản đề xuất');opts=sel.locator('option').all_text_contents();idx=next((i for i,v in enumerate(opts) if '2' in v),1);sel.select_option(index=idx);s.fill('Hiệu lực đến','2027-12-21T10:30');s.click('Lưu báo giá nháp');s.click('Phát hành báo giá');s.confirm()
  a.reload();a.click('Chấp nhận báo giá');a.confirm();a.click('Tiếp tục mua từ báo giá');a.p.wait_for_timeout(500);a.dump('QUOTE_CART');ck('BUS-I05 cart carries quote and company','QA Studio' in a.body() and 'Từ báo giá' in a.body() and '3 sản phẩm' in a.body())
 def review():
  # separate new user with no business cart
  o.goto('/products/moc');o.click('Thêm vào giỏ');o.goto('/checkout')
  for l in o.p.locator('input:visible,textarea:visible').all():
   tag=l.evaluate("x=>[x.type,x.labels?.[0]?.innerText]");t=str(tag).lower()
   if 'họ tên' in t or 'người nhận' in t:l.fill('QA Simulated')
   elif 'điện thoại' in t:l.fill('0901234567')
   elif 'địa chỉ' in t:l.fill('17 QA Avenue')
   elif l.get_attribute('type')=='email':l.fill(os.environ['QA_OTHER_EMAIL'])
  for i in range(3):o.p.locator('select:visible').nth(i).select_option(index=1);o.p.wait_for_timeout(300)
  o.click('Tiếp tục thanh toán')
  for el in o.p.locator('input[type=radio]').all():
   if any(v in str(el.evaluate("x=>[x.value,x.labels?.[0]?.innerText]")).lower() for v in ['cod','khi nhận']):el.check()
  for el in o.p.locator('input[type=checkbox]:visible').all():el.check()
  o.click('Kiểm tra đơn hàng');o.click('Đặt hàng');o.dump('ORDER_SUCCESS')
  s.goto('/admin/orders');s.p.locator('a[href*="#/admin/orders/"]').first.click();s.p.wait_for_timeout(350)
  o.goto('/engagement/reviews?product=moc');ck('ORD-ENG-004 not eligible pre-delivery',o.btn('Viết đánh giá').count()==0)
  for i in range(14):
   bs=[v.strip() for v in s.p.get_by_role('button').all_text_contents()]
   t=next((x for x in ['Xác nhận','Đã xác nhận','Đang vận chuyển','Hoàn thành','Đã giao','Đã giao hàng','Đang giao'] if x in bs),None)
   if not t:break
   s.click(t)
  o.reload();wait(o,'Viết đánh giá');o.click('Viết đánh giá');o.p.get_by_label('2 sao',exact=True).check();o.fill('Tiêu đề','QA retest verified');o.fill('Nội dung đánh giá','Finish matched product info on QA fixture');o.click('Gửi đánh giá');wait(o,'Bạn đã gửi đánh giá');n.goto('/engagement/reviews?product=moc');ck('ENG-REV-008 moderation pending hidden','QA retest verified' not in n.body())
  s.goto('/admin/reviews');s.click('Xem đánh giá');s.click('Phê duyệt');s.confirm();n.reload();n.dump('REVIEW_PUBLISHED');ck('ENG-MOD-003 low rating approved', 'QA retest verified' in n.body() and '2.0 / 5' in n.body())
  s.click('Đã đăng');s.click('Xem đánh giá');s.click('Ẩn đánh giá');s.p.get_by_label('Lý do').select_option(index=2);s.confirm();n.reload();ck('ENG-MOD-005 hidden excluded', 'QA retest verified' not in n.body() and '2.0 / 5' not in n.body())

 def edge():
  a.goto('/products/moc');a.p.get_by_label('Gỗ tối',exact=True).check();a.click('Lưu sản phẩm');a.goto('/account/saved');ck('ENG-SAV-006 saved exact DARK variant','Gỗ tối' in a.body() and 'Ghế băng Mộc' in a.body());a.click('Thêm vào giỏ hàng');a.goto('/cart');ck('ENG-SAV-009 cart exact variant','Gỗ tối' in a.body() and 'Ghế băng Mộc' in a.body());a.goto('/account/saved');ck('ENG-SAV-009 saved item remains','Ghế băng Mộc' in a.body())
  a.goto('/account/membership');a.click('Tạo hồ sơ doanh nghiệp');a.fill('Tên doanh nghiệp mới','QA transfer');a.click('Tạo doanh nghiệp');a.fill('Email người nhận',os.environ['QA_OTHER_EMAIL']);a.click('Mời thành viên');o.goto('/account/membership');o.click('Chấp nhận');a.reload();a.click('Chuyển quyền');a.confirm();a.reload();o.reload();o.dump('NEW_OWNER');ck('MEM-I02/06 owner transfer','Quản trị viên' in a.body() and o.btn('Chuyển quyền').count()==1 and a.btn('Chuyển quyền').count()==0)
  o.click('Xóa');o.confirm();a.reload();a.goto('/account');ck('MEM-I03 removed account remains','Thông tin giao hàng' in a.body());a.goto('/business');ck('MEM-I03 removed membership cannot initiate business','Chọn doanh nghiệp đang hoạt động' in a.body());o.goto('/account/membership');o.click('Ngừng hoạt động doanh nghiệp');o.confirm();o.goto('/business');ck('MEM-I07 inactive company blocked','Chọn doanh nghiệp đang hoạt động' in o.body())
 def delivery():
  a.goto('/account/delivery')
  for k,ad,flag in [('QA North','123 QA Way',True),('QA South','234 QA Ave',False)]:
   a.click('Thêm địa chỉ');a.fill('Tên địa chỉ',k);a.fill('Người nhận và liên hệ','QA Synthetic 0901234111');a.p.get_by_label('Địa chỉ',exact=True).fill(ad);a.p.get_by_label('Đặt làm mặc định').set_checked(flag);a.click('Lưu địa chỉ')
  a.click('Đặt mặc định');a.reload();r=a.p.evaluate("async ()=>{const r=await fetch('/api/v1/me/addresses');return [r.status,await r.json()]}");ck('ACC-DEL-005 default switched',r[0]==200 and any(i['label']=='QA South' and i['primary'] for i in r[1]) and sum(i['primary'] for i in r[1])==1)
  a.btn('Chỉnh sửa').first.click();a.fill('Tên địa chỉ','QA Modified');a.p.get_by_label('Địa chỉ',exact=True).fill('345 QA Park');a.click('Lưu địa chỉ');a.reload();ck('ACC-DEL-003 edit persisted','QA Modified' in a.body() and '345 QA Park' in a.body());a.goto('/checkout');ck('ACC-CHK-002 default prefill',a.p.get_by_label('Địa chỉ giao hàng').input_value()=='345 QA Park')
  a.goto('/account/delivery');a.btn('Xóa').first.click();a.dump('ADDRESS_DELETE_CONFIRM');buttons=[v.strip() for v in a.p.get_by_role('button').all_text_contents()];t=next((v for v in buttons if 'Xác nhận' in v or v=='Xóa địa chỉ'),None);print('delete confirm buttons',buttons,flush=True);
  if t:a.click(t)
  elif buttons.count('Xóa')>2:a.btn('Xóa').last.click();a.p.wait_for_timeout(600)
  a.reload();a.dump('ADDRESS_AFTER_DELETE');ck('ACC-DEL-004 deleted persisted',a.btn('Xóa').count()==1)
 for k,f in [('edge',edge),('delivery',delivery)]:run(k,f)
 (D/('edge-results-'+str(w)+'.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2))
