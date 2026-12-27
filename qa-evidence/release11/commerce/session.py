import os,sys,json,pathlib,re
from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r11');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];P=sync_playwright().start();B=P.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);trace=[];cases=[];quotepayload=[];orders=[]
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append(dict(role=role,method=r.request.method,path=path,status=r.status))
  if r.request.method=='POST' and (path.endswith('/checkout/quote') or path.endswith('/orders')):
   try:
    data={'path':path,'status':r.status,'request':r.request.post_data_json,'response':r.json()}
    if path.endswith('/checkout/quote'):quotepayload.append(data)
    else:orders.append(data)
   except:pass
 p.on('response',cap)
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(650)
def show(p):print(p.locator('body').inner_text()[:6500]);print('CTRLS',p.locator('input,select,textarea').evaluate_all("xs=>xs.map(x=>[x.tagName,x.type,x.labels?.[0]?.innerText,x.type==='password'?'[redacted]':x.value])"))
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(500)
def click(p,t):p.get_by_text(t,exact=True).filter(visible=True).last.click();p.wait_for_timeout(500)
def ss(p,s):p.screenshot(path=str(D/(s+'.png')),full_page=True)
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def form(tab,code,name,fields={}):
 go(s,'/admin/references');click(s,tab);click(s,'Thêm bản ghi')
 s.get_by_label('Mã ổn định').fill(code);s.get_by_label('Tên hiển thị').fill(name)
 for label,val in fields.items():
  x=s.get_by_label(re.compile('^'+re.escape(label))).last
  if x.evaluate('e=>e.tagName')=='SELECT':x.select_option(label=val)
  else:x.fill(str(val))
 click(s,'Lưu thay đổi');s.wait_for_timeout(600)
def sel(p,l,v):p.get_by_label(re.compile('^'+re.escape(l))).last.select_option(label=v);p.wait_for_timeout(400)
def login(p,role):
 go(p,'/admin/orders' if role=='STAFF' else '/account');p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);btn(p,'Đăng nhập');p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=20000);p.wait_for_timeout(600)
def fixture():
 form('Quy cách bán','qa11-comm-pack4','Bộ 4 QA Commerce',{'Đơn vị bán':'bộ','Số lượng mỗi đơn vị':'4','Đơn vị cơ sở':'chiếc'})
 form('Định nghĩa thuộc tính','qa11-comm-fixed','QA Commerce Fixed Pack',{'Kiểu giá trị':'Tham chiếu dữ liệu dùng chung','Loại tham chiếu':'Quy cách bán'})
 form('Định nghĩa thuộc tính','qa11-comm-finish','QA Commerce Finish',{'Kiểu giá trị':'Danh sách lựa chọn'})
 form('Giá trị lựa chọn','qa11-comm-red','Red QA Commerce',{'Định nghĩa thuộc tính':'QA Commerce Finish'})
 go(s,'/admin/products/new');s.get_by_label('Tên sản phẩm').fill('QA Commerce Pack R11');sel(s,'Danh mục','Ghế băng');s.get_by_label('Đường dẫn',exact=True).fill('qa-comm-pack-r11');s.get_by_label('Mô tả').fill('Synthetic Commerce Pack11');s.get_by_label('Đường dẫn ảnh nội bộ').fill('/assets/storefront/21a9cbcb40e42432.webp');btn(s,'Tạo bản nháp');s.get_by_text('QA Commerce Pack R11',exact=True).first.wait_for(timeout=12000);s.wait_for_timeout(500);sel(s,'Định nghĩa thuộc tính','QA Commerce Fixed Pack');s.locator('select').filter(has=s.get_by_role('option',name='Bộ 4 QA Commerce')).select_option(label='Bộ 4 QA Commerce');btn(s,'Lưu thuộc tính')
 click(s,'Bắt đầu cấu hình phiên bản');btn(s,'Thêm nhóm');sel(s,'Định nghĩa nhóm','QA Commerce Finish');sel(s,'Vai trò','Hoàn thiện');s.get_by_label('Red QA Commerce',exact=True).check();btn(s,'Lưu nhóm');btn(s,'Xem trước tổ hợp');sel(s,'Tổ hợp mới','Red QA Commerce');s.get_by_label('SKU',exact=True).fill('QA11-COMM-RED');btn(s,'Tạo một phiên bản');click(s,'Chỉnh sửa phiên bản');s.get_by_label('Giá bán (₫)',exact=True).fill('120000');s.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill('12');s.get_by_label('Hoạt động',exact=True).check();s.get_by_label('Phiên bản mặc định',exact=True).check();btn(s,'Lưu phiên bản');btn(s,'Đăng bán');btn(s,'Xác nhận');s.wait_for_timeout(800);ss(s,'fixture-published');note('fixture','PASS','Actual staff authored fixed Pack4 product, Finish-only Red SKU price120k stock12 explicit default and published.')
def create_business():
 go(a,'/account/membership');btn(a,'Tạo hồ sơ doanh nghiệp');a.get_by_label('Tên doanh nghiệp mới').fill('QA Commerce R11 Studio');btn(a,'Tạo doanh nghiệp')
def request_quote():
 go(a,'/business/new?type=planning')
 for k,v in [('Nhu cầu chính','QA Commerce Pack quote'),('Yêu cầu chi tiết','Synthetic pack quote selection'),('Không gian / mục đích sử dụng','QA lounge'),('Số lượng / quy mô','2'),('Ngân sách dự kiến','500000'),('Liên hệ ưu tiên','In-app only')]:a.get_by_label(k).first.fill(v)
 btn(a,'Gửi yêu cầu');a.get_by_text('Đã tiếp nhận yêu cầu',exact=False).first.wait_for(timeout=15000)
 go(s,'/admin/business');s.reload();s.wait_for_timeout(700);s.get_by_role('link',name='Mở yêu cầu',exact=True).first.click();s.wait_for_timeout(800)
 opts=s.get_by_label('Phiên bản đang bán').locator('option').all_text_contents();matches=[x for x in opts if 'QA Commerce Pack R11' in x];print('picker',matches,flush=True);s.get_by_label('Phiên bản đang bán').select_option(label=matches[0]);s.get_by_label('Tóm tắt đề xuất').fill('QA Commerce Pack proposal');s.get_by_label('Số lượng').first.fill('2');btn(s,'Thêm vào đề xuất');btn(s,'Lưu đề xuất nháp');btn(s,'Chia sẻ đề xuất');btn(s,'Xác nhận');s.get_by_label('Phiên bản đề xuất').select_option(index=1);s.get_by_label('Hiệu lực đến').fill('2027-12-20T10:30');btn(s,'Lưu báo giá nháp');btn(s,'Phát hành báo giá');btn(s,'Xác nhận')
 go(a,'/business');links=[e for e in a.get_by_role('link').all() if '#/business/request/' in (e.get_attribute('href') or '')];links[0].click();a.get_by_text('Chấp nhận báo giá',exact=False).first.wait_for(timeout=18000);ss(a,'issued-quote');btn(a,'Chấp nhận báo giá');btn(a,'Xác nhận');a.wait_for_timeout(650);ss(a,'accepted-quote')
 note('accepted-pack','PASS' if 'Bộ 4 QA Commerce' in a.locator('body').inner_text() and '2 bộ × Bộ 4 QA Commerce' in a.locator('body').inner_text() and '240.000' in a.locator('body').inner_text() else 'FAIL','Accepted old fixed Pack4 qty2 price240k visual.')
 return a.url
s=B.new_context(viewport={'width':1440,'height':900}).new_page();a=B.new_context(viewport={'width':390,'height':844}).new_page();s.set_default_timeout(8000);a.set_default_timeout(8000);watch(s,'staff');watch(a,'customer')
print('READY',B.version,flush=True)
for ln in sys.stdin:
 try:
  if ln.strip()=='QUIT':break
  exec(ln,globals())
 except Exception as e:print(repr(e))
 sys.stdout.flush()
B.close()

