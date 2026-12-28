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
   path=prod('vqa-r16-001',[dim(color,['black','blue'],'finish'),dim(length,[{'amount':200,'unit':'mm'},{'amount':300,'unit':'mm'}],'size')])
   schema=ok('GET',path+'/dimensions');pre=pv(path)
   dd=[dim(length,[{'amount':300,'unit':'mm'},{'amount':200,'unit':'mm'}],'size'),dim(color,['blue','black'],'finish')]
   reorder=dims(path,dd);post=pv(path);dupe=dims(path,dd+[dd[0]])
   good=[d['definition_id'] for d in schema['dimensions']]==[color['id'],length['id']] and [x['label'] for x in schema['dimensions'][0]['values']]==['black','blue'] and [x['label'] for x in schema['dimensions'][1]['values']]==['200 mm','300 mm'] and reorder[0]<300 and sorted(x['canonical'] for x in pre['rows'])==sorted(x['canonical'] for x in post['rows']) and err(dupe,'VARIANT_DIMENSION_DUPLICATED')
   note(variant_g(1),'PASS' if good else 'FAIL',dict(initial_schema=schema,initial_preview=pre,reorder=reorder,after_preview=post,duplicate=dupe))
  task(variant_g(1),one)
  size=ref('definition','size','VQA Size',value_kind='enum')
  m=ref('option','size-m','M',parent_id=size['id']);l=ref('option','size-l','L',parent_id=size['id']);xl=ref('option','size-xl','XL',parent_id=size['id'])
  def two():
   path=prod('vqa-r16-002',[dim(color,['black handle'],'finish'),dim(size,[m['id'],l['id']],'size')])
   a=manual(path,{color['id']:'black handle'},'vqa-r16-002-missing')
   z=manual(path,{color['id']:'black handle',size['id']:m['id'],length['id']:{'amount':200,'unit':'mm'}},'vqa-r16-002-unexpected')
   n=len(typed(path)['variants'])
   note(variant_g(2),'PASS' if err(a,'MISSING_DIMENSION_VALUE') and err(z,'UNEXPECTED_DIMENSION_VALUE') and n==0 else 'FAIL',dict(missing=a,unexpected=z,persisted=n))
  task(variant_g(2),two)
  def three():
   path=prod('vqa-r16-003',[dim(size,[m['id'],l['id']],'size')])
   a=manual(path,{size['id']:xl['id']},'vqa-r16-003-outside')
   now=next(x for x in ok('GET','/admin/references') if x['id']==l['id']);off=ok('PUT','/admin/references/'+l['id'],dict(now,active=False))
   z=manual(path,{size['id']:l['id']},'vqa-r16-003-inactive');n=len(typed(path)['variants'])
   note(variant_g(3),'PASS' if err(a,'INVALID_DIMENSION_VALUE') and err(z,'ATTRIBUTE_OPTION_INACTIVE') and n==0 else 'FAIL',dict(outside=a,inactive=z,persisted=n))
   ok('PUT','/admin/references/'+l['id'],dict(off,active=True))
  task(variant_g(3),three)
  def four():
   path=prod('vqa-r16-004',[dim(color,['black','blue'],'finish')]);v=create(path,'vqa-r16-004-black',{color['id']:'black'});gallery(path)
   r=change(path,v,active=True,price_vnd=99000,stock=3,default_variant_id=v['variant_id']);assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   d0=dims(path,[]);replacement=ref('definition','color-replacement','VQA Color Replacement',value_kind='text')
   d1=dims(path,[dim(replacement,['black'],'finish')]);d2=dims(path,[dim(color,['black','blue','red'],'finish')]);after2=typed(path)['variants']
   d3=dims(path,[dim(color,['red','blue','black'],'finish')]);after3=typed(path)['variants'];pr=pv(path)
   d4=dims(path,[dim(color,['red','blue'],'finish')]);after4=typed(path)['variants'];schema=ok('GET',path+'/dimensions')
   good=err(d0,'VARIANT_DIMENSION_LOCKED') and err(d1,'VARIANT_DIMENSION_LOCKED') and d2[0]<300 and d3[0]<300 and err(d4,'VARIANT_DIMENSION_LOCKED') and all(x[0]['canonical']==v['canonical'] and x[0]['selection']==v['selection'] and x[0]['variant_id']==v['variant_id'] for x in [after2,after3,after4]) and [row['selection'][color['id']] for row in pr['rows']]==['red','blue','black']
   note(variant_g(4),'PASS' if good else 'FAIL',dict(remove_dimension=d0,replace=d1,add=d2,reorder=d3,preview=pr,remove_used=d4,variant_before=v,after=after4,schema=schema))
  task(variant_g(4),four)
  def five():
   path=prod('vqa-r16-005',[dim(color,['black handle'],'finish')]);v=create(path,'vqa-r16-005-first',{color['id']:'black handle'});r=manual(path,{color['id']:' Black  Handle '},'vqa-r16-005-second');after=typed(path)['variants']
   note(variant_g(5),'PASS' if err(r,'DUPLICATE_VARIANT_COMBINATION') and len(after)==1 and after[0]['canonical']==v['canonical'] else 'FAIL',dict(before=v,duplicate=r,after=after))
  task(variant_g(5),five)
  def six():
   path=prod('vqa-r16-006',[dim(length,[{'amount':200,'unit':'mm'},{'amount':300,'unit':'mm'}],'size'),dim(color,['black','blue'],'finish')])
   pre=pv(path);r=dims(path,[dim(color,['blue','black'],'finish'),dim(length,[{'amount':300,'unit':'mm'},{'amount':200,'unit':'mm'}],'size')]);post=pv(path)
   sel={length['id']:{'amount':200,'unit':'mm'},color['id']:'black'};v=create(path,'vqa-r16-006-first',sel);z=manual(path,{color['id']:'black',length['id']:{'amount':20,'unit':'cm'}},'vqa-r16-006-second')
   # Explicitly check ordinary client-provided canonical field is not authoritative:
   # accept only if derived persisted identity remains correct or request rejects unsupported field.
   x=manual(path,{length['id']:{'amount':200,'unit':'mm'},color['id']:'black'},'vqa-r16-006-third',canonical='client-supplied-separate-identity')
   vs=typed(path)['variants'];same=sorted(k['canonical'] for k in pre['rows'])==sorted(k['canonical'] for k in post['rows'])
   authoritative=(x[0]>=400 and len(vs)==1 and vs[0]['canonical']==v['canonical'])
   status='PASS' if r[0]<300 and same and err(z,'DUPLICATE_VARIANT_COMBINATION') and authoritative else 'FAIL'
   note(variant_g(6),status,dict(before=pre,display_reorder=r,after=post,first=v,equivalent=z,client_canonical=x,persisted=vs))
  task(variant_g(6),six)
  def seven():
   tech=ref('definition','handle-length','VQA HandleLength',value_kind='number',unit='mm',unit_family='length')
   path=prod('vqa-r16-007',[dim(length,[{'amount':300,'unit':'mm'}],'size')]);ok('PUT',path+'/technical-definitions',dict(revision=typed(path)['revision'],definition_ids=[tech['id']]))
   v=create(path,'vqa-r16-007');tp=path+'/typed-variants/'+v['variant_id']+'/technical'
   r=req('PUT',tp,dict(revision=typed(path)['revision'],values={tech['id']:{'amount':1200,'unit':'mm'}}));rd=ok('GET',tp);after=typed(path)['variants'][0]
   bad=req('PUT',tp,dict(revision=typed(path)['revision'],values={length['id']:{'amount':500,'unit':'mm'}}))
   good=r[0]<300 and any(x['definition_id']==tech['id'] and x['value'].get('millimetres_scaled')==1200000000 and x['value'].get('scale')==1000000 for x in rd['values']) and after['canonical']==v['canonical'] and after['selection']==v['selection'] and err(bad,'INVALID_VARIANT_TECHNICAL_VALUE')
   note(variant_g(7),'PASS' if good else 'FAIL',dict(before=v,write=r,read=rd,after=after,invalid_scope=bad))
  task(variant_g(7),seven)
  def eight():
   a=prod('vqa-r16-008a',[dim(color,['black'])]);b=prod('vqa-r16-008b',[dim(color,['red'])])
   nav(a);p.get_by_role('button',name='Xem trước tổ hợp',exact=True).click();p.get_by_label('Tổ hợp mới').select_option(label='black');p.get_by_label('SKU',exact=True).fill(' ABC-001 ');p.get_by_role('button',name='Tạo một phiên bản',exact=True).click();p.wait_for_timeout(900)
   first=typed(a)['variants'];z=manual(b,{color['id']:'red'},'ABC-001');second=typed(b)['variants']
   note(variant_g(8),'PASS' if len(first)==1 and first[0]['sku']=='abc-001' and err(z,'SKU_ALREADY_EXISTS') and not second else 'FAIL',dict(created_by_ui=first,cross_product_duplicate=z,other=second))
  task(variant_g(8),eight)
  def nine_more():
   path=prod('vqa-r16-009',[dim(color,['black'],'finish')]);v=create(path,'vqa-r16-009-black');gallery(path)
   z=change(path,v,active=True,price_vnd=0,stock=3);zero=typed(path)['variants'][0];txt0=observe(path);rd0=ok('GET',path+'/readiness')
   a=change(path,v,active=True,price_vnd=99000,stock=3);positive=typed(path)['variants'][0];p.reload();p.wait_for_timeout(1100);txt1=p.locator('body').inner_text();rd1=ok('GET',path+'/readiness')
   good=z[0]<300 and a[0]<300 and zero['active'] is True and zero['price_vnd']==0 and positive['active'] is True and positive['price_vnd']==99000 and 'NO_SALE_READY_VARIANT' in txt0 and 'NO_SALE_READY_VARIANT' not in txt1 and 'NO_SALE_READY_VARIANT' in json.dumps(rd0) and 'NO_SALE_READY_VARIANT' not in json.dumps(rd1)
   note(variant_g(9),'PASS' if good else 'FAIL',dict(zero=z,zero_variant=zero,zero_ui=txt0[-1100:],zero_readiness=rd0,positive=a,positive_variant=positive,positive_ui=txt1[-1100:],positive_readiness=rd1))
  task(variant_g(9),nine_more)
  def ten():
   path=prod('vqa-r16-010',[dim(color,['black','red'],'finish')]);v=create(path,'vqa-r16-010-black',{color['id']:'black'});w=create(path,'vqa-r16-010-red',{color['id']:'red'});gallery(path)
   for i,va in enumerate([v,w]):
    r=change(path,va,active=True,price_vnd=99000,stock=3,**({'default_variant_id':va['variant_id']} if i==0 else {}));assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   before=current(path);a=change(path,v,active=False,price_vnd=99000,stock=3)
   replace=change(path,w,active=True,price_vnd=99000,stock=3,default_variant_id=w['variant_id']);off=change(path,v,active=False,price_vnd=99000,stock=3)
   vs=typed(path)['variants'];final=current(path)
   note(variant_g(10),'PASS' if before['default_variant_id']==v['variant_id'] and err(a,'DEFAULT_VARIANT_NOT_SALE_READY') and replace[0]<300 and off[0]<300 and final['default_variant_id']==w['variant_id'] and next(x for x in vs if x['variant_id']==v['variant_id'])['active'] is False else 'FAIL',dict(before_default=before['default_variant_id'],deny=a,replacement=replace,inactivate=off,after_default=final['default_variant_id'],variants=vs))
  task(variant_g(10),ten)
  def eleven():
   a=prod('vqa-r16-011-fixed',[dim(color,['black'])]);assert fixed(a,packdef,pack['id'])[0]<300;v=create(a,'vqa-r16-011-fixed')
   b=prod('vqa-r16-011-dimension',[dim(packdef,[pack['id']],'pack')]);w=create(b,'vqa-r16-011-dimension')
   now=next(x for x in ok('GET','/admin/references') if x['id']==pack['id']);ren=ok('PUT','/admin/references/'+pack['id'],dict(now,name='VQA Pack Renamed'))
   after=typed(b)['variants'][0];preview=pv(b)
   mat=ref('material','mat','VQA material');wrong=manual(b,{packdef['id']:mat['id']},'vqa-r16-011-wrong')
   other=ref('pack','pack2','VQA Pack Two',selling_unit='box',quantity=5,base_unit='piece');d=prod('vqa-r16-011-off',[dim(packdef,[other['id']],'pack')])
   ok('PUT','/admin/references/'+other['id'],dict(other,active=False));inactive=manual(d,{packdef['id']:other['id']},'vqa-r16-011-inactive')
   good=v['pack']=='VQA Pack' and 'packdef' not in v['canonical'] and w['pack']=='VQA Pack' and w['canonical']==after['canonical']==preview['rows'][0]['canonical'] and wrong[0]>=400 and err(inactive,'MASTER_INACTIVE')
   note(variant_g(11),'PASS' if good else 'FAIL',dict(fixed_variant=v,dim_variant=w,rename=ren,after_rename=after,preview=preview,wrong_kind=wrong,inactive=inactive))
  task(variant_g(11),eleven)
  def twelve():
   a=prod('vqa-r16-012a',[dim(color,['black','red'])]);v=create(a,'vqa-r16-012-black',{color['id']:'black'});w=create(a,'vqa-r16-012-red',{color['id']:'red'})
   imgs=ok('PUT',a+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='VQA one',primary_image=True),dict(id=str(uuid.uuid4()),path='/assets/storefront/d17bb3947f042c85.webp',alt='VQA two',primary_image=False)]))['media']
   b=prod('vqa-r16-012b',[dim(color,['blue'])]);foreign=gallery(b)['media'][0]
   prefix=a+'/typed-variants/';x=prefix+v['variant_id']+'/gallery';y=prefix+w['variant_id']+'/gallery'
   def ass(path,images):return req('PUT',path,dict(revision=ok('GET',path)['revision'],images=images))
   def assignment(i,primary):return dict(media_id=imgs[i]['id'],primary_image=primary)
   first=ass(x,[assignment(0,True),assignment(1,False)]);second=ass(y,[assignment(1,True),assignment(0,False)])
   rd1=ok('GET',x);rd2=ok('GET',y);dual=ass(x,[assignment(0,True),assignment(1,True)]);cross=ass(y,[dict(media_id=foreign['id'],primary_image=True)])
   final1=ok('GET',x);final2=ok('GET',y);expected=[imgs[0]['id'],imgs[1]['id']];ids=lambda r:[i['media_id'] for i in r['images']]
   good=first[0]<300 and second[0]<300 and ids(rd1)==expected and ids(rd2)==expected[::-1] and all(sum(i['primary_image'] for i in r['images'])<=1 for r in [rd1,rd2,final1,final2]) and err(dual,'INVALID_VARIANT_MEDIA_ASSIGNMENT') and err(cross,'INVALID_VARIANT_MEDIA_ASSIGNMENT') and final1['images']==rd1['images'] and final2['images']==rd2['images']
   note(variant_g(12),'PASS' if good else 'FAIL',dict(first=first,second=second,reads=[rd1,rd2],dual=dual,cross=cross,final=[final1,final2]))
  task(variant_g(12),twelve)
  def thirteen_no_order():
   path=prod('vqa-r16-013',[dim(color,['black','red'],'finish')]);assert fixed(path,packdef,pack['id'])[0]<300
   v=create(path,'vqa-r16-013-black',{color['id']:'black'});w=create(path,'vqa-r16-013-red',{color['id']:'red'});gallery(path)
   for i,va in enumerate([v,w]):
    r=change(path,va,active=True,price_vnd=99000,stock=3,**({'default_variant_id':va['variant_id']} if i==0 else {}));assert r[0]<300,r
   assert publish(path)[0]<300
   before=typed(path)['variants'];pubpath='/catalog/products/vqa-r16-013';beforepub=guest.request.get(A+pubpath).json()
   def resolve(sel):
    r=guest.request.post(A+pubpath+'/resolve',data={'dimensions':sel});return [r.status,r.json()]
   r0=resolve(w['selection'])
   off=change(path,w,active=False,price_vnd=99000,stock=3);after=typed(path)['variants'];afterpub=guest.request.get(A+pubpath).json();r1=resolve(w['selection'])
   other=prod('vqa-r16-013-other',[dim(color,['blue'],'finish')]);dup=manual(other,{color['id']:'blue'},'VQA-R16-013-RED')
   h0=next(x for x in before if x['variant_id']==w['variant_id']);h1=next(x for x in after if x['variant_id']==w['variant_id'])
   preserved=all(h0[k]==h1[k] for k in ['sku','price_vnd','pack','pack_details','selection','canonical','variant_id']);public_removed=w['variant_id'] not in [x['id'] for x in afterpub['variants']] and 'red' not in [x['label'] for d in afterpub['typed_dimensions'] for x in d['values']]
   resolve_good=r0[0]==200 and r0[1].get('variant',{}).get('id')==w['variant_id'] and r1[0]==200 and r1[1].get('variant') is None
   good=off[0]<300 and h1['active'] is False and preserved and public_removed and resolve_good and err(dup,'SKU_ALREADY_EXISTS')
   note(variant_g(13),'PARTIAL' if good else 'FAIL',dict(before=h0,after=h1,inactivation=off,public_before=beforepub,public_after=afterpub,resolve_before=r0,resolve_after=r1,duplicate_sku=dup,history_limit='No permitted existing historical order for newly created fixture; no checkout/order action performed. Prior independent R11 historical evidence separate, not transferred.'))
  task(variant_g(13),thirteen_no_order)
  (OUT/'variant-r16-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'variant-r16-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
