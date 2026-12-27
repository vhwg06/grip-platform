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



 def moderation():
  seen=[]
  def capture(r):
   if r.request.method=='GET' and '/api/v1/admin/' in r.url and '/session' not in r.url:
    try:val=r.json()
    except:val=r.text()
    seen.append({'path':r.url.split('/api/v1')[-1],'status':r.status,'response':val})
  p.on('response',capture);nav(p,'admin/reviews');p.wait_for_timeout(1100);txt=body(p);ctl=p.locator('input,select,button,a').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0).map(e=>[e.tagName,e.type,e.labels?.[0]?.innerText,e.textContent,e.value,e.href])');print('ACTUAL MODERATION GETS',seen,flush=True);endpoint=next(x['path'] for x in seen if 'review' in x['path']);rows=ctx.request.get(A+endpoint);print('G40 moderator UI',txt,ctl,flush=True);p.screenshot(path=str(D/'g40-moderator-queue.png'),full_page=True)
  check('G40 authorized moderator actual queue',rows.status==200 and 'Đánh giá' in txt,'authorized staff sees moderation queue',{'ui':txt,'HTTP':rows.status})
  data=rows.json() if rows.status==200 else None;evidence.append(dict(method='GET',path=endpoint,status=rows.status,response=data));inspect=[v for v in ctl if v[0] in ['INPUT','SELECT']];note('G40 queue filter supported controls','PASS' if any(v[1]=='search' for v in inspect) and any(v[0]=='SELECT' for v in inspect) else 'PARTIAL','observed human-search and filter controls, actual populated filter behavior conditional fixture',[inspect,data])
  support=b.new_context();sp=support.new_page();nav(sp,'admin/products');sp.locator('input[type=email]').fill(os.environ['QA_SUPPORT_EMAIL']);sp.locator('input[type=password]').fill(os.environ['QA_SUPPORT_PASSWORD']);bclick(sp,'Đăng nhập');sp.get_by_text('QA support',exact=True).first.wait_for(timeout=15000);nav(sp,'admin/reviews');sp.wait_for_timeout(900);den=support.request.get(A+endpoint)
  check('G40 ordinary support moderation denial',den.status==403 and ('Tài khoản hỗ trợ' in body(sp) or 'Khách hàng' in body(sp)),'no ordinary support review moderation; actual HTTP403',{'status':den.status,'ui':body(sp)[-650:]});sp.screenshot(path=str(D/'g40-support-denied.png'),full_page=True)
  names=p.locator('a,button').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0).map(e=>e.innerText)')
  check('G40 no private list admin navigation in observed surface',not any(re.search('Danh sách đã lưu|Saved List|Danh sách riêng tư',s,re.I) for s in names),'normal moderation/admin UI does not include Saved List browsing affordance',names)
  entries=data if isinstance(data,list) else next((v for k,v in data.items() if isinstance(v,list) and k in ['items','reviews','rows']),[]) if isinstance(data,dict) else []
  if entries:
   links=p.locator('a[href*="/admin/reviews/"]');print('G40 synthetic queue links',links.count(),flush=True)
   if links.count():
    links.first.click();p.wait_for_timeout(650);note('G40 existing authorized review detail','PARTIAL','actual decision relevant context/actions only, no rewrite/other private exposure, verify existing seed manually',body(p));p.screenshot(path=str(D/'g40-seed-review.png'),full_page=True)
  else:note('G40 populated moderation context and privacy','BLOCKED','authorized decision-relevant seed review required for product/status/context filters, no rewrite, public contact privacy; no workaround G38',{'queue_response':data,'no_hidden_route_probed':True})
 task('G40 review moderation scope',moderation)
 (D/'g40-final.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))
