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
  def pub(path):
   slug=path.split('/')[-1];r=guest.request.get(A+'/catalog/products/'+slug);assert r.status==200,r.status;return r.json()
  def resolve(path,selection):
   slug=path.split('/')[-1];r=guest.request.post(A+'/catalog/products/'+slug+'/resolve',data={'dimensions':selection});return [r.status,r.json()]
  def active(path,vs):
   gallery(path)
   for i,v in enumerate(vs):
    a=change(path,v,active=True,price_vnd=120000+i*10000,stock=4,**({'default_variant_id':v['variant_id']} if i==0 else {}));assert a[0]<300,a
   assert publish(path)[0]<300
  color=ref('definition','ext-color','Ext Color',value_kind='text')
  length=ref('definition','ext-length','Ext Length',value_kind='number',unit='mm',unit_family='length')
  boolean=ref('definition','ext-boolean','Ext Reversible',value_kind='boolean')
  enum=ref('definition','ext-enum','Ext Finish',value_kind='enum')
  op=ref('option','ext-oak','Oak',parent_id=enum['id'])
  op2=ref('option','ext-ash','Ash',parent_id=enum['id'])
  def boolean_case():
   name='EXT-TYPED-BOOLEAN';path=prod('r10-ext-boolean',[dim(boolean,[True,False]),dim(enum,[op['id'],op2['id']],'finish')])
   pre=pv(path);assert pre['total']==4
   a=create(path,'ext-bool-yes',{boolean['id']:True,enum['id']:op['id']});b=create(path,'ext-bool-no',{boolean['id']:False,enum['id']:op['id']})
   before=typed(path)
   bad=manual(path,{boolean['id']:'not-a-boolean',enum['id']:op['id']},'ext-bool-invalid')
   dup=manual(path,{boolean['id']:True,enum['id']:op['id']},'ext-bool-dup')
   after=typed(path)
   active(path,[a,b]);public0=pub(path);res0=[resolve(path,v['selection']) for v in [a,b]]
   # Mutable display metadata should not change semantic canonical or option identity.
   refs=ok('GET','/admin/references');now=next(x for x in refs if x['id']==op['id'])
   ren=ok('PUT','/admin/references/'+op['id'],dict(now,name='Oak Display Revised',position=5))
   refs=ok('GET','/admin/references');df=next(x for x in refs if x['id']==boolean['id']);dr=ok('PUT','/admin/references/'+boolean['id'],dict(df,name='Ext Reversible Revised'))
   public1=pub(path);res1=[resolve(path,v['selection']) for v in [a,b]];latest=typed(path)
   v0={v['variant_id']:v for v in before['variants']};v1={v['variant_id']:v for v in latest['variants']}
   same=all(v0[k]['canonical']==v1[k]['canonical'] and v0[k]['selection']==v1[k]['selection'] for k in v0)
   expected=bad[0]>=400 and err(dup,'DUPLICATE_VARIANT_COMBINATION') and before==after and a['canonical']!=b['canonical'] and {a['selection'][boolean['id']],b['selection'][boolean['id']]}=={True,False} and same and all(r[0]==200 and r[1].get('variant',{}).get('id')==v['variant_id'] for group in [res0,res1] for r,v in zip(group,[a,b]))
   note(name,'PASS' if expected else 'FAIL',dict(preview=pre,invalid=bad,duplicate=dup,before=before,after_invalid=after,public_before=public0,option_rename=ren,definition_rename=dr,public_after=public1,resolve_before=res0,resolve_after=res1,latest=latest,stable=same))
  task('EXT-TYPED-BOOLEAN',boolean_case)
  def authored():
   name='EXT-AUTHORED-NO-STATE';p1=prod('r10-ext-authored',[dim(color,['black'],'finish')])
   # Same reusable definition used elsewhere as Dimension; here Fixed Attribute.
   q=fixed(p1,boolean,False);assert q[0]<300,q
   a=fixed(p1,length,{'amount':200,'unit':'mm'});assert a[0]<300,a
   f1=ok('GET',p1+'/fixed-values')
   z=fixed(p1,length,{'amount':20,'unit':'cm'});assert z[0]<300,z
   f2=ok('GET',p1+'/fixed-values');rev=current(p1)['revision']
   bad=fixed(p1,length,{'amount':200,'unit':'kg'});f3=ok('GET',p1+'/fixed-values');rev2=current(p1)['revision']
   pk=ref('pack','ext-pack','Ext QA Pack',selling_unit='box',quantity=4,base_unit='piece');pd=ref('definition','ext-packref','Ext Pack Ref',value_kind='master_reference',target_kind='pack')
   assert fixed(p1,pd,pk['id'])[0]<300
   tech=ref('definition','ext-tech-bool','Ext Technical Boolean',value_kind='boolean')
   ok('PUT',p1+'/technical-definitions',dict(revision=typed(p1)['revision'],definition_ids=[tech['id']]))
   v=create(p1,'ext-authored-black');tr=ok('PUT',p1+'/typed-variants/'+v['variant_id']+'/technical',dict(revision=typed(p1)['revision'],values={tech['id']:True}))
   badtech=req('PUT',p1+'/typed-variants/'+v['variant_id']+'/technical',dict(revision=typed(p1)['revision'],values={tech['id']:'not-a-boolean'}))
   technical=ok('GET',p1+'/typed-variants/'+v['variant_id']+'/technical')
   gallery(p1);assert change(p1,v,active=True,price_vnd=125000,stock=7,default_variant_id=v['variant_id'])[0]<300
   preview=ok('GET',p1+'/storefront-preview');assert publish(p1)[0]<300
   public=pub(p1);rr=resolve(p1,v['selection'])
   listing=guest.request.get(A+'/catalog/products?limit=100');assert listing.status==200;ls=next(x for x in listing.json()['items'] if x['id']=='r10-ext-authored')
   prohibited={'stock','inventory','warehouse','order','orders','order_state','stock_quantity','purchase_limit','warranty_claim','warranty_claims'}
   def fields(x,path=''):
    if isinstance(x,dict):return [path+'/'+k for k in x if k in prohibited]+[v for k,o in x.items() for v in fields(o,path+'/'+k)]
    if isinstance(x,list):return [v for i,o in enumerate(x) for v in fields(o,path+'/'+str(i))]
    return []
   def value(rows,id):return next(x['value'] for x in rows if x['definition_id']==id)
   no_state={k:fields(v) for k,v in [('public',public),('listing',ls),('resolve',rr[1]),('draft_preview',preview)]}
   expected=value(f1,length['id'])==value(f2,length['id'])==value(f3,length['id']) and rev2==rev and bad[0]>=400 and value(f3,boolean['id']) is False and badtech[0]>=400 and any(w['definition_id']==tech['id'] and w['value'] is True for w in technical['values']) and all(not no_state[k] for k in ['public','listing','resolve','draft_preview'])
   note(name,'PASS' if expected else 'FAIL',dict(fixed_first=f1,fixed_equivalent=f2,rejected_unit=bad,fixed_after_invalid=f3,revisions=[rev,rev2],technical_write=tr,technical_invalid=badtech,technical_read=technical,public=public,listing=ls,resolution=rr,preview=preview,operational_keys=no_state,scope='No warranty tested; full MODEL004 remains existing partial.'))
  task('EXT-AUTHORED-NO-STATE',authored)
  def stale():
   name='EXT-STALE-VARIANT';path=prod('r10-ext-stale',[dim(color,['black'],'finish')]);v=create(path,'ext-stale-black');active(path,[v])
   original=typed(path);revision=original['revision'];vp=path+'/typed-variants/'+v['variant_id']
   good=req('PUT',vp,dict(revision=revision,price_vnd=170000,stock=4,active=True));assert good[0]<300
   after=typed(path)
   bad=req('PUT',vp,dict(revision=revision,price_vnd=180000,stock=5,active=True));final=typed(path);public=pub(path)
   note(name,'PASS' if err(bad,'STALE_PRODUCT_MODEL') and final==after and after['revision']>revision and final['variants'][0]['price_vnd']==170000 and public['variants'][0]['price_vnd']==170000 else 'FAIL',dict(original=original,first=good,stale=bad,after=after,final=final,public=public['variants']))
  task('EXT-STALE-VARIANT',stale)
  def media():
   name='EXT-MEDIA-NO-PRIMARY-FALLBACK';path=prod('r10-ext-media',[dim(color,['black','red'],'finish')]);a=create(path,'ext-media-black',{color['id']:'black'});b=create(path,'ext-media-red',{color['id']:'red'})
   imgs=ok('PUT',path+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='Model primary image',primary_image=True),dict(id=str(uuid.uuid4()),path='/assets/storefront/d17bb3947f042c85.webp',alt='Variant secondary image',primary_image=False)]))['media']
   for i,v in enumerate([a,b]):
    z=change(path,v,active=True,price_vnd=120000,stock=4,**({'default_variant_id':v['variant_id']} if i==0 else {}));assert z[0]<300
   assert publish(path)[0]<300
   vp=path+'/typed-variants/'+b['variant_id']+'/gallery'
   z=ok('PUT',vp,dict(revision=ok('GET',vp)['revision'],images=[dict(media_id=imgs[1]['id'],primary_image=False)]));no_primary=resolve(path,b['selection']);detail=pub(path)
   z2=ok('PUT',vp,dict(revision=ok('GET',vp)['revision'],images=[dict(media_id=imgs[1]['id'],primary_image=True)]));primary=resolve(path,b['selection']);detail2=pub(path)
   good=no_primary[1]['variant']['image']==imgs[0]['path'] and primary[1]['variant']['image']==imgs[1]['path'] and next(v for v in detail['variants'] if v['id']==b['variant_id'])['image']==imgs[0]['path'] and next(v for v in detail2['variants'] if v['id']==b['variant_id'])['image']==imgs[1]['path']
   note(name,'PASS' if good else 'FAIL',dict(images=imgs,without_primary_write=z,fallback=no_primary,public_without_primary=detail,primary_write=z2,primary_resolve=primary,public_with_primary=detail2))
  task('EXT-MEDIA-NO-PRIMARY-FALLBACK',media)
  (OUT/'extended-semantic-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'extended-semantic-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
