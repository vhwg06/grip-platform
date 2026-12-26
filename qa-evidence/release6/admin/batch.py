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
 # real UI snapshot proving current API connection and schema observed
 def observe(r):
  if '/api/v1/admin/' in r.url and '/session' not in r.url and r.request.method!='GET':
   try: j=r.json()
   except:j=None
   evidence.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=j))
 p.on('response',observe)
 def go(r):nav(p,'admin/'+r)
 go('references');p.get_by_text('Thêm bản ghi',exact=True).first.click();p.wait_for_timeout(500);p.get_by_label('Mã ổn định',exact=True).fill('qa-r6-parent');p.get_by_label('Tên hiển thị',exact=True).fill('QA R6 parent');p.get_by_label('Vị trí',exact=True).fill('11');bclick(p,'Lưu thay đổi');parent=next(x for x in get('/admin/references') if x['code']=='qa-r6-parent')
 def masters():
  child=ref('category','qa-r6-child','QA R6 child',position=12,parent_id=parent['id']);check('SC-GREEN-MASTER-001',child['parent_id']==parent['id'] and child['position']==12 and not any(k in child for k in ['attribute_schema','product_template','publication_rule']),'root/child relationship and ordered category-only vocabulary',child)
  # Edit and delete via standard resource URI observed from actual reference edit UI
  p.get_by_label('Tên hiển thị',exact=True).fill('QA R6 parent updated');bclick(p,'Lưu thay đổi');r=next(x for x in get('/admin/references') if x['id']==parent['id']);print('EDITCONTRACT',evidence[-2],flush=True)
  actual=req('DELETE','/admin/references/'+child['id']);still=any(x['id']==child['id'] for x in get('/admin/references'));check('SC-GREEN-MASTER-003',actual[0]>=400 and still,'Category cannot hard-delete; remains readable',[actual,still])
  types=[]
  for k,kwargs in [('text',{}),('number',dict(unit='mm')),('boolean',{}),('enum',{}),('master_reference',dict(target_kind='material'))]:
   try:types.append(ref('definition','qa-'+k,'QA '+k, value_kind=k,**kwargs))
   except Exception as e:print('kind failure',k,str(e),flush=True)
  note('SC-GREEN-MASTER-004','PARTIAL' if len(types)==5 else 'FAIL','Five definition kinds; numeric unit family, enum option identity, exact target and boolean fields',types)
  enum=next(x for x in types if x['value_kind']=='enum')
  opt=ref('option','qa-opt','QA option',parent_id=enum['id'],position=1,swatch='/assets/storefront/21a9cbcb40e42432.webp')
  newdata=dict(opt,name='QA option updated',position=2,swatch='/assets/storefront/d17bb3947f042c85.webp');r=req('PUT','/admin/references/'+opt['id'],newdata);duplicate=req('POST','/admin/references',dict(opt,id='',revision=0))
  note('SC-GREEN-MASTER-005','PARTIAL' if r[0]<300 and duplicate[0]>=400 else 'FAIL','updated display, unique identity/code and used option immutable',(r,duplicate))
  for kind,kw in [('material',{}),('finish',dict(swatch='/assets/storefront/21a9cbcb40e42432.webp')),('pack',dict(selling_unit='box',quantity=2,base_unit='piece'))]:ref(kind,'qa-ref-'+kind,'QA '+kind,**kw)
  note('SC-GREEN-MASTER-008','PARTIAL','typed master create plus historical inactivity/error invariants','created all three master kinds, full reference checks pending')
 task('master batch',masters)
 def models():
  # Actual API supports the observed ProductModel payload. Omit slug intentionally for normalized create.
  r=req('POST','/admin/products',dict(name='Grip Handle A',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
  if r[0]<300:
   note('SC-GREEN-MODEL-001','PARTIAL','created draft normalized slug and aggregate ownership',r)
  else:check('SC-GREEN-MODEL-001',False,'create without slug, auto-normalize',r)
  model=prod('QA R6 model','qa-r6-model');id=model['id'];change=upd(id,slug='qa-r6-premium');rename=upd(id,name='QA renamed model');dup=req('POST','/admin/products',dict(id='qa-r6-dup',name='QA duplicate',slug='qa-r6-premium',category='Ghế băng',status='draft',price_vnd=0,stock=0,variants=[]))
  check('SC-GREEN-MODEL-002',change[0]<300 and rename[0]<300 and rename[1].get('slug')=='qa-r6-premium' and iserr(dup,'PRODUCT_SLUG_ALREADY_EXISTS'),'Draft slug explicit edit remains after rename; duplicate refused',(change,rename,dup))
  bad=upd(id,status='discontinued');check('SC-GREEN-MODEL-015',iserr(bad,'PRODUCT_MODEL_NOT_ACTIVE') and current(id)['status']=='draft','discontinue draft refused, remains draft',bad)
  d=req('DELETE','/admin/products/'+id);missing=req('DELETE','/admin/products/qa-r6-nonexistent');note('SC-GREEN-MODEL-013','PARTIAL' if iserr(d,'INVALID_PRODUCT_LIFECYCLE_TRANSITION') and iserr(missing,'PRODUCT_MODEL_NOT_FOUND') else 'FAIL','delete rejected in all lifecycle states and missing semantic code',(d,missing))
  # Invalid ordinary edit followed by readiness. Record only observable clauses.
  changed=upd(id,name='',category='QA Missing category');print('bad draft edit',changed,flush=True)
  go('products/'+id);p.screenshot(path=str(D/'invalid-draft.png'),full_page=True)
  note('SC-GREEN-MODEL-007','PARTIAL','all four blocker IDs and issue schema, no persisted percentage, rejection','UI readiness '+body(p)[-1800:])
 task('model identity and lifecycle batch',models)
 # G24 customer scope
 def operator():
  go('customers');p.get_by_text('QA Customer',exact=True).first.click();p.wait_for_timeout(800);print('CUSTOMER',body(p)[-2500:],p.get_by_role('button').all_text_contents(),p.locator('input,textarea,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText])'),flush=True);p.screenshot(path=str(D/'customer-detail.png'),full_page=True)
 task('G24 operator',operator)
 (D/'batch.json').write_text(json.dumps({'release':'acf89a0fc854db565cd49e562d9ab06cfadf5f53','cases':verdict,'evidence':evidence},indent=2,ensure_ascii=False))
