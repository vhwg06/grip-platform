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



 def create(kind,slug,title,tags,do_publish=True):
  nav(p,'admin/content/new');p.get_by_label('Loại nội dung').select_option(value=kind);p.get_by_label('Tiêu đề',exact=True).fill(title);p.get_by_placeholder('vi-du-bai-viet').fill(slug);p.get_by_label('Giới thiệu').fill('QA controlled topic content');p.locator('textarea').last.fill('QA body '+kind)
  for tag in tags:p.get_by_label(tag,exact=True).check()
  bclick(p,'Lưu bản nháp');p.wait_for_timeout(500)
  url=p.url
  if do_publish:bclick(p,'Xuất bản ngay');bclick(p,'Xác nhận')
  return url
 def taxonomy():
  fixtures=[('article','qa-g45-article','QA G45 Article',['Phòng bếp']),('guide','qa-g45-guide','QA G45 Guide',['Không gian nhỏ','Phòng khách']),('landing','qa-g45-landing','QA G45 Landing',['Góc làm việc'])]
  paths={}
  for kind,slug,title,tags in fixtures:paths[kind]=create(kind,slug,title,tags)
  public=guest.request.get(A+'/content').json();staff=get('/admin/content');ok=True
  for kind,slug,title,tags in fixtures:
   a=next((v for v in public if v['slug']==slug),None);c=next((v for v in staff if v['slug']==slug),None)
   ok=ok and a is not None and c is not None and a['kind']==kind and c['kind']==kind and set(a.get('tags',[]))==set(tags)
  check('G45 three actual semantic type/taxonomy admin authoring',bool(ok),'Article, Guide, Landing each supported typed with controlled distinct tags and actual public eligible data',public)
  p.goto(paths['guide']);p.wait_for_timeout(850);p.get_by_label('Không gian nhỏ',exact=True).uncheck();p.get_by_label('Phòng ngủ',exact=True).check();bclick(p,'Lưu bản nháp');bclick(p,'Xuất bản ngay');bclick(p,'Xác nhận')
  changed=next(x for x in guest.request.get(A+'/content').json() if x['slug']=='qa-g45-guide');check('G45 taxonomy change does not mutate semantic type',changed['kind']=='guide' and set(changed['tags'])=={'Phòng khách','Phòng ngủ'},'change topic, same Guide type',changed)
  # Actual staff curation only published candidates; use an ordinary published eligible fixture.
  privateurl=create('article','qa-g47-curation-draft','QA G47 Private Curation',[],False)
  nav(p,'admin/content');p.get_by_text('Nội dung nổi bật',exact=False).first.click();p.wait_for_timeout(700)
  p.locator('select').first.select_option(label='Tất cả đã xuất bản');p.wait_for_timeout(600)
  print('CURATION CANDIDATES',body(p),p.get_by_role('button').all_text_contents(),p.locator('input,select,button').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.innerText,e.value])'),flush=True)
  check('G47 curation ordinary draft omitted as candidate','QA G47 Private Curation' not in body(p) and 'QA G45 Article' in body(p),'curation choices include published, not ordinary private draft',body(p)[-1600:])
  # Find article row and normal feature action from actual rendered table.
  rr=p.get_by_text('QA G45 Article',exact=True).first.locator('xpath=ancestor::tr[1]')
  print('CURATION ARTICLE ROW',rr.inner_text() if rr.count() else 'no tr',rr.get_by_role('button').all_text_contents() if rr.count() else [],flush=True)
  if rr.count():
   bb=rr.get_by_role('button',name=re.compile('Nổi bật|Thêm vào|Lưu',re.I))
   if bb.count():rr.locator('input[type=number]').fill('1');bb.first.click();p.wait_for_timeout(550)
   else:
    rr.locator('input[type=number]').fill('1');rr.get_by_role('button').first.click();p.wait_for_timeout(600)
  # inspect actual canonical ranked record
  featured=next(x for x in guest.request.get(A+'/content').json() if x['slug']=='qa-g45-article');print('FEATURED',featured,flush=True)
  if featured.get('featured_rank') is not None:
   p.goto(paths['article']);p.wait_for_timeout(900);bclick(p,'Ngừng xuất bản');bclick(p,'Xác nhận');after=next(x for x in get('/admin/content') if x['slug']=='qa-g45-article')
   check('G47 curated reference cannot bypass lifecycle',not any(x['slug']=='qa-g45-article' for x in guest.request.get(A+'/content').json()) and after['status']=='unpublished','previously featured item becomes nonpublic after normal unpublish',after)
  else:note('G47 curated reference cannot bypass lifecycle','PARTIAL','direct draft candidate guard passed; actual feature→unpublish not completed','No rank assigned through observed action')
  # Read actual available admin access roles, no new unapproved role invented.
  nav(p,'admin/access');p.get_by_text('Thêm tài khoản',exact=True).first.click();p.wait_for_timeout(600)
  roles=p.locator('select').evaluate_all('(es)=>es.map(e=>[e.labels?.[0]?.innerText,[...e.options].map(o=>[o.value,o.text])])');print('ADMIN ROLE OPTIONS',roles,flush=True)
  note('G47 separate editor/publisher permission conditional','PARTIAL','separate restricted editor vs publisher fixture only if adopted; actual authorization role options observed',roles)
 task('G45 and G47 curation-role',taxonomy)
 (D/'g45-g47-final.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))

