import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r7'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
def note(case,status,expected,actual):
 v=dict(case=case,status=status,expected=expected,actual=str(actual)[:3000]);verdict.append(v);print(case,status,str(actual)[:450],flush=True)
def check(case,ok,expected,actual):note(case,'PASS' if ok else 'FAIL',expected,actual)
def task(case,f):
 try:f()
 except Exception as e:note(case,'BLOCKED','Required full scenario',str(e))
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def bclick(p,t):p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(700)
def body(p):return p.locator('body').inner_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);ctx=b.new_context(viewport={'width':1440,'height':1000});guest=b.new_context();p=ctx.new_page();p.set_default_timeout(4000)
 nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);bclick(p,'Đăng nhập');p.wait_for_timeout(1500)
 api=ctx.request
 def req(m,path,data=None):
  r=api.fetch(A+path,method=m,data=data) if data is not None else api.fetch(A+path,method=m)
  try:x=r.json()
  except:x=r.text()
  evidence.append(dict(method=m,path=path,status=r.status,payload=data,response=x));print(m,path,r.status,str(x)[:240],flush=True);return r.status,x
 def get(path):return req('GET',path)[1]
 def ref(kind,code,name,**kwargs):
  data=dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0)
  data.update(kwargs);s,r=req('POST','/admin/references',data);assert s<300,(s,r);return r
 def prod(name,slug,category='Ghế băng',**extra):
  data=dict(id=slug,name=name,slug=slug,description='',category=category,status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]);data.update(extra);s,r=req('POST','/admin/products',data);assert s<300,(s,r);return r
 def products():return get('/admin/products')
 def current(id):return next(x for x in products() if x['id']==id)
 def upd(id,**kw):
  r=current(id);data={k:r[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in r};data.update(preserve_variants=bool(r['variants']),variants=[]);data.update(kw);return req('PUT','/admin/products/'+id,data)
 def iserr(r,code):return r[0]>=400 and code in str(r[1])
 def public(id):return id in guest.request.get(A+'/catalog/products').text()

 def expecterr(n,r,code,extra=True):check(n,iserr(r,code) and extra,code,r)
 def dim(id,rev,defs):
  return req('PUT','/admin/products/'+id+'/dimensions',dict(revision=rev,dimensions=defs))
 def preview(id):return req('POST','/admin/products/'+id+'/combinations/preview',{})
 def gen(id,rev,selected):return req('POST','/admin/products/'+id+'/combinations/generate',dict(revision=rev,selected=selected))
 def gallery(id,rev,media):return req('PUT','/admin/products/'+id+'/gallery',dict(revision=rev,media=media))
 def variant(id,vid,rev,**kw):return req('PUT','/admin/products/'+id+'/typed-variants/'+vid,dict(revision=rev,**kw))
 def schema(id):return get('/admin/products/'+id+'/dimensions')
 def img():return dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='QA photo',primary_image=True)
 # authentic browser login; normal request contracts observed in round2 and verified against real endpoint
 def fixture(id,category='Ghế băng',defs=None):
  prod('QA '+id,id,category);dd=dim(id,0,defs or []);assert dd[0]<300,dd
  return preview(id)[1]
 def publish(id):return upd(id,status='published')

 def fixed(id,df,refvalue,rev):return req('PUT','/admin/products/'+id+'/fixed-values/'+df,dict(value=refvalue,revision=rev))
 def expected_err(r,code):return r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')==code



 def listen(r):
  if '/api/v1/admin/' not in r.url or r.request.method=='GET' or '/session' in r.url:return
  try:j=r.json()
  except:j=r.text()
  evidence.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=j));print('UI',str(evidence[-1])[:750],flush=True)
 p.on('response',listen)

 def observe_page(page,route,name):
  observed=[]
  def trace(r):
   if '/api/v1/' not in r.url or '/session' in r.url or r.request.method!='GET':return
   try:d=r.json()
   except:d=r.text()
   observed.append({'method':'GET','path':r.url.split('/api/v1')[-1],'status':r.status,'response':d})
  page.on('response',trace);nav(page,route);page.wait_for_timeout(1200)
  controls=page.locator('input,select,textarea,button,a,[role=tab]').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0).map(e=>({tag:e.tagName,type:e.type,label:e.labels?.[0]?.innerText||e.getAttribute("aria-label")||e.innerText,href:e.getAttribute("href")}))')
  txt=body(page);page.screenshot(path=str(D/(name+'.png')),full_page=True);page.remove_listener('response',trace)
  return {'route':route,'controls':controls,'text':txt,'observed':observed}
 def residual():
  id='qa-r10-residual-model004';prod('QA Warranty Boundary Model',id)
  size=ref('definition','r10-residual-size','QA residual size',value_kind='enum');opt=ref('option','r10-residual-m','QA M',parent_id=size['id']);length=ref('definition','r10-residual-length','QA residual length',value_kind='number',unit='mm',unit_family='length');pack=ref('pack','r10-residual-pack','QA residual Pack',selling_unit='box',quantity=3,base_unit='piece');pdf=ref('definition','r10-residual-pack-def','QA fixed Pack',value_kind='master_reference',target_kind='pack')
  assert upd(id,description='QA catalog description before stock change')[0]<300
  assert fixed(id,pdf['id'],pack['id'],current(id)['revision'])[0]<300
  assert fixed(id,length['id'],{'amount':200,'unit':'mm'},current(id)['revision'])[0]<300
  assert dim(id,0,[dict(definition_id=size['id'],role='size',values=[opt['id']])])[0]<300
  pv=preview(id)[1];g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[img()])[0]<300
  assert variant(id,vid,preview(id)[1]['revision'],price_vnd=115000,stock=4,active=True,default_variant_id=vid)[0]<300;assert publish(id)[0]<300
  a=observe_page(p,'admin/products/'+id,'warranty-admin-full')
  for x in p.get_by_role('button',name='Thuộc tính kỹ thuật & ảnh',exact=True).all():x.click();p.wait_for_timeout(350)
  a['expanded_controls']=p.locator('input,select,textarea,button,a,[role=tab]').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0).map(e=>({tag:e.tagName,type:e.type,label:e.labels?.[0]?.innerText||e.getAttribute("aria-label")||e.innerText,href:e.getAttribute("href")}))')
  a['expanded_text']=body(p);p.screenshot(path=str(D/'warranty-admin-expanded.png'),full_page=True)
  pg=guest.new_page();ub=observe_page(pg,'products/'+id,'warranty-public')
  for label in ['Hỗ trợ sau mua và đổi trả','Thông tin sản phẩm']:
   t=pg.get_by_text(label,exact=True)
   if t.count():t.first.click();pg.wait_for_timeout(350)
  ub['expanded_text']=body(pg);pg.screenshot(path=str(D/'warranty-public-expanded.png'),full_page=True)
  def actual_state():
   return {'aggregate':current(id),'fixed_values':get('/admin/products/'+id+'/fixed-values'),'dimensions':get('/admin/products/'+id+'/dimensions'),'gallery':get('/admin/products/'+id+'/gallery'),'variants':get('/admin/products/'+id+'/typed-variants'),'public':guest.request.get(A+'/catalog/products/'+id).json()}
  before=actual_state();rr=variant(id,vid,preview(id)[1]['revision'],price_vnd=115000,stock=2,active=True);after=actual_state()
  def essentials(x):
   agg=x['aggregate'];return {k:agg.get(k) for k in ['id','name','slug','category','description','image','status','default_variant_id']}
  unchanged=essentials(before)==essentials(after) and before['fixed_values']==after['fixed_values'] and before['gallery']['media']==after['gallery']['media'] and before['dimensions']['dimensions']==after['dimensions']['dimensions']
  vv0=next(v for v in before['variants']['variants'] if v['variant_id']==vid);vv1=next(v for v in after['variants']['variants'] if v['variant_id']==vid)
  check('MODEL004 observable commercial vs authored data',rr[0]<300 and vv0['stock']==4 and vv1['stock']==2 and unchanged and vv0['sku']==vv1['sku'] and vv0['canonical']==vv1['canonical'],'stock-only supported commerce edit changes stock without touching authored content, references, dimensions/gallery/default/identity',[rr,vv0,vv1,unchanged])
  listres=guest.request.get(A+'/catalog/products').json()
  def locate_product(x):
   if isinstance(x,dict):
    if x.get('id')==id or x.get('slug')==id:yield x
    for v in x.values():yield from locate_product(v)
   elif isinstance(x,list):
    for v in x:yield from locate_product(v)
  owned_list=list(locate_product(listres))
  public_detail=after['public'];pv=next(v for v in public_detail.get('variants',[]) if v.get('id')==vid)
  selection=pv.get('typed_selection',{});rrpub=guest.request.post(A+'/catalog/products/'+id+'/resolve',data={'dimensions':selection});resolved=rrpub.json()
  operational_names={'stock','inventory','warehouse','order','purchase_limit','purchase_limits','warranty_claim','warranty_claims','stock_count','order_id','warehouse_id'}
  def exposed(d,path=''):
   if isinstance(d,dict):
    for k,v in d.items():
     q=path+'/'+k
     if k.lower() in operational_names:yield (q,v)
     yield from exposed(v,q)
   elif isinstance(d,list):
    for i,v in enumerate(d):yield from exposed(v,path+'/'+str(i))
  scope={'list_product':owned_list,'detail':public_detail,'resolve':resolved};leaks={k:list(exposed(v)) for k,v in scope.items()}
  note('MODEL004 public operational fields','PASS' if owned_list and rrpub.status==200 and not any(leaks.values()) else 'FAIL','Section 22: list/detail/resolve exclude operational fields; direct normal observed public resolver contract',{'status':rrpub.status,'list_match':len(owned_list),'operational_fields':leaks,'admin_aggregate_stock':after['aggregate'].get('stock')})
  keys={'admin_aggregate':sorted(before['aggregate'].keys()),'admin_typed_variant':sorted(vv0.keys()),'public_top':sorted(before['public'].keys()),'public_model':sorted(before['public'].get('model',{}).keys()),'public_variant':sorted(before['public'].get('variants',[{}])[0].keys())}
  controls=a['controls']+a['expanded_controls'];war=[x for x in controls if re.search('bảo hành|warranty',str(x.get('label') or ''),re.I)]
  note('MODEL004 exact residual warranty','PARTIAL','Explicit ProductModel warranty summary authoring field/operation and full internal operational ownership not assumed','Visible matching authoring controls '+str(war)+'; public expanded content '+ub['expanded_text'][-1100:]+'; exposed keys '+str(keys))
  (D/'residual-visible.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','admin':a,'public':ub,'state_keys':keys,'before':before,'after':after,'warranty_related_admin_controls':war,'observe_content_separation':unchanged,'public_list_product':owned_list,'public_resolution':resolved,'public_operational_field_paths':leaks},ensure_ascii=False,indent=2))
 task('MODEL004 residual',residual)
 (D/'residual-result.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))
