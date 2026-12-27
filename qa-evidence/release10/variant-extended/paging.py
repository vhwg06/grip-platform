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
  from urllib.parse import urlencode
  color=ref('definition','ext-page-color','Ext Page Color',value_kind='text')
  category=ref('category','ext-page-category','QA Paging Category')
  def make(slug,make_active):
   path='/admin/products/'+slug
   ok('POST','/admin/products',dict(id=slug,name='Equal QA Display Name',slug=slug,description='Synthetic page tie fixture',category=category['name'],status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
   ok('PUT',path+'/dimensions',dict(revision=0,dimensions=[dim(color,['red','blue'],'finish')]))
   if not make_active:return path,[]
   vs=[create(path,slug+'-'+c,{color['id']:c}) for c in ['red','blue']];gallery(path)
   for i,v in enumerate(vs):
    z=change(path,v,active=True,price_vnd=120000,stock=3,**({'default_variant_id':v['variant_id']} if i==0 else {}));assert z[0]<300,z
   assert publish(path)[0]<300
   return path,vs
  def archive(path):
   model=current(path);data={k:model[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in model};data.update(status='archived',preserve_variants=True,variants=[]);return req('PUT',path,data)
  def paging():
   listed=[];variantids=[];extra=[]
   for i in range(4):
    slug='r10-ext-page-%02d'%i;path,vs=make(slug,True);listed.append(slug);variantids += [x['variant_id'] for x in vs]
   dp,_=make('r10-ext-page-draft',False)
   ap,vs=make('r10-ext-page-archived',True);a=archive(ap);assert a[0]<300,a
   variantids += [x['variant_id'] for x in vs]
   def page(n):
    r=guest.request.get(A+'/catalog/products?'+urlencode({'category':category['name'],'page':n,'limit':2}));assert r.status==200,r.status;return r.json()
   pages=[page(n) for n in [1,2,3]]
   again=[page(n) for n in [1,2,3]]
   ids=[[i['id'] for i in r['items']] for r in pages]
   same=[[i['id'] for i in r['items']] for r in again]==ids
   flat=[i for row in ids for i in row]
   all_rows=[i for r in pages for i in r['items']]
   good=same and len(flat)==4 and set(flat)==set(listed) and len(flat)==len(set(flat)) and not set(flat)&set(variantids) and all(r['total']==4 and r['limit']==2 and r['page']==i for r,i in zip(pages,[1,2,3])) and [r['has_more'] for r in pages]==[True,False,False] and len(pages[2]['items'])==0 and all(x['category']==category['name'] and x['variant_count']==2 and x['name']=='Equal QA Display Name' for x in all_rows)
   d=guest.request.get(A+'/catalog/products/r10-ext-page-draft');ar=guest.request.get(A+'/catalog/products/r10-ext-page-archived')
   # Distinct actual equal-name product models must resolve by stable slug.
   details=[]
   for slug in listed:
    rd=guest.request.get(A+'/catalog/products/'+slug);details.append(dict(slug=slug,http=rd.status,id=rd.json().get('model',{}).get('id') if rd.status==200 else None))
   good=good and d.status==404 and ar.status==404 and all(x['http']==200 and x['slug']==x['id'] for x in details)
   note('EXT-PUBLIC-MULTIPAGE-TIES','PASS' if good else 'FAIL',dict(actual_pages=pages,repeat_pages=again,expected_active=listed,variant_ids=variantids,distinct_active_details=details,draft_status=d.status,archived_status=ar.status,stable=same))
  task('EXT-PUBLIC-MULTIPAGE-TIES',paging)
  (OUT/'extended-public-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'extended-public-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
