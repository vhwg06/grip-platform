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
  color=ref('definition','ext-bound-color','Ext Boundary Color',value_kind='text')
  size=ref('definition','ext-bound-size','Ext Boundary Size',value_kind='text')
  def gen_many(path,ss):return req('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=ss))
  def bounds():
   name='EXT-GENERATION-INCLUSIVE-PREVIEW-LIMITS'
   a=prod('r10-ext-bound100',[dim(color,['C%02d'%x for x in range(10)]),dim(size,['S%02d'%x for x in range(10)])]);q=pv(a);count=len(typed(a)['variants'])
   b=prod('r10-ext-bound1000',[dim(color,['C%02d'%x for x in range(25)]),dim(size,['S%02d'%x for x in range(40)])]);z=pv(b);count2=len(typed(b)['variants'])
   good=q['total']==100 and len(q['rows'])==100 and q.get('warning') is None and count==0 and z['total']==1000 and len(z['rows'])==1000 and 'VARIANT_COMBINATION_WARNING' in json.dumps(z['warning']) and count2==0
   note(name,'PASS' if good else 'FAIL',dict(at_100={'total':q['total'],'length':len(q['rows']),'warning':q.get('warning'),'persisted':count},at_1000={'total':z['total'],'length':len(z['rows']),'warning':z.get('warning'),'persisted':count2}))
  task('EXT-GENERATION-INCLUSIVE-PREVIEW-LIMITS',bounds)
  def manual_limit():
   name='EXT-MANUAL-CREATE-INCLUSIVE-500';p=prod('r10-ext-bound-persist',[dim(color,['C%02d'%x for x in range(19)]),dim(size,['S%02d'%x for x in range(27)])]);q=pv(p);ss=[x['selection'] for x in q['rows']]
   # Ordinary one-variant manual create never creates sibling combinations.
   first=manual(p,ss[0],'ext-single-first');assert first[0]<300
   one=typed(p)['variants'];assert len(one)==1
   batches=[]
   for i in range(1,499,100):
    z=gen_many(p,ss[i:min(i+100,499)]);assert z[0]<300,z;batches.append(dict(created=sum(v['status']=='created' for v in z[1]['results']),items=len(z[1]['results'])))
   prior=typed(p);assert len(prior['variants'])==499
   allowed=manual(p,ss[499],'ext-five-hundred');at_limit=typed(p)
   refused=manual(p,ss[500],'ext-five-hundred-one');final=typed(p)
   success=allowed[0]<300 and len(at_limit['variants'])==500 and any(v['sku']=='ext-five-hundred' and v['active'] is False for v in at_limit['variants']) and err(refused,'VARIANT_COMBINATION_LIMIT_EXCEEDED') and final==at_limit and all(v['sku']!='ext-five-hundred-one' for v in final['variants'])
   note(name,'PASS' if success else 'FAIL',dict(preview_count=q['total'],manual_first=first,sibling_count_after_first=len(one),batches=batches,prior_count=len(prior['variants']),manual_500=allowed,at_limit_count=len(at_limit['variants']),manual_501=refused,final_count=len(final['variants']),same_final=final==at_limit))
  task('EXT-MANUAL-CREATE-INCLUSIVE-500',manual_limit)
  (OUT/'extended-boundary-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'extended-boundary-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
