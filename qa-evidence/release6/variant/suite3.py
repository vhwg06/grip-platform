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
   v=dict(id='SC-GREEN-VARIANT-%03d'%n,status=status,detail=detail);verdict.append(v);print("CASE",json.dumps(v,ensure_ascii=False),flush=True)
  def task(n,f):
   try:f()
   except Exception as e:note(n,'BLOCKED',str(e)[:1200])
  def typed(path):return ok('GET',path+'/typed-variants')
  def gen(path,sel):return req('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=[sel]))
  def create(path):
   pv=ok('POST',path+'/combinations/preview',{})
   for row in pv['rows']:ok('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=[row['selection']]))
   return typed(path)['variants']
  def change(path,v,**kw):return req('PUT',path+'/typed-variants/'+v['variant_id'],dict(revision=typed(path)['revision'],**kw))
  def code(r,c):return c in json.dumps(r[1],ensure_ascii=False)
  size=ref('definition','size','VQA Size',value_kind='enum')
  m=ref('option','m','M',parent_id=size['id']);l=ref('option','l','L',parent_id=size['id']);xl=ref('option','xl','XL',parent_id=size['id'])
  color=ref('definition','color','VQA Color',value_kind='text')
  length=ref('definition','length','VQA Length',value_kind='number',unit='mm',unit_family='length')
  tech=ref('definition','tech','VQA HandleLength',value_kind='number',unit='mm',unit_family='length')
  pack=ref('pack','pack','VQA Pack',selling_unit='box',quantity=4,base_unit='piece')
  packdef=ref('definition','packdef','VQA Pack Definition',value_kind='master_reference',target_kind='pack')
  def two():
   path=prod('vqa-002',[dim(color,['black handle'],'finish'),dim(size,[m['id'],l['id']],'size')])
   a=gen(path,{color['id']:'black handle'})
   z=gen(path,{color['id']:'black handle',size['id']:m['id'],tech['id']:'irrelevant'})
   n=len(typed(path)['variants'])
   note(2,'PASS' if code(a,'MISSING_DIMENSION_VALUE') and code(z,'UNEXPECTED_DIMENSION_VALUE') and n==0 else 'FAIL',dict(missing=a,unexpected=z,persisted=n))
  # prior case recorded
  def three():
   path=prod('vqa-003',[dim(size,[m['id'],l['id']],'size')])
   a=gen(path,{size['id']:xl['id']})
   now=next(x for x in ok('GET','/admin/references') if x['id']==l['id']);off=ok('PUT','/admin/references/'+l['id'],dict(now,active=False))
   z=gen(path,{size['id']:l['id']}); n=len(typed(path)['variants'])
   note(3,'PASS' if code(a,'INVALID_DIMENSION_VALUE') and code(z,'ATTRIBUTE_OPTION_INACTIVE') and n==0 else 'FAIL',dict(outside=a,inactive=z,persisted=n))
   ok('PUT','/admin/references/'+l['id'],dict(off,active=True))
  # prior case recorded
  def five():
   path=prod('vqa-005',[dim(color,['black handle'],'finish')]);v=create(path)[0];r=gen(path,{color['id']:' Black  Handle '});vs=typed(path)['variants'];note(5,'PASS' if code(r,'DUPLICATE_VARIANT_COMBINATION') and len(vs)==1 else 'PARTIAL' if len(vs)==1 and code(r,'existing') else 'FAIL',dict(before=v,response=r,after=vs,limit='Generation is defined to treat existing as idempotent; distinct create command not observed.'))
  # prior case recorded
  def six():
   path=prod('vqa-006',[dim(length,[{'amount':200,'unit':'mm'}],'size')]);v=create(path)[0];r=gen(path,{length['id']:{'amount':20,'unit':'cm'}});vs=typed(path)['variants'];note(6,'PARTIAL' if len(vs)==1 and (code(r,'existing') or code(r,'DUPLICATE_VARIANT_COMBINATION')) else 'FAIL',dict(before=v,response=r,after=vs,limit='Generation idempotency observed instead of distinct create; reorder and authoritative client identity not observed.'))
  # prior case recorded
  def seven():
   path=prod('vqa-007',[dim(length,[{'amount':300,'unit':'mm'}],'size')]);ok('PUT',path+'/technical-definitions',dict(revision=typed(path)['revision'],definition_ids=[tech['id']]))
   v=create(path)[0];tp=path+'/typed-variants/'+v['variant_id']+'/technical'
   r=req('PUT',tp,dict(revision=typed(path)['revision'],values={tech['id']:{'amount':1200,'unit':'mm'}}))
   rd=ok('GET',tp);after=typed(path)['variants'][0]
   bad=req('PUT',tp,dict(revision=typed(path)['revision'],values={length['id']:{'amount':500,'unit':'mm'}}))
   good=r[0]<300 and '1200000000' in json.dumps(rd) and after['canonical']==v['canonical'] and after['selection']==v['selection'] and code(bad,'INVALID_VARIANT_TECHNICAL_VALUE')
   note(7,'PASS' if good else 'FAIL',dict(before=v,write=r,read=rd,after=after,invalid_scope=bad))
  # prior case recorded
  def eight():
   a=prod('vqa-008a',[dim(color,['black'])]);b=prod('vqa-008b',[dim(color,['red'])]);v=create(a)[0];w=create(b)[0]
   r=change(a,v,sku=' ABC-001 ');qa=typed(a)['variants'][0];z=change(b,w,sku='ABC-001');qb=typed(b)['variants'][0]
   note(8,'PASS' if qa['sku']=='abc-001' and code(z,'SKU_ALREADY_EXISTS') else 'BLOCKED' if qa['sku']==v['sku'] and qb['sku']==w['sku'] else 'FAIL',dict(write=r,read=qa,duplicate=z,other=qb,limit='No SKU editing control on observed UI; SKU field not verified as supported update contract.'))
  # prior case recorded
  def eleven():
   a=prod('vqa-011-fixed',[dim(color,['black'])])
   model=next(x for x in ok('GET','/admin/products') if x['id']=='vqa-011-fixed')
   fix=req('PUT',a+'/fixed-values/'+packdef['id'],dict(revision=model['revision'],value=pack['id']))
   v=create(a)[0]
   b=prod('vqa-011-dimension',[dim(packdef,[pack['id']],'pack')]);w=create(b)[0]
   now=next(x for x in ok('GET','/admin/references') if x['id']==pack['id']);ren=ok('PUT','/admin/references/'+pack['id'],dict(now,name='VQA Pack Renamed'))
   after=typed(b)['variants'][0];pv=ok('POST',b+'/combinations/preview',{})
   note(11,'PARTIAL' if fix[0]<300 and v['canonical'].find('packdef')<0 and w['canonical']==after['canonical'] and pv['rows'][0]['canonical']==w['canonical'] else 'FAIL',dict(fixed=fix,fixed_variant=v,dim_variant=w,after_rename=after,preview=pv,limit='Inactive/wrong kind validation and exact effective fixed Pack inheritance not proven.'))
  def eleven_more():
   a=prod('vqa-011-fixed',[dim(color,['black'])]);model=next(x for x in ok('GET','/admin/products') if x['id']=='vqa-011-fixed')
   ok('PUT',a+'/fixed-values/'+packdef['id'],dict(revision=model['revision'],value=pack['id']));v=create(a)[0]
   b=prod('vqa-011-dimension',[dim(packdef,[pack['id']],'pack')]);w=create(b)[0]
   now=next(x for x in ok('GET','/admin/references') if x['id']==pack['id']);ren=ok('PUT','/admin/references/'+pack['id'],dict(now,name='VQA Pack Renamed'))
   after=typed(b)['variants'][0];pv=ok('POST',b+'/combinations/preview',{})
   mat=ref('material','mat','VQA material')
   wrong=gen(b,{packdef['id']:mat['id']})
   other=ref('pack','pack2','VQA Pack Two',selling_unit='box',quantity=5,base_unit='piece')
   d=prod('vqa-011-off',[dim(packdef,[other['id']],'pack')])
   ok('PUT','/admin/references/'+other['id'],dict(other,active=False));inactive=gen(d,{packdef['id']:other['id']})
   note(11,'PASS' if v['pack']=='VQA Pack' and 'packdef' not in v['canonical'] and w['pack']=='VQA Pack' and w['canonical']==after['canonical']==pv['rows'][0]['canonical'] and code(wrong,'failed') and code(inactive,'failed') else 'FAIL',dict(fixed_variant=v,dim_variant=w,renamed=after,preview=pv,wrong_kind=wrong,inactive=inactive))
  # previous case recorded
  def gallery(path):
   return ok('PUT',path+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='VQA one',primary_image=True),dict(id=str(uuid.uuid4()),path='/assets/storefront/d17bb3947f042c85.webp',alt='VQA two',primary_image=False)]))['media']
  def twelve():
   a=prod('vqa-012a',[dim(color,['black','red'])]);vs=create(a);imgs=gallery(a)
   p.goto(W+'/#/admin/products/vqa-012a');p.wait_for_timeout(900);p.get_by_role('button',name='Thuộc tính kỹ thuật & ảnh',exact=True).first.click();p.wait_for_timeout(700)
   print('MEDIA UI',p.locator('body').inner_text()[-2800:],flush=True)
   print('MEDIA CONTROLS',p.locator('input,select,button').evaluate_all("(es)=>es.filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.type,e.labels?.[0]?.innerText,e.getAttribute('aria-label'),e.tagName==='BUTTON'?e.innerText:null])"),flush=True)
   calls=[]
   def observe(r):
    if '/api/v1/admin/' in r.url and '/session' not in r.url and r.request.method!='GET':
     calls.append(dict(path=r.url.split('/api/v1')[-1],status=r.status,body=r.request.post_data_json,response=r.json()));print('MEDIA WRITE',calls[-1],flush=True)
   p.on('response',observe)
   p.get_by_label('VQA one',exact=True).check();p.get_by_label('VQA two',exact=True).check()
   print('CHECKED UI',p.locator('body').inner_text()[-3500:],flush=True)
   p.get_by_role('button',name='Lưu thư viện ảnh',exact=True).first.click();p.wait_for_timeout(500)
   if not calls:raise RuntimeError('No supported media save request')
   c=calls[-1];print('MEDIA CONTROLS AFTER',p.locator('input,select,button').evaluate_all("(es)=>es.filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.type,e.labels?.[0]?.innerText,e.getAttribute('aria-label'),e.tagName==='BUTTON'?e.innerText:null])"),flush=True)
   note(12,'PARTIAL',dict(images=imgs,variants=vs,actual=c,limit='Need use observed save contract to verify independent ordering and cross ownership.'))
  def tweleve_more():
   a=prod('vqa-012a',[dim(color,['black','red'])]);vs=create(a);imgs=gallery(a)
   b=prod('vqa-012b',[dim(color,['black'])]);foreign=gallery(b)[0]
   prefix=a+'/typed-variants/'
   x=prefix+vs[0]['variant_id']+'/gallery';y=prefix+vs[1]['variant_id']+'/gallery'
   def ass(path,images):
    return req('PUT',path,dict(revision=ok('GET',path)['revision'],images=images))
   def assignment(i,primary):return dict(media_id=imgs[i]['id'],primary_image=primary)
   first=ass(x,[assignment(0,True),assignment(1,False)]);second=ass(y,[assignment(1,True),assignment(0,False)])
   rd1=ok('GET',x);rd2=ok('GET',y)
   dual=ass(x,[assignment(0,True),assignment(1,True)])
   cross=ass(y,[dict(media_id=foreign['id'],primary_image=True)])
   final1=ok('GET',x);final2=ok('GET',y)
   expected=[imgs[0]['id'],imgs[1]['id']];ids=lambda r:[i['media_id'] for i in r['images']]
   good=first[0]<300 and second[0]<300 and ids(rd1)==expected and ids(rd2)==expected[::-1] and all(sum(i['primary_image'] for i in r['images'])<=1 for r in [rd1,rd2,final1,final2]) and cross[0]>=400 and code(cross,'INVALID_VARIANT_MEDIA_ASSIGNMENT')
   note(12,'PASS' if good else 'FAIL',dict(first=first,second=second,reads=[rd1,rd2],dual=dual,cross=cross,final=[final1,final2]))
  task(12,tweleve_more)
  def thirteen():
   a=prod('vqa-013',[dim(size,[m['id'],l['id']],'size')]);gallery(a)
   model=next(x for x in ok('GET','/admin/products') if x['id']=='vqa-013')
   ok('PUT',a+'/fixed-values/'+packdef['id'],dict(revision=model['revision'],value=pack['id']))
   vs=create(a)
   for i,v in enumerate(vs):
    r=change(a,v,active=True,price_vnd=99000,stock=3,**({'default_variant_id':v['variant_id']} if i==0 else {}));assert r[0]<300,r
   model=next(x for x in ok('GET','/admin/products') if x['id']=='vqa-013')
   data={k:model[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in model};data.update(status='published',preserve_variants=True,variants=[])
   pub=req('PUT',a,data);assert pub[0]<300,pub
   before=typed(a)['variants'];g=guest.request.get(A+'/catalog/products/vqa-013');public_before=g.json()
   off=change(a,vs[1],active=False,price_vnd=99000,stock=3);after=typed(a)['variants'];g=guest.request.get(A+'/catalog/products/vqa-013');pub_after=g.json()
   note(13,'PARTIAL' if off[0]<300 and not after[1]['active'] else 'FAIL',dict(before=before,public_before=public_before,off=off,after=after,public_after=pub_after,limit='Exact public resolution, history and inactive SKU reserve not established.'))
  # previous case recorded
  (OUT/'variant-verdicts3.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'variant-trace3.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
