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


 def cms():
  id='qa-g47-catalog';prod('QA G47 Catalog Card',id);df=ref('definition','g47-size','QA G47 Size',value_kind='enum');o=ref('option','g47-m','QA M',parent_id=df['id']);assert dim(id,0,[dict(definition_id=df['id'],role='size',values=[o['id']])])[0]<300
  pv=preview(id)[1];g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[img()])[0]<300;assert variant(id,vid,preview(id)[1]['revision'],price_vnd=123000,stock=4,active=True,default_variant_id=vid)[0]<300;assert publish(id)[0]<300
  slug='qa-g47-article';nav(p,'admin/content/new');p.get_by_label('Tiêu đề',exact=True).fill('QA editor first title');p.get_by_placeholder('vi-du-bai-viet').fill(slug);p.get_by_label('Giới thiệu').fill('QA G47 preview');p.locator('textarea').last.fill('QA article working body')
  # Real structured product block discovery. Only ordinary supported picker.
  p.get_by_label('Loại khối').select_option(value='product');bclick(p,'Thêm khối');p.wait_for_timeout(450)
  info=p.locator('input,select,textarea').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0).map(e=>({type:e.type,label:e.labels?.[0]?.innerText,placeholder:e.placeholder,options:e.options?[...e.options].map(o=>[o.value,o.text]):null}))')
  print('PRODUCT BLOCK',info,body(p)[-2200:],flush=True);p.screenshot(path=str(D/'g47-product-picker.png'),full_page=True)
  select=p.locator('select').filter(has_text='QA G47 Catalog Card')
  if select.count():select.last.select_option(label='QA G47 Catalog Card')
  else:
   picker=p.get_by_placeholder(re.compile('Tìm.*sản phẩm|Tìm.*Catalog',re.I))
   if picker.count():picker.last.fill('QA G47 Catalog Card');p.wait_for_timeout(650);target=p.get_by_text('QA G47 Catalog Card',exact=True);target.last.click();p.wait_for_timeout(400)
  bclick(p,'Lưu bản nháp');rows=get('/admin/content');row=next(x for x in rows if x['slug']==slug);cid=row['id'];publicrows=lambda:guest.request.get(A+'/content').json()
  check('G47 ordinary draft remains private',row.get('status')=='draft' and not any(x.get('slug')==slug for x in publicrows()),'saved draft absent public listing',row)
  previewlink=p.get_by_role('link',name=re.compile('Xem trước'));previewlink.first.click();p.wait_for_timeout(800);url=p.url;before=body(p);p.screenshot(path=str(D/'g47-preview-private.png'),full_page=True)
  gp=guest.new_page();gp.goto(url);gp.wait_for_timeout(900);check('G47 preview guest denial','QA article working body' in before and 'QA article working body' not in body(gp),'authorized editor sees saved draft, same ordinary route anonymous denied',[before,body(gp)[-500:]])
  if any(b.get('kind')=='product' for b in row.get('blocks',[])):
   pv2=preview(id)[1];r=variant(id,vid,pv2['revision'],price_vnd=157000,stock=4,active=True);p.reload();p.wait_for_timeout(850);after=body(p)
   check('G47 preview current Catalog projection',r[0]<300 and '123.000' in before and '157.000' in after and '123.000' not in after,'draft preview renders actual current Catalog price without editing content',[before[-1500:],after[-1500:]])
  else:note('G47 preview current Catalog projection','PARTIAL','actual product block should reference canonical existing Catalog product','Product block not successfully configured; conditions not met')
  # Open actual editable route using previous Back to draft link.
  back=p.get_by_role('link',name=re.compile('Quay lại bản nháp'));back.first.click();p.wait_for_timeout(650);bclick(p,'Xuất bản ngay');bclick(p,'Xác nhận')
  currentpub=next((x for x in publicrows() if x['slug']==slug),None);check('G47 initial publication',currentpub and currentpub['title']=='QA editor first title','authorized explicit publish public',currentpub)
  p.get_by_label('Tiêu đề',exact=True).fill('QA editor second title PRIVATE');bclick(p,'Lưu bản nháp');pubbefore=next(x for x in publicrows() if x['slug']==slug)
  check('G47 working revision private',pubbefore['title']=='QA editor first title','saving published working revision does not alter public title',pubbefore)
  # Normal actual synthetic support staff without content permission.
  support=b.new_context();sp=support.new_page();nav(sp,'admin/products');sp.locator('input[type=email]').fill(os.environ['QA_SUPPORT_EMAIL']);sp.locator('input[type=password]').fill(os.environ['QA_SUPPORT_PASSWORD']);bclick(sp,'Đăng nhập');nav(sp,'admin/content/'+cid);sp.wait_for_timeout(700)
  ui=body(sp);read=support.request.get(A+'/admin/content');edit=support.request.get(A+'/admin/content/'+cid)
  # Use only normal observed ordinary publication route against our own synthetic item, with real current revision, compare state.
  adminrow=next(x for x in get('/admin/content') if x['id']==cid);den=support.request.post(A+'/admin/content/'+cid+'/publish',data={'revision':adminrow['revision']})
  check('G47 unauthorized support publish rejected',read.status==403 and edit.status in [403,401] and den.status in [403,401] and 'QA editor second title PRIVATE' not in ui and next(x for x in publicrows() if x['slug']==slug)['title']=='QA editor first title','support ordinary role no CMS read/preview/publish, original public unchanged',{'read':read.status,'edit':edit.status,'publish':den.status,'body':den.text(),'ui':ui[-700:]})
  bclick(p,'Xuất bản ngay');bclick(p,'Xác nhận');now=next(x for x in publicrows() if x['slug']==slug);check('G47 authorized republish working revision',now['title']=='QA editor second title PRIVATE','authorized Publish exposes working changes',now)
  bclick(p,'Ngừng xuất bản');bclick(p,'Xác nhận');check('G47 unpublish editable nonpublic',not any(x['slug']==slug for x in publicrows()) and any(x['slug']==slug for x in get('/admin/content')),'unpublished retains editable record but removed from public',get('/admin/content'))
  nav(p,'admin/content');print('CURATION INDEX',body(p),p.locator('a,button').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0).map(e=>[e.tagName,e.innerText,e.getAttribute("href")])'),flush=True)
  feature=p.get_by_text('Nội dung nổi bật',exact=False)
  if feature.count():feature.first.click();p.wait_for_timeout(850);print('CURATION UI',body(p),p.locator('input,select,button').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.innerText,e.options?[...e.options].map(o=>o.text):null])'),flush=True);p.screenshot(path=str(D/'g47-curation.png'),full_page=True)
 task('G47 CMS permission preview',cms)
 (D/'g47.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))
