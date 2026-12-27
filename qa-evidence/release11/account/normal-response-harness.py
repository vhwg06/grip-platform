from common import *
old_label='Bộ 4 QA Saved'
new_label='Bộ 6 QA Saved'
def visible(app,t):app.p.get_by_text(t,exact=True).filter(visible=True).last.click();app.p.wait_for_timeout(600)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);s=App(b,'STAFF','/admin')
 def form(tab,code,name,fields={}):
  s.goto('/admin/references');visible(s,tab);visible(s,'Thêm bản ghi')
  s.fill('Mã ổn định',code);s.fill('Tên hiển thị',name)
  for label,val in fields.items():
   x=s.p.get_by_label(re.compile('^'+re.escape(label))).first
   if x.evaluate('e=>e.tagName')=='SELECT':x.select_option(label=val)
   else:x.fill(str(val))
  visible(s,'Lưu thay đổi');s.p.wait_for_timeout(600)
 def sel(n,v):s.p.get_by_label(re.compile('^'+n)).first.select_option(label=v);s.p.wait_for_timeout(400)
 def product(kind,name,slug,sku):
  s.goto('/admin/products/new');s.fill('Tên sản phẩm',name);s.p.get_by_label('Danh mục').select_option(label='Ghế băng');s.fill('Đường dẫn',slug);s.fill('Mô tả','Synthetic saved pack regression');s.fill('Đường dẫn ảnh nội bộ','/assets/storefront/21a9cbcb40e42432.webp');s.click('Tạo bản nháp')
  if kind=='fixed':
   sel('Định nghĩa thuộc tính','QA Saved Pack');sel('Giá trị',old_label);s.click('Lưu thuộc tính')
  s.click('Bắt đầu cấu hình phiên bản');s.click('Thêm nhóm')
  if kind=='fixed':
   sel('Định nghĩa nhóm','QA Saved Finish');sel('Vai trò','Hoàn thiện');s.p.get_by_label('QA Saved Red',exact=True).check()
  else:
   sel('Định nghĩa nhóm','QA Saved Pack')
   lbls=s.p.get_by_label(re.compile('^Vai trò')).locator('option').all_text_contents();print('PACK_ROLE_OPTIONS',lbls,flush=True)
   role=next(x for x in lbls if 'Quy cách' in x);sel('Vai trò',role);s.p.get_by_label(old_label,exact=True).check()
  s.click('Lưu nhóm');s.click('Xem trước tổ hợp');s.dump('fixture-combo-'+kind)
  options=s.p.get_by_label('Tổ hợp mới').locator('option').all_text_contents();print('COMBINATION_OPTIONS',kind,options,flush=True)
  sel('Tổ hợp mới',next(x for x in options if ('QA Saved Red' if kind=='fixed' else old_label) in x))
  s.p.get_by_label('SKU',exact=True).fill(sku);s.click('Tạo một phiên bản');s.click('Chỉnh sửa phiên bản');s.p.get_by_label('Giá bán (₫)',exact=True).fill('120000');s.p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill('8');s.p.get_by_label('Hoạt động',exact=True).check();s.p.get_by_label('Phiên bản mặc định',exact=True).check();s.click('Lưu phiên bản');s.click('Đăng bán');s.confirm();s.reload();s.dump('fixture-published-'+kind)
 def login_context(a,role):
  a.p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);a.p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);a.click('Đăng nhập');a.p.locator('input[type=password]').first.wait_for(state='hidden',timeout=20000)
 def save(kind,name,slug,role,width):
  a=App(b);a.p.set_viewport_size({'width':width,'height':920});a.goto('/products/'+slug);wait(a,name)
  a.p.locator('input[type=number]').first.fill('2');a.click('Lưu sản phẩm');login_context(a,role);wait(a,'Đã lưu')
  ck(f'{width} {kind} contextual auth returned selected PDP', slug in a.p.url and a.btn('Đã lưu').count()==1 and old_label in a.body(),str(a.p.url).split('#')[-1])
  a.goto('/account/saved');wait(a,name);a.dump(f'{kind}-{width}-before-saved')
  return a
 def get_observed(a,pattern):
  paths=[x[2] for x in a.net if x[0]=='GET' and re.search(pattern,x[2])]
  if not paths:return None
  return a.p.evaluate("async p=>{const r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1])
 def card(a,name):
  # Find visible product link then smallest ancestor containing its add/remove controls.
  x=a.p.get_by_role('link',name=name,exact=True).first
  if not x.count():x=a.p.get_by_text(name,exact=True).filter(visible=True).first
  return x.evaluate_handle("""e=>{let n=e;while(n&&n!==document.body){if(n.innerText.includes('Thêm vào giỏ') && n.innerText.includes('Xóa'))return n;n=n.parentElement}return e.parentElement.parentElement}""").as_element()
 def current(a,kind,name,slug,sku,width):
  a.goto('/account/saved');a.reload();wait(a,name);a.dump(f'{kind}-{width}-current-saved')
  c=card(a,name);body=c.inner_text();print('CURRENT_CARD',kind,width,body,flush=True)
  ck(f'{width} {kind} current Pack shown exactly once existing saved card',body.count(new_label)==1 and old_label not in body,body[:600])
  ck(f'{width} {kind} current membership exactly one',a.p.get_by_text(name,exact=True).filter(visible=True).count()==1)
  buttons=c.query_selector_all('button'); print('CARD_BUTTONS',[(x.inner_text(),x.get_attribute('aria-label')) for x in buttons],flush=True)
  add=next((x for x in buttons if 'Thêm vào giỏ' in x.inner_text() or 'Thêm vào giỏ' in (x.get_attribute('aria-label') or '')),None)
  if not add:raise Exception('Observed saved card add button not found; manual inspect necessary')
  observed=[]
  a.p.on('response',lambda r:observed.append(r) if '/api/v1/' in r.url and r.request.method in ('POST','PUT') else None)
  add.click();a.p.wait_for_timeout(1000);a.goto('/cart');wait(a,name);a.p.wait_for_timeout(1000);a.dump(f'{kind}-{width}-quote-current-cart')
  selection=[]
  def snapshots(v):
   if isinstance(v,dict):
    if any(k in v for k in ['sku','sku_code','pack_details','variant_id']):
     selection.append({k:v[k] for k in ('sku','sku_code','quantity','pack','pack_details','variant_id','product_name','name','unit_price_vnd','line_total_vnd') if k in v})
    for z in v.values():snapshots(z)
   elif isinstance(v,list):
    for z in v:snapshots(z)
  for r in observed:
   print('ACTUAL_CART_RESPONSE',kind,width,r.request.method,r.status,r.url.split('/api/v1/')[-1],flush=True)
   if 200<=r.status<300:
    try:snapshots(r.json())
    except Exception:pass
  print('NORMAL_QUOTE_SELECTIONS',kind,width,json.dumps(selection,ensure_ascii=False),flush=True)
  match=[x for x in selection if x.get('sku')==sku or x.get('sku_code')==sku]
  ck(f'{width} {kind} exact actual canonical quote SKU and qty1 Pack6', any(x.get('quantity')==1 and x.get('pack_details',{}).get('quantity')==6 and x.get('pack')==new_label for x in match),match)
 
  j=get_observed(a,r'^(cart|carts)(?:/[^?]+)?(?:\?.*)?$');print('CART_STATUS',None if j is None else j[0],flush=True)
  # Actual data from observed own cart response; print only exact SKU/qty/labels if shape known, not contacts.
  if j:
   d=j[1];out=[]
   def walk(v):
    if isinstance(v,dict):
     if any(k in v for k in ['sku','sku_code','pack_details']):
      out.append({k:v[k] for k in ('sku','sku_code','quantity','pack','pack_details','variant_id','product_name','name') if k in v})
     for x in v.values():walk(x)
    elif isinstance(v,list):
     for x in v:walk(x)
   walk(d); print('CART_CURRENT_SELECTIONS',kind,width,json.dumps(out,ensure_ascii=False),flush=True)
   match=[x for x in out if x.get('sku')==sku or x.get('sku_code')==sku]
   ck(f'{width} {kind} canonical cart current SKU Pack composition',any(x.get('quantity') in (1,2) and x.get('pack_details',{}).get('quantity')==6 and x.get('pack')==new_label for x in match),match)
  ck(f'{width} {kind} cart current visible Pack',new_label in a.body() and old_label not in a.body(),a.body()[-1800:])
  a.goto('/account/saved');wait(a,name);ck(f'{width} {kind} membership survives Add',new_label in card(a,name).inner_text())
 def main():
  form('Quy cách bán','qa_r11_saved_pack4',old_label,{'Đơn vị bán':'bộ','Số lượng mỗi đơn vị':'4','Đơn vị cơ sở':'chiếc'})
  form('Định nghĩa thuộc tính','qa_r11_saved_pack','QA Saved Pack',{'Kiểu giá trị':'Tham chiếu dữ liệu dùng chung','Loại tham chiếu':'Quy cách bán'})
  form('Định nghĩa thuộc tính','qa_r11_saved_finish','QA Saved Finish',{'Kiểu giá trị':'Danh sách lựa chọn'})
  form('Giá trị lựa chọn','qa_r11_saved_red','QA Saved Red',{'Định nghĩa thuộc tính':'QA Saved Finish'})
  prods=[('fixed','QA Fixed Saved Product','qa-fixed-saved','qa-r11-fixed-red'),('dimensional','QA Dim Saved Product','qa-dim-saved','qa-r11-dim-pack')]
  for spec in prods:product(*spec)
  users=[]
  for width,role in [(390,'CUSTOMER'),(1440,'OTHER')]:
   for kind,name,slug,sku in prods:users.append((save(kind,name,slug,role,width),kind,name,slug,sku,width))
  s.goto('/admin/references');visible(s,'Quy cách bán');visible(s,old_label);before=s.p.url;s.fill('Tên hiển thị',new_label);s.fill('Số lượng mỗi đơn vị','6');visible(s,'Lưu thay đổi');s.reload();s.dump('master-current')
  ck('Same supported master current label and quantity persist',s.p.url==before and s.p.get_by_label('Tên hiển thị',exact=True).input_value()==new_label and s.p.get_by_label('Số lượng mỗi đơn vị').input_value()=='6')
  for u in users:run(f'current {u[1]} {u[-1]}',lambda u=u:current(*u))
 run('R11 saved pack fixture and context',main)
 (D/'quote-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
