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


 def legacy():
  id='qa-r9-legacy-default';prod('QA legacy default',id);assert gallery(id,0,[photo()])[0]<300
  nav(p,'admin/products/'+id);p.wait_for_timeout(900);click(p,'Thêm phiên bản');p.get_by_label('Tên phiên bản',exact=True).fill('QA Legacy variant');p.get_by_label('SKU',exact=True).fill('QA-R9-LEGACY-001');p.get_by_label('Giá bán (₫)',exact=True).fill('0')
  selector=p.locator('select').last;selector.select_option(index=1);before=current(id);click(p,'Lưu thay đổi');zero=ev[-1];state=current(id);shot(p,'legacy-zero-default')
  check('MODEL016 legacy zero default guard',zero['status']>=400 and isinstance(zero['response'],dict) and zero['response'].get('error')=='DEFAULT_VARIANT_NOT_SALE_READY' and state==before,'assign explicit zero-price default in normal legacy editor refused, unchanged draft',[zero,state])
  # Same actual editor remains open after failure; make price positive.
  if not p.get_by_label('Giá bán (₫)',exact=True).count():raise ValueError('legacy editor unavailable after validation')
  p.get_by_label('Giá bán (₫)',exact=True).fill('125000');click(p,'Lưu thay đổi');valid=ev[-1];actual=current(id)
  check('legacy positive default valid',valid['status']<300 and actual['default_variant_id'] is not None and actual['variants'][0]['price_vnd']==125000,'same normal row positive price allowed explicit default',[valid,actual])
  if valid['status']<300:
   p.get_by_label('Giá bán (₫)',exact=True).fill('0');click(p,'Lưu thay đổi');bad=ev[-1];after=current(id);shot(p,'legacy-devalue')
   check('MODEL016 legacy devaluation guard',bad['status']>=400 and isinstance(bad['response'],dict) and bad['response'].get('error')=='DEFAULT_VARIANT_NOT_SALE_READY' and actual==after,'existing legacy default cannot be devalued to zero through ordinary form',[bad,actual,after])
 task('legacy default',legacy)
 (D/'legacy-default.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','cases':results,'evidence':ev},indent=2,ensure_ascii=False))


