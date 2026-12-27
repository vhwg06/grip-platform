import os,json,uuid,pathlib
from playwright.sync_api import sync_playwright
A=os.environ['QA_API_URL']; W=os.environ['QA_WEB_URL']; OUT=pathlib.Path.cwd(); evidence=[]
def run():
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']); ctx=b.new_context(viewport={'width':1440,'height':1000}); guest=b.new_context(); p=ctx.new_page(); p.set_default_timeout(5000)
  p.goto(W+'/#/admin/products');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for()
  api=ctx.request
  auth=api.post(A+'/admin/session',data=dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']));print('API login',auth.status,flush=True)
  def req(m,path,data=None):
   r=api.fetch(A+path,method=m,data=data) if data is not None else api.fetch(A+path,method=m)
   try:x=r.json()
   except:x=r.text()
   evidence.append(dict(method=m,path=path,status=r.status,payload=data,response=x));return r.status,x
  def ok(m,path,data=None):
   s,r=req(m,path,data);assert s<300,(s,r);return r
  def ref(kind,code,name,**kw):
   d=dict(id='',kind=kind,code='vqa-'+code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);d.update(kw);return ok('POST','/admin/references',d)
  def prod(id,dims):
   path='/admin/products/'+id;ok('POST','/admin/products',dict(id=id,name=id,slug=id,description='Variant QA',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]));ok('PUT',path+'/dimensions',dict(revision=0,dimensions=dims));return path
  def dim(d,values,role='other'):return dict(definition_id=d['id'],role=role,values=values)
  verdict=[]
  def note(n,status,detail):
   v=dict(id=n,status=status,detail=detail);verdict.append(v);print("CASE",json.dumps(v,ensure_ascii=False),flush=True)
  def task(n,f):
   try:f()
   except Exception as e:note(n,'BLOCKED',str(e)[:1500])
  def typed(path):return ok('GET',path+'/typed-variants')
  def pv(path):return ok('POST',path+'/combinations/preview',{})
  def change(path,v,**kw):return req('PUT',path+'/typed-variants/'+v['variant_id'],dict(revision=typed(path)['revision'],**kw))
  def manual(path,sel,sku,**kw):return req('POST',path+'/variants/create',dict(revision=typed(path)['revision'],selection=sel,sku=sku,label=None,**kw))
  def gen(path,sel):return req('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=[sel]))
  def create(path,sku,sel=None):
   if sel is None:sel=pv(path)['rows'][0]['selection']
   r=manual(path,sel,sku);assert r[0]<300,r
   return next(v for v in typed(path)['variants'] if v['variant_id']==r[1]['variant_id'])
  def err(r,c):return r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')==c
  def current(path):return next(x for x in ok('GET','/admin/products') if x['id']==path.split('/')[-1])
  def publish(path):
   model=current(path); data={k:model[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in model};data.update(status='published',preserve_variants=True,variants=[])
   return req('PUT',path,data)
  def gallery(path):return ok('PUT',path+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='VQA one',primary_image=True)]))
  def dims(path,ds):return req('PUT',path+'/dimensions',dict(revision=typed(path)['revision'],dimensions=ds))
  def fixed(path,df,value):return req('PUT',path+'/fixed-values/'+df['id'],dict(revision=current(path)['revision'],value=value))
  def nav(path):p.goto(W+'/#'+path);p.wait_for_timeout(900)
  def observe(path):
   nav(path);return p.locator('body').inner_text()
  def variant_g(n):return 'SC-GREEN-VARIANT-%03d'%n
  color=ref('definition','color','VQA Color',value_kind='text')
  length=ref('definition','length','VQA Length',value_kind='number',unit='mm',unit_family='length')
  pack=ref('pack','pack','VQA Pack',selling_unit='box',quantity=4,base_unit='piece')
  packdef=ref('definition','packdef','VQA Pack Definition',value_kind='master_reference',target_kind='pack')
  def one():
   path=prod('vqa-r11-001',[dim(color,['black','blue'],'finish'),dim(length,[{'amount':200,'unit':'mm'},{'amount':300,'unit':'mm'}],'size')])
   schema=ok('GET',path+'/dimensions');pre=pv(path)
   dd=[dim(length,[{'amount':300,'unit':'mm'},{'amount':200,'unit':'mm'}],'size'),dim(color,['blue','black'],'finish')]
   reorder=dims(path,dd);post=pv(path);dupe=dims(path,dd+[dd[0]])
   good=[d['definition_id'] for d in schema['dimensions']]==[color['id'],length['id']] and [x['label'] for x in schema['dimensions'][0]['values']]==['black','blue'] and [x['label'] for x in schema['dimensions'][1]['values']]==['200 mm','300 mm'] and reorder[0]<300 and sorted(x['canonical'] for x in pre['rows'])==sorted(x['canonical'] for x in post['rows']) and err(dupe,'VARIANT_DIMENSION_DUPLICATED')
   note(variant_g(1),'PASS' if good else 'FAIL',dict(initial_schema=schema,initial_preview=pre,reorder=reorder,after_preview=post,duplicate=dupe))
  # not in this targeted R11 history scope
  size=ref('definition','size','VQA Size',value_kind='enum')
  m=ref('option','size-m','M',parent_id=size['id']);l=ref('option','size-l','L',parent_id=size['id']);xl=ref('option','size-xl','XL',parent_id=size['id'])
  def two():
   path=prod('vqa-r11-002',[dim(color,['black handle'],'finish'),dim(size,[m['id'],l['id']],'size')])
   a=manual(path,{color['id']:'black handle'},'vqa-r11-002-missing')
   z=manual(path,{color['id']:'black handle',size['id']:m['id'],length['id']:{'amount':200,'unit':'mm'}},'vqa-r11-002-unexpected')
   n=len(typed(path)['variants'])
   note(variant_g(2),'PASS' if err(a,'MISSING_DIMENSION_VALUE') and err(z,'UNEXPECTED_DIMENSION_VALUE') and n==0 else 'FAIL',dict(missing=a,unexpected=z,persisted=n))
  # not in this targeted R11 history scope
  def three():
   path=prod('vqa-r11-003',[dim(size,[m['id'],l['id']],'size')])
   a=manual(path,{size['id']:xl['id']},'vqa-r11-003-outside')
   now=next(x for x in ok('GET','/admin/references') if x['id']==l['id']);off=ok('PUT','/admin/references/'+l['id'],dict(now,active=False))
   z=manual(path,{size['id']:l['id']},'vqa-r11-003-inactive');n=len(typed(path)['variants'])
   note(variant_g(3),'PASS' if err(a,'INVALID_DIMENSION_VALUE') and err(z,'ATTRIBUTE_OPTION_INACTIVE') and n==0 else 'FAIL',dict(outside=a,inactive=z,persisted=n))
   ok('PUT','/admin/references/'+l['id'],dict(off,active=True))
  # not in this targeted R11 history scope
  def four():
   path=prod('vqa-r11-004',[dim(color,['black','blue'],'finish')]);v=create(path,'vqa-r11-004-black',{color['id']:'black'});gallery(path)
   r=change(path,v,active=True,price_vnd=99000,stock=3,default_variant_id=v['variant_id']);assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   d0=dims(path,[]);replacement=ref('definition','color-replacement','VQA Color Replacement',value_kind='text')
   d1=dims(path,[dim(replacement,['black'],'finish')]);d2=dims(path,[dim(color,['black','blue','red'],'finish')]);after2=typed(path)['variants']
   d3=dims(path,[dim(color,['red','blue','black'],'finish')]);after3=typed(path)['variants'];pr=pv(path)
   d4=dims(path,[dim(color,['red','blue'],'finish')]);after4=typed(path)['variants'];schema=ok('GET',path+'/dimensions')
   good=err(d0,'VARIANT_DIMENSION_LOCKED') and err(d1,'VARIANT_DIMENSION_LOCKED') and d2[0]<300 and d3[0]<300 and err(d4,'VARIANT_DIMENSION_LOCKED') and all(x[0]['canonical']==v['canonical'] and x[0]['selection']==v['selection'] and x[0]['variant_id']==v['variant_id'] for x in [after2,after3,after4]) and [row['selection'][color['id']] for row in pr['rows']]==['red','blue','black']
   note(variant_g(4),'PASS' if good else 'FAIL',dict(remove_dimension=d0,replace=d1,add=d2,reorder=d3,preview=pr,remove_used=d4,variant_before=v,after=after4,schema=schema))
  # not in this targeted R11 history scope
  def five():
   path=prod('vqa-r11-005',[dim(color,['black handle'],'finish')]);v=create(path,'vqa-r11-005-first',{color['id']:'black handle'});r=manual(path,{color['id']:' Black  Handle '},'vqa-r11-005-second');after=typed(path)['variants']
   note(variant_g(5),'PASS' if err(r,'DUPLICATE_VARIANT_COMBINATION') and len(after)==1 and after[0]['canonical']==v['canonical'] else 'FAIL',dict(before=v,duplicate=r,after=after))
  # not in this targeted R11 history scope
  def six():
   path=prod('vqa-r11-006',[dim(length,[{'amount':200,'unit':'mm'},{'amount':300,'unit':'mm'}],'size'),dim(color,['black','blue'],'finish')])
   pre=pv(path);r=dims(path,[dim(color,['blue','black'],'finish'),dim(length,[{'amount':300,'unit':'mm'},{'amount':200,'unit':'mm'}],'size')]);post=pv(path)
   sel={length['id']:{'amount':200,'unit':'mm'},color['id']:'black'};v=create(path,'vqa-r11-006-first',sel);z=manual(path,{color['id']:'black',length['id']:{'amount':20,'unit':'cm'}},'vqa-r11-006-second')
   # Explicitly check ordinary client-provided canonical field is not authoritative:
   # accept only if derived persisted identity remains correct or request rejects unsupported field.
   x=manual(path,{length['id']:{'amount':200,'unit':'mm'},color['id']:'black'},'vqa-r11-006-third',canonical='client-supplied-separate-identity')
   vs=typed(path)['variants'];same=sorted(k['canonical'] for k in pre['rows'])==sorted(k['canonical'] for k in post['rows'])
   authoritative=(x[0]>=400 and len(vs)==1 and vs[0]['canonical']==v['canonical'])
   status='PASS' if r[0]<300 and same and err(z,'DUPLICATE_VARIANT_COMBINATION') and authoritative else 'FAIL'
   note(variant_g(6),status,dict(before=pre,display_reorder=r,after=post,first=v,equivalent=z,client_canonical=x,persisted=vs))
  # not in this targeted R11 history scope
  def seven():
   tech=ref('definition','handle-length','VQA HandleLength',value_kind='number',unit='mm',unit_family='length')
   path=prod('vqa-r11-007',[dim(length,[{'amount':300,'unit':'mm'}],'size')]);ok('PUT',path+'/technical-definitions',dict(revision=typed(path)['revision'],definition_ids=[tech['id']]))
   v=create(path,'vqa-r11-007');tp=path+'/typed-variants/'+v['variant_id']+'/technical'
   r=req('PUT',tp,dict(revision=typed(path)['revision'],values={tech['id']:{'amount':1200,'unit':'mm'}}));rd=ok('GET',tp);after=typed(path)['variants'][0]
   bad=req('PUT',tp,dict(revision=typed(path)['revision'],values={length['id']:{'amount':500,'unit':'mm'}}))
   good=r[0]<300 and any(x['definition_id']==tech['id'] and x['value'].get('millimetres_scaled')==1200000000 and x['value'].get('scale')==1000000 for x in rd['values']) and after['canonical']==v['canonical'] and after['selection']==v['selection'] and err(bad,'INVALID_VARIANT_TECHNICAL_VALUE')
   note(variant_g(7),'PASS' if good else 'FAIL',dict(before=v,write=r,read=rd,after=after,invalid_scope=bad))
  # not in this targeted R11 history scope
  def eight():
   a=prod('vqa-r11-008a',[dim(color,['black'])]);b=prod('vqa-r11-008b',[dim(color,['red'])])
   nav(a);p.get_by_role('button',name='Xem trước tổ hợp',exact=True).click();p.get_by_label('Tổ hợp mới').select_option(label='black');p.get_by_label('SKU',exact=True).fill(' ABC-001 ');p.get_by_role('button',name='Tạo một phiên bản',exact=True).click();p.wait_for_timeout(900)
   first=typed(a)['variants'];z=manual(b,{color['id']:'red'},'ABC-001');second=typed(b)['variants']
   note(variant_g(8),'PASS' if len(first)==1 and first[0]['sku']=='abc-001' and err(z,'SKU_ALREADY_EXISTS') and not second else 'FAIL',dict(created_by_ui=first,cross_product_duplicate=z,other=second))
  # not in this targeted R11 history scope
  def nine_more():
   path=prod('vqa-r11-009',[dim(color,['black'],'finish')]);v=create(path,'vqa-r11-009-black');gallery(path)
   z=change(path,v,active=True,price_vnd=0,stock=3);zero=typed(path)['variants'][0];txt0=observe(path);rd0=ok('GET',path+'/readiness')
   a=change(path,v,active=True,price_vnd=99000,stock=3);positive=typed(path)['variants'][0];p.reload();p.wait_for_timeout(1100);txt1=p.locator('body').inner_text();rd1=ok('GET',path+'/readiness')
   good=z[0]<300 and a[0]<300 and zero['active'] is True and zero['price_vnd']==0 and positive['active'] is True and positive['price_vnd']==99000 and 'NO_SALE_READY_VARIANT' in txt0 and 'NO_SALE_READY_VARIANT' not in txt1 and 'NO_SALE_READY_VARIANT' in json.dumps(rd0) and 'NO_SALE_READY_VARIANT' not in json.dumps(rd1)
   note(variant_g(9),'PASS' if good else 'FAIL',dict(zero=z,zero_variant=zero,zero_ui=txt0[-1100:],zero_readiness=rd0,positive=a,positive_variant=positive,positive_ui=txt1[-1100:],positive_readiness=rd1))
  # not in this targeted R11 history scope
  def ten():
   path=prod('vqa-r11-010',[dim(color,['black','red'],'finish')]);v=create(path,'vqa-r11-010-black',{color['id']:'black'});w=create(path,'vqa-r11-010-red',{color['id']:'red'});gallery(path)
   for i,va in enumerate([v,w]):
    r=change(path,va,active=True,price_vnd=99000,stock=3,**({'default_variant_id':va['variant_id']} if i==0 else {}));assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   before=current(path);a=change(path,v,active=False,price_vnd=99000,stock=3)
   replace=change(path,w,active=True,price_vnd=99000,stock=3,default_variant_id=w['variant_id']);off=change(path,v,active=False,price_vnd=99000,stock=3)
   vs=typed(path)['variants'];final=current(path)
   note(variant_g(10),'PASS' if before['default_variant_id']==v['variant_id'] and err(a,'DEFAULT_VARIANT_NOT_SALE_READY') and replace[0]<300 and off[0]<300 and final['default_variant_id']==w['variant_id'] and next(x for x in vs if x['variant_id']==v['variant_id'])['active'] is False else 'FAIL',dict(before_default=before['default_variant_id'],deny=a,replacement=replace,inactivate=off,after_default=final['default_variant_id'],variants=vs))
  # not in this targeted R11 history scope
  def eleven():
   a=prod('vqa-r11-011-fixed',[dim(color,['black'])]);assert fixed(a,packdef,pack['id'])[0]<300;v=create(a,'vqa-r11-011-fixed')
   b=prod('vqa-r11-011-dimension',[dim(packdef,[pack['id']],'pack')]);w=create(b,'vqa-r11-011-dimension')
   now=next(x for x in ok('GET','/admin/references') if x['id']==pack['id']);ren=ok('PUT','/admin/references/'+pack['id'],dict(now,name='VQA Pack Renamed'))
   after=typed(b)['variants'][0];preview=pv(b)
   mat=ref('material','mat','VQA material');wrong=manual(b,{packdef['id']:mat['id']},'vqa-r11-011-wrong')
   other=ref('pack','pack2','VQA Pack Two',selling_unit='box',quantity=5,base_unit='piece');d=prod('vqa-r11-011-off',[dim(packdef,[other['id']],'pack')])
   ok('PUT','/admin/references/'+other['id'],dict(other,active=False));inactive=manual(d,{packdef['id']:other['id']},'vqa-r11-011-inactive')
   good=v['pack']=='VQA Pack' and 'packdef' not in v['canonical'] and w['pack']=='VQA Pack' and w['canonical']==after['canonical']==preview['rows'][0]['canonical'] and wrong[0]>=400 and err(inactive,'MASTER_INACTIVE')
   note(variant_g(11),'PASS' if good else 'FAIL',dict(fixed_variant=v,dim_variant=w,rename=ren,after_rename=after,preview=preview,wrong_kind=wrong,inactive=inactive))
  # not in this targeted R11 history scope
  def twelve():
   a=prod('vqa-r11-012a',[dim(color,['black','red'])]);v=create(a,'vqa-r11-012-black',{color['id']:'black'});w=create(a,'vqa-r11-012-red',{color['id']:'red'})
   imgs=ok('PUT',a+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='VQA one',primary_image=True),dict(id=str(uuid.uuid4()),path='/assets/storefront/d17bb3947f042c85.webp',alt='VQA two',primary_image=False)]))['media']
   b=prod('vqa-r11-012b',[dim(color,['blue'])]);foreign=gallery(b)['media'][0]
   prefix=a+'/typed-variants/';x=prefix+v['variant_id']+'/gallery';y=prefix+w['variant_id']+'/gallery'
   def ass(path,images):return req('PUT',path,dict(revision=ok('GET',path)['revision'],images=images))
   def assignment(i,primary):return dict(media_id=imgs[i]['id'],primary_image=primary)
   first=ass(x,[assignment(0,True),assignment(1,False)]);second=ass(y,[assignment(1,True),assignment(0,False)])
   rd1=ok('GET',x);rd2=ok('GET',y);dual=ass(x,[assignment(0,True),assignment(1,True)]);cross=ass(y,[dict(media_id=foreign['id'],primary_image=True)])
   final1=ok('GET',x);final2=ok('GET',y);expected=[imgs[0]['id'],imgs[1]['id']];ids=lambda r:[i['media_id'] for i in r['images']]
   good=first[0]<300 and second[0]<300 and ids(rd1)==expected and ids(rd2)==expected[::-1] and all(sum(i['primary_image'] for i in r['images'])<=1 for r in [rd1,rd2,final1,final2]) and err(dual,'INVALID_VARIANT_MEDIA_ASSIGNMENT') and err(cross,'INVALID_VARIANT_MEDIA_ASSIGNMENT') and final1['images']==rd1['images'] and final2['images']==rd2['images']
   note(variant_g(12),'PASS' if good else 'FAIL',dict(first=first,second=second,reads=[rd1,rd2],dual=dual,cross=cross,final=[final1,final2]))
  # not in this targeted R11 history scope
  def thirteen():
   path=prod('vqa-r11-013',[dim(color,['black','red'],'finish')]);assert fixed(path,packdef,pack['id'])[0]<300
   v=create(path,'vqa-r11-013-black',{color['id']:'black'});w=create(path,'vqa-r11-013-red',{color['id']:'red'});gallery(path)
   for i,va in enumerate([v,w]):
    r=change(path,va,active=True,price_vnd=99000,stock=3,**({'default_variant_id':va['variant_id']} if i==0 else {}));assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   before=typed(path)['variants'];q=guest.new_page();q.goto(W+'/#/products/vqa-r11-013');q.wait_for_timeout(950)
   pubpath='/catalog/products/vqa-r11-013';beforepub=guest.request.get(A+pubpath).json()
   ui_before=q.locator('body').inner_text();print('PDP',ui_before[-2000:],flush=True)
   def resolve(sel):
    r=guest.request.post(A+pubpath+'/resolve',data={'dimensions':sel});return [r.status,r.json()]
   resolve_before=resolve(w['selection'])
   placed=[];history_before=None;history_after=None;history_error=None
   def cap(res):
    if res.request.method=='POST' and res.url.endswith('/orders') and res.status==201:
     o=res.json();placed.append({'id':o['id'],'code':o.get('code')})
   q.on('response',cap)
   def btn(name):q.get_by_role('button',name=name,exact=True).last.click();q.wait_for_timeout(350)
   try:
    red=q.get_by_label('red',exact=True)
    if red.count():red.check()
    else:q.get_by_role('button',name='red',exact=True).click()
    q.wait_for_timeout(500);btn('Thêm vào giỏ')
    q.goto(W+'/#/checkout');q.wait_for_timeout(500)
    q.get_by_label('Họ tên').fill('QA Variant History');q.get_by_label('Số điện thoại').fill('0901234567');q.get_by_label('Địa chỉ giao hàng').fill('Synthetic QA Street');q.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');q.wait_for_timeout(450);q.get_by_label('Hình thức nhận hàng').select_option(index=1);q.get_by_label('Lịch khả dụng').select_option(index=1)
    btn('Tiếp tục thanh toán');q.get_by_label('Thanh toán khi nhận hàng').check();q.locator('input[type=checkbox]').check();btn('Kiểm tra đơn hàng');btn('Xác nhận đặt hàng');q.get_by_text('Xem chi tiết đơn hàng',exact=True).wait_for();q.get_by_text('Xem chi tiết đơn hàng',exact=True).click();q.wait_for_timeout(650)
    if placed:
     hr=guest.request.get(A+'/orders/'+placed[-1]['id']);history_before=[hr.status,hr.json()]
   except Exception as ex:history_error=str(ex)[:1000];print('order fixture issue',history_error,flush=True)
   z=change(path,w,active=False,price_vnd=99000,stock=3);after=typed(path)['variants'];afterpub=guest.request.get(A+pubpath).json()
   resolve_after=resolve(w['selection'])
   if placed:
    hr=guest.request.get(A+'/orders/'+placed[-1]['id']);history_after=[hr.status,hr.json()]
   q.goto(W+'/#/products/vqa-r11-013');q.wait_for_timeout(700);ui_after=q.locator('body').inner_text()
   other=prod('vqa-r11-013-other',[dim(color,['blue'],'finish')]);dup=manual(other,{color['id']:'blue'},'VQA-R11-013-RED')
   h0=next(x for x in before if x['variant_id']==w['variant_id']);h1=next(x for x in after if x['variant_id']==w['variant_id'])
   preserved=all(h0[k]==h1[k] for k in ['sku','price_vnd','pack','selection','variant_id','canonical']);public_removed=w['variant_id'] not in [x['id'] for x in afterpub['variants']] and 'red' not in [x['label'] for d in afterpub['typed_dimensions'] for x in d['values']]
   good=z[0]<300 and h1['active'] is False and preserved and public_removed and err(dup,'SKU_ALREADY_EXISTS')
   resolution_good=resolve_before[1].get('variant',{}).get('id')==w['variant_id'] and resolve_after[1].get('variant') is None
   # Historical snapshot must identify tested SKU and be actually retained. Avoid storing buyer contacts in evidence.
   def snapshot(h):
    if not h or h[0]!=200:return None
    x=h[1];return x.get('snapshot') or x.get('order',{}).get('snapshot') or x.get('items')
   hbefore=snapshot(history_before);hafter=snapshot(history_after)
   history_good=bool(hbefore and hafter and hbefore==hafter and 'vqa-r11-013-red' in json.dumps(hbefore))
   note(variant_g(13),'PASS' if good and resolution_good and history_good else 'PARTIAL' if good and resolution_good else 'FAIL',dict(before=h0,after=h1,inactivation=z,public_before=beforepub,public_after=afterpub,duplicate_sku=dup,resolve_before=resolve_before,resolve_after=resolve_after,history_before=hbefore,history_after=hafter,history_error=history_error,history_proved=history_good))
  task(variant_g(13),thirteen)
  def master():
   mid='SC-GREEN-MASTER-008'
   mat=ref('material','master-mat','VQA Master Material');fin=ref('finish','master-fin','VQA Finish',swatch='/assets/storefront/21a9cbcb40e42432.webp')
   pk=ref('pack','master-pack','VQA Master Pack',selling_unit='box',quantity=4,base_unit='piece')
   df=ref('definition','master-mat-def','VQA Material Definition',value_kind='master_reference',target_kind='material')
   fixedp=prod('vqa-r11-master-fixed',[dim(color,['black'])]);assert fixed(fixedp,df,mat['id'])[0]<300
   varp=prod('vqa-r11-master-var',[dim(df,[mat['id']])]);v=create(varp,'vqa-master-mat')
   other=prod('vqa-r11-master-other',[dim(color,['red'])])
   now=next(x for x in ok('GET','/admin/references') if x['id']==mat['id']);off=req('PUT','/admin/references/'+mat['id'],dict(now,active=False))
   wrong=fixed(other,df,fin['id']);missing=fixed(other,df,str(uuid.uuid4()));inactive=fixed(other,df,mat['id'])
   variant_inactive=manual(varp,{df['id']:mat['id']},'vqa-master-new')
   historical_fixed=ok('GET',fixedp+'/fixed-values');historical_variant=typed(varp)['variants'][0]
   duplicate=req('POST','/admin/references',dict(mat,id='',code='vqa-duplicate-master',revision=0))
   curr=next(x for x in ok('GET','/admin/references') if x['id']==mat['id']);kind=req('PUT','/admin/references/'+mat['id'],dict(curr,kind='finish'))
   records=[x for x in ok('GET','/admin/references') if x['id'] in [mat['id'],fin['id'],pk['id']]]
   keys=set(k for x in records for k in x);nooper=not bool(keys & {'stock','inventory','stock_quantity','quantity_pricing','price_vnd','warehouse'})
   hist=mat['id'] in json.dumps(historical_fixed) and historical_variant['selection']==v['selection'] and historical_variant['canonical']==v['canonical']
   nav(fixedp);fixed_ui=p.locator('body').inner_text();nav(varp);var_ui=p.locator('body').inner_text()
   good=off[0]<300 and err(inactive,'MASTER_INACTIVE') and hist and err(wrong,'MASTER_KIND_MISMATCH') and err(missing,'MASTER_NOT_FOUND') and duplicate[0]>=400 and kind[0]>=400 and bool(fin['swatch']) and pk['selling_unit']=='box' and pk['quantity']==4 and pk['base_unit']=='piece' and nooper and 'VQA Master Material' in fixed_ui and 'VQA Master Material' in var_ui
   note(mid,'PASS' if good else 'FAIL',dict(off=off,wrong=wrong,missing=missing,inactive=inactive,variant_inactive=variant_inactive,fixed_read=historical_fixed,variant_before=v,variant_after=historical_variant,dup=duplicate,kind_change=kind,masters=records,no_operational_state=nooper,fixed_ui=fixed_ui[-1600:],variant_ui=var_ui[-1600:]))
  task('SC-GREEN-MASTER-008',master)
  def category_history():
   cat=ref('category','hist-category','R11 QA Historical Category')
   def draft(slug,category):
    path='/admin/products/'+slug;r=req('POST','/admin/products',dict(id=slug,name=slug,slug=slug,description='History category fixture',category=category,status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
    return path,r
   path,r=draft('r11-history-cat-active',cat['name']);assert r[0]<300,r
   assert dims(path,[dim(color,['red'],'finish')])[0]<300
   v=create(path,'r11-history-cat-active');gallery(path);assert change(path,v,active=True,price_vnd=99000,stock=3,default_variant_id=v['variant_id'])[0]<300;assert publish(path)[0]<300
   d,r=draft('r11-history-cat-draft',cat['name']);assert r[0]<300
   assert dims(d,[dim(color,['red'],'finish')])[0]<300;dv=create(d,'r11-history-cat-draft');gallery(d);assert change(d,dv,active=True,price_vnd=99000,stock=3,default_variant_id=dv['variant_id'])[0]<300
   curr=next(x for x in ok('GET','/admin/references') if x['id']==cat['id']);off=ok('PUT','/admin/references/'+cat['id'],dict(curr,active=False))
   new,missing=draft('r11-history-cat-missing','Missing R11 QA Category');new2,inactive=draft('r11-history-cat-inactive',cat['name'])
   z=publish(d);after=current(d)
   detail=guest.request.get(A+'/catalog/products/r11-history-cat-active');listing=guest.request.get(A+'/catalog/products?limit=100');pd=detail.json() if detail.status==200 else None
   good=err(missing,'CATEGORY_NOT_FOUND') and err(inactive,'CATEGORY_INACTIVE') and z[0]>=400 and after['status']=='draft' and detail.status==200 and any(x['id']=='r11-history-cat-active' for x in listing.json()['items'])
   note('SC-GREEN-MASTER-002','PASS' if good else 'FAIL',dict(deactivate=off,missing=missing,inactive=inactive,draft_publish=z,draft_status=after['status'],public_detail=pd,public_model_ids=[x['id'] for x in listing.json()['items']]))
  task('SC-GREEN-MASTER-002',category_history)
  def enum_history():
   df=ref('definition','r11-hist-enum','R11 History Finish',value_kind='enum');opt=ref('option','r11-hist-oak','Oak',parent_id=df['id']);newopt=ref('option','r11-hist-ash','Ash',parent_id=df['id'])
   p1=prod('r11-enum-fixed',[dim(color,['red'])]);assert fixed(p1,df,opt['id'])[0]<300
   path=prod('r11-enum-variant',[dim(df,[opt['id'],newopt['id']],'finish')]);v=create(path,'r11-enum-variant',{df['id']:opt['id']})
   now=next(x for x in ok('GET','/admin/references') if x['id']==opt['id']);rename=ok('PUT','/admin/references/'+opt['id'],dict(now,name='Oak Renamed',position=2))
   after_rename=typed(path)['variants'][0];off=ok('PUT','/admin/references/'+opt['id'],dict(rename,active=False))
   other=prod('r11-enum-fresh',[dim(color,['black'])]);bad=fixed(other,df,opt['id']);missing=fixed(other,df,str(uuid.uuid4()));badvar=manual(path,{df['id']:opt['id']},'r11-enum-inactive-new')
   delete=req('DELETE','/admin/references/'+opt['id']);fixedread=ok('GET',p1+'/fixed-values');vread=typed(path)['variants'][0]
   ref_stable=after_rename['canonical']==v['canonical']==vread['canonical'] and after_rename['selection']==v['selection']==vread['selection']
   expected=err(bad,'ATTRIBUTE_OPTION_INACTIVE') and err(missing,'ATTRIBUTE_OPTION_NOT_FOUND') and err(badvar,'ATTRIBUTE_OPTION_INACTIVE') and err(delete,'ATTRIBUTE_OPTION_IN_USE') and ref_stable and any(x['definition_id']==df['id'] and x['value']==opt['id'] and x['reference_name']=='Oak Renamed' for x in fixedread)
   note('SC-GREEN-MASTER-006','PASS' if expected else 'FAIL',dict(rename=rename,deactivate=off,fixed_inactive=bad,missing=missing,new_variant_inactive=badvar,delete=delete,existing_fixed=fixedread,variant_before=v,variant_renamed=after_rename,variant_after_inactive=vread))
  task('SC-GREEN-MASTER-006',enum_history)
  (OUT/'history-r11-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'history-r11-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
