def verdict(k,ok,obs):record(k,'PASS' if ok else 'FAIL',obs)
def dump(k,v):(o/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2))
try:
 ref('Quy cách bán','Bộ 4 QA','qa_r8_pack4');lab('Đơn vị bán').fill('bộ');lab('Số lượng mỗi đơn vị').fill('4');lab('Đơn vị cơ sở').fill('chiếc');save_ref()
 ref('Định nghĩa thuộc tính','QA R8 Fixed Pack','qa_r8_fixed_pack',value_kind='Tham chiếu dữ liệu dùng chung');sel('Loại tham chiếu','Quy cách bán');save_ref()
 ref('Định nghĩa thuộc tính','QA R8 Finish','qa_r8_finish',value_kind='Danh sách lựa chọn');save_ref();option('Red','red','QA R8 Finish')
 ref('Định nghĩa thuộc tính','QA R8 Pack Option','qa_r8_packopt',value_kind='Danh sách lựa chọn');save_ref();option('Bộ 4 QA Dimension','qa_r8_4','QA R8 Pack Option')
 fixtures=[('qa-r8-fixed','QA R8 Fixed','qa-r8-fixed-red','Bộ 4 QA','fixed'),('qa-r8-dimension','QA R8 Dimension','qa-r8-dim-red','Bộ 4 QA Dimension','dimension')]
 for slug,title,sku,pack,kind in fixtures:
  p=staff;new(slug,title);editpath=p.url
  if kind=='fixed':
   sel('Định nghĩa thuộc tính','QA R8 Fixed Pack');sel('Giá trị','Bộ 4 QA');btn('Lưu thuộc tính')
  btn('Bắt đầu cấu hình phiên bản');group('QA R8 Finish','Hoàn thiện',['Red'])
  if kind=='dimension':group('QA R8 Pack Option','Quy cách bán',[pack])
  variant('Red' if kind=='fixed' else 'Red · '+pack,sku);edit_variant(0,120000,8,True,True);publish();p.wait_for_timeout(450)
  product=get('/catalog/products/'+slug);dump(kind+'-public',product)
  verdict(kind+'-fixture',product['variants'][0]['pack']==pack and product['variants'][0]['sku']==sku and product['variants'][0]['price_vnd']==120000,{'model':product['model'],'variant':product['variants'][0],'fixed_values':product['fixed_values']})
  for w in [390,1440]:
   key=str(w)+'-'+kind;q=b.new_page(viewport={'width':w,'height':844 if w==390 else 900});q.set_default_timeout(8000);p=q;go('/products/'+slug);p.get_by_role('radio',name='Red').wait_for(timeout=10000)
   btn('Tăng số lượng');t=body();verdict(key+'-PDP',('2 bộ × '+pack in t) and sku in t and p.get_by_role('spinbutton').input_value()=='2',t[:1350]);snap(key+'-pdp')
   reqs=[];p.on('request',lambda r:reqs.append({'url':r.url.split('/api/v1/')[-1],'method':r.method,'body':r.post_data_json}) if '/api/v1/' in r.url and r.method=='POST' else None)
   btn('Thêm vào giỏ');p.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=10000);go('/cart');p.wait_for_timeout(500);t=body();snap(key+'-cart')
   verdict(key+'-SF06-cart',pack in t and t.count(pack)==1 and '240.000' in t and '2 sản phẩm' in t and title in t and 'Red' in t,{'body':t,'pack_count':t.count(pack),'observed_purchase_request':reqs[-4:]})
   p.reload();p.wait_for_timeout(600);t=body();verdict(key+'-cart-refresh',pack in t and '240.000' in t and '2 sản phẩm' in t,t[-1000:])
   btn('Tiếp tục đặt hàng');p.wait_for_timeout(500);snap(key+'-checkout-start');record(key+'-checkout-start','PASS' if '240.000' in body() and '2 sản phẩm' in body() else 'FAIL',body()[:1000]);q.close()
except Exception as e:record('SF06-harness','BLOCKED',str(e)[:1600]);snap('SF06-blocker')
