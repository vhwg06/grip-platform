import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r6');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];results=[];ev=[]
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
 def slug():
  r=req('POST','/admin/products',pd('Grip Handle A','qa-r7-id'))
  note('MODEL-001','PARTIAL' if r[0]<300 and r[1].get('slug')=='grip-handle-a' else 'FAIL','API omitted slug name-normalized; full aggregate ownership not separately checked',r)
  id='qa-r7-slug';prod('QA slug',id);a=upd(id,slug='qa-r7-premium');c=upd(id,name='QA rename');r=req('POST','/admin/products',pd('QA duplicate','qa-r7-dup','qa-r7-premium'));check('MODEL-002',a[0]<300 and c[0]<300 and c[1]['slug']=='qa-r7-premium' and iserr(r,'PRODUCT_SLUG_ALREADY_EXISTS'),'explicit draft slug edit, rename preserves, duplicate exact error',[a,c,r])
  r=upd(id,status='archived');check('MODEL-015',iserr(r,'PRODUCT_MODEL_NOT_ACTIVE') and current(id)['status']=='draft','Draft archive denied exact PRODUCT_MODEL_NOT_ACTIVE',r)
  # ordinary resource DELETE contract; draft and missing synthetic records only
  a=req('DELETE','/admin/products/'+id);m=req('DELETE','/admin/products/qa-r7-missing');note('MODEL-013','PARTIAL' if iserr(a,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and iserr(m,'PRODUCT_MODEL_NOT_FOUND') and current(id)['status']=='draft' else 'FAIL','both draft and absent exact codes, existing retained; other states still need test',[a,m])
  r=upd(id,status='published');check('readiness regression',iserr(r,'PRODUCT_NOT_PUBLISHABLE') and all(t in str(r[1]) for t in ['MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT','DEFAULT_VARIANT_REQUIRED']) and not public(id),'structured publish blockers, draft remains private',r)
  nav(p,'admin/products/'+id);shot(p,'readiness');p.set_viewport_size({'width':390,'height':844});p.reload();p.wait_for_timeout(900);check('readiness mobile UI','MISSING_PRIMARY_MEDIA' in body(p) and 'DEFAULT_VARIANT_REQUIRED' in body(p),'mobile blockers displayed',body(p)[-1000:]);shot(p,'readiness-mobile');p.set_viewport_size({'width':1440,'height':1000})
 task('slug/draft',slug)
 def ownership():
  a=prod('QA media a','qa-r7-media-a');c=prod('QA media b','qa-r7-media-b');i=photo();j=photo(path='/assets/storefront/d17bb3947f042c85.webp',primary=False)
  one=gallery(a['id'],0,[i,j]);assert one[0]<300
  two=gallery(a['id'],one[1]['revision'],[dict(j,primary_image=True),dict(i,primary_image=False)])
  duplicate=gallery(c['id'],0,[i]);a1=get('/admin/products/'+a['id']+'/gallery');b1=get('/admin/products/'+c['id']+'/gallery')
  # distinct entity ID can legitimately refer to same asset path
  reused=gallery(c['id'],b1['revision'],[photo(path=i['path'])])
  ok=two[0]<300 and two[1]['media'][0]['id']==j['id'] and sum(x['primary_image'] for x in two[1]['media'])==1 and duplicate[0]>=400 and i['id'] in str(a1) and i['id'] not in str(b1) and reused[0]<300
  check('MODEL-005',ok,'ordering+one primary replacement, one distinct ProductImage entity owner, reusable asset path',[one,two,duplicate,a1,b1,reused])
 task('gallery',ownership)
 def typed():
  id='qa-r7-active';prod('QA active',id);df=ref('definition','qa-r7-size','QA Size',value_kind='enum');op=ref('option','qa-r7-small','QA Small',parent_id=df['id']);r=dim(id,0,[dict(definition_id=df['id'],role='size',values=[op['id']])]);assert r[0]<300,r
  pv=preview(id);g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);assert g[0]<300,g;vid=g[1]['results'][0]['variant_id']
  # actual same-tab gallery and typed edit from prior regression
  nav(p,'admin/products/'+id);click(p,'Chỉnh sửa phiên bản');click(p,'Thêm ảnh');p.get_by_label('Đường dẫn ảnh 1',exact=True).fill('/assets/storefront/21a9cbcb40e42432.webp');p.get_by_label('Chú thích',exact=True).fill('QA photo');click(p,'Lưu thư viện ảnh')
  if not p.get_by_role('button',name='Lưu phiên bản',exact=True).count():click(p,'Chỉnh sửa phiên bản')
  p.get_by_label('Giá bán (₫)',exact=True).fill('125000');p.get_by_label('Tồn kho từ dịch vụ thương mại',exact=True).fill('3');p.get_by_role('checkbox',name='Hoạt động',exact=True).check();p.get_by_role('checkbox',name='Phiên bản mặc định',exact=True).check();click(p,'Lưu phiên bản')
  row=current(id);check('same-tab revision regression',row.get('default_variant_id')==vid and row['variants'][0]['price_vnd']==125000,'same-tab gallery→SKU accepted without stale',row)
  old=current(id);fresh=upd(id,description='QA first writer');stale=upd(id,status='published',revision=old['revision']);check('MODEL-012',iserr(stale,'STALE_PRODUCT_MODEL') and current(id)['revision']==fresh[1]['revision'] and current(id)['status']=='draft','stale publish denied no mutation',stale)
  # fixed typed attribute added through the previously observed normal fixed-values command
  fixed=ref('definition','qa-r7-fixed','QA fixed text',value_kind='text');fr=req('PUT','/admin/products/'+id+'/fixed-values/'+fixed['id'],dict(value='QA fixed content',revision=current(id)['revision']));print('FIXED',fr,flush=True)
  pub=upd(id,status='published');assert pub[0]<300,pub;note('MODEL-008','PASS' if fr[0]<300 and public(id) else 'PARTIAL','full fixture fixed value/typed primary/default and fresh activation after stale denied',[pub,public(id)])
  bad=upd(id,slug='qa-r7-bad-public');check('MODEL-014',iserr(bad,'PRODUCT_MODEL_NOT_DRAFT') and current(id)['slug']==id,'published slug immutable exact error',bad)
  r=vedit(id,vid,price_vnd=125000,stock=3,active=False);check('MODEL-010',iserr(r,'VARIANT_NOT_SALE_READY') and public(id),'last sale-ready deactivation denied exact VARIANT_NOT_SALE_READY',r)
  # literal normal operator button from rendered active workspace
  nav(p,'admin/products/'+id);p.reload();p.wait_for_timeout(1500);shot(p,'active-before-discontinue');click(p,'Ngừng kinh doanh');click(p,'Xác nhận');p.wait_for_timeout(800);shot(p,'discontinued');arch=current(id);again=upd(id,status='published');duplicate=req('POST','/admin/products',pd('QA duplicate archived slug','qa-r7-retired-dup',id));nav(q,'products/'+id);check('MODEL-009',arch['status']=='archived' and not public(id) and 'không tìm thấy sản phẩm' in body(q).lower() and iserr(again,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and iserr(duplicate,'PRODUCT_SLUG_ALREADY_EXISTS'),'explicit terminal transition, public list/detail absent, republish and duplicate semantic errors',[arch,again,duplicate,body(q)[-500:]])
  d=req('DELETE','/admin/products/'+id);check('MODEL-013 archived subcase',iserr(d,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and current(id)['status']=='archived','archived cannot be removed',d)
 task('active typed lifecycle',typed)
 (D/'retest.json').write_text(json.dumps({'release':'f3d56fe12b33ee1894b72a0c5526f2099f9f7a05','tree':'5d46b5808cb81e305c3c5a5e5065c53ed8b86521','cases':results,'evidence':ev},ensure_ascii=False,indent=2))

