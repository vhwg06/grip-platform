from common import *
mode=sys.argv[2] if len(sys.argv)>2 else 'price'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);a=App(b,'CUSTOMER');s=App(b,'STAFF','/admin')
 def visible(app,t):app.p.get_by_text(t,exact=True).filter(visible=True).last.click();app.p.wait_for_timeout(600)
 def form(tab,code,name,fields={}):
  s.goto('/admin/references');visible(s,tab);visible(s,'Thêm bản ghi');s.dump('pack-reference-'+code)
  s.fill('Mã ổn định',code);s.fill('Tên hiển thị',name)
  for label,val in fields.items():
   x=s.p.get_by_label(re.compile('^'+re.escape(label))).first
   if x.evaluate('e=>e.tagName')=='SELECT':x.select_option(label=val)
   else:x.fill(str(val))
  visible(s,'Lưu thay đổi')
  s.p.wait_for_timeout(700)
 def fixture():
  form('Quy cách bán','qa_r10_quote_pack4','Bộ 4 QA Quote',{'Đơn vị bán':'bộ','Số lượng mỗi đơn vị':'4','Đơn vị cơ sở':'chiếc'})
  form('Định nghĩa thuộc tính','qa_r10_quote_fixed_pack','QA Quote Fixed Pack',{'Kiểu giá trị':'Tham chiếu dữ liệu dùng chung','Loại tham chiếu':'Quy cách bán'})
  form('Định nghĩa thuộc tính','qa_r10_quote_finish','QA Quote Finish',{'Kiểu giá trị':'Danh sách lựa chọn'})
  form('Giá trị lựa chọn','qa_r10_quote_red','Red QA Quote',{'Định nghĩa thuộc tính':'QA Quote Finish'})
  s.goto('/admin/products/new');s.fill('Tên sản phẩm','QA Quote Pack Product');s.p.get_by_label('Danh mục').select_option(label='Ghế băng');s.fill('Đường dẫn','qa-quote-pack');s.fill('Mô tả','Synthetic pack quote fixture');s.fill('Đường dẫn ảnh nội bộ','/assets/storefront/21a9cbcb40e42432.webp');s.click('Tạo bản nháp');s.dump('pack-product-draft')
  # supported observed fixed Pack + Finish-only SKU
  def sel(n,v):s.p.get_by_label(re.compile('^'+n)).first.select_option(label=v);s.p.wait_for_timeout(400)
  sel('Định nghĩa thuộc tính','QA Quote Fixed Pack');sel('Giá trị','Bộ 4 QA Quote');s.click('Lưu thuộc tính')
  s.click('Bắt đầu cấu hình phiên bản');s.click('Thêm nhóm');sel('Định nghĩa nhóm','QA Quote Finish');sel('Vai trò','Hoàn thiện');s.p.get_by_label('Red QA Quote',exact=True).check();s.click('Lưu nhóm');s.click('Xem trước tổ hợp');s.dump('pack-preview')
  sel('Tổ hợp mới','Red QA Quote');s.p.get_by_label('SKU',exact=True).fill('qa-r10-quote-red');s.click('Tạo một phiên bản');s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Giá bán (₫)',exact=True).fill('120000');s.p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill('8');s.p.get_by_label('Hoạt động',exact=True).check();s.p.get_by_label('Phiên bản mặc định',exact=True).check();s.click('Lưu phiên bản');s.click('Đăng bán');s.confirm();s.reload();s.dump('pack-published')
  a.goto('/products/qa-quote-pack');wait(a,'QA Quote Pack Product');a.dump('pack-public-pdp');ck('R10 published pack actual PDP','Bộ 4 QA Quote' in a.body())
 def own_order(app):
  paths=[x[2] for x in app.net if x[0]=='GET' and re.fullmatch(r'orders/[^/?]+',x[2])]
  j=app.p.evaluate("async p=>{const r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1]);return j
 def old_purchase():
  global old,old_url,old_snapshot
  old=App(b,'OTHER');old.goto('/products/qa-quote-pack');wait(old,'QA Quote Pack Product');old.click('Thêm vào giỏ');old.goto('/cart');wait(old,'QA Quote Pack Product');old.dump('old-direct-pack-cart')
  old.click('Tiếp tục đặt hàng')
  for el in old.p.locator('input:visible,textarea:visible').all():
   t=str(el.evaluate("x=>[x.type,x.labels?.[0]?.innerText]")).lower()
   if 'họ tên' in t or 'người nhận' in t:el.fill('QA Old Pack Buyer')
   elif 'điện thoại' in t:el.fill('0901234567')
   elif 'địa chỉ' in t:el.fill('17 QA Avenue')
   elif el.get_attribute('type')=='email':el.fill(os.environ['QA_OTHER_EMAIL'])
  for lab in ['Khu vực nhận hàng','Hình thức nhận hàng','Lịch giao nhận','Khung giờ giao nhận','Ngày giao hàng']:
   f=old.p.get_by_label(re.compile('^'+lab))
   if f.count():f.first.select_option(index=2 if lab=='Hình thức nhận hàng' else 1);old.p.wait_for_timeout(700)
  for i in range(old.p.locator('select:visible').count()):
   x=old.p.locator('select:visible').nth(i)
   if not x.input_value():x.select_option(index=1);old.p.wait_for_timeout(600)
  old.click('Tiếp tục thanh toán')
  for el in old.p.locator('input[type=radio]').all():
   if any(v in str(el.evaluate("x=>[x.value,x.labels?.[0]?.innerText]")).lower() for v in ['cod','khi nhận']):el.check()
  for el in old.p.locator('input[type=checkbox]:visible').all():el.check()
  old.click('Kiểm tra đơn hàng');old.click('Xác nhận đặt hàng');wait(old,'Xem chi tiết đơn hàng');old.p.get_by_role('link',name='Xem chi tiết đơn hàng',exact=True).click();wait(old,'CHI TIẾT ĐƠN HÀNG');old.dump('old-pack-order-placed');old_url=old.p.url;old_snapshot=own_order(old)[1];print('OLD_ORDER_BEFORE_MASTER',json.dumps({'items':old_snapshot['items'],'total':old_snapshot['total_vnd']},ensure_ascii=False),flush=True);ck('old legitimate placed pack snapshot exists',old_snapshot['items'][0]['pack_details']['quantity']==4 and old_snapshot['items'][0]['quantity']==1)
 def public_projection(stage):
  public=App(b);public.goto('/products/qa-quote-pack');wait(public,'QA Quote Pack Product');public.p.wait_for_timeout(900);public.dump('pack-public-'+stage)
  paths=[x[2] for x in public.net if x[0]=='GET' and re.fullmatch(r'catalog/products/qa-quote-pack',x[2])]
  if paths:
   j=public.p.evaluate("async p=>{const r=await fetch('/api/v1/'+p);return [r.status,await r.json()]}",paths[-1]);print('PUBLIC_PACK_API_'+stage,json.dumps(j,ensure_ascii=False),flush=True)
  return public
 def buyer_probe(stage):
  q=App(b);q.goto('/products/qa-quote-pack');wait(q,'QA Quote Pack Product');q.p.locator('input[type=number]').first.fill('8');q.click('Thêm vào giỏ');q.p.wait_for_timeout(1500);q.goto('/cart');q.p.wait_for_timeout(1800);q.dump('pack-stock-public-'+stage)
  ck('G04 independent public selection full offered 8 packs '+stage,'8' in q.body() and 'Bộ 4 QA Quote' in q.body() and 'không đủ' not in q.body().lower() and 'không còn' not in q.body().lower() and q.btn('Tiếp tục đặt hàng').is_enabled())
 def project(path,stamp):
  j=a.p.evaluate("async path=>{const r=await fetch('/api/v1/'+path,{credentials:'include'});return [r.status,await r.json()]}",path);print('QUOTE_API_'+stamp,json.dumps(j,ensure_ascii=False),flush=True);return j
 def staff_project(stamp):
  paths=[x[2] for x in s.net if x[0]=='GET' and re.fullmatch(r'admin/business/requests/[^/?]+',x[2])];
  if paths:
   j=s.p.evaluate("async path=>{const r=await fetch('/api/v1/'+path,{credentials:'include'});return [r.status,await r.json()]}",paths[-1]);print('STAFF_QUOTE_'+stamp,json.dumps(j,ensure_ascii=False),flush=True)
 def draft_issue(ver,qty):
  opts=s.p.get_by_label('Phiên bản đang bán').locator('option').all_text_contents();opt=next(x for x in opts if 'QA Quote Pack Product' in x);s.p.get_by_label('Phiên bản đang bán').select_option(label=opt);s.fill('Tóm tắt đề xuất','QA Pack v'+str(ver));s.fill('Số lượng',str(qty));s.click('Thêm vào đề xuất');s.dump('pack-proposal-line-v'+str(ver));s.click('Lưu đề xuất nháp');staff_project('proposal_draft_v'+str(ver));s.click('Chia sẻ đề xuất');s.confirm();idx=next((i for i,x in enumerate(s.p.get_by_label('Phiên bản đề xuất').locator('option').all_text_contents()) if 'QA Pack v'+str(ver) in x),1);s.p.get_by_label('Phiên bản đề xuất').select_option(index=idx);s.fill('Hiệu lực đến','2027-12-20T10:30');s.click('Lưu báo giá nháp');staff_project('quote_draft_v'+str(ver));s.click('Phát hành báo giá');s.confirm();staff_project('quote_issued_v'+str(ver))
 def quote():
  a.goto('/account/membership');a.click('Tạo hồ sơ doanh nghiệp');a.fill('Tên doanh nghiệp mới','QA R10 Pack Studio');a.click('Tạo doanh nghiệp')
  a.goto('/business/new?type=planning')
  for k,v in [('Nhu cầu chính','QA Pack quote'),('Yêu cầu chi tiết','Synthetic pack quote selection'),('Không gian / mục đích sử dụng','QA lounge'),('Số lượng / quy mô','2'),('Ngân sách dự kiến','500000'),('Liên hệ ưu tiên','In-app only')]:a.fill(k,v)
  a.click('Gửi yêu cầu');wait(a,'Đã tiếp nhận yêu cầu');s.goto('/admin/business');s.p.get_by_role('link',name='Mở yêu cầu',exact=True).first.click();s.p.wait_for_timeout(700);s.dump('pack-quote-picker')
  opts=s.p.get_by_label('Phiên bản đang bán').locator('option').all_text_contents();print('PACK_PICKER_OPTIONS',opts,flush=True)
  opts_match=[x for x in opts if 'QA Quote Pack Product' in x];ck('R10 quote picker includes published typed pack product',bool(opts_match));assert opts_match
  draft_issue(1,1)
  a.goto('/business');links=[e for e in a.p.get_by_role('link').all() if '#/business/request/' in (e.get_attribute('href') or '')];links[0].click();wait(a,'Chấp nhận báo giá');a.dump('pack-quote-v1-issued');quote_url=a.p.url
  detailpaths=[x[2] for x in a.net if x[0]=='GET' and re.fullmatch(r'business/requests/[^/?]+',x[2])];path=detailpaths[-1];v1=project(path,'V1_ISSUED')
  a.click('Yêu cầu điều chỉnh');a.fill('Nội dung cần điều chỉnh','QA revise from one to two packs');a.click('Gửi yêu cầu điều chỉnh');wait(a,'Đã yêu cầu điều chỉnh');ck('G05 obsolete no accept',a.btn('Chấp nhận báo giá').count()==0 and 'Đã thay thế' in a.body())
  s.reload();draft_issue(2,2);a.reload();wait(a,'Chấp nhận báo giá');a.dump('pack-quote-v2-issued');j=project(path,'V2_ISSUED');ck('G05 fixed pack v1 unchanged and v2 qty2', 'Phiên bản 1' in a.body() and 'Phiên bản 2' in a.body() and '2 bộ × Bộ 4 QA Quote' in a.body() and '1 bộ × Bộ 4 QA Quote' in a.body())
  with a.p.expect_response(lambda r:r.request.method=='POST' and 'business/requests/' in r.url and r.url.endswith('/accept')) as accept:
   a.click('Chấp nhận báo giá');a.confirm()
  print('OBSERVED_ACCEPT_API',accept.value.status, json.dumps(accept.value.json(),ensure_ascii=False),flush=True)
  a.dump('pack-quote-accepted');j=a.p.evaluate("async path=>{const r=await fetch('/api/v1/'+path,{credentials:'include'});return [r.status,await r.json()]}",path);print('OBSERVED_QUOTE_API_ACCEPTED',json.dumps(j,ensure_ascii=False),flush=True);ck('R10 accepted quote captures explicit pack','2 bộ × Bộ 4 QA Quote' in a.body() and 'Mỗi bộ gồm 4 chiếc' in a.body())
  buyer_probe('accepted')
  a.click('Tiếp tục mua từ báo giá');wait(a,'Từ báo giá');a.dump('pack-quote-cart');ck('R10 quote handoff exact pack quantity','Bộ 4 QA Quote' in a.body() and '2' in a.body() and 'QA R10 Pack Studio' in a.body())
  # modify stock/price via actual typed variant editor; original quote historical read must not change
  if mode=='price':
   s.goto('/admin/products/qa-quote-pack');s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Giá bán (₫)',exact=True).fill('150000');s.click('Lưu phiên bản');s.reload();s.dump('pack-current-price')
  if mode in ['composition','label','qty']:
   new_label='Bộ 6 QA Quote' if mode=='composition' else ('QA Pack Four Renamed' if mode=='label' else 'Bộ 4 QA Quote');new_qty=6 if mode in ['composition','qty'] else 4
   s.goto('/admin/references');visible(s,'Quy cách bán');visible(s,'Bộ 4 QA Quote');s.dump('pack-master-edit-original');master_url=s.p.url;print('MASTER_BEFORE',s.p.get_by_label('Tên hiển thị',exact=True).input_value(),s.p.get_by_label('Số lượng mỗi đơn vị').input_value(),master_url,flush=True)
   s.fill('Tên hiển thị',new_label);s.fill('Số lượng mỗi đơn vị',str(new_qty));visible(s,'Lưu thay đổi');s.dump('pack-master-edit-result');s.reload();print('MASTER_AFTER',s.p.get_by_label('Tên hiển thị',exact=True).input_value(),s.p.get_by_label('Số lượng mỗi đơn vị').input_value(),s.p.url,flush=True);ck('same master ID current terms persisted',s.p.url==master_url and s.p.get_by_label('Tên hiển thị',exact=True).input_value()==new_label and s.p.get_by_label('Số lượng mỗi đơn vị').input_value()==str(new_qty))
   public=public_projection('after-master');ck('current master label propagated to fresh PDP',new_label in public.body())
   if mode=='composition':
    s.goto('/admin/products/qa-quote-pack');s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Giá bán (₫)',exact=True).fill('150000');s.click('Lưu phiên bản');s.reload();s.dump('pack-current-price')

  a.p.goto(quote_url);wait(a,'Tiếp tục mua từ báo giá');a.dump('pack-accepted-after-price');project(path,'AFTER_CATALOG_CHANGE');ck('R10 accepted quote original price and Pack immutable','240.000' in a.body() and 'Bộ 4 QA Quote' in a.body())
  a.p.goto(quote_url);wait(a,'Tiếp tục mua từ báo giá');a.click('Tiếp tục mua từ báo giá');a.dump('pack-replace-confirm');a.confirm();wait(a,'Từ báo giá');a.p.wait_for_timeout(1400);a.dump('pack-cart-current-price');current_total='300.000' if mode in ['price','composition'] else '240.000';current_pack='Bộ 6 QA Quote' if mode=='composition' else ('QA Pack Four Renamed' if mode=='label' else 'Bộ 4 QA Quote');ck('R10 cart current exact pack price and quantity',current_total in a.body() and current_pack in a.body() and '2 bộ' in a.body())
  a.click('Tiếp tục đặt hàng');a.dump('pack-checkout-fields')
  for el in a.p.locator('input:visible,textarea:visible').all():
   t=str(el.evaluate("x=>[x.type,x.labels?.[0]?.innerText]")).lower()
   if 'họ tên' in t or 'người nhận' in t:el.fill('QA Pack Buyer')
   elif 'điện thoại' in t:el.fill('0901234567')
   elif 'địa chỉ' in t:el.fill('17 QA Avenue')
   elif el.get_attribute('type')=='email':el.fill(os.environ['QA_CUSTOMER_EMAIL'])
  for lab in ['Khu vực nhận hàng','Hình thức nhận hàng','Lịch giao nhận','Khung giờ giao nhận','Ngày giao hàng']:
   f=a.p.get_by_label(re.compile('^'+lab))
   if f.count():f.first.select_option(index=2 if mode=='unchanged' and lab=='Hình thức nhận hàng' else 1);a.p.wait_for_timeout(700)
  for i in range(a.p.locator('select:visible').count()):
   x=a.p.locator('select:visible').nth(i)
   if not x.input_value():x.select_option(index=1);a.p.wait_for_timeout(600)
  a.dump('pack-checkout-filled');a.click('Tiếp tục thanh toán');a.dump('pack-payment-ui')
  for el in a.p.locator('input[type=radio]').all():
   if any(v in str(el.evaluate("x=>[x.value,x.labels?.[0]?.innerText]")).lower() for v in ['cod','khi nhận']):el.check()
  for el in a.p.locator('input[type=checkbox]:visible').all():el.check()
  a.click('Kiểm tra đơn hàng');a.dump('pack-checkout-current-price')
  if mode in ['composition','label','qty']:
   a.p.set_viewport_size({'width':768,'height':920});a.p.wait_for_timeout(400);a.p.screenshot(path=str(D/'pack-composition-checkout-768.png'),full_page=True);a.p.set_viewport_size({'width':w,'height':920});a.p.wait_for_timeout(400)
  if mode!='unchanged':
   ck('R10 changed quote explicit consent before placement',not a.btn('Xác nhận đặt hàng').is_enabled());acks=a.p.locator('input[type=checkbox]:visible');print('ACK_LABELS',acks.evaluate_all("es=>es.map(x=>x.labels?.[0]?.innerText)"),flush=True)
   for el in acks.all():el.check()
  else:
   # no ack required if actual total same; if delivery/pickup adds cost, explicit consent is legitimate
   gt=a.p.get_by_text('Tổng đơn hiện tại',exact=True).count()>0;print('UNCHANGED_GATE_SHOWN',gt,flush=True)
   if not a.btn('Xác nhận đặt hàng').is_enabled() and a.p.locator('input[type=checkbox]:visible').count():
    for x in a.p.locator('input[type=checkbox]:visible').all():x.check()
   ck('R10 unchanged pack normal placement control available',a.btn('Xác nhận đặt hàng').is_enabled())
  a.click('Xác nhận đặt hàng');wait(a,'Xem chi tiết đơn hàng');a.p.get_by_role('link',name='Xem chi tiết đơn hàng',exact=True).click();wait(a,'CHI TIẾT ĐƠN HÀNG');a.dump('pack-placed-order');paths=[x[2] for x in a.net if x[0]=='GET' and re.fullmatch(r'orders/[^/?]+',x[2])]
  if paths:
   j=a.p.evaluate("async path=>{const r=await fetch('/api/v1/'+path,{credentials:'include'});return [r.status,await r.json()]}",paths[-1]);print('OBSERVED_OWN_ORDER_API',json.dumps(j,ensure_ascii=False),flush=True)
  if a.btn('Tải xác nhận đơn hàng (.json)').count():
   with a.p.expect_download(timeout=18000) as receipt:a.btn('Tải xác nhận đơn hàng (.json)').first.click()
   dl=receipt.value;d=json.loads(Path(dl.path()).read_text());print('OBSERVED_ORDER_CONFIRMATION_JSON',json.dumps(d,ensure_ascii=False),flush=True)
   text=json.dumps(d,ensure_ascii=False);ck('R10 order confirmation carries pack',current_pack in text and 'qa-r10-quote-red' in text)
  ck('R10 placed order exact pack quote variant qty',current_pack in a.body() and 'qa-r10-quote-red'.lower() in a.body().lower() and 'QA R10 Pack Studio' in a.body() and 'Báo giá nguồn' in a.body() and current_total in a.body() and current_pack in a.body())
 try:fixture();buyer_probe('before-quote');quote()
 except Exception as e:print('HARNESS pack fixture or workflow',str(e)[:500],flush=True);results.append([w,'pack quote workflow','INCOMPLETE',str(e)[:300]])
 (D/('packapi-'+str(w)+'-'+mode+'.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2))
