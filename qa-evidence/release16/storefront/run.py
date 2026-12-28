import os,json,re,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r16');base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[]
def record(k,status,observed):
 c=dict(id=k,status=status,observed=observed);cases.append(c);print(c,flush=True);(o/'bdd-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);staff=b.new_page(viewport={'width':1440,'height':900});p=staff;p.set_default_timeout(3500)
 def pause():p.wait_for_timeout(330)
 def go(path):p.goto(base+'/#'+path);pause()
 def btn(n):p.get_by_role('button',name=n,exact=True).click();pause()
 def lk(n):p.get_by_role('link',name=n,exact=True).click();pause()
 def lab(n):return p.get_by_label(n,exact=True)
 def sel(n,v):p.get_by_label(re.compile('^'+n)).select_option(label=v)
 def body():return p.locator('body').inner_text()
 def snap(name):p.screenshot(path=str(o/(name+'.png')),full_page=True)
 def controls():return p.locator('button,input,select,textarea,a,summary').evaluate_all("es=>es.filter(e=>e.offsetWidth&&e.offsetHeight).map(e=>[e.tagName,e.type,e.labels?.[0]?.textContent.trim().slice(0,85),e.innerText?.trim().slice(0,100),e.getAttribute('aria-label'),e.getAttribute('href'),e.disabled])")
 def http(path):return p.request.get(api+path)
 def get(path):return http(path).json()
 def ref(kind,name,code,definition=None,value_kind=None):
  go('/admin/references');btn(kind);lk('Thêm bản ghi');lab('Mã ổn định').fill(code);lab('Tên hiển thị').fill(name)
  if definition:sel('Định nghĩa thuộc tính',definition)
  if value_kind:sel('Kiểu giá trị',value_kind)
 def save_ref():btn('Lưu thay đổi')
 def option(name,code,definition):ref('Giá trị lựa chọn',name,code,definition);save_ref()
 def new(slug,name,cat='Ghế băng'):
  go('/admin/products/new');lab('Tên sản phẩm').fill(name);sel('Danh mục',cat);lab('Đường dẫn').fill(slug);lab('Mô tả').fill('Sản phẩm tổng hợp QA');p.get_by_label('Giá cơ sở').fill('120000');lab('Tồn kho tổng').fill('8');lab('Đường dẫn ảnh nội bộ').fill(im1);btn('Tạo bản nháp')
 def group(n,role,opts):
  btn('Thêm nhóm');sel('Định nghĩa nhóm',n);sel('Vai trò',role)
  for opt in opts:lab(opt).check()
  btn('Lưu nhóm')
 def variant(combo,sku):
  btn('Xem trước tổ hợp');sel('Tổ hợp mới',combo);lab('SKU').fill(sku);btn('Tạo một phiên bản')
 def edit_variant(index,price,stock,active,default=False):
  p.get_by_role('button',name='Chỉnh sửa phiên bản').nth(index).click();lab('Giá bán (₫)').fill(str(price));lab('Tồn kho từ dịch vụ thương mại').fill(str(stock));lab('Hoạt động').set_checked(active)
  if default:lab('Phiên bản mặc định').check()
  btn('Lưu phiên bản')
 def publish():btn('Đăng bán');btn('Xác nhận')
 go('/admin');lab('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);lab('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD']);btn('Đăng nhập');p.get_by_role('button',name='Đăng xuất').wait_for(timeout=10000);go('/admin/products')
 models=get('/catalog/products')['items'];im1=models[0]['image'];im2=models[-1]['image'];print('ready',body()[:380],flush=True)
 exec(open(str(o/'bdd-preview.py')).read())
 while True:
  try:line=input('ACTION ');exec(line)
  except EOFError:break
  except SystemExit:break
  except Exception as e:print('ERROR',str(e)[:1300],flush=True)




