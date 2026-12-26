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

 net=[]
 def observe(r):
  if '/api/v1/admin/' not in r.url or r.request.method=='GET' or '/session' in r.url:return
  try:val=r.json()
  except:val=r.text()
  x=dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=val);net.append(x);print('UIRESP',str(x)[:900],flush=True)
 p.on('response',observe)
 def make(id,category='Ghế băng'):
  size=ref('definition',id+'-size','QA Size '+id,value_kind='enum')
  opt1=ref('option',id+'-m','QA M',parent_id=size['id'])
  opt2=ref('option',id+'-l','QA L',parent_id=size['id'])
  ds=[dict(definition_id=size['id'],role='size',values=[opt1['id'],opt2['id']])]
  pv=fixture(id,category,ds)
  ga=gen(id,pv['revision'],[x['selection'] for x in pv['rows']]);assert ga[0]<300,ga
  vids=[x['variant_id'] for x in ga[1]['results']]
  g=gallery(id,0,[img()]);assert g[0]<300,g
  return size,opt1,opt2,ds,vids,g
 def lifecycle():
  id='qa-r6-life';size,o1,o2,ds,vid,g=make(id)
  rv=preview(id)[1];v=variant(id,vid[0],rv['revision'],price_vnd=0,stock=1,active=True,default_variant_id=vid[0]);print('zero-default',v,flush=True)
  # actual draft default zero may be rejected before it is configured; no artificial backend manipulation
  if v[0]<300:
   r=publish(id);expecterr('SC-GREEN-MODEL-016',r,'DEFAULT_VARIANT_NOT_SALE_READY',current(id)['status']=='draft')
  else:note('SC-GREEN-MODEL-016','BLOCKED','draft explicit default zero price precondition','setting zero default rejected '+str(v))
  for i,vidi in enumerate(vid):
   rv=preview(id)[1];kw=dict(price_vnd=120000+i*30000,stock=2,active=True)
   if i==0:kw['default_variant_id']=vidi
   assert variant(id,vidi,rv['revision'],**kw)[0]<300
  assert publish(id)[0]<300
  rv=preview(id)[1];r=variant(id,vid[0],rv['revision'],price_vnd=120000,stock=2,active=False)
  rv=preview(id)[1];set2=variant(id,vid[1],rv['revision'],price_vnd=150000,stock=2,active=True,default_variant_id=vid[1])
  rv=preview(id)[1];r2=variant(id,vid[0],rv['revision'],price_vnd=120000,stock=2,active=False)
  check('SC-GREEN-VARIANT-010',r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')=='DEFAULT_VARIANT_NOT_SALE_READY' and set2[0]<300 and r2[0]<300 and current(id)['default_variant_id']==vid[1],'cannot disable default until replacement, then old allowed',[r,set2,r2,current(id)])
  # exact UI normal discontinuation; wait loaded and inspect body, not only buttons
  nav(p,'admin/products/'+id);p.reload();p.wait_for_timeout(1400);print('LIFE BODY',body(p)[-1700:],p.get_by_role('button').all_text_contents(),flush=True);p.screenshot(path=str(D/'active-lifecycle.png'),full_page=True)
  buttons=p.get_by_role('button').all_text_contents()
  normal=next((x for x in buttons if 'Ngừng' in x and 'dùng' not in x),None)
  if normal:
   bclick(p,normal);bclick(p,'Xác nhận')
   ended=current(id);again=publish(id);dup=req('POST','/admin/products',dict(id='qa-r6-other',name='QA other',slug=id,category='Ghế băng',status='draft',price_vnd=0,stock=0,variants=[]))
   detail=guest.new_page();nav(detail,'products/'+id)
   check('SC-GREEN-MODEL-009',not public(id) and 'không tìm' in body(detail).lower() and isinstance(again[1],dict) and again[1].get('error')=='INVALID_PRODUCT_LIFECYCLE_TRANSITION' and isinstance(dup[1],dict) and dup[1].get('error')=='PRODUCT_SLUG_ALREADY_EXISTS','explicit terminal lifecycle, no detail/public/list, reserve slug',[ended,again,dup,body(detail)[-600:]])
  else:note('SC-GREEN-MODEL-009','BLOCKED','ordinary lifecycle UI',body(p)[-1300:])
 task('active lifecycle',lifecycle)
 def draft_and_variant():
  id='qa-r6-manu';size,o1,o2,ds,vid,g=make(id)
  nav(p,'admin/products/'+id);bclick(p,'Xem trước tổ hợp');print('VARIANT EXACT',body(p)[-2400:],p.get_by_role('button').all_text_contents(),flush=True)
  # actual existing combination and inactive option metadata
  updated=req('PUT','/admin/references/'+o1['id'],dict(o1,name='QA M updated',position=3))
  off=req('PUT','/admin/references/'+o1['id'],dict(updated[1],active=False))
  old=preview(id);print('AFTER OFF',old,flush=True)
  # exact historical option removal refusal
  delete=req('DELETE','/admin/references/'+o1['id'])
  note('SC-GREEN-MASTER-006','PARTIAL','new inactive/missing denied, historical reads and hard delete semantic code', [off,old,delete])
  # cross-scope from actual technical controls UI
  nav(p,'admin/products/'+id);print('TECH UI',body(p)[-1600:],p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,35)'),flush=True)
  # normal fixed selection UI available even for assigned dimension; inspect practical conflict
  s=p.get_by_label('Định nghĩa thuộc tính',exact=True)
  if s.count():s.select_option(label=size['name']);print('FIXED-AFTER',body(p)[-1400:],flush=True)
  # attempt mark definition technical, expect conflict if existing dimension same definition
  cb=p.get_by_role('checkbox',name=size['name'],exact=True)
  if cb.count():
   cb.check();bclick(p,'Lưu thuộc tính kỹ thuật');record=net[-1] if net else None;print('TECH-RESPONSE',record,flush=True)
 task('additional typed',draft_and_variant)
 def operator():
  nav(p,'admin/customers');p.get_by_text('QA Customer',exact=True).first.click();p.wait_for_timeout(700);bclick(p,'Chỉnh sửa');p.get_by_label('Tên hiển thị',exact=True).fill('QA Customer Edited');bclick(p,'Lưu');p.reload();p.wait_for_timeout(1200);check('ACC-ADM-CUS-004 operator edit persistence','QA Customer Edited' in body(p),'permitted operator name change persists on reload',body(p)[-800:]);bclick(p,'Vô hiệu hóa');print('DISABLE',body(p)[-1200:],p.get_by_role('button').all_text_contents(),flush=True)
  if p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
  else:
   btn=p.get_by_role('button',name=re.compile('Vô hiệu hóa'));print('DISBTN',btn.count(),flush=True)
   if btn.count():btn.last.click();p.wait_for_timeout(500)
  print('AFTERDIS',body(p)[-1200:],p.get_by_role('button').all_text_contents(),flush=True);p.screenshot(path=str(D/'customer-disabled.png'),full_page=True)
  for t in p.get_by_role('button').all_text_contents():
   if t in ['Kích hoạt lại','Kích hoạt','Khôi phục','Bật lại']:bclick(p,t);break
  if p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
  p.reload();p.wait_for_timeout(1000);note('ACC-ADM-CUS-005','PARTIAL','current state valid actions/explained consequences/refresh, customer session consequences not yet checked',body(p)[-800:])
 task('operator G24',operator)
 (D/'batch3.json').write_text(json.dumps({'release':'acf89a0fc854db565cd49e562d9ab06cfadf5f53','cases':verdict,'evidence':evidence+net},indent=2,ensure_ascii=False))
