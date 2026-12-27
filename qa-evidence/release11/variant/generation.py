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
  c=ref('definition','gen-color','Generation Color',value_kind='text');sd=ref('definition','gen-size','Generation Size',value_kind='text');td=ref('definition','gen-type','Generation Type',value_kind='text')
  def gid(n):return 'SC-GREEN-GENERATION-%03d'%n
  def g(path,ss):return req('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=ss))
  def first():
   path=prod('r11-gen-four',[dim(c,['Red','Blue'],'finish'),dim(sd,['S','M'],'size')]);q=pv(path)
   n=len(typed(path)['variants'])
   note(gid(1),'PASS' if q['total']==4 and len({x['canonical'] for x in q['rows']})==4 and all(x['status'] in ['new','existing','excluded'] for x in q['rows']) and n==0 else 'FAIL',dict(preview=q,persisted=n))
   target=next(x for x in q['rows'] if x['selection']=={c['id']:'Red',sd['id']:'S'});v=g(path,[target['selection']]);assert v[0]<300,v
   p2=pv(path);vs=typed(path)['variants'];existing=[x for x in p2['rows'] if x['status']=='existing'];new=[x for x in p2['rows'] if x['status']=='new']
   note(gid(2),'PASS' if len(existing)==1 and existing[0]['canonical']==target['canonical'] and len(new)==3 and len(vs)==1 else 'FAIL',dict(generated=v,preview=p2,persisted=vs))
   rr=g(path,[target['selection']]);after=typed(path)['variants']
   note(gid(6),'PASS' if rr[0]<300 and rr[1]['results'][0]['status']=='existing' and vs==after else 'FAIL',dict(retry=rr,before=vs,after=after))
  task('GENERATION-001/002/006 harness',first)
  def threshold():
   p=prod('r11-gen-warning',[dim(c,['Color %03d'%i for i in range(101)],'finish')]);a=req('POST',p+'/combinations/preview',{});n=len(typed(p)['variants'])
   note(gid(3),'PASS' if a[0]<300 and a[1]['total']==101 and 'VARIANT_COMBINATION_WARNING' in json.dumps(a[1].get('warning')) and n==0 else 'FAIL',dict(http=a[0],total=a[1].get('total'),warning=a[1].get('warning'),persisted=n))
   q=prod('r11-gen-hard-limit',[dim(c,['C%d'%i for i in range(7)]),dim(sd,['S%d'%i for i in range(11)]),dim(td,['T%d'%i for i in range(13)])]);z=req('POST',q+'/combinations/preview',{});n=len(typed(q)['variants'])
   note(gid(4),'PASS' if err(z,'VARIANT_COMBINATION_LIMIT_EXCEEDED') and n==0 else 'FAIL',dict(response=z,persisted=n))
  task('GENERATION-003/004 harness',threshold)
  def subset():
   p=prod('r11-gen-six',[dim(c,['Red','Blue'],'finish'),dim(sd,['S','M','L'],'size')]);q=pv(p);ss=[x['selection'] for x in q['rows'][:2]];a=g(p,ss);vs=typed(p)['variants'];after=pv(p)
   note(gid(5),'PASS' if q['total']==6 and a[0]<300 and len(vs)==2 and all(x['active'] is False for x in vs) and len([x for x in after['rows'] if x['status']=='new'])==4 and {x['canonical'] for x in vs}=={x['canonical'] for x in q['rows'][:2]} else 'FAIL',dict(preview=q,generated=a,persisted=vs,remaining=after))
   want=next(x for x in after['rows'] if x['status']=='new')
   z=g(p,[want['selection'],{c['id']:'Red'}]);end=typed(p)['variants'];res=z[1].get('results',[])
   good=z[0]<300 and len(end)==3 and len(res)==2 and res[0]['status']=='created' and res[1]['status']=='failed' and res[1]['error']=='MISSING_DIMENSION_VALUE' and any(x['canonical']==want['canonical'] and x['active'] is False for x in end)
   note(gid(7),'PASS' if good else 'FAIL',dict(response=z,persisted=end))
  task('GENERATION-005/007 harness',subset)
  def hard_persist():
   p=prod('r11-gen-persist-limit',[dim(c,['C%02d'%i for i in range(19)]),dim(sd,['S%02d'%i for i in range(27)])]);q=pv(p);assert q['total']==513,q['total'];ss=[x['selection'] for x in q['rows']];batch=[]
   for x in range(0,499,100):
    a=g(p,ss[x:min(x+100,499)]);assert a[0]<300,a;batch.append(dict(len=len(a[1]['results']),created=sum(y['status']=='created' for y in a[1]['results'])))
   prior=typed(p)['variants'];z=g(p,ss[499:501]);after=typed(p)['variants'];ids=lambda arr:sorted(x['variant_id'] for x in arr)
   note(gid(8),'PASS' if len(prior)==499 and err(z,'VARIANT_COMBINATION_LIMIT_EXCEEDED') and ids(prior)==ids(after) else 'FAIL',dict(initial_preview_total=q['total'],batch_creation=batch,before=len(prior),reject=z,after=len(after),same_ids=ids(prior)==ids(after)))
  task(gid(8),hard_persist)
  (OUT/'generation-r11-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'generation-r11-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
