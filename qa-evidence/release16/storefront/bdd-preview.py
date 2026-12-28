# Executed inside independent QA browser helper, no application code imported.
from urllib.parse import urlencode
def result(k,ok,d):record(k,'PASS' if ok else 'FAIL',d)
def dump(k,obj):(o/(k+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def fresh():p.reload();p.wait_for_timeout(600)
def publish_confirm(slug):
 publish();p.wait_for_timeout(600)
 return get('/catalog/products/'+slug)
def choose_image():
 p.locator('#product-variants').get_by_role('button',name='Đặt ảnh chính').click()
 p.locator('#product-variants').get_by_role('button',name='Lưu thư viện ảnh').click();pause()
try:
 ref('Định nghĩa thuộc tính','QA Color','qa_color',value_kind='Danh sách lựa chọn');save_ref()
 ref('Định nghĩa thuộc tính','QA Size','qa_size',value_kind='Độ dài');sel('Đơn vị chuẩn','mm');lab('Vị trí').fill('2');save_ref()
 for n in ['Blue','Green','Red']:option(n,n.lower(),'QA Color')
 ref('Định nghĩa thuộc tính','QA Technical','qa_technical',value_kind='Độ dài');sel('Đơn vị chuẩn','mm');save_ref()
 ref('Định nghĩa thuộc tính','QA Fixed','qa_fixed',value_kind='Văn bản');save_ref()
 new('grip-handle-a','GRIP Handle QA');editurl=p.url;editorid=editurl.split('/')[-1];btn('Bắt đầu cấu hình phiên bản');group('QA Color','Hoàn thiện',['Red','Blue','Green'])
 btn('Thêm nhóm');sel('Định nghĩa nhóm','QA Size');sel('Vai trò','Kích thước');lab('Giá trị độ dài (phân cách dấu phẩy)').fill('200,300');sel('Đơn vị','mm');btn('Lưu nhóm')
 variant('Blue · 300 mm','qa-blue300');variant('Red · 200 mm','qa-red200');variant('Green · 200 mm','qa-green200')
 edit_variant(0,100000,8,True);edit_variant(2,180000,8,True,True)
 lab('QA Technical').check();btn('Lưu thuộc tính kỹ thuật');sel('Định nghĩa thuộc tính','QA Fixed');lab('Giá trị').fill('QA fixed label');btn('Lưu thuộc tính')
 btn('Thêm ảnh');btn('Thêm ảnh');lab('Đường dẫn ảnh 1').fill(im1);lab('Chú thích').first.fill('QA model');lab('Đường dẫn ảnh 2').fill(im2);lab('Chú thích').last.fill('QA red variant');btn('Lưu thư viện ảnh');fresh()
 p.get_by_role('button',name='Thuộc tính kỹ thuật & ảnh').last.click();pause();lab('Độ dài QA Technical').fill('25');sel('Đơn vị','cm');p.get_by_role('button',name='Lưu thuộc tính kỹ thuật').last.click();pause();fresh()
 p.get_by_role('button',name='Thuộc tính kỹ thuật & ảnh').last.click();pause();lab('QA red variant').check();pause();choose_image()
 pvpath='/admin/products/'+editorid+'/storefront-preview';btn('Xem trước');pv=get(pvpath);dump('draft-preview',pv);snap('bdd-preview')
 guest=b.new_page(viewport={'width':1440,'height':900});guest.set_default_timeout(8000);gget=lambda path:guest.request.get(api+path)
 ids=[x['id'] for x in gget('/catalog/products?limit=100').json()['items']]
 result('SC-GREEN-PREVIEW-001',pv['model']['status']=='draft' and pv['model']['id'] not in ids and gget('/catalog/products/grip-handle-a').status==404,{'draft':pv['model'],'public_ids':ids})
 result('SC-GREEN-PREVIEW-002',pv['model']['name']=='GRIP Handle QA' and pv['fixed_values'][0]['value']=='QA fixed label' and [x['code'] for x in pv['typed_dimensions']]==['qa_color','qa_size'] and [x['label'] for x in pv['typed_dimensions'][0]['values']]==['Blue','Green','Red'] and [x['label'] for x in pv['typed_dimensions'][1]['values']]==['200 mm','300 mm'] and [x['alt'] for x in pv['gallery']]==['QA model','QA red variant'] and not any(k in json.dumps(pv) for k in ['inventory','warehouse','warranty_claim','stock_quantity','order_state']),'draft-preview.json')
 dv=pv['default_variant'];result('SC-GREEN-PREVIEW-003',dv['sku']=='qa-red200' and dv['price_vnd']==180000 and dv['image']==im2 and dv['finish']=='Red' and dv['size']=='200 mm' and min(v['price_vnd'] for v in pv['variants'])==100000,dv)
 lab('Độ dài QA Technical').fill('26');sel('Đơn vị','cm');p.get_by_role('button',name='Lưu thuộc tính kỹ thuật').last.click();pause();aft=get(pvpath)['default_variant'];result('SC-GREEN-PREVIEW-004',dv['id']==aft['id'] and dv['typed_selection']==aft['typed_selection'] and aft['technical'][0]['value']['millimetres_scaled']==260000000,{'before':dv,'after':aft})
except Exception as ex:
 record('BDD-harness-interrupted','BLOCKED',str(ex)[:1800]);snap('bdd-harness')


