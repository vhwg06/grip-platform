import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r7');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];results=[];ev=[]
def note(n,s,e,a):results.append(dict(id=n,status=s,expected=e,actual=str(a)[:4000]));print(n,s,str(a)[:400],flush=True)
def check(n,ok,e,a):note(n,'PASS' if ok else 'FAIL',e,a)
def task(n,f):
 try:f()
 except Exception as e:note(n,'BLOCKED','complete scenario',str(e))
def body(p):return p.locator('body').inner_text()
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(900)
def click(p,t):p.get_by_role('button',name=t,exact=True).click();p.wait_for_timeout(650)
def login(p,key):
 nav(p,'admin/products');p.locator('input[type=email]').fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD']);click(p,'Đăng nhập');p.wait_for_timeout(1000)
def shot(p,n):p.screenshot(path=str(D/(n+'.png')),full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);ctx=b.new_context(viewport={'width':1440,'height':1000});guest=b.new_context(viewport={'width':390,'height':844});p=ctx.new_page();q=guest.new_page();p.set_default_timeout(5500);q.set_default_timeout(5500)
 nav(q,'admin/products');check('anonymous identity','Linh Nguyễn' not in body(q) and 'QA admin' not in body(q),'anonymous has no named operator',body(q)[:300]);login(p,'STAFF');p.get_by_text('QA admin',exact=True).first.wait_for(timeout=18000);check('staff name','QA admin' in body(p),'real signed-in identity',body(p)[:300])
 sup=b.new_context(viewport={'width':390,'height':844});sp=sup.new_page();login(sp,'SUPPORT');sp.get_by_text('QA support',exact=True).first.wait_for(timeout=18000);check('support name / role','QA support' in body(sp) and sup.request.get(A+'/admin/products').status==403,'correct role and forbidden catalog',body(sp)[:400])
 api=ctx.request
 def req(m,path,data=None):
  r=api.fetch(A+path,method=m,data=data) if data is not None else api.fetch(A+path,method=m)
  try:x=r.json()
  except:x=r.text()
  if not(m=='GET' and path in ['/admin/products','/admin/references']):ev.append(dict(method=m,path=path,status=r.status,payload=data,response=x))
  print(m,path,r.status,str(x)[:150],flush=True);return r.status,x
 def get(path):return req('GET',path)[1]
 def iserr(r,code):return r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')==code
 def ref(kind,code,name,**kw):
  d=dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,unit_family=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);d.update(kw);r=req('POST','/admin/references',d);assert r[0]<300,r;return r[1]
 def pd(name,id,slug=None,category='Ghế băng'):
  d=dict(id=id,name=name,category=category,status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[])
  if slug is not None:d['slug']=slug
  return d
 def prod(name,id,**kw):
  r=req('POST','/admin/products',pd(name,id,id,**kw));assert r[0]<300,r;return r[1]
 def current(id):return next(x for x in get('/admin/products') if x['id']==id)
 def upd(id,**kw):
  x=current(id);d={k:x[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in x};d.update(preserve_variants=bool(x['variants']),variants=[]);d.update(kw);return req('PUT','/admin/products/'+id,d)
 def photo(i=None,path='/assets/storefront/21a9cbcb40e42432.webp',primary=True):return dict(id=i or str(uuid.uuid4()),path=path,alt='QA synthetic',primary_image=primary)
 def gallery(id,rev,med):return req('PUT','/admin/products/'+id+'/gallery',dict(revision=rev,media=med))
 def dim(id,rev,defs):return req('PUT','/admin/products/'+id+'/dimensions',dict(revision=rev,dimensions=defs))
 def preview(id):return req('POST','/admin/products/'+id+'/combinations/preview',{})[1]
 def gen(id,rev,rows):return req('POST','/admin/products/'+id+'/combinations/generate',dict(revision=rev,selected=rows))
 def vedit(id,vid,**kw):return req('PUT','/admin/products/'+id+'/typed-variants/'+vid,dict(revision=preview(id)['revision'],**kw))
 def public(id):return id in guest.request.get(A+'/catalog/products').text()
 def mut(r):
  if '/api/v1/admin/' in r.url and r.request.method!='GET' and '/session' not in r.url:
   try:x=r.json()
   except:x=r.text()
   ev.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=x))
 p.on('response',mut)


 def make_size(id,pack=None,mode='fixed'):
  prod('QA '+id,id);df=ref('definition',id+'-size','QA Size '+id,value_kind='enum');o=ref('option',id+'-m','QA M',parent_id=df['id']);o2=ref('option',id+'-l','QA L',parent_id=df['id'])
  if mode=='fixed':
   pdef=ref('definition',id+'-pack','QA fixed Pack',value_kind='master_reference',target_kind='pack')
   r=req('PUT','/admin/products/'+id+'/fixed-values/'+pdef['id'],dict(value=pack['id'],revision=current(id)['revision']));assert r[0]<300,r
  if mode=='dimension':
   dpack=ref('definition',id+'-pack','QA Pack dimension',value_kind='master_reference',target_kind='pack')
   dims=[dict(definition_id=df['id'],role='size',values=[o['id'],o2['id']]),dict(definition_id=dpack['id'],role='pack',values=[pack['id']])]
  else:dims=[dict(definition_id=df['id'],role='size',values=[o['id'],o2['id']])]
  assert dim(id,0,dims)[0]<300
  pv=preview(id);g=gen(id,pv['revision'],[x['selection'] for x in pv['rows']]);assert g[0]<300;vid=g[1]['results'][0]['variant_id'];second=g[1]['results'][1]['variant_id'];assert gallery(id,0,[photo()])[0]<300
  assert vedit(id,vid,price_vnd=125000,stock=3,active=True,default_variant_id=vid)[0]<300;assert vedit(id,second,price_vnd=125000,stock=3,active=True)[0]<300
  if mode=='explicit':
   nav(p,'admin/products/'+id);p.wait_for_timeout(950);
   for cb in p.get_by_role('checkbox',name='Chọn phiên bản',exact=True).all():cb.check()
   p.locator('select').filter(has_text='Gán quy cách bán').first.select_option(label='Gán quy cách bán');p.wait_for_timeout(600);print('EXPLICIT PACK UI',body(p)[-2500:],p.locator('select,input').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,50)'),flush=True)
   p.locator('select').filter(has_text=pack['name']).last.select_option(value=pack['id']);click(p,'Áp dụng cho 2 phiên bản')
   print('PACK COMMAND',ev[-1],flush=True)
  assert upd(id,status='published')[0]<300
  return id,vid
 def capture_pack(id,vid):
  # Actual public product page opens default variant and normal selection resolution. Record real HTTP requests.
  observed=[]
  def pubobs(r):
   if '/api/v1/' in r.url and ('catalog' in r.url or 'products' in r.url):
    try:j=r.json()
    except:j=r.text()
    observed.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],request_body=r.request.post_data,status=r.status,response=j))
  page=guest.new_page();page.on('response',pubobs);nav(page,'products/'+id);page.wait_for_timeout(1200)
  for txt in ['QA L','QA M']:
   choice=page.get_by_role('button',name=txt,exact=True)
   if choice.count() and choice.first.is_enabled():choice.first.click();page.wait_for_timeout(650)
  ui=body(page);print('PUBLIC PACK PAGE',id,ui[-1600:],flush=True)
  detail=get('/admin/products/'+id+'/typed-variants');fixedv=get('/admin/products/'+id+'/fixed-values');dims=get('/admin/products/'+id+'/dimensions')
  selected=next((x for x in detail['variants'] if x['variant_id']==vid),None)
  print('PACK SNAP',id,selected,fixedv,dims,observed,flush=True);ev.extend(observed)
  return dict(id=id,variant=selected,fixed=fixedv,dimensions=dims,public=observed,ui=ui[-1700:])
 def pack():
  target=ref('pack','qa-r10-pack-shared','QA Pack Original',selling_unit='box',quantity=2,base_unit='piece')
  ids=[]
  for mode in ['fixed','dimension','explicit']:
   try:ids.append((mode,*make_size('qa-r10-'+mode,target,mode)))
   except Exception as e:note('Pack '+mode,'BLOCKED','legitimate normal setup',str(e));print('PACK MODE ERROR',mode,str(e),flush=True)
  before={mode:capture_pack(id,vid) for mode,id,vid in ids}
  row=next(x for x in get('/admin/references') if x['id']==target['id']);rename=req('PUT','/admin/references/'+row['id'],dict(row,name='QA Pack Renamed'));assert rename[0]<300,rename
  after={mode:capture_pack(id,vid) for mode,id,vid in ids};row=next(x for x in get('/admin/references') if x['id']==target['id']);quant=req('PUT','/admin/references/'+row['id'],dict(row,quantity=5));assert quant[0]<300,quant
  final={mode:capture_pack(id,vid) for mode,id,vid in ids}
  for mode,id,vid in ids:
   a,b,c=before[mode],after[mode],final[mode];identity=all(z['variant']['variant_id']==vid and z['variant']['sku']==a['variant']['sku'] and z['variant']['canonical']==a['variant']['canonical'] for z in [a,b,c])
   note('PACK-'+mode+' rename/quantity','PASS' if identity and 'QA Pack Renamed' in str(b) and 'QA Pack Renamed' in str(c) else 'FAIL','active same stable Pack reference rename+quantity current metadata refreshed; identity/SKU same; exact admin/public label/details manually evaluate saved actual payload',dict(identity=identity,before=a,after=b,final=c))
  out=dict(pack_id=target['id'],before=before,after_rename=after,after_quantity=final,refs=[rename,quant]);(D/'pack-final-snapshots.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
 task('pack current stable metadata',pack)
 (D/'pack-final.json').write_text(json.dumps({'release':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','cases':results,'evidence':ev},ensure_ascii=False,indent=2))
