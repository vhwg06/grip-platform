import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r3'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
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

 def scopes_and_model():
  id='qa-r6-scope';mat=ref('material','qa-r6-mat-scope','QA Scope Material');df=ref('definition','qa-r6-material-scope','Material Scope',value_kind='master_reference',target_kind='material');prod('QA Scope',id)
  assert fixed(id,df['id'],mat['id'],current(id)['revision'])[0]<300
  assert dim(id,0,[])[0]<300
  pv=preview(id)[1];a=dim(id,pv['revision'],[dict(definition_id=df['id'],role='finish',values=[mat['id']])]);pv=preview(id)[1];b=req('PUT','/admin/products/'+id+'/technical-definitions',dict(revision=pv['revision'],definition_ids=[df['id']]))
  nav(p,'admin/products/'+id);p.wait_for_timeout(1100);txt=body(p);check('SC-GREEN-MODEL-003',expected_err(a,'ATTRIBUTE_SCOPE_CONFLICT') and expected_err(b,'ATTRIBUTE_SCOPE_CONFLICT') and 'QA Scope Material' in txt,'both cross-scope commands reject exact code; current Fixed value preserved',[a,b,txt[-1500:]])
 task('initialized fixed scope conflict',scopes_and_model)
 def omitted_slug():
  nav(p,'admin/products/new');p.get_by_label('Tên sản phẩm',exact=True).fill('Grip Handle A');p.get_by_label('Danh mục').first.select_option(index=1)
  print('SLUG FORM',p.get_by_label('Đường dẫn',exact=True).input_value(),flush=True)
  p.get_by_label('Đường dẫn',exact=True).fill('')
  try:bclick(p,'Tạo bản nháp')
  except Exception as e:print('SLUG BLOCK',str(e),flush=True)
  p.wait_for_timeout(900);rows=products();matches=[x for x in rows if x['name']=='Grip Handle A'];note('SC-GREEN-MODEL-001-UI','PARTIAL' if matches and matches[0]['slug']=='grip-handle-a' else 'FAIL','form omitted slug expected generated name-derived unique public slug',[matches,body(p)[-800:]]);p.screenshot(path=str(D/'slug-omitted.png'),full_page=True)
 task('omitted slug through UI',omitted_slug)
 def content():
  id='qa-r6-content';prod('QA typed content',id);df=ref('definition','qa-length','QA Length',value_kind='number',unit='mm',unit_family='length');r=upd(id,description='QA typed catalog description');nav(p,'admin/products/'+id);p.wait_for_timeout(700)
  sel=p.locator('select').filter(has=p.locator('option',has_text='QA Length')).last;sel.select_option(label='QA Length');p.wait_for_timeout(450);print('MEASURE UI',p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(-15)'),flush=True);print('MEASURE TEXT',body(p)[-1600:],flush=True)
  p.screenshot(path=str(D/'measure-ui.png'),full_page=True)
  # normal typed length value in actual UI
  numeric=p.locator('input[type=number]');print('NUM',numeric.count(),numeric.evaluate_all('(es)=>es.map(e=>[e.labels?.[0]?.innerText,e.value])'))
  if p.get_by_label('Giá trị',exact=True).count():
   p.get_by_label('Giá trị',exact=True).fill('200');bclick(p,'Lưu thuộc tính')
  note('SC-GREEN-MODEL-004','PARTIAL','typed content including fixed Pack/measurements/warranty summary and no operational fields; observed description, fixed attributes available; no full warranty/measurement scenario',body(p)[-1400:])
 task('typed model content',content)
 (D/'batch6.json').write_text(json.dumps({'release':'acf89a0fc854db565cd49e562d9ab06cfadf5f53','cases':verdict,'evidence':evidence},indent=2,ensure_ascii=False))
