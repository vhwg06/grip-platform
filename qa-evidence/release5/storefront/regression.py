import os,json,re,traceback,urllib.request,platform
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r2');base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[]
def test(key,good,detail='',state=None):
 r=dict(case=key,status=state or ('PASS' if good else 'FAIL'),observed=str(detail)[:1000]);cases.append(r);print(r,flush=True);(o/'regression-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def get(path):
 with urllib.request.urlopen(api+path) as r:return json.load(r)
def go(p,path):p.goto(base+'/#'+path);p.wait_for_timeout(300)
def body(p):return p.locator('body').inner_text()
def snap(p,name):p.screenshot(path=str(o/(name+'.png')),full_page=True)
def btn(p,n):p.get_by_role('button',name=n,exact=True).click();p.wait_for_timeout(260)
def lab(p,n):return p.get_by_label(n,exact=True)
def sel(p,n,v):p.get_by_label(re.compile('^'+n)).select_option(label=v)
def h(p):return p.locator('h1').inner_text()
def context(b,w):return b.new_context(viewport={'width':w,'height':844 if w==390 else 900},locale='vi-VN')
def page(c):
 p=c.new_page();p.set_default_timeout(3000);return p
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 (o/'env.txt').write_text('Chromium '+b.version+' '+platform.system()+' '+platform.machine())
 listing=get('/catalog/products?limit=50');print('catalog fixtures',[(x['slug'],x['name'],x['variant_count']) for x in listing['items']],flush=True)

 for w in [390,1440]:
  for attempt in range(3):
   p=page(context(b,w));key=f'{w}-guest-repro-{attempt}'
   net=[];p.on('response',lambda r:net.append((r.request.method,r.status,r.url.split('/api/v1/')[-1].split('?')[0])) if '/api/v1/' in r.url else None)
   go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();btn(p,'Tăng số lượng');btn(p,'Thêm vào giỏ')
   try:
    p.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=5000)
    test(key+'-confirmed-success',True,body(p)[-600:])
   except Exception as e:test(key+'-confirmed-success',False,body(p)[-700:]+str(net));snap(p,key+'-failure')
   go(p,'/cart');t=body(p);test(key+'-cart','Gỗ tối' in t and '6.380.000' in t,t);p.reload();p.wait_for_timeout(700);test(key+'-refresh','Gỗ tối' in body(p) and '6.380.000' in body(p),body(p)[-450:]);p.context.close()
 staff=page(context(b,1440));go(staff,'/admin');lab(staff,'Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);lab(staff,'Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD']);btn(staff,'Đăng nhập');staff.get_by_role('button',name='Đăng xuất').wait_for(timeout=8000);go(staff,'/admin/products')
 print('staff overview',body(staff)[:620],flush=True)
 def ref(kind,name,code,definition=None):
  go(staff,'/admin/references');btn(staff,kind);staff.get_by_role('link',name='Thêm bản ghi').click();staff.wait_for_timeout(150);lab(staff,'Mã ổn định').fill(code);lab(staff,'Tên hiển thị').fill(name)
  if definition:sel(staff,'Định nghĩa thuộc tính',definition)
  else:sel(staff,'Kiểu giá trị','Danh sách lựa chọn')
  btn(staff,'Lưu thay đổi')
 try:
  for name,cn in [('QA size','qa_r5_size'),('QA pack','qa_r5_pack')]:ref('Định nghĩa thuộc tính',name,cn)
  ref('Giá trị lựa chọn','120 cm','qa_r5_120','QA size');ref('Giá trị lựa chọn','Bộ 4 chiếc','qa_r5_4','QA pack')
  go(staff,'/admin/products/new');lab(staff,'Tên sản phẩm').fill('Ghế R5 QA');sel(staff,'Danh mục','Ghế băng');lab(staff,'Đường dẫn').fill('qa-r5-pack');lab(staff,'Mô tả').fill('Mẫu độc lập QA');staff.get_by_label('Giá cơ sở').fill('120000');lab(staff,'Tồn kho tổng').fill('8');lab(staff,'Đường dẫn ảnh nội bộ').fill(listing['items'][0]['image']);btn(staff,'Tạo bản nháp');btn(staff,'Bắt đầu cấu hình phiên bản')
  for n,role,opt in [('QA size','Kích thước','120 cm'),('QA pack','Quy cách bán','Bộ 4 chiếc')]:
   btn(staff,'Thêm nhóm');sel(staff,'Định nghĩa nhóm',n);sel(staff,'Vai trò',role);lab(staff,opt).check();btn(staff,'Lưu nhóm')
  btn(staff,'Xem trước tổ hợp');sel(staff,'Tổ hợp mới','120 cm · Bộ 4 chiếc');lab(staff,'SKU').fill('qa-r5-pack');btn(staff,'Tạo một phiên bản');btn(staff,'Chỉnh sửa phiên bản');lab(staff,'Giá bán (₫)').fill('120000');lab(staff,'Tồn kho từ dịch vụ thương mại').fill('8');lab(staff,'Hoạt động').check();lab(staff,'Phiên bản mặc định').check();btn(staff,'Lưu phiên bản');btn(staff,'Đăng bán');btn(staff,'Xác nhận');test('publish-typed',get('/catalog/products/qa-r5-pack')['variants'][0]['sku']=='qa-r5-pack');snap(staff,'staff-published')
 except Exception as e:
  test('fixture',False,str(e),state='BLOCKED');snap(staff,'fixture-blocker');raise
 def stock(q):
  go(staff,'/admin/products/qa-r5-pack');btn(staff,'Chỉnh sửa phiên bản');lab(staff,'Tồn kho từ dịch vụ thương mại').fill(str(q));btn(staff,'Lưu phiên bản')
 for w in [390,1440]:
  pre=str(w)+'-';p=page(context(b,w));stock(8)
  try:
   go(p,'/products/qa-r5-pack');btn(p,'Tăng số lượng');snap(p,pre+'pack-two');test(pre+'pack-two-pdp','2 bộ × Bộ 4 chiếc' in body(p),body(p)[250:670]);btn(p,'Thêm vào giỏ');go(p,'/cart');test(pre+'pack-two-cart','120 cm · Bộ 4 chiếc' in body(p) and '240.000' in body(p),body(p)[-450:])
   # independent empty shopper for stale and known stock
   p.context.close();p=page(context(b,w));go(p,'/products/qa-r5-pack');btn(p,'Tăng số lượng');stock(0);btn(p,'Thêm vào giỏ');snap(p,pre+'stale-oos');t=body(p);spin=p.get_by_role('spinbutton');add=p.get_by_role('button',name='Thêm vào giỏ',exact=True);test(pre+'SF03-stale-oos-state','Tạm hết hàng' in t and (not add.count() or add.is_disabled()) and spin.input_value()=='2',{'text':t[250:800],'add_present':add.count(),'add_enabled':add.is_enabled() if add.count() else False,'quantity':spin.input_value()})
   go(p,'/cart');test(pre+'stale-no-false-add','Ghế R5 QA' not in body(p),body(p)[-400:]);go(p,'/products/qa-r5-pack');snap(p,pre+'fresh-oos');test(pre+'SF02-oos-stepper',p.get_by_role('spinbutton').is_disabled() and p.get_by_role('button',name='Tăng số lượng').is_disabled(),{'spin_enabled':p.get_by_role('spinbutton').is_enabled(),'plus_enabled':p.get_by_role('button',name='Tăng số lượng').is_enabled()})
   stock(8);btn(p,'Kiểm tra lại');p.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for(timeout=5000);btn(p,'Tăng số lượng');btn(p,'Thêm vào giỏ');p.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=7000);go(p,'/cart');test(pre+'restock-same-sku','Ghế R5 QA' in body(p) and '240.000' in body(p),body(p)[-400:]);snap(p,pre+'restock-cart')
  except Exception as e:test(pre+'typed-suite-interrupted',False,str(e),state='BLOCKED');snap(p,pre+'typed-error')
  p.context.close()
 # public content actual publish
 try:
  go(staff,'/admin/content/new');staff.get_by_label(re.compile('^Loại nội dung')).select_option('guide');lab(staff,'Tiêu đề').fill('Hướng dẫn GRIP QA');staff.get_by_placeholder('vi-du-bai-viet').fill('qa-r5-guide');lab(staff,'Giới thiệu').fill('Hướng dẫn phòng mẫu');staff.locator('textarea').last.fill('Đo khoảng trống trước khi mua ghế.');staff.get_by_text('Phòng bếp',exact=True).click();btn(staff,'Lưu bản nháp');btn(staff,'Xuất bản ngay');btn(staff,'Xác nhận');p=page(context(b,390));go(p,'/content');link=p.get_by_role('link',name=re.compile('Hướng dẫn GRIP QA'));btn(p,'Phòng khách');test('guide-wrong-topic',link.count()==0);btn(p,'Phòng bếp');test('guide-topic',link.count()==1);lab(p,'Tìm nội dung').fill('GRIP QA');btn(p,'Tìm');link.click();p.wait_for_timeout(300);test('guide-search-detail','Đo khoảng trống trước khi mua ghế.' in body(p),body(p)[-450:]);snap(p,'guide-published')
 except Exception as e:test('guide-blocker',False,str(e),state='BLOCKED')
 
 # publish ten additional simple models to exercise actual continuation
 try:
  for i in range(10):
   slug='qa-r5-page-'+str(i);go(staff,'/admin/products/new');lab(staff,'Tên sản phẩm').fill('Ghế thử '+str(i));sel(staff,'Danh mục','Ghế băng');lab(staff,'Đường dẫn').fill(slug);lab(staff,'Mô tả').fill('QA paging');staff.get_by_label('Giá cơ sở').fill('50000');lab(staff,'Tồn kho tổng').fill('8');lab(staff,'Đường dẫn ảnh nội bộ').fill(listing['items'][0]['image']);btn(staff,'Tạo bản nháp');btn(staff,'Thêm phiên bản');lab(staff,'Tên phiên bản').fill('QA tiêu chuẩn');lab(staff,'SKU').fill(slug);lab(staff,'Giá bán (₫)').fill('50000');sel(staff,'Phiên bản mặc định','QA tiêu chuẩn');btn(staff,'Lưu thay đổi');btn(staff,'Đăng bán');btn(staff,'Xác nhận');get('/catalog/products/'+slug)
  allmodels=get('/catalog/products?limit=50')
  for w in [390,1440]:
   p=page(context(b,w));go(p,'/catalog');t=body(p);total=allmodels['total'];test(str(w)+'-page1',f'Hiển thị 12 / {total}' in t,t[-550:]);btn(p,'Xem thêm');p.wait_for_timeout(500);t=body(p);test(str(w)+'-page2',all(x['name'] in t for x in allmodels['items']) and f'Hiển thị {total} / {total}' in t,t[-500:]);snap(p,str(w)+'-paging')
 except Exception as e:test('pagination-blocker',False,str(e),state='BLOCKED')
 b.close()

