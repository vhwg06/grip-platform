import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r16');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];results=[];ev=[]
def note(n,s,e,a):results.append(dict(id=n,status=s,expected=e,actual=str(a)[:4000]));print(n,s,str(a)[:400],flush=True)
def check(n,ok,e,a):note(n,'PASS' if ok else 'FAIL',e,a)
def task(n,f):
 try:f()
 except Exception as e:note(n,'BLOCKED','complete scenario',str(e))
def body(p):return p.locator('body').inner_text()
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def click(p,t):p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(650)
def login(p,key):
 nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD']);click(p,'Đăng nhập');p.wait_for_timeout(1000)
def shot(p,n):p.screenshot(path=str(D/(n+'.png')),full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);ctx=b.new_context(viewport={'width':1440,'height':1000});guest=b.new_context(viewport={'width':390,'height':844});p=ctx.new_page();q=guest.new_page();p.set_default_timeout(5500);q.set_default_timeout(5500)
 nav(q,'admin/products');check('anonymous identity','Linh Nguyễn' not in body(q) and 'QA admin' not in body(q),'anonymous has no named operator',body(q)[:300]);login(p,'STAFF');p.get_by_text('QA admin',exact=True).first.wait_for(timeout=18000);check('staff name','QA admin' in body(p),'real signed-in identity',body(p)[:300])
 sup=b.new_context(viewport={'width':390,'height':844});sp=sup.new_page();login(sp,'SUPPORT');sp.get_by_text('QA support',exact=True).first.wait_for(timeout=18000);check('support name / role','QA support' in body(sp) and sup.request.get(A+'/admin/products').status==403,'correct role and forbidden catalog',body(sp)[:400])
 api=ctx.request
 def req(m,path,data=None):
  r=api.fetch(A+path,method=m,data=data) if data is not None else api.fetch(A+path,method=m)
  try:x=r.json()
  except:x=r.text()
  if not(m=='GET' and path in ['/admin/products','/admin/references']):ev.append(dict(method=m,path=path,status=r.status,payload=data,response=x))
  print(m,path,r.status,str(x)[:150],flush=True);return r.status,x
 def get(path):return req('GET',path)[1]
 def iserr(r,code):return r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')==code
 def ref(kind,code,name,**kw):
  d=dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,unit_family=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);d.update(kw);r=req('POST','/admin/references',d);assert r[0]<300,r;return r[1]
 def pd(name,id,slug=None,category='Ghế băng'):
  d=dict(id=id,name=name,category=category,status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[])
  if slug is not None:d['slug']=slug
  return d
 def prod(name,id,**kw):
  r=req('POST','/admin/products',pd(name,id,id,**kw));assert r[0]<300,r;return r[1]
 def current(id):return next(x for x in get('/admin/products') if x['id']==id)
 def upd(id,**kw):
  x=current(id);d={k:x[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in x};d.update(preserve_variants=bool(x['variants']),variants=[]);d.update(kw);return req('PUT','/admin/products/'+id,d)
 def photo(i=None,path='/assets/storefront/21a9cbcb40e42432.webp',primary=True):return dict(id=i or str(uuid.uuid4()),path=path,alt='QA synthetic',primary_image=primary)
 def gallery(id,rev,med):return req('PUT','/admin/products/'+id+'/gallery',dict(revision=rev,media=med))
 def dim(id,rev,defs):return req('PUT','/admin/products/'+id+'/dimensions',dict(revision=rev,dimensions=defs))
 def preview(id):return req('POST','/admin/products/'+id+'/combinations/preview',{})[1]
 def gen(id,rev,rows):return req('POST','/admin/products/'+id+'/combinations/generate',dict(revision=rev,selected=rows))
 def vedit(id,vid,**kw):return req('PUT','/admin/products/'+id+'/typed-variants/'+vid,dict(revision=preview(id)['revision'],**kw))
 def public(id):return id in guest.request.get(A+'/catalog/products').text()
 def mut(r):
  if '/api/v1/admin/' in r.url and r.request.method!='GET' and '/session' not in r.url:
   try:x=r.json()
   except:x=r.text()
   ev.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=x))
 p.on('response',mut)

 def readiness_case():
  cat=ref('category','r9-qa-readiness-category','QA readiness category');id='qa-r9-incomplete'
  create=req('POST','/admin/products',pd('',id,id,cat['name']));assert create[0]<300,create
  uri=[]
  def obs(r):
   if '/api/v1/admin/' in r.url and (id in r.url or '/references' in r.url):
    try:v=r.json()
    except:v=r.text()
    if 'readiness' in r.url:uri.append((r.url.split('/api/v1')[-1],r.status,v))
  p.on('response',obs);nav(p,'admin/products/'+id);p.wait_for_timeout(1200);initialui=body(p);shot(p,'valid-category-blank-name')
  beforecat=next(x for x in get('/admin/references') if x['id']==cat['id']);off=req('PUT','/admin/references/'+cat['id'],dict(beforecat,active=False));assert off[0]<300,off
  p.reload();p.wait_for_timeout(1200);revisedui=body(p);shot(p,'all-readiness-blockers');print('OBSERVED READINESS',uri,flush=True)
  current_before=current(id);attempt=upd(id,status='published');current_after=current(id);r=attempt[1];blockers=r.get('issues',[]) if isinstance(r,dict) else []
  expected={'MISSING_NAME','INVALID_CATEGORY','MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT'};required={'code','scope','target_id','section','field','message'}
  codes={x.get('code') for x in blockers};allfields=all(required.issubset(x) for x in blockers);nopct=not any(k in current_after for k in ['percentage','readiness_percentage','percent','readiness_percent'])
  actual_readiness=r.get('readiness',{}) if isinstance(r,dict) else {};projection_ok=actual_readiness.get('ready') is False or actual_readiness.get('is_ready') is False
  print('READINESS EXACT',create,off,attempt,current_before==current_after,nopct,projection_ok,initialui[-800:],revisedui[-1600:],flush=True)
  check('SC-GREEN-MODEL-007 observable contract',iserr(attempt,'PRODUCT_NOT_PUBLISHABLE') and expected.issubset(codes) and allfields and current_before==current_after and current_after['status']=='draft' and not public(id) and all(x in revisedui for x in expected) and 'INVALID_CATEGORY' not in initialui and nopct,'blank-name explicit slug Draft, deactivate formerly valid category, derived blockers/programmatic structure + unchanged draft/private; no percentage field in persisted public admin resource',[attempt,current_before,current_after,uri])
  note('SC-GREEN-MODEL-007 physical nonpersistence','BLOCKED','Physical persistence of percentage cannot be certified through black-box; externally derived behavior and resource fields observed','No direct DB or implementation inspection permitted. Dynamic count recalculation from category change verified in UI.')
  p.set_viewport_size({'width':390,'height':844});p.reload();p.wait_for_timeout(900);check('MODEL007 mobile blockers',all(x in body(p) for x in expected),'all four structured blockers visible at mobile',body(p)[-1600:]);shot(p,'all-readiness-mobile');p.set_viewport_size({'width':1440,'height':1000})
 task('MODEL007',readiness_case)
 def typed_default():
  id='qa-r9-zero-typed';prod('QA default typed',id);df=ref('definition','qa-r9-default-def','QA zero default',value_kind='enum');o=ref('option','qa-r9-default-opt','QA M',parent_id=df['id']);assert dim(id,0,[dict(definition_id=df['id'],role='size',values=[o['id']])])[0]<300
  pp=preview(id);g=gen(id,pp['revision'],[pp['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[photo()])[0]<300
  a=vedit(id,vid,price_vnd=0,stock=2,active=True,default_variant_id=vid);check('MODEL016 typed zero default guard',iserr(a,'DEFAULT_VARIANT_NOT_SALE_READY') and current(id)['default_variant_id'] is None,'assign zero-price default rejected before invalid state',a)
  assert vedit(id,vid,price_vnd=125000,stock=2,active=True,default_variant_id=vid)[0]<300;before=current(id)
  z=vedit(id,vid,price_vnd=0,stock=2,active=True);n=vedit(id,vid,price_vnd=125000,stock=2,active=False);after=current(id)
  check('MODEL016 typed default degradation guard',iserr(z,'DEFAULT_VARIANT_NOT_SALE_READY') and iserr(n,'DEFAULT_VARIANT_NOT_SALE_READY') and before==after,'default price zero or inactive mutation denied on Draft, no state mutation',[z,n,before,after])
 task('typed default guard',typed_default)
 def legacy_default():
  id='qa-r9-zero-legacy';prod('QA default legacy',id);nav(p,'admin/products/'+id);p.wait_for_timeout(800);click(p,'Thêm phiên bản');print('LEGACY CONTROLS',p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.value,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,35)'),p.get_by_role('button').all_text_contents(),body(p)[-1750:],flush=True)
  shot(p,'legacy-controls')
  # UI-based discovery of supported legacy variant editor, avoid unknown/unadvertised APIs.
  fields=p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText])')
  note('MODEL016 legacy guard','PARTIAL','normal legacy editor observed; explicit zero-price default mutation must be tested with supported controls',fields)
 task('legacy default discovery',legacy_default)
 (D/'priority.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','cases':results,'evidence':ev},indent=2,ensure_ascii=False))


