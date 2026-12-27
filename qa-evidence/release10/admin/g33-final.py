import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r7-extended'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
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




 import secrets
 def safe_record(r):
  if '/api/v1/admin/' not in r.url or '/session' in r.url or r.request.method=='GET':return
  try:out=r.json()
  except:out=r.text()
  try:
   payload=json.loads(r.request.post_data or '{}')
   def redact(x):
    if isinstance(x,dict):return {k:('[redacted]' if 'password' in k.lower() or 'secret' in k.lower() else redact(v)) for k,v in x.items()}
    if isinstance(x,list):return [redact(v) for v in x]
    return x
   payload=redact(payload);out=redact(out)
  except:payload='[not retained]'
  evidence.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=payload,response=out))
 p.on('response',safe_record)
 def staff():
  nav(p,'admin/access');rows=get('/admin/staff-principals');customers=get('/admin/accounts');print('ACCESS UI',body(p),p.locator('a[href]').evaluate_all('(es)=>es.map(x=>[x.innerText,x.getAttribute("href")]).filter(x=>x[0])'),flush=True);p.screenshot(path=str(D/'g33-access-separate.png'),full_page=True)
  check('G33 separate admin/customer surface',isinstance(rows,list) and isinstance(customers,list) and not any(x.get('email')==y.get('email') for x in rows for y in customers),'actual distinct account directories, no shared rows',[rows,customers])
  assert sum(x.get('role')=='admin' and x.get('active',True) for x in rows)==1,rows
  p.get_by_text('Thêm tài khoản',exact=True).first.click();p.wait_for_timeout(800)
  print('G33 create controls',p.locator('input,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?[...e.options].map(o=>[o.value,o.text]):null])'),flush=True)
  name='QA G33 Secondary';email='qa-g33-secondary@example.invalid';pwd='Qa-G33-'+secrets.token_urlsafe(18)
  p.get_by_label('Tên hiển thị',exact=True).fill(name);p.get_by_label('Email',exact=True).fill(email);p.get_by_label('Mật khẩu ban đầu').fill(pwd);p.get_by_label('Vai trò').select_option(value='support');bclick(p,'Lưu thay đổi');bclick(p,'Xác nhận');p.wait_for_timeout(1000)
  q=next(x for x in get('/admin/staff-principals') if x.get('email')==email);check('G33 actual separate staff provisioning',q['role']=='support','new synthetic staff support record',q)
  detailurl=p.url;secondary=b.new_context();sp=secondary.new_page();nav(sp,'admin/products');sp.locator('input[type=email]').fill(email);sp.locator('input[type=password]').fill(pwd);bclick(sp,'Đăng nhập');
  try:sp.get_by_text(name,exact=True).first.wait_for(timeout=12000)
  except Exception:print('NEW STAFF UI',body(sp)[-750:],flush=True)
  sp.wait_for_timeout(1000);sres=secondary.request.get(A+'/admin/session');check('G33 real new staff session',sres.status==200 and sres.json().get('role')=='support','new provisioned support can sign in with own credentials',sres.status)
  p.get_by_label('Vai trò').select_option(value='admin');bclick(p,'Lưu thay đổi');bclick(p,'Xác nhận');p.wait_for_timeout(600);q=next(x for x in get('/admin/staff-principals') if x.get('email')==email);check('G33 ordinary supported role promotion',q['role']=='admin','secondary role now privileged',q)
  # Demote secondary via normal operator flow so final original privileged principal remains.
  p.get_by_label('Vai trò').select_option(value='support');bclick(p,'Lưu thay đổi');bclick(p,'Xác nhận');p.wait_for_timeout(700)
  p.locator('select').last.select_option(value='false');bclick(p,'Lưu thay đổi');bclick(p,'Xác nhận');p.wait_for_timeout(700);prior=get('/admin/staff-principals');q=next(x for x in prior if x.get('email')==email);check('G33 non-final staff revoke',q.get('active') is False,'ordinary non-final staff state revoked',q);print('G33 ROLES',prior,flush=True)
  # Open exact original privileged row in dedicated actual admin Access list; no invented endpoints.
  nav(p,'admin/access');p.wait_for_timeout(500);ln=p.locator('a[href*="/admin/access/"]').filter(has_text='QA admin')
  print('G33 admin row links',ln.count(),flush=True)
  if ln.count():ln.first.click()
  else:p.get_by_text('qa-admin@example.test',exact=True).first.click()
  p.wait_for_timeout(750);print('G33 last admin detail',body(p),p.locator('select').evaluate_all('(es)=>es.map(e=>[e.labels?.[0]?.innerText,e.value,e.disabled,[...e.options].map(o=>[o.value,o.text,o.disabled])])'),flush=True);p.screenshot(path=str(D/'g33-last-admin-detail.png'),full_page=True)
  # Last-privileged invariant explicitly shown in actual UI. Attempt normal supported transition only if selectable.
  role=p.get_by_label('Vai trò');opt=role.locator('option[value=support]')
  if role.is_enabled() and opt.count() and not opt.evaluate('(e)=>e.disabled'):
   role.select_option(value='support');bclick(p,'Lưu thay đổi')
   if p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
   p.wait_for_timeout(800);last=evidence[-1] if evidence else None;final=get('/admin/staff-principals')
   check('G33 final privileged demotion denied',last and last['status']>=400 and any(x.get('role')=='admin' and x.get('active',True) for x in final) and 'admin' in str(final),'ordinary final-admin role removal refusal, last privileged principal preserved',[last,body(p)[-1200:],final])
   p.screenshot(path=str(D/'g33-last-admin-error.png'),full_page=True)
  else:note('G33 final privileged demotion','PARTIAL','UI prevents selection, exact backend submit not supplied through normal controls',body(p)[-1000:])
  # On supported state select, ensure ordinary revoke final principal also refused (only if previous role guard preserved).
  p.reload();p.wait_for_timeout(900);state=p.locator('select').last;print('G33 state control',state.locator('option').evaluate_all('(es)=>es.map(e=>[e.value,e.text,e.disabled])'),flush=True)
  if state.count() and state.is_enabled() and state.locator('option[value=false]').count() and not state.locator('option[value=false]').evaluate('(e)=>e.disabled'):
   state.select_option(value='false');bclick(p,'Lưu thay đổi')
   if p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
   p.wait_for_timeout(850);last=evidence[-1];final=get('/admin/staff-principals');check('G33 final privileged revoke denied',last['status']>=400 and any(x.get('role')=='admin' and x.get('active',True) for x in final),'last-admin revoke refused and preserved',[last,body(p)[-900:],final]);p.screenshot(path=str(D/'g33-last-revoke-error.png'),full_page=True)
  else:note('G33 final privileged revoke','PARTIAL','ordinary revoke not exposed/selectable; not forcing unavailable action',body(p)[-750:])
 task('G33 admin access protection',staff)
 (D/'g33-final.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))

