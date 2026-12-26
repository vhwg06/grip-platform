import os,json,re,traceback,pathlib
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r2')
W=os.environ['QA_WEB_URL']; A=os.environ['QA_API_URL']; results=[]; net=[]
def rec(n,ok,obs):
 results.append({'case':n,'status':'PASS' if ok else 'FAIL','evidence':str(obs)[:1400]});print(n,ok,str(obs)[:500],flush=True)
def run(n,f):
 try:f()
 except Exception as e:results.append({'case':n,'status':'BLOCKED-HARNESS','evidence':str(e)[:500]});print('BLOCKED',n,str(e)[:500],flush=True)
def body(p):return p.locator('body').inner_text()
def nav(p,r):
 p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def click(p,t):
 p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(600)
def field(p,t,v):p.get_by_label(t,exact=True).fill(v)
def login(p,key):
 nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD']);click(p,'Đăng nhập');p.wait_for_timeout(1100)
def link(p,t):p.get_by_text(t,exact=True).first.click();p.wait_for_timeout(600)
def screenshot(p,n):p.screenshot(path=str(D/(n+'.png')),full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 staff=b.new_context(viewport={'width':1440,'height':1000});g=b.new_context(viewport={'width':390,'height':844});p=staff.new_page();q=g.new_page();p.set_default_timeout(4500);q.set_default_timeout(4500)
 def observe(r):
  if '/api/v1/admin/' not in r.url or r.request.method=='GET':return
  try: data=r.json()
  except: data={}
  if 'session' not in r.url:net.append([r.request.method,r.url.split('/api/v1/')[-1],r.status,data, r.request.post_data]);print('RESPONSE',r.status,r.url.split('/api/v1/')[-1],str(data)[:200],flush=True)
 p.on('response',observe)
 def ident():
  nav(q,'admin/products');screenshot(q,'anonymous');rec('identity anonymous', 'Linh Nguyễn' not in body(q) and 'QA admin' not in body(q),body(q)[:320])
  login(p,'STAFF');p.get_by_text('QA admin',exact=True).first.wait_for(timeout=16000);rec('identity staff', 'QA admin' in body(p) and 'Linh Nguyễn' not in body(p),body(p)[:300]);screenshot(p,'staff')
  sup=b.new_context(viewport={'width':390,'height':844});s=sup.new_page();login(s,'SUPPORT');rec('identity support','QA support' in body(s) and 'Linh Nguyễn' not in body(s),body(s)[:300]);screenshot(s,'support')
  status={x:sup.request.get(A+x).status for x in ['/admin/accounts','/admin/products','/admin/promotions','/admin/content']};rec('support role permissions',status['/admin/accounts']==200 and all(status[x]==403 for x in list(status)[1:]),status)
 run('identity',ident)
 def product():
  nav(p,'admin/products/new');field(p,'Tên sản phẩm','QA Retest Table');p.get_by_label('Danh mục').first.select_option(index=1);field(p,'Đường dẫn','qa-r2-table');click(p,'Tạo bản nháp');screenshot(p,'draft-before-publish')
  print('DRAFTWORK',body(p)[-1900:],flush=True);rec('readiness workspace three blockers',all(t in body(p) for t in ['MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT','DEFAULT_VARIANT_REQUIRED','5/8']),body(p)[-1250:])
  rows=staff.request.get(A+'/admin/products').json();item=next(x for x in rows if x['id']=='qa-r2-table');print('DRAFTAPI',item,flush=True)
  nav(p,'admin/products');print('DRAFTLIST',body(p)[-2300:],flush=True);rec('readiness list counts','5/8 đạt' in body(p), body(p)[-650:]);screenshot(p,'draft-list')
  p.set_viewport_size({'width':390,'height':844});nav(p,'admin/products/qa-r2-table');screenshot(p,'mobile-readiness');rec('mobile no horizontal overflow',p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.evaluate('document.documentElement.scrollWidth'));p.set_viewport_size({'width':1440,'height':1000})
  publish=p.get_by_role('button',name='Đăng bán',exact=True)
  if publish.is_enabled():
   publish.click();p.wait_for_timeout(350);confirm=p.get_by_role('button',name='Xác nhận',exact=True)
   if confirm.count() and confirm.is_enabled():confirm.click();p.wait_for_timeout(900)
  else:
   print('BLOCKED PUBLISH UI DISABLED');rec('UI blocks incomplete publication',True,'button disabled')
  click(p,'Lưu thay đổi');p.wait_for_timeout(700);print('SAVEOBS',net[-1] if net else None,flush=True);screenshot(p,'draft-publish');print('AFTERPUB',body(p)[-1400:],flush=True)
  cur=next(x for x in staff.request.get(A+'/admin/products').json() if x['id']=='qa-r2-table')
  payload=json.loads(next(r[4] for r in reversed(net) if r[0]=='PUT' and r[1]=='admin/products/qa-r2-table'));payload.update(status='published',revision=cur['revision']);r=staff.request.put(A+'/admin/products/qa-r2-table',data=payload);rec('explicit invalid publication semantic 422', r.status==422 and 'PRODUCT_NOT_PUBLISHABLE' in r.text() and 'MISSING_PRIMARY_MEDIA' in r.text(),[r.status,r.text()]);cur=next(x for x in staff.request.get(A+'/admin/products').json() if x['id']=='qa-r2-table');pub=g.request.get(A+'/catalog/products').json();rec('incomplete draft remains private',cur.get('status')=='draft' and 'qa-r2-table' not in str(pub),cur.get('status'))
 run('draft and readiness',product)
 def ref(kind,code,name,parent=None):
  nav(p,'admin/references');link(p,'Thêm bản ghi');p.get_by_label('Loại bản ghi').select_option(value=kind);field(p,'Mã ổn định',code);field(p,'Tên hiển thị',name)
  if kind=='definition':p.get_by_label('Kiểu giá trị').select_option(value='enum')
  if kind=='option':p.locator('select').last.select_option(label=parent)
  if kind=='pack':
   field(p,'Đơn vị bán','box');field(p,'Số lượng mỗi đơn vị','2');field(p,'Đơn vị cơ sở','piece')
  click(p,'Lưu thay đổi')
 def typed():
  ref('definition','r2-size','QA Size');ref('option','r2-small','QA Small','QA Size');ref('pack','qa-r2-pack','QA Pack')
  nav(p,'admin/products/qa-r2-table');click(p,'Bắt đầu cấu hình phiên bản');click(p,'Thêm nhóm');p.get_by_label('Định nghĩa nhóm').select_option(label='QA Size');p.get_by_label('Vai trò').select_option(label='Kích thước');p.get_by_label('QA Small',exact=True).check();click(p,'Lưu nhóm');click(p,'Xem trước tổ hợp');p.get_by_label('QA Small · Mới',exact=True).check();click(p,'Tạo 1 phiên bản đã chọn');click(p,'Chỉnh sửa phiên bản')
  nav(q,'products/moc');imgs=q.locator('img[src]').evaluate_all('(es)=>es.map(x=>x.getAttribute("src"))');src=next(s for s in imgs if s.startswith('/assets/'))
  click(p,'Thêm ảnh');field(p,'Đường dẫn ảnh 1',src);field(p,'Chú thích','QA gallery');click(p,'Lưu thư viện ảnh')
  if not p.get_by_role('button',name='Lưu phiên bản',exact=True).count():click(p,'Chỉnh sửa phiên bản')
  field(p,'Giá bán (₫)','125000');field(p,'Tồn kho từ dịch vụ thương mại','4');p.get_by_role('checkbox',name='Hoạt động',exact=True).check();p.get_by_role('checkbox',name='Phiên bản mặc định',exact=True).check();click(p,'Lưu phiên bản');screenshot(p,'sku-save-no-reload');row=next(x for x in staff.request.get(A+'/admin/products').json() if x['id']=='qa-r2-table');rec('same-tab gallery then SKU update',bool(row['variants'][0].get('price_vnd')==125000 and row.get('default_variant_id')),row)
  # two concurrent forms see same initial revision
  x=staff.new_page();y=staff.new_page();nav(x,'admin/products/qa-r2-table');nav(y,'admin/products/qa-r2-table');field(x,'Mô tả','QA first winner');click(x,'Lưu thay đổi');field(y,'Mô tả','QA stale writer');click(y,'Lưu thay đổi')
  row=next(x for x in staff.request.get(A+'/admin/products').json() if x['id']=='qa-r2-table');rec('actual stale editor rejected',row['description']=='QA first winner' and 'STALE_PRODUCT_MODEL' in body(y),[row.get('description'),body(y)[:360]])
  nav(p,'admin/products/qa-r2-table');p.reload();p.wait_for_timeout(1800);click(p,'Đăng bán');click(p,'Xác nhận');screenshot(p,'published')
  row=next(x for x in staff.request.get(A+'/admin/products').json() if x['id']=='qa-r2-table');rec('typed publication',row['status']=='published' and row['price_vnd']==125000,row)
 run('typed operations',typed)
 def promo():
  nav(p,'admin/promotions');link(p,'Tạo khuyến mãi');click(p,'Giảm giá tự động');field(p,'Tên nội bộ','QA R2 Auto');p.get_by_label('Giá trị giảm',exact=False).fill('10');click(p,'Lưu');click(p,'Kích hoạt');click(p,'Xác nhận');data=staff.request.get(A+'/admin/promotions').json();rec('auto promo activation',any(x['name']=='QA R2 Auto' and x['active'] for x in data),[(x['name'],x['active']) for x in data])
 run('promotion',promo)
 def cms():
  nav(p,'admin/content/new');field(p,'Tiêu đề','QA R2 Guide');p.get_by_placeholder('vi-du-bai-viet').fill('qa-r2-guide');field(p,'Giới thiệu','QA summary');p.locator('textarea').last.fill('QA body');click(p,'Lưu bản nháp');rec('CMS draft private',not any(x['slug']=='qa-r2-guide' for x in g.request.get(A+'/content').json()),'public list');click(p,'Xuất bản ngay');click(p,'Xác nhận');rec('CMS published',any(x['slug']=='qa-r2-guide' for x in g.request.get(A+'/content').json()),'public list')
 run('content',cms)
 (D/'publish-rerun.json').write_text(json.dumps({'release':'e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057','cases':results,'network':net},ensure_ascii=False,indent=2))
