from playwright.sync_api import sync_playwright
import os,re,json,hashlib,traceback
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r23-qh01'); W=os.environ['QA_WEB_URL']
class App:
 def __init__(s,b,role=None,route='/account'):
  s.ctx=b.new_context(viewport={'width':1440,'height':900});s.p=s.ctx.new_page();s.p.set_default_timeout(12000);s.net=[];s.p.on('response',lambda r:s.net.append([r.request.method,r.status,r.url.split('/api/v1/')[-1]]) if '/api/v1/' in r.url else None)
  if role:
   s.goto(route);s.p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);s.p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);s.click('Đăng nhập');s.p.locator('input[type=password]').first.wait_for(state='hidden',timeout=18000)
 def goto(s,p):s.p.goto(W+'/#'+p);s.p.wait_for_timeout(750)
 def btn(s,t):return s.p.get_by_role('button',name=t,exact=True)
 def click(s,t):s.btn(t).first.click();s.p.wait_for_timeout(650)
 def fill(s,l,t):s.p.get_by_label(l).first.fill(t)
 def wait(s,t):s.p.get_by_text(t,exact=False).filter(visible=True).first.wait_for(timeout=18000)
 def body(s):return s.p.locator('body').inner_text()
 def confirm(s):
  if s.btn('Xác nhận').count():s.click('Xác nhận')
 def links(s):return [(e.inner_text(),e.get_attribute('href')) for e in s.p.get_by_role('link').all() if e.is_visible()]
 def reload(s):s.p.reload();s.p.wait_for_timeout(1000)
cases=[]; observations={}
def ck(k,ok,detail=''):
 row=[k,'PASS' if ok else 'FAIL',detail];cases.append(row);print('CASE',json.dumps(row,ensure_ascii=False),flush=True);(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def safe(v):
 return re.sub(r'[a-fA-F0-9-]{24,}','SYN-ID',str(v))
def note(k,v):
 observations[k]=v;print(k,json.dumps(v,ensure_ascii=False),flush=True);(D/'observations.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2))
def shoot(a,k):
 path=D/(k+'.png');a.p.screenshot(path=str(path),full_page=True,animations='disabled')
 note(k,{'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'viewport':a.p.viewport_size,'scrollWidth':a.p.evaluate('document.documentElement.scrollWidth')})
def observed_get(a,pat):
 paths=[z[2] for z in a.net if z[0]=='GET' and re.fullmatch(pat,z[2])]
 if not paths:raise Exception('No observed GET '+pat)
 return a.p.evaluate("async p=>{let r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1])
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 s=App(b,'STAFF','/admin');a=App(b,'CUSTOMER');other=App(b,'OTHER')
 def visible(app,t):app.p.get_by_text(t,exact=True).filter(visible=True).last.click();app.p.wait_for_timeout(600)
 def form(tab,code,name,fields={}):
  s.goto('/admin/references');visible(s,tab);visible(s,'Thêm bản ghi')
  s.fill('Mã ổn định',code);s.fill('Tên hiển thị',name)
  for label,val in fields.items():
   x=s.p.get_by_label(re.compile('^'+re.escape(label))).first
   if x.evaluate('e=>e.tagName')=='SELECT':x.select_option(label=val)
   else:x.fill(str(val))
  visible(s,'Lưu thay đổi');s.p.wait_for_timeout(600)
 def sel(n,v):s.p.get_by_label(re.compile('^'+n)).first.select_option(label=v);s.p.wait_for_timeout(400)
 def fixture():
  form('Quy cách bán','qa_r23_qh_pack','Bộ 4 QA QH',{'Đơn vị bán':'bộ','Số lượng mỗi đơn vị':'4','Đơn vị cơ sở':'chiếc'})
  form('Định nghĩa thuộc tính','qa_r23_qh_fixed','QA QH Pack',{'Kiểu giá trị':'Tham chiếu dữ liệu dùng chung','Loại tham chiếu':'Quy cách bán'})
  form('Định nghĩa thuộc tính','qa_r23_qh_finish','QA QH Finish',{'Kiểu giá trị':'Danh sách lựa chọn'})
  form('Giá trị lựa chọn','qa_r23_qh_red','QA QH Red',{'Định nghĩa thuộc tính':'QA QH Finish'})
  s.goto('/admin/products/new');s.fill('Tên sản phẩm','QA R23 QH Product');s.p.get_by_label('Danh mục').select_option(label='Ghế băng');s.fill('Đường dẫn','qa-r23-qh');s.fill('Mô tả','Synthetic QH check only');s.fill('Đường dẫn ảnh nội bộ','/assets/storefront/21a9cbcb40e42432.webp');s.click('Tạo bản nháp')
  sel('Định nghĩa thuộc tính','QA QH Pack');sel('Giá trị','Bộ 4 QA QH');s.click('Lưu thuộc tính')
  s.click('Bắt đầu cấu hình phiên bản');s.click('Thêm nhóm');sel('Định nghĩa nhóm','QA QH Finish');sel('Vai trò','Hoàn thiện');s.p.get_by_label('QA QH Red',exact=True).check()
  s.click('Lưu nhóm');s.click('Xem trước tổ hợp');opts=s.p.get_by_label('Tổ hợp mới').locator('option').all_text_contents();sel('Tổ hợp mới',next(x for x in opts if 'QA QH Red' in x))
  s.p.get_by_label('SKU',exact=True).fill('qa-r23-qh-red');s.click('Tạo một phiên bản');s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Giá bán (₫)',exact=True).fill('120000');s.p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill('8');s.p.get_by_label('Hoạt động',exact=True).check();s.p.get_by_label('Phiên bản mặc định',exact=True).check();s.click('Lưu phiên bản');s.click('Đăng bán');s.confirm();s.reload()
  route=s.p.url.split('#')[-1]
  note('staff-postpublish-visible',safe(s.body())[:3500]);return route
 def stock(route,n):
  s.goto(route)
  if not s.btn('Chỉnh sửa phiên bản').count():visible(s,'Mở không gian chỉnh sửa')
  s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill(str(n));s.click('Lưu phiên bản');s.reload()
  if not s.btn('Chỉnh sửa phiên bản').count():visible(s,'Mở không gian chỉnh sửa')
  s.click('Chỉnh sửa phiên bản')
  v=s.p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).input_value();ck('staff actual ordinary current stock '+str(n),v==str(n));s.goto('/admin')
 def make_quote():
  a.goto('/account/membership');a.wait('QA Three Member Studio')
  a.goto('/business/new?type=planning')
  for k,v in [('Nhu cầu chính','QA R23 QH Shortage'),('Yêu cầu chi tiết','QA isolated synthetic pack shortage'),('Không gian / mục đích sử dụng','QA workspace'),('Số lượng / quy mô','3'),('Ngân sách dự kiến','500000'),('Liên hệ ưu tiên','In-app QA only')]:a.fill(k,v)
  a.click('Gửi yêu cầu');a.wait('Đã tiếp nhận yêu cầu')
  s.goto('/admin/business');s.wait('QA R23 QH Shortage');opts=[e for e in s.p.get_by_role('link').all() if e.is_visible() and '/admin/business/' in (e.get_attribute('href') or '')];opts[0].click();s.wait('QA R23 QH Shortage')
  s.fill('Tóm tắt đề xuất','QA R23 three selling packs');s.fill('Số lượng','3')
  opt=next(v for v in s.p.get_by_label('Phiên bản đang bán').locator('option').all_text_contents() if 'QA R23 QH Product' in v);s.p.get_by_label('Phiên bản đang bán').select_option(label=opt)
  s.click('Thêm vào đề xuất');s.click('Lưu đề xuất nháp');s.click('Chia sẻ đề xuất');s.confirm();s.p.get_by_label('Phiên bản đề xuất').select_option(index=1);s.fill('Hiệu lực đến','2028-12-31T10:30');s.click('Lưu báo giá nháp');s.click('Phát hành báo giá');s.confirm()
  a.goto('/business');a.wait('QA R23 QH Shortage');links=[x for x in a.p.get_by_role('link').all() if x.is_visible() and '/business/request/' in (x.get_attribute('href') or '')];links[0].click();a.wait('Chấp nhận báo giá');a.click('Chấp nhận báo giá');a.confirm();a.wait('Tiếp tục mua từ báo giá')
  route=a.p.url.split('#')[-1];note('accepted_quote_text',safe(a.body())[:5500]);shoot(a,'accepted');return route
 def cart():
  a.p.set_viewport_size({'width':1440,'height':900});a.goto('/cart');a.p.wait_for_timeout(1000);return a.body()
 try:
  p=fixture();q=make_quote()
  # Normal separate previous cart from public product.
  a.goto('/products/moc');a.click('Thêm vào giỏ');a.goto('/cart');a.wait('Ghế băng Mộc');before=cart();note('prior_cart_text',safe(before)[:4000]);ck('ordinary prior cart exists','Ghế băng Mộc' in before);note('prior_cart_sha256',digest(before));shoot(a,'prior-cart')
  for n,w in [(2,1440),(0,390)]:
   stock(p,n);a.goto(q);a.p.set_viewport_size({'width':w,'height':900});a.wait('Tiếp tục mua từ báo giá');shoot(a,'before-handoff-'+str(n));start=len(a.net)
   a.click('Tiếp tục mua từ báo giá');a.p.wait_for_timeout(900)
   note('handoff-'+str(n),{'text':safe(a.body())[:6500],'route':safe(a.p.url.split('#')[-1]),'responses':[(m,c,safe(path)) for m,c,path in a.net[start:]],'buttons':a.p.locator('button:visible').all_text_contents()})
   shoot(a,'handoff-'+str(n))
   confirmation=next((v for v in ['Thay thế giỏ hàng','Thay thế','Xác nhận'] if a.btn(v).count() and a.btn(v).is_enabled()),None)
   if confirmation:
    a.click(confirmation);a.p.wait_for_timeout(800);note('post-confirm-'+str(n),safe(a.body())[:6500]);shoot(a,'post-confirm-'+str(n))
   after=cart();ck('shortage '+str(n)+' leaves prior cart unchanged',after==before,{'sha_before':digest(before),'sha_after':digest(after)});shoot(a,'unchanged-cart-'+str(n))
  stock(p,8);a.goto(q);a.p.set_viewport_size({'width':1440,'height':900});a.click('Tiếp tục mua từ báo giá');a.p.wait_for_timeout(850);note('restored-before-confirm',{'text':safe(a.body())[:6000],'buttons':a.p.locator('button:visible').all_text_contents()});shoot(a,'restored-confirm')
  confirmation=next((v for v in ['Thay thế giỏ hàng','Thay thế','Xác nhận'] if a.btn(v).count() and a.btn(v).is_enabled()),None)
  if confirmation:a.click(confirmation)
  a.p.wait_for_timeout(800);note('restored-after-confirm',safe(a.body())[:6500]);shoot(a,'restored-cart')
  j=cart();ck('restored replacement actual target only','QA R23 QH Product' in j and 'Ghế băng Mộc' not in a.body());note('restored-cart-sha256',digest(j))
  guest=App(b);guest.goto('/business');note('guest-normal-business',{'quote_visible':'QA R23 QH Shortage' in guest.body(),'stock_visible':'QA R23 QH Product' in guest.body(),'sign_in_required':'Đăng nhập' in guest.body()});shoot(guest,'guest-business')
 except Exception as e:
  note('blocked_or_error',safe(str(e))[:1100]);traceback.print_exc()
 b.close()
