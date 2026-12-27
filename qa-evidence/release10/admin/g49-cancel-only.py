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



 def listen(r):
  if '/api/v1/admin/' not in r.url or r.request.method=='GET' or '/session' in r.url:return
  try:j=r.json()
  except:j=r.text()
  evidence.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=j));print('UI',str(evidence[-1])[:750],flush=True)
 p.on('response',listen)



 def cancel_case():
  import datetime,time,zoneinfo
  slug='qa-g49-confirm-cancel';nav(p,'admin/content/new');p.get_by_label('Tiêu đề',exact=True).fill('QA G49 Confirm Cancel');p.get_by_placeholder('vi-du-bai-viet').fill(slug);p.get_by_label('Giới thiệu').fill('QA calm cancel');p.locator('textarea').last.fill('QA content');bclick(p,'Lưu bản nháp')
  now=datetime.datetime.now(zoneinfo.ZoneInfo('Asia/Bangkok'));due=now.replace(second=0,microsecond=0)+datetime.timedelta(minutes=1 if now.second<35 else 2)
  p.get_by_text('Lên lịch',exact=True).first.click();p.wait_for_timeout(450);p.locator('input[type=datetime-local]:visible').first.fill(due.strftime('%Y-%m-%dT%H:%M'));bclick(p,'Lưu lịch')
  if p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
  q0=next(x for x in get('/admin/content') if x['slug']==slug);assert q0['publish_at']
  recorded=datetime.datetime.fromisoformat(q0['publish_at'].replace('Z','+00:00'))
  bclick(p,'Hủy lịch');p.screenshot(path=str(D/'g49-confirm-dialog.png'),full_page=True);bclick(p,'Xác nhận hủy lịch')
  q1=next(x for x in get('/admin/content') if x['slug']==slug);pub=lambda:any(x.get('slug')==slug for x in guest.request.get(A+'/content').json());p.screenshot(path=str(D/'g49-confirmed-cancel.png'),full_page=True)
  check('G49 actual confirmed cancellation',q1['publish_at'] is None and q1['status']=='draft' and not pub(),'pending schedule removed without publishing',[q0,q1])
  samples=[];until=recorded+datetime.timedelta(seconds=12)
  while datetime.datetime.now(datetime.timezone.utc)<until:
   samples.append({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'public':pub()});time.sleep(2)
  q2=next(x for x in get('/admin/content') if x['slug']==slug);check('G49 canceled action not executed after natural old deadline',not any(x['public'] for x in samples) and not pub() and q2['status']=='draft' and q2['publish_at'] is None,'no lifecycle event even past original due',{'old_due':recorded.isoformat(),'now':datetime.datetime.now(datetime.timezone.utc).isoformat(),'row':q2,'samples':samples})
  (D/'g49-cancel-samples.json').write_text(json.dumps(samples,indent=2))
 task('G49 cancel only',cancel_case)
 (D/'g49-cancel-only.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))

