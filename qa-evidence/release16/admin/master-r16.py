import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r16'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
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

 def master_basic():
  parent=ref('category','r8-master-parent','QA parent category',position=11);child=ref('category','r8-master-child','QA child category',position=12,parent_id=parent['id'])
  check('SC-GREEN-MASTER-001',parent['position']==11 and child['position']==12 and child['parent_id']==parent['id'] and not any(k in child for k in ['attribute_schema','product_template','publication_rule']),'ordered classification-only Category hierarchy',[parent,child])
  r=req('DELETE','/admin/references/'+child['id']);still=any(x['id']==child['id'] for x in get('/admin/references'));check('SC-GREEN-MASTER-003',r[0]>=400 and still,'reference cannot be hard-deleted; still readable',[r,still])
  arr=[]
  for k,opts in [('text',{}),('number',dict(unit='mm',unit_family='length')),('boolean',{}),('enum',{}),('master_reference',dict(target_kind='material'))]:arr.append(ref('definition','r8-master-'+k,'QA master '+k,value_kind=k,**opts))
  op=ref('option','r8-m-opt','QA stable option',parent_id=arr[3]['id']);number=arr[1];boolean=arr[2];master=arr[4]
  check('SC-GREEN-MASTER-004',len(arr)==5 and number['unit']=='mm' and number['unit_family']=='length' and boolean['unit'] is None and boolean['target_kind'] is None and op['parent_id']==arr[3]['id'] and bool(op['id']) and master['target_kind']=='material','all typed definitions, canonical length, boolean nulls, stable child enum ID, valid master target',arr+[op])
 task('master hierarchy typed defs',master_basic)
 def category_history():
  cat=ref('category','r8-active-cat','QA live category');size=ref('definition','r8-category-size','QA size category',value_kind='enum');v=ref('option','r8-cat-m','QA M',parent_id=size['id']);id='qa-r8-cat';pv=fixture(id,cat['name'],[dict(definition_id=size['id'],role='size',values=[v['id']])]);g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[img()])[0]<300
  assert variant(id,vid,preview(id)[1]['revision'],price_vnd=125000,stock=3,active=True,default_variant_id=vid)[0]<300;assert publish(id)[0]<300
  old=next(x for x in get('/admin/references') if x['id']==cat['id']);off=req('PUT','/admin/references/'+cat['id'],dict(old,active=False))
  data=lambda ident,category:dict(id=ident,slug=ident,name='QA invalid assignment',category=category,status='draft',price_vnd=0,stock=0,variants=[])
  inactive=req('POST','/admin/products',data('qa-r8-cat-inactive',cat['name']));missing=req('POST','/admin/products',data('qa-r8-cat-missing','QA nonexistent category'));check('SC-GREEN-MASTER-002',off[0]<300 and public(id) and expected_err(inactive,'CATEGORY_INACTIVE') and expected_err(missing,'CATEGORY_NOT_FOUND'),'historical active product remains public; new inactive/nonexistent classification exact errors',[off,inactive,missing,public(id)])
 task('category historical',category_history)
 def master_fixed():
  id='qa-r6-fixed-main';other='qa-r6-fixed-other';prod('QA main',id);prod('QA other',other)
  mat=ref('material','qa-mat','QA Material');fin=ref('finish','qa-fin','QA Finish',swatch='/assets/storefront/21a9cbcb40e42432.webp');pack=ref('pack','qa-pack','QA Pack',selling_unit='box',quantity=4,base_unit='piece')
  df=ref('definition','qa-mat-def','Material',value_kind='master_reference',target_kind='material')
  put=fixed(id,df['id'],mat['id'],current(id)['revision']);assert put[0]<300,put
  assert dim(id,0,[])[0]<300;dr=dim(id,1,[dict(definition_id=df['id'],role='finish',values=[mat['id']])])
  tech=req('PUT','/admin/products/'+id+'/technical-definitions',dict(revision=1,definition_ids=[df['id']]))
  page=ctx.new_page();nav(page,'admin/products/'+id);text=body(page)
  # read displayed initial fixed Material value; independent conflict response for dimension and technical.
  check('SC-GREEN-MODEL-003',expected_err(dr,'ATTRIBUTE_SCOPE_CONFLICT') and expected_err(tech,'ATTRIBUTE_SCOPE_CONFLICT') and 'QA Material' in text,'both scope conflicts denied, existing value retained',(dr,tech,text[-1600:]))
  # deactivate used master; invalid kind and missing refs before/after with observed fixed payload
  mm=get('/admin/references');mnow=next(x for x in mm if x['id']==mat['id'])
  off=req('PUT','/admin/references/'+mat['id'],dict(mnow,active=False))
  i=fixed(other,df['id'],mat['id'],current(other)['revision'])
  wrong=fixed(other,df['id'],fin['id'],current(other)['revision'])
  missing=fixed(other,df['id'],str(uuid.uuid4()),current(other)['revision'])
  page.reload();page.wait_for_timeout(800);text=body(page)
  duplicate=req('POST','/admin/references',dict(mat,id='',code='qa-mat-duplicate',revision=0));m2=next(x for x in get('/admin/references') if x['id']==mat['id']);kind=req('PUT','/admin/references/'+mat['id'],dict(m2,kind='finish'))
  note('SC-GREEN-MASTER-008','PARTIAL' if all([expected_err(i,'MASTER_INACTIVE'),expected_err(wrong,'MASTER_KIND_MISMATCH'),expected_err(missing,'MASTER_NOT_FOUND'),duplicate[0]>=400,kind[0]>=400,'QA Material' in text]) else 'FAIL','three kinds, inactive/new rejection, wrong kind/missing, unique (kind,name), immutable kind, historical product and variant references, Pack/swatches and no inventory state',[off,i,wrong,missing,duplicate,kind,text[-1000:]])
  # definition metadata then semantic changes, missing & inactive new assignments
  dcur=next(x for x in get('/admin/references') if x['id']==df['id']);md=req('PUT','/admin/references/'+df['id'],dict(dcur,name='Material renamed',position=2));assert md[0]<300
  imm=req('PUT','/admin/references/'+df['id'],dict(md[1],value_kind='text',target_kind=None));missingdf=fixed(other,str(uuid.uuid4()),mat['id'],current(other)['revision']);dnow=next(x for x in get('/admin/references') if x['id']==df['id']);inactive=req('PUT','/admin/references/'+df['id'],dict(dnow,active=False));newinactive=fixed(other,df['id'],mat['id'],current(other)['revision']);page.reload();page.wait_for_timeout(800);txt=body(page)
  check('SC-GREEN-MASTER-007',expected_err(imm,'ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE') and expected_err(missingdf,'ATTRIBUTE_DEFINITION_NOT_FOUND') and expected_err(newinactive,'ATTRIBUTE_DEFINITION_INACTIVE') and 'QA Material' in txt,'display metadata accepted, semantic immutable; missing/inactive assigned denied; historical value visible',[md,imm,missingdf,inactive,newinactive,txt[-1200:]])
 task('fixed master and scopes',master_fixed)
 def media():
  aa=prod('QA gallery owner','qa-r6-image-owner2');bb=prod('QA gallery other','qa-r6-image-other2');im=img();r1=gallery(aa['id'],0,[im]);r2=gallery(bb['id'],0,[im])
  aget=req('GET','/admin/products/'+aa['id']+'/gallery');bget=req('GET','/admin/products/'+bb['id']+'/gallery');check('SC-GREEN-MODEL-005',not(r1[0]<300 and r2[0]<300 and im['id'] in str(aget[1]) and im['id'] in str(bget[1])),'unique ProductImage identity belongs to only one model', [r1,r2,aget,bget])
 # covered by current retest
 def enum_options():
  parent=ref('definition','qa-used-enum','QA Used Enum',value_kind='enum');opt=ref('option','qa-used-option','QA Used Option',position=1,parent_id=parent['id'],swatch='/assets/storefront/21a9cbcb40e42432.webp');id='qa-r6-enum1';other='qa-r6-enum2';prod('QA enum1',id);prod('QA enum2',other)
  assert fixed(id,parent['id'],opt['id'],current(id)['revision'])[0]<300
  row=next(x for x in get('/admin/references') if x['id']==opt['id']);change=req('PUT','/admin/references/'+opt['id'],dict(row,name='QA Option changed',position=2,swatch='/assets/storefront/d17bb3947f042c85.webp'));assert change[0]<300,change
  duplicate=req('POST','/admin/references',dict(opt,id='',name='QA another label',revision=0));mod=req('PUT','/admin/references/'+opt['id'],dict(change[1],code='qa-different-code'))
  check('SC-GREEN-MASTER-005',change[1]['code']==opt['code'] and change[1]['position']==2 and change[1]['name']=='QA Option changed' and change[1]['swatch']!=opt['swatch'] and duplicate[0]>=400 and mod[0]>=400,'stable code, duplicate refusal, independent display changes, used code immutable',[change,duplicate,mod])
  row=next(x for x in get('/admin/references') if x['id']==opt['id']);off=req('PUT','/admin/references/'+opt['id'],dict(row,active=False));bad=fixed(other,parent['id'],opt['id'],current(other)['revision']);missing=fixed(other,parent['id'],str(uuid.uuid4()),current(other)['revision']);dele=req('DELETE','/admin/references/'+opt['id']);nav(p,'admin/products/'+id);p.wait_for_timeout(1200);txt=body(p)
  check('SC-GREEN-MASTER-006',expected_err(bad,'ATTRIBUTE_OPTION_INACTIVE') and expected_err(missing,'ATTRIBUTE_OPTION_NOT_FOUND') and expected_err(dele,'ATTRIBUTE_OPTION_IN_USE') and 'QA Option changed' in txt,'inactive/missing options new assignment semantic error, existing value remains, no hard delete',[off,bad,missing,dele,txt[-1400:]])
 task('used enum historical',enum_options)
 (D/'master-r8.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','cases':verdict,'evidence':evidence},indent=2,ensure_ascii=False))


