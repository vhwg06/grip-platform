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
 fresh();pu=publish_confirm('grip-handle-a');dump('public-detail',pu)
 red=next(v for v in pu['variants'] if v['sku']=='qa-red200');blue=next(v for v in pu['variants'] if v['sku']=='qa-blue300');dims=red['typed_selection'];cd=pu['typed_dimensions'][0]['definition_id'];sd=pu['typed_dimensions'][1]['definition_id']
 p=guest;go('/products/grip-handle-a');p.get_by_role('radio',name='Red').wait_for();snap('bdd-default-public');mainimg=p.locator('img:visible').evaluate_all("es=>es.filter(e=>e.width>300).map(e=>e.getAttribute('src'))")
 result('SC-GREEN-PUBLIC-003',pu['model']['default_variant_id']==red['id'] and red['price_vnd']==180000 and blue['price_vnd']==100000 and im2 in mainimg and 'qa-red200' in body() and p.get_by_role('radio',name='Red').is_checked() and p.get_by_role('radio',name='200 mm').is_checked(),{'body':body()[:550],'media':mainimg})
 result('SC-GREEN-PUBLIC-007',blue['image']==pu['model']['image']==im1 and red['image']==im2 and im1!=im2 and len(pu['gallery'])==2,{'blue':blue['image'],'red':red['image'],'model':pu['model']['image']})
 resolve=lambda d:guest.request.post(api+'/catalog/products/grip-handle-a/resolve',data={'dimensions':d}).json()
 eq=resolve({**dims,sd:{'amount':20,'unit':'cm'}});result('SC-GREEN-PUBLIC-005',(eq.get('variant') or {}).get('id')==red['id'],eq)
 par=resolve({cd:dims[cd]});ps=resolve({sd:{'amount':200,'unit':'mm'}})
 result('SC-GREEN-PUBLIC-006',[d['code'] for d in par['typed_compatible']]==['qa_color','qa_size'] and [v['label'] for v in par['typed_compatible'][1]['values']]==['200 mm'] and [v['label'] for v in ps['typed_compatible'][0]['values']]==['Red'] and [v['label'] for v in par['typed_compatible'][0]['values']]==['Blue','Red'],{'selected_red':par,'selected_200':ps})
 # Old SF02/SF03 spot checks with same SKU actual inventory
 for w in [390,1440]:
  p=staff;p.goto(editurl);fresh();edit_variant(2,180000,8,True,True)
  q=b.new_page(viewport={'width':w,'height':844 if w==390 else 900});q.set_default_timeout(7000);p=q;go('/products/grip-handle-a');p.get_by_role('radio',name='Red').wait_for();btn('Tăng số lượng')
  p=staff;p.goto(editurl);fresh();edit_variant(2,180000,0,True,True)
  p=q;btn('Thêm vào giỏ');p.wait_for_timeout(500);t=body();result(str(w)+'-SF03-OOS','Tạm hết hàng' in t and p.get_by_role('spinbutton').input_value()=='2' and not p.get_by_role('button',name='Thêm vào giỏ',exact=True).count(),t[-900:]);snap(str(w)+'-stale-oos')
  fresh();p.get_by_role('spinbutton').wait_for();result(str(w)+'-SF02-stepper',p.get_by_role('spinbutton').is_disabled() and p.get_by_role('button',name='Tăng số lượng').is_disabled(),body()[-650:]);snap(str(w)+'-fresh-oos')
  p=staff;p.goto(editurl);fresh();edit_variant(2,180000,8,True,True);q.close()
 p=staff;ref('Danh mục','QA Handles','qa_handles');save_ref();ref('Định nghĩa thuộc tính','QA Letter Size','qa_letter',value_kind='Danh sách lựa chọn');save_ref();option('M','m','QA Letter Size');option('L','l','QA Letter Size')
 new('qa-red-m','QA Red M','QA Handles');edit2=p.url;editor2=edit2.split('/')[-1];btn('Bắt đầu cấu hình phiên bản');group('QA Color','Hoàn thiện',['Red','Green']);group('QA Letter Size','Kích thước',['M','L']);variant('Red · M','qa-rm');variant('Green · M','qa-gm');variant('Red · L','qa-rl');edit_variant(2,120000,8,True,True);edit_variant(0,90000,8,False);d=publish_confirm('qa-red-m');dump('red-m-public',d)
 dp=get('/admin/products/'+editor2+'/storefront-preview');km=d['variants'][0]['typed_selection'];c2=dp['typed_dimensions'][0]['definition_id'];s2=dp['typed_dimensions'][1]['definition_id'];gval=next(x['value'] for x in dp['typed_dimensions'][0]['values'] if x['label']=='Green');lval=next(x['value'] for x in dp['typed_dimensions'][1]['values'] if x['label']=='L')
 attempts={'exact':km,'missing':{},'partial':{c2:km[c2]},'unexpected':{**km,'unexpected':'qa'},'inactive':{**km,c2:gval},'not_sale_ready':{**km,s2:lval}};rd={k:guest.request.post(api+'/catalog/products/qa-red-m/resolve',data={'dimensions':v}).json() for k,v in attempts.items()}
 result('SC-GREEN-PUBLIC-004',rd['exact']['variant']['sku']=='qa-rm' and all(rd[k].get('variant') is None for k in attempts if k!='exact'),rd)
 filt=gget('/catalog/products?'+urlencode({'category':'QA Handles','limit':1,'page':1})).json();result('SC-GREEN-PUBLIC-008',len(filt['items'])==1 and filt['items'][0]['category']=='QA Handles' and pu['model']['category']!='QA Handles',filt)
 btn('Ngừng kinh doanh');btn('Xác nhận');new('qa-bdd-draft','QA draft model');draftid=p.url.split('/')[-1];statuses={k:gget('/catalog/products/'+k).status for k in ['grip-handle-a','qa-red-m','qa-bdd-draft']};ls=gget('/catalog/products?limit=100').json();ids=[x['id'] for x in ls['items']];ready={x['id']:gget('/catalog/products/'+x['slug']).json()['variants'] for x in ls['items']}
 result('SC-GREEN-PUBLIC-001',statuses=={'grip-handle-a':200,'qa-red-m':404,'qa-bdd-draft':404} and pu['model']['id'] in ids and not set(ids)&{d['model']['id'],draftid} and len(ids)==len(set(ids)) and all(len(v)>0 for v in ready.values()) and all(v['id'] not in ids for vs in ready.values() for v in vs),{'statuses':statuses,'ids':ids,'variants':{k:[v['sku'] for v in vs] for k,vs in ready.items()}})
 result('SC-GREEN-PUBLIC-002',statuses=={'grip-handle-a':200,'qa-red-m':404,'qa-bdd-draft':404} and pu['model']['slug']=='grip-handle-a' and pu['model']['description']=='Sản phẩm tổng hợp QA' and pu['model']['category']=='Ghế băng' and len(pu['gallery'])==2 and [x['code'] for x in pu['typed_dimensions']]==['qa_color','qa_size'] and [x['label'] for x in pu['typed_dimensions'][0]['values']]==['Blue','Red'] and [x['label'] for x in pu['typed_dimensions'][1]['values']]==['200 mm','300 mm'] and len(pu['variants'])==2 and red['technical'][0]['value']['millimetres_scaled']==260000000 and not any(k in json.dumps(pu) for k in ['inventory','warehouse','warranty_claim','stock_quantity','order_state']),{'statuses':statuses,'public_projection':'public-detail.json'})
except Exception as ex:
 record('BDD-harness-interrupted','BLOCKED',str(ex)[:1800]);snap('bdd-harness')

