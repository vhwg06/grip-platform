import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r5'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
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


 def identity_exact():
  id='qa-r8-owned';r=req('POST','/admin/products',dict(id=id,name='Grip Handle A',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]));assert r[0]<300
  dup=req('POST','/admin/products',dict(id='qa-r8-owned-copy',name='QA copy',slug='grip-handle-a',category='Ghế băng',status='draft',price_vnd=0,stock=0,variants=[]))
  txt=ref('definition','r8-own-text','QA Owned text',value_kind='text');size=ref('definition','r8-own-size','QA owned size',value_kind='enum');o=ref('option','r8-own-m','QA M',parent_id=size['id']);assert fixed(id,txt['id'],'QA aggregate',current(id)['revision'])[0]<300
  assert upd(id,description='QA owned description')[0]<300;assert dim(id,0,[dict(definition_id=size['id'],role='size',values=[o['id']])])[0]<300
  pv=preview(id)[1];g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];gg=gallery(id,0,[img()]);assert gg[0]<300
  # Explicitly set default only after current variant becomes sale-ready
  assert variant(id,vid,preview(id)[1]['revision'],price_vnd=125000,stock=3,active=True,default_variant_id=vid)[0]<300
  nav(p,'admin/products/'+id);p.wait_for_timeout(1200);txt=body(p);c=current(id)
  check('SC-GREEN-MODEL-001',r[1]['status']=='draft' and r[1]['slug']=='grip-handle-a' and expected_err(dup,'PRODUCT_SLUG_ALREADY_EXISTS') and c['category']=='Ghế băng' and c['description']=='QA owned description' and c['default_variant_id']==vid and 'QA aggregate' in txt and 'QA owned size' in txt and 'QA M' in txt and len(get('/admin/products/'+id+'/gallery')['media'])==1,'new no-slug normalized unique draft independently owns category, content, dimensions, gallery, default/variant',[r,dup,c,txt[-2200:]])
  assert publish(id)[0]<300;d=req('DELETE','/admin/products/'+id);check('SC-GREEN-MODEL-013 active subcase',expected_err(d,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and current(id)['status']=='published' and public(id),'active delete denied still public',d)
  g2=gallery(id,gg[1]['revision'],[]);check('SC-GREEN-MODEL-011',expected_err(g2,'MISSING_PRIMARY_MEDIA') and current(id)['status']=='published' and public(id),'last primary remove refused unchanged public',g2)
 task('identity owned lifecycle',identity_exact)
 def invalid_default():
  id='qa-r8-expdefault';df=ref('definition','r8-default-size','QA default size',value_kind='enum');o=ref('option','r8-default-m','QA M',parent_id=df['id']);pv=fixture(id,'Ghế băng',[dict(definition_id=df['id'],role='size',values=[o['id']])]);g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[img()])[0]<300
  r=variant(id,vid,preview(id)[1]['revision'],price_vnd=0,stock=1,active=True);assert r[0]<300
  # Legitimate attempt to select zero-priced default; no persistence bypass if domain guards early.
  v=variant(id,vid,preview(id)[1]['revision'],price_vnd=0,stock=1,active=True,default_variant_id=vid)
  if v[0]<300:
   p=publish(id);check('SC-GREEN-MODEL-016','DEFAULT_VARIANT_NOT_SALE_READY' in str(p[1]) and current(id)['status']=='draft','default zero not sale-ready publish denied',p)
  else:note('SC-GREEN-MODEL-016','BLOCKED','required given zero priced explicit default cannot form via normal supported edit',v)
  if current(id)['default_variant_id'] is None:
   assert variant(id,vid,preview(id)[1]['revision'],price_vnd=125000,stock=1,active=True)[0]<300
   r=publish(id);check('SC-GREEN-MODEL-006',expected_err(r,'PRODUCT_NOT_PUBLISHABLE') and 'DEFAULT_VARIANT_REQUIRED' in str(r[1]) and current(id)['status']=='draft','primary + positive active variant, no explicit default => semantic issue',r)
 task('default readiness',invalid_default)
 def missing_name():
  id='qa-r8-missing-name';base=prod('QA initially valid',id)
  r=upd(id,name='',category='QA Missing Category')
  if r[0]>=400:
   note('SC-GREEN-MODEL-007','BLOCKED','Given draft missing name and invalid Category not establishable through normal mutation; no persistence bypass',[r,current(id)])
  else:
   pub=publish(id);note('SC-GREEN-MODEL-007','PARTIAL','readiness four blockers and structured issues; persistence property unobservable by black-box',pub)
 task('invalid name-category protective guard',missing_name)
 def historical_master_variant():
  mat=ref('material','r8-history-mat','QA history material');fin=ref('finish','r8-history-fin','QA history finish',swatch='/assets/storefront/21a9cbcb40e42432.webp');pack=ref('pack','r8-history-pack','QA history pack',selling_unit='box',quantity=4,base_unit='piece');fixeddf=ref('definition','r8-history-fixed','QA fixed material',value_kind='master_reference',target_kind='material');dimdf=ref('definition','r8-history-dim','QA dimension material',value_kind='master_reference',target_kind='material')
  a='qa-r8-history-a';b='qa-r8-history-b';c='qa-r8-history-c';prod('QA historical fixed',a);prod('QA historical variant',b);prod('QA future new',c);assert fixed(a,fixeddf['id'],mat['id'],current(a)['revision'])[0]<300
  dimr=dim(b,0,[dict(definition_id=dimdf['id'],role='other',values=[mat['id']])]);assert dimr[0]<300,dimr
  pv=preview(b)[1];g=gen(b,pv['revision'],[pv['rows'][0]['selection']]);assert g[0]<300,g
  bpage=ctx.new_page();nav(bpage,'admin/products/'+b);oldb=body(bpage);apage=ctx.new_page();nav(apage,'admin/products/'+a);olda=body(apage)
  mr=next(x for x in get('/admin/references') if x['id']==mat['id']);off=req('PUT','/admin/references/'+mat['id'],dict(mr,active=False))
  inactive=fixed(c,fixeddf['id'],mat['id'],current(c)['revision']);wrong=fixed(c,fixeddf['id'],fin['id'],current(c)['revision']);missing=fixed(c,fixeddf['id'],str(uuid.uuid4()),current(c)['revision'])
  dupe=req('POST','/admin/references',dict(mat,id='',code='r8-history-dupe',revision=0));m2=next(x for x in get('/admin/references') if x['id']==mat['id']);kind=req('PUT','/admin/references/'+mat['id'],dict(m2,kind='finish'))
  apage.reload();bpage.reload();apage.wait_for_timeout(1000);bpage.wait_for_timeout(1000);at=body(apage);bt=body(bpage);bdiag=preview(b)
  fields_clear=not any(k in x for x in [mat,fin,pack] for k in ['stock','inventory','quantity_price','quantity_pricing'])
  ok=expected_err(inactive,'MASTER_INACTIVE') and expected_err(wrong,'MASTER_KIND_MISMATCH') and expected_err(missing,'MASTER_NOT_FOUND') and dupe[0]>=400 and kind[0]>=400 and 'QA history material' in at and 'QA history material' in bt and g[1]['results'][0]['variant_id'] in str(bdiag) and pack['selling_unit']=='box' and pack['quantity']==4 and pack['base_unit']=='piece' and fin['swatch'] and fields_clear
  check('SC-GREEN-MASTER-008',bool(ok),'three kinds typed, own fixed and Variant historical references, exact incorrect/inactive/missing, name uniqueness/kind immutable, no inventory/quantity pricing fields',[off,inactive,wrong,missing,dupe,kind,at[-1200:],bt[-1500:],bdiag])
 task('master historical variant reference',historical_master_variant)
 (D/'model-extra.json').write_text(json.dumps({'release':'c77dfa8019f375379ccb747024e72a135740a651','cases':verdict,'evidence':evidence},indent=2,ensure_ascii=False))
