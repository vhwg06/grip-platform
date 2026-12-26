def verdict(k,ok,obs):record(k,'PASS' if ok else 'FAIL',obs)
def dump(k,v):(o/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2))
def fresh():p.reload();p.wait_for_timeout(500)
def draft(slug,title):
 go('/admin/products/new');lab('Tên sản phẩm').fill(title);sel('Danh mục','Ghế băng');lab('Đường dẫn').fill(slug);lab('Mô tả').fill('Sản phẩm tổng hợp QA');lab('Đường dẫn ảnh nội bộ').fill(im1);btn('Tạo bản nháp')
def public_page(w,slug):
 c=b.new_context(viewport={'width':w,'height':844 if w==390 else 900});pg=c.new_page();pg.set_default_timeout(10000);pg.goto(base+'/#/products/'+slug);pg.get_by_role('radio',name='Red').wait_for(timeout=12000);return c,pg
def get_public(g,slug):return g.request.get(api+'/catalog/products/'+slug).json()
def save_master(label,qty):
 global p
 p=staff;p.goto(master_url);p.wait_for_timeout(450);lab('Tên hiển thị').fill(label);lab('Số lượng mỗi đơn vị').fill(str(qty));btn('Lưu thay đổi');p.wait_for_timeout(350)
def variant_current(g,slug,expected,qty,initialid):
 d=get_public(g,slug);v=d['variants'][0];dim=v['typed_selection'];rr=g.request.post(api+'/catalog/products/'+slug+'/resolve',data={'dimensions':dim});r=rr.json();return d,v,r,rr.status
try:
 ref('Quy cách bán','QA Bộ 4','qa_r10_master');lab('Đơn vị bán').fill('bộ');lab('Số lượng mỗi đơn vị').fill('4');lab('Đơn vị cơ sở').fill('chiếc');save_ref();master_url=p.url;print('master route',master_url,flush=True)
 for n,k in [('QA Fixed Pack R10','qa_r10_fixed_pack'),('QA Dimension Pack R10','qa_r10_dimension_pack')]:
  ref('Định nghĩa thuộc tính',n,k,value_kind='Tham chiếu dữ liệu dùng chung');sel('Loại tham chiếu','Quy cách bán');save_ref()
 ref('Định nghĩa thuộc tính','QA Finish R10','qa_r10_finish',value_kind='Danh sách lựa chọn');save_ref();option('Red','red','QA Finish R10')
 products=[('qa-r10-fixed','QA R10 Fixed','qa-r10-fixed-red','fixed'),('qa-r10-dimension','QA R10 Dimension','qa-r10-dim-red','dimension')]
 for slug,title,sku,kind in products:
  p=staff;draft(slug,title)
  if kind=='fixed':sel('Định nghĩa thuộc tính','QA Fixed Pack R10');sel('Giá trị','QA Bộ 4');btn('Lưu thuộc tính')
  btn('Bắt đầu cấu hình phiên bản');group('QA Finish R10','Hoàn thiện',['Red'])
  if kind=='dimension':group('QA Dimension Pack R10','Quy cách bán',['QA Bộ 4'])
  variant('Red' if kind=='fixed' else 'Red · QA Bộ 4',sku);edit_variant(0,120000,8,True,True);publish();p.wait_for_timeout(500)
  dp=get('/catalog/products/'+slug);print('initial',kind,dp['variants'][0],dp['typed_dimensions'],flush=True);dump(kind+'-initial',dp)
 # inspect actual initial projections; stable reference IDs check
 guest=b.new_page();g=guest;initial={kind:get_public(g,slug) for slug,title,sku,kind in products};dump('pack-initial-projections',initial)
 # open stale configured PDPs *before* mutation on both widths for both types
 stale={}
 for slug,title,sku,kind in products:
  for w in (390,1440):
   c,q=public_page(w,slug);q.get_by_role('button',name='Tăng số lượng').click();q.wait_for_timeout(250);stale[(kind,w)]=(c,q)
 # stage label-only; stage qty-only; stage combined
 stages=[('label','QA Hộp 4','4'),('quantity','QA Hộp 4','6'),('combined','QA Bộ 8 mới','8')]
 for stage,label,amount in stages:
  save_master(label,int(amount))
  for slug,title,sku,kind in products:
   d,v,r,code=variant_current(g,slug,label,int(amount),initial[kind]['variants'][0]['id']);dump(f'{stage}-{kind}-projection',{'detail':d,'resolve':r,'http':code});print('STAGE',stage,kind,'variant',v,'resolved',r.get('variant'),flush=True)
   # derive pack details from actual initial and current response (validate known fields below separately if schema differs)
   rv=r.get('variant') or {};basev=initial[kind]['variants'][0]
   verdict(f'{stage}-{kind}-identity-label',v.get('id')==basev['id'] and v.get('sku')==sku and v.get('price_vnd')==120000 and v.get('pack')==label and code==200 and rv.get('id')==basev['id'] and rv.get('pack')==label,{'detail_variant':v,'resolved_variant':rv,'dimensions':d.get('typed_dimensions'),'fixed':d.get('fixed_values')})
   # Real fresh anonymous PDP and Cart checkout current; both widths final and stage label on mobile, quantity on desktop.
   for w in ([390,1440] if stage=='combined' else [390] if stage=='label' else [1440]):
    c,q=public_page(w,slug);p=q;q.get_by_role('button',name='Tăng số lượng').click();q.wait_for_timeout(400);t=body();k=f'{stage}-{kind}-{w}';snap(k+'-pdp');verdict(k+'-PDP',sku in t and ('2 bộ × '+label) in t and q.get_by_role('spinbutton').input_value()=='2',t)
    net=[];q.on('request',lambda x:net.append({'path':x.url.split('/api/v1/')[-1],'method':x.method,'body':x.post_data_json}) if '/api/v1/' in x.url and x.method=='POST' and ('quote' in x.url or 'eligibility' in x.url) else None)
    btn('Thêm vào giỏ');q.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=12000);go('/cart');q.get_by_text('2 bộ × '+label,exact=True).first.wait_for(timeout=12000);q.wait_for_timeout(350);t=body();snap(k+'-cart');line=t.split('\nSản phẩm\n',1)[-1];verdict(k+'-cart',line.count('2 bộ × '+label)==1 and '240.000' in t and '2 bộ' in t,{'body':t,'requests':net[-8:]})
    btn('Tiếp tục đặt hàng');q.get_by_role('heading',name='Thông tin người mua & giao hàng').wait_for(timeout=10000);t=body();snap(k+'-checkout');verdict(k+'-checkout','2 bộ × '+label in t and '240.000' in t,t);c.close()
 # stale pages originally opened before all master mutations; Add should explicitly revalidate or recover without SKU/qty loss, no dup cart.
 for slug,title,sku,kind in products:
  for w in (390,1440):
   c,q=stale[(kind,w)];p=q;k=f'stale-{kind}-{w}';t=body();snap(k+'-before');q.get_by_role('button',name='Thêm vào giỏ',exact=True).click();q.wait_for_timeout(1000);after=body();snap(k+'-after');print('stale outcome',k,after[-1000:],flush=True)
   # If click yields notice success and line current then good. If explicit refresh required, use actual refresh button or reload and preserve selected SKU/qty as observed.
   if 'Đã thêm vào giỏ hàng' not in after:
    record(k+'-initial-result','OBSERVED',{'before':t,'after':after,'qty':q.get_by_role('spinbutton').input_value()})
    retry=q.get_by_role('button',name=re.compile('Kiểm tra lại|Thử lại|Cập nhật lựa chọn'))
    if retry.count() and retry.first.is_visible():retry.first.click();q.wait_for_timeout(700)
    else:q.reload();q.get_by_role('radio',name='Red').wait_for(timeout=12000)
    if q.get_by_role('spinbutton').input_value()!='2':q.get_by_role('button',name='Tăng số lượng').click()
    if q.get_by_role('button',name='Thêm vào giỏ',exact=True).is_enabled():btn('Thêm vào giỏ');q.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=10000)
   go('/cart');q.wait_for_timeout(750);t=body();snap(k+'-cart');verdict(k+'-settled','2 bộ × QA Bộ 8 mới' in t and '240.000' in t and '2 bộ trong giỏ hàng' in t,{'before':after,'cart':t});c.close()
except Exception as ex:record('PACK-DRIFT-harness','BLOCKED',str(ex)[:1800]);snap('pack-drift-harness')
