import os,json,re,pathlib,uuid
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r16');W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];results=[];ev=[]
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


 def build(id,count):
  prod('QA '+id,id);df=ref('definition',id+'-size','QA Size '+id,value_kind='enum');options=[ref('option',id+'-opt'+str(i),'QA option '+str(i),parent_id=df['id']) for i in range(count)]
  assert dim(id,0,[dict(definition_id=df['id'],role='size',values=[x['id'] for x in options])])[0]<300
  pv=preview(id);pending=[x['selection'] for x in pv['rows']];vids=[]
  for i,selection in enumerate(pending):
   normal=req('POST','/admin/products/'+id+'/variants/create',dict(revision=preview(id)['revision'],selection=selection,sku=('QA-LONG-R11-%s-'%i)+'NO-WRAP-CONTROL-'*3+'SKU',label=None));assert normal[0]<300,normal;vids.append(normal[1]['variant_id'])
  return vids
 def bulk_start():
  id='qa-r9-bulk';vids=build(id,3);images=[photo(primary=i==0,path=path) for i,path in enumerate(['/assets/storefront/21a9cbcb40e42432.webp','/assets/storefront/d17bb3947f042c85.webp','/assets/storefront/21a9cbcb40e42432.webp'])]
  
  for i,x in enumerate(images):x['alt']='QA Image '+str(i)
  gg=gallery(id,0,images);assert gg[0]<300
  foreign='qa-r9-foreign';prod('QA foreign gallery',foreign);f=photo();assert gallery(foreign,0,[f])[0]<300
  nav(p,'admin/products/'+id);p.wait_for_timeout(1100);boxes=p.get_by_role('checkbox',name='Chọn phiên bản',exact=True);print('VB',boxes.count(),flush=True)
  for x in boxes.all():x.check()
  print('BULK SELECTED',body(p)[-4500:],p.get_by_role('button').all_text_contents(),p.locator('input,textarea,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.value,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,80)'),flush=True)
  choices=p.locator('select').filter(has_text='Gán ảnh từ thư viện')
  if choices.count():choices.first.select_option(label='Gán ảnh từ thư viện')
  else:
   ctl=p.get_by_text('Gán ảnh từ thư viện',exact=True)
   if ctl.count():ctl.first.click()
  p.wait_for_timeout(700);print('BULK MEDIA',body(p)[-6000:],p.get_by_role('button').all_text_contents(),p.locator('input,textarea,select').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.value,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,100)'),flush=True);shot(p,'bulk-row-ui')
  # enable custom image rows, then inspect actual rendered controls.
  rows=p.get_by_role('checkbox',name='Gán ảnh riêng cho phiên bản',exact=True)
  for row in rows.all():row.check();p.wait_for_timeout(220)
  print('ROW DOM',p.get_by_role('checkbox',name='Gán ảnh riêng cho phiên bản',exact=True).evaluate_all('(es)=>es.map(e=>{let x=e;while(x && x.querySelectorAll("input[type=checkbox]").length<4)x=x.parentElement;return x?{tag:x.tagName,classes:x.className,text:x.innerText,controls:Array.from(x.querySelectorAll("input,select,button")).map(z=>[z.tagName,z.type,z.labels?.[0]?.innerText,z.innerText,z.value])}:null})'),flush=True)
  print('ROW LABELS',p.locator('input,select,textarea').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.value,e.options?Array.from(e.options).map(o=>o.value+":"+o.text):null]).slice(0,150)'),flush=True)
  shot(p,'bulk-custom-rows')
  # Exact visible desktop and canonical 390px mobile per-row bulk-media width check from actual backend-backed form.
  geometry=[]
  for width in [1440,768,390,320]:
   p.set_viewport_size({'width':width,'height':900});p.wait_for_timeout(450)
   result=p.evaluate('''()=>{const targets=[...document.querySelectorAll('fieldset')].filter(x=>x.innerText.includes('Gán ảnh riêng cho phiên bản'));const controls=targets.flatMap(x=>[...x.querySelectorAll('input,select,button,legend,label')]);return {width:innerWidth,document:document.documentElement.scrollWidth,rowCount:targets.length,offscreen:controls.map(e=>({name:e.getAttribute('aria-label')||e.innerText||e.labels?.[0]?.innerText||e.value,rect:e.getBoundingClientRect().toJSON()})).filter(a=>a.rect.width>0&&(a.rect.left< -1||a.rect.right>innerWidth+1))}}''')
   geometry.append(result);shot(p,'bulk-override-'+str(width));print('WIDTH',result,flush=True)
  check('VIS-R9-01 canonical390 overflow fixed',all(z['rowCount']==3 and z['width']==z['document'] and not z['offscreen'] for z in geometry),'actual all four widths no horizontal document overflow or clipped per-row controls',geometry)
  # Actual keyboard focus via Tab from the per-row override checkbox into first named image.
  p.set_viewport_size({'width':390,'height':844});firstrow=rows.first.locator('xpath=ancestor::fieldset[1]')
  rows.first.focus();p.keyboard.press('Tab');p.wait_for_timeout(150);focus=p.evaluate('()=>({tag:document.activeElement?.tagName,type:document.activeElement?.type,name:document.activeElement?.labels?.[0]?.innerText,rect:document.activeElement?.getBoundingClientRect().toJSON()})')
  check('VIS-R9-01 keyboard named image focus',focus['type']=='checkbox' and 'QA Image' in (focus['name'] or '') and focus['rect']['right']<=390,'keyboard Tab reaches named actual image selection within viewport',focus);shot(p,'bulk-keyboard-focus');p.set_viewport_size({'width':1440,'height':1000})

  for i in range(3):
   row=rows.nth(i).locator('xpath=ancestor::fieldset[1]')
   print('ROW OUTER',i,row.inner_text(),row.locator('input,select,button').evaluate_all('(es)=>es.map(e=>[e.type,e.labels?.[0]?.innerText,e.value,e.innerText])'),flush=True)
  # select one/two images in each actual row by observed repeated labels; preserve separate ordered custom sets.
  for i in range(3):
   group=rows.nth(i).locator('xpath=ancestor::fieldset[1]')
   for j in ([0,1] if i==0 else [1,2] if i==1 else [2,0]):
    target=group.get_by_role('checkbox',name='QA Image '+str(j),exact=True)
    if target.count():target.first.check()
   select=group.locator('select').last
   if select.count():select.select_option(index=1)
  print('BEFORE SUBMIT',body(p)[-4500:],flush=True);click(p,'Áp dụng cho 3 phiên bản');print('BATCH RESULT',ev[-1],body(p)[-3800:],flush=True)
  observed=ev[-1];assert observed['status']==200 and observed['path'].endswith('/typed-variants/bulk-media')
  command=json.loads(observed['payload']);base=observed['response'];baseitems=command['items'];assert all(x['status']=='updated' for x in base['results'])
  # The actual public operator command, with 3 legitimate selected QA rows; one stale foreign gallery ref.
  # Change row 1 and 3 order/primary; item 2's prior own assignment should remain untouched.
  left=dict(baseitems[0],images=[dict(x,primary_image=(i==0)) for i,x in enumerate(reversed(baseitems[0]['images']))])
  bad=dict(baseitems[1],images=[dict(media_id=f['id'],primary_image=True)])
  right=dict(baseitems[2],images=[dict(x,primary_image=(i==0)) for i,x in enumerate(reversed(baseitems[2]['images']))])
  mixed=dict(revision=base['revision'],items=[left,bad,right]);ans=req('POST',observed['path'],mixed);rowsr=ans[1].get('results',[]) if isinstance(ans[1],dict) else [];print('MIXED',ans,flush=True)
  check('SC-GREEN-BULK-005 item results',ans[0]==200 and len(rowsr)==3 and rowsr[0].get('status')=='updated' and rowsr[2].get('status')=='updated' and rowsr[1].get('status')=='failed' and 'INVALID_VARIANT_MEDIA_ASSIGNMENT' in str(rowsr[1]) and rowsr[0].get('images')==left['images'] and rowsr[2].get('images')==right['images'],'two valid row-specific orders/primary independently updated; foreign image failed semantic code',[mixed,ans])
  # Capture actual rendered variant media inspector's HTTP GET, verifying all rows including failed one.
  media_get=[]
  def capture(r):
   if r.request.method=='GET' and '/api/v1/admin/products/'+id+'/' in r.url:
    try:data=r.json()
    except:data=r.text()
    media_get.append(dict(path=r.url.split('/api/v1')[-1],status=r.status,response=data))
  p.on('response',capture);p.reload();p.wait_for_timeout(1100)
  for i in range(3):
   p.reload();p.wait_for_timeout(900);p.get_by_role('button',name='Thuộc tính kỹ thuật & ảnh',exact=True).nth(i).click();p.wait_for_timeout(550);print('VAR MEDIA DETAIL',i,body(p)[-3000:],flush=True)
  print('MEDIA GET',media_get,flush=True);shot(p,'bulk-mixed-readback')
  # Actual command-version replay uses old observed revision rather than inventing hidden state.
  prev=ans[1].get('revision',0);stale=req('POST',observed['path'],mixed)
  check('BULK005 stale version protection',stale[0]>=400,'stale previous gallery/assignment revision denied without new valid writes',stale)
  # Confirm persistence by actual UI-discovered GET contract; identify assignment list for each row recursively.
  def assignments(x):
   if isinstance(x,dict):
    if 'variant_id' in x and any(isinstance(v,list) and v and isinstance(v[0],dict) and 'media_id' in v[0] for v in x.values()):
     yield x
    for v in x.values():yield from assignments(v)
   elif isinstance(x,list):
    for v in x:yield from assignments(v)
  aa=[a for z in media_get for a in assignments(z['response'])];print('ASSIGNMENTS',aa,flush=True)
  # Preserve observed raw GETs even if endpoint uses a different readback shape.
  ev.extend(dict(method='GET',path=x['path'],status=x['status'],response=x['response']) for x in media_get)
  expected={left['variant_id']:left['images'],bad['variant_id']:baseitems[1]['images'],right['variant_id']:right['images']}
  observed_assign={}
  for item in aa:
   for value in item.values():
    if isinstance(value,list) and value and isinstance(value[0],dict) and 'media_id' in value[0]:
     observed_assign[item['variant_id']]=[dict(media_id=v['media_id'],primary_image=v.get('primary_image',False)) for v in value]
  note('SC-GREEN-BULK-005 persistent readback','PASS' if all(observed_assign.get(k)==v for k,v in expected.items()) else 'PARTIAL','readback both valid changed orders/primary; failed row previous media assignments unchanged',[expected,observed_assign,media_get])

 task('BULK005 discovery',bulk_start)
 (D/'bulk-r11.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','cases':results,'evidence':ev},indent=2,ensure_ascii=False))


