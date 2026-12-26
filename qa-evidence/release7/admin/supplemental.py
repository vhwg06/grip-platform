import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r4');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];results=[];ev=[]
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

 def fixture(id,withvariants=False):
  prod('QA '+id,id);definition=ref('definition',id+'-size','QA Size '+id,value_kind='enum');m=ref('option',id+'-m','QA M',parent_id=definition['id']);l=ref('option',id+'-l','QA L',parent_id=definition['id']);ds=[dict(definition_id=definition['id'],role='size',values=[m['id'],l['id']])]
  assert dim(id,0,ds)[0]<300
  return definition,m,l,ds
 def sku():
  id='qa-r7-skus';df,m,l,ds=fixture(id)
  nav(p,'admin/products/'+id);p.wait_for_timeout(1100);click(p,'Xem trước tổ hợp');p.wait_for_timeout(650);print('SKU CONTROLS',p.get_by_role('button').all_text_contents(),p.locator('input,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null])'),flush=True)
  p.get_by_label('Tổ hợp mới').select_option(label='QA M');p.get_by_label('SKU',exact=True).fill(' ABC-001 ');click(p,'Tạo một phiên bản');p.wait_for_timeout(800);rows=current(id);first=next((x for x in rows['variants'] if x['sku'].lower().strip()=='abc-001'),None)
  print('FIRST SKU',rows,body(p)[-1500:],flush=True)
  click(p,'Xem trước tổ hợp');p.get_by_label('Tổ hợp mới').select_option(label='QA L');p.get_by_label('SKU',exact=True).fill('ABC-001');click(p,'Tạo một phiên bản');p.wait_for_timeout(650)
  dup=ev[-1];check('VARIANT-008 manual creation',first is not None and first['sku']=='abc-001' and dup['status']>=400 and 'SKU_ALREADY_EXISTS' in str(dup['response']) and len(current(id)['variants'])==1,'normal manual SKU assignment trims/lowercases, duplicate refused exact code',[first,dup,current(id)])
  # Existing SKU editor: actual controls observed, no guessing unadvertised API route
  nav(p,'admin/products/'+id);p.reload();p.wait_for_timeout(900);p.get_by_role('button',name='Chỉnh sửa phiên bản',exact=True).first.click();p.wait_for_timeout(450);controls=p.locator('input,textarea,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText])');shot(p,'sku-edit');note('VARIANT-008 existing SKU edit','PARTIAL' if not any(x[1]=='SKU' for x in controls) else 'PASS','existing Variant SKU edit UI if offered, manual creation tested separately',controls)
 task('manual SKU',sku)
 def active_delete():
  id='qa-r7-actdelete';df,m,l,ds=fixture(id);pv=preview(id);r=gen(id,pv['revision'],[pv['rows'][0]['selection']]);assert r[0]<300;vid=r[1]['results'][0]['variant_id'];assert gallery(id,0,[photo()])[0]<300
  r=vedit(id,vid,price_vnd=99000,stock=3,active=True,default_variant_id=vid);assert r[0]<300,r;assert upd(id,status='published')[0]<300
  got=req('DELETE','/admin/products/'+id);check('MODEL-013 active subcase',iserr(got,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and current(id)['status']=='published' and public(id),'active delete refused, remains actual public',got)
 task('active delete',active_delete)
 def exact_remaining():
  id='qa-r7-exactdim';df,m,l,ds=fixture(id);color=ref('definition','qa-r7-color','QA Color',value_kind='enum');red=ref('option','qa-r7-red','QA Red',parent_id=color['id']);blue=ref('option','qa-r7-blue','QA Blue',parent_id=color['id'])
  dims=[dict(definition_id=color['id'],role='finish',values=[red['id'],blue['id']]),ds[0]]
  a=dim(id,preview(id)['revision'],dims);pv=preview(id);assert a[0]<300
  duplicate=dim(id,pv['revision'],dims+[dims[1]])
  orig=sorted(r['canonical'] for r in pv['rows']);reorder=dim(id,pv['revision'],list(reversed(dims)));after=preview(id);check('VARIANT-001',a[0]<300 and iserr(duplicate,'VARIANT_DIMENSION_DUPLICATED') and reorder[0]<300 and orig==sorted(r['canonical'] for r in after['rows']),'ordered dimensions and allowed values, duplicate refusal, display order independent identity',[a,duplicate,reorder,orig,after])
 task('dimension display order',exact_remaining)
 (D/'supplemental.json').write_text(json.dumps({'release':'9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd','cases':results,'evidence':ev},ensure_ascii=False,indent=2))
