import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r5'); A=os.environ['QA_API_URL'];W=os.environ['QA_WEB_URL']; verdict=[]; evidence=[]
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
 def content():
  id='qa-r8-content-exact';prod('QA typed content',id);df=ref('definition','r8-content-size','QA length',value_kind='number',unit='mm',unit_family='length');pack=ref('pack','r8-content-pack','QA Fixed Pack',selling_unit='box',quantity=2,base_unit='piece');pd=ref('definition','r8-content-pack-def','QA Pack definition',value_kind='master_reference',target_kind='pack')
  assert upd(id,description='QA catalog description')[0]<300;assert fixed(id,pd['id'],pack['id'],current(id)['revision'])[0]<300
  nav(p,'admin/products/'+id);p.wait_for_timeout(1100);sel=p.locator('select').filter(has=p.locator('option',has_text='QA length')).last;sel.select_option(label='QA length');p.wait_for_timeout(300);print('MEASURE',p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(-15)'),flush=True)
  p.get_by_label('Độ dài',exact=True).fill('200');p.locator('select').filter(has=p.locator('option[value=mm]')).last.select_option(value='mm');bclick(p,'Lưu thuộc tính');one=next(x for x in reversed(evidence) if x['path'].endswith('/fixed-values/'+df['id']))
  sel=p.locator('select').filter(has=p.locator('option',has_text='QA length')).last;sel.select_option(label='QA length');p.get_by_label('Độ dài',exact=True).fill('20');p.locator('select').filter(has=p.locator('option[value=mm]')).last.select_option(value='cm');bclick(p,'Lưu thuộc tính');two=next(x for x in reversed(evidence) if x['path'].endswith('/fixed-values/'+df['id']))
  print('MEASURE NORM',one,two,flush=True)
  # Test only ordinary declared measurement field using actual shape observed in supported UI.
  payload=json.loads(two['payload']);payload['revision']=current(id)['revision']
  if isinstance(payload.get('value'),dict) and 'unit' in payload['value']:payload['value']['unit']='kg';bad=req('PUT','/admin/products/'+id+'/fixed-values/'+df['id'],payload)
  else:bad='incompatible unit request shape not confirmed'
  p.reload();p.wait_for_timeout(850);p.screenshot(path=str(D/'typed-content-final.png'),full_page=True)
  note('SC-GREEN-MODEL-004','PARTIAL','description and typed fixed Pack, equivalent measured units verified if canonical values same, invalid unit denied if supported; warranty summary operation not observed, operational ownership not independently asserted',[one,two,bad,body(p)[-1700:]])
 task('product content',content)
 def cms():
  nav(p,'admin/content/new');p.get_by_label('Tiêu đề',exact=True).fill('QA R8 media');p.get_by_placeholder('vi-du-bai-viet').fill('qa-r8-media');p.get_by_label('Giới thiệu').fill('QA editorial example');p.locator('textarea').last.fill('QA text');p.get_by_label('Loại khối').select_option(value='media');bclick(p,'Thêm khối')
  f=p.locator('input[type=file]').first;f.set_input_files({'name':'qa.txt','mimeType':'text/plain','buffer':b'Plain editorial QA data'});p.wait_for_timeout(500);invalid='PNG, JPEG hoặc WebP' in body(p)
  g=guest.new_page();g.set_content('<h1 style="color:navy">QA upload</h1>');img=g.screenshot(clip={'x':0,'y':0,'width':100,'height':50});f.set_input_files({'name':'qa-editorial.png','mimeType':'image/png','buffer':img});p.wait_for_timeout(700);bclick(p,'Lưu bản nháp');pub=p.get_by_role('button',name='Xuất bản ngay',exact=True);blocked=not pub.is_enabled()
  p.get_by_label('Mô tả thay thế').fill('A navy QA headline');bclick(p,'Lưu bản nháp');bclick(p,'Xuất bản ngay');bclick(p,'Xác nhận');rows=guest.request.get(A+'/content').json();good=any(x.get('slug')=='qa-r8-media' and 'A navy QA headline' in str(x.get('blocks')) for x in rows)
  check('CMS media accessibility spot regression',invalid and blocked and good,'text invalid, generated PNG accepted, missing alt blocks, supplied alt preserved after publish',[invalid,blocked,good,rows]);p.screenshot(path=str(D/'cms-media-published.png'),full_page=True)
 # CMS verified prior batch
 (D/'measurement-final.json').write_text(json.dumps({'release':'c77dfa8019f375379ccb747024e72a135740a651','cases':verdict,'evidence':evidence},indent=2,ensure_ascii=False))
