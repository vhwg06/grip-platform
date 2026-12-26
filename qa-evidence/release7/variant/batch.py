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
  def four():
   path=prod('vqa-r7-004',[dim(color,['black','blue'],'finish')]);v=create(path,'vqa-r7-004-black',{color['id']:'black'});gallery(path)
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
   path=prod('vqa-r7-005',[dim(color,['black handle'],'finish')]);v=create(path,'vqa-r7-005-first',{color['id']:'black handle'});r=manual(path,{color['id']:' Black  Handle '},'vqa-r7-005-second');after=typed(path)['variants']
   note(variant_g(5),'PASS' if err(r,'DUPLICATE_VARIANT_COMBINATION') and len(after)==1 and after[0]['canonical']==v['canonical'] else 'FAIL',dict(before=v,duplicate=r,after=after))
  task(variant_g(5),five)
  def six():
   path=prod('vqa-r7-006',[dim(length,[{'amount':200,'unit':'mm'},{'amount':300,'unit':'mm'}],'size'),dim(color,['black','blue'],'finish')])
   pre=pv(path);r=dims(path,[dim(color,['blue','black'],'finish'),dim(length,[{'amount':300,'unit':'mm'},{'amount':200,'unit':'mm'}],'size')]);post=pv(path)
   sel={length['id']:{'amount':200,'unit':'mm'},color['id']:'black'};v=create(path,'vqa-r7-006-first',sel);z=manual(path,{color['id']:'black',length['id']:{'amount':20,'unit':'cm'}},'vqa-r7-006-second')
   # Explicitly check ordinary client-provided canonical field is not authoritative:
   # accept only if derived persisted identity remains correct or request rejects unsupported field.
   x=manual(path,{length['id']:{'amount':200,'unit':'mm'},color['id']:'black'},'vqa-r7-006-third',canonical='client-supplied-separate-identity')
   vs=typed(path)['variants'];same=sorted(k['canonical'] for k in pre['rows'])==sorted(k['canonical'] for k in post['rows'])
   authoritative=(x[0]>=400 and len(vs)==1 and vs[0]['canonical']==v['canonical'])
   status='PASS' if r[0]<300 and same and err(z,'DUPLICATE_VARIANT_COMBINATION') and authoritative else 'FAIL'
   note(variant_g(6),status,dict(before=pre,display_reorder=r,after=post,first=v,equivalent=z,client_canonical=x,persisted=vs))
  task(variant_g(6),six)
  def nine():
   path=prod('vqa-r7-009',[dim(color,['black'],'finish')]);v=create(path,'vqa-r7-009-black');gallery(path);calls=[]
   def capture(r):
    if '/api/v1/admin/products/vqa-r7-009/' in r.url and r.request.method=='GET':
     try:calls.append(dict(path=r.url.split('/api/v1')[-1],status=r.status,response=r.json()))
     except:pass
   p.on('response',capture)
   z=change(path,v,active=True,price_vnd=0,stock=3);zero=typed(path)['variants'][0];txt0=observe(path);snap0=list(calls);calls.clear()
   a=change(path,v,active=True,price_vnd=99000,stock=3);positive=typed(path)['variants'][0];txt1=observe(path);snap1=list(calls);p.remove_listener('response',capture)
   # Public UI explicit readiness criterion no sale ready before; after criterion disappears.
   good=z[0]<300 and a[0]<300 and zero['active'] is True and zero['price_vnd']==0 and positive['active'] is True and positive['price_vnd']==99000 and 'NO_SALE_READY_VARIANT' in txt0 and 'NO_SALE_READY_VARIANT' not in txt1
   note(variant_g(9),'PASS' if good else 'FAIL',dict(zero=z,zero_variant=zero,zero_ui=txt0[-1700:],zero_reads=snap0,positive=a,positive_variant=positive,positive_ui=txt1[-1700:],positive_reads=snap1))
  task(variant_g(9),nine)
  def thirteen():
   path=prod('vqa-r7-013',[dim(color,['black','red'],'finish')]);assert fixed(path,packdef,pack['id'])[0]<300
   v=create(path,'vqa-r7-013-black',{color['id']:'black'});w=create(path,'vqa-r7-013-red',{color['id']:'red'});gallery(path)
   for i,va in enumerate([v,w]):
    r=change(path,va,active=True,price_vnd=99000,stock=3,**({'default_variant_id':va['variant_id']} if i==0 else {}));assert r[0]<300,r
   r=publish(path);assert r[0]<300,r
   before=typed(path)['variants'];q=guest.new_page();q.goto(W+'/');q.wait_for_timeout(800)
   pubpath='/catalog/products/vqa-r7-013';beforepub=guest.request.get(A+pubpath).json()
   # Open the actual product link from listing if shown, otherwise observe link via public listing.
   link=q.get_by_role('link',name='vqa-r7-013',exact=True)
   ui_before=None;ui_after=None;public_calls=[]
   def pubobs(res):
    if '/api/v1/catalog/' in res.url and 'vqa-r7-013' in res.url:
     try:public_calls.append(dict(path=res.url.split('/api/v1')[-1],method=res.request.method,status=res.status,payload=res.request.post_data,response=res.json()))
     except:pass
   q.on('response',pubobs)
   if link.count() and link.first.is_visible():
    link.first.click();q.wait_for_timeout(700);ui_before=q.locator('body').inner_text()
    red=q.get_by_role('button',name='red',exact=True)
    if red.count() and red.first.is_visible():red.first.click();q.wait_for_timeout(500)
   z=change(path,w,active=False,price_vnd=99000,stock=3);after=typed(path)['variants'];afterpub=guest.request.get(A+pubpath).json()
   if ui_before:q.reload();q.wait_for_timeout(700);ui_after=q.locator('body').inner_text()
   other=prod('vqa-r7-013-other',[dim(color,['blue'],'finish')]);dup=manual(other,{color['id']:'blue'},'VQA-R7-013-RED')
   h0=next(x for x in before if x['variant_id']==w['variant_id']);h1=next(x for x in after if x['variant_id']==w['variant_id'])
   preserved=all(h0[k]==h1[k] for k in ['sku','price_vnd','pack','selection','variant_id','canonical']);public_removed=w['variant_id'] not in [x['id'] for x in afterpub['variants']] and 'red' not in [x['label'] for d in afterpub['typed_dimensions'] for x in d['values']]
   good=z[0]<300 and h1['active'] is False and preserved and public_removed and err(dup,'SKU_ALREADY_EXISTS')
   note(variant_g(13),'PARTIAL' if good else 'FAIL',dict(before=h0,after=h1,inactivation=z,public_before=beforepub,public_after=afterpub,duplicate_sku=dup,ui_before=ui_before,ui_after=ui_after,public_calls=public_calls,limit='History and explicit resolution to be established from known supported surface.'))
  task(variant_g(13),thirteen)
  (OUT/'variant-r4-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'variant-r4-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
