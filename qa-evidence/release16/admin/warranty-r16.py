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



 def listen(r):
  if '/api/v1/admin/' not in r.url or r.request.method=='GET' or '/session' in r.url:return
  try:j=r.json()
  except:j=r.text()
  evidence.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,payload=r.request.post_data,response=j));print('UI',str(evidence[-1])[:750],flush=True)
 p.on('response',listen)

 def observe_page(page,route,name):
  observed=[]
  def trace(r):
   if '/api/v1/' not in r.url or '/session' in r.url or r.request.method!='GET':return
   try:d=r.json()
   except:d=r.text()
   observed.append({'method':'GET','path':r.url.split('/api/v1')[-1],'status':r.status,'response':d})
  page.on('response',trace);nav(page,route);page.wait_for_timeout(1200)
  controls=page.locator('input,select,textarea,button,a,[role=tab]').evaluate_all('(es)=>es.filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0).map(e=>({tag:e.tagName,type:e.type,label:e.labels?.[0]?.innerText||e.getAttribute("aria-label")||e.innerText,href:e.getAttribute("href")}))')
  txt=body(page);page.screenshot(path=str(D/(name+'.png')),full_page=True);page.remove_listener('response',trace)
  return {'route':route,'controls':controls,'text':txt,'observed':observed}


 def run():
  id='qa-r11-model004';prod('QA Warranty R11',id)
  a=observe_page(p,'admin/products/'+id,'draft-initial')
  check('G51 optional omission',current(id).get('warranty_summary') is None and p.get_by_label('Tóm tắt bảo hành').input_value()=='','Omitted warranty is absent/null and UI empty',current(id).get('warranty_summary'))
  desc='QA description R11 catalog authoring';summary='QA bảo hành 24 tháng cho cấu kiện sản phẩm.'
  p.get_by_label('Mô tả',exact=True).fill(desc);p.get_by_label('Tóm tắt bảo hành').fill(summary);bclick(p,'Lưu thay đổi')
  a1=current(id)
  check('G51 UI author draft warranty',a1.get('description')==desc and a1.get('warranty_summary')==summary,'Normal authoring saves exact description and warranty summary',{'description':a1.get('description'),'summary':a1.get('warranty_summary'),'status':a1.get('status')})
  assert a1.get('warranty_summary')==summary
  size=ref('definition','r11-qa-size','QA R11 size',value_kind='enum');opt=ref('option','r11-qa-m','QA M',parent_id=size['id']);length=ref('definition','r11-qa-length','QA R11 length',value_kind='number',unit='mm',unit_family='length');pack=ref('pack','r11-qa-pack','QA R11 Pack',selling_unit='box',quantity=3,base_unit='piece');pdf=ref('definition','r11-qa-pack-def','QA R11 fixed Pack',value_kind='master_reference',target_kind='pack')
  assert fixed(id,pdf['id'],pack['id'],current(id)['revision'])[0]<300
  assert fixed(id,length['id'],{'amount':200,'unit':'mm'},current(id)['revision'])[0]<300
  f1=get('/admin/products/'+id+'/fixed-values')
  assert fixed(id,length['id'],{'amount':20,'unit':'cm'},current(id)['revision'])[0]<300
  f2=get('/admin/products/'+id+'/fixed-values')
  def lengthvalue(fs):
   return next((x for x in fs if type(x)==dict and x.get('definition_id')==length['id']),None) if type(fs)==list else fs
  beforebad=get('/admin/products/'+id+'/fixed-values')
  bad=fixed(id,length['id'],{'amount':1,'unit':'kg'},current(id)['revision'])
  afterbad=get('/admin/products/'+id+'/fixed-values')
  check('MODEL004 canonical length',lengthvalue(f1)==lengthvalue(f2) and '"mm": 200' in json.dumps(f2),'Equivalent 200 mm / 20 cm canonical mm 200',{'before':lengthvalue(f1),'after':lengthvalue(f2)})
  check('MODEL004 incompatible unit',expected_err(bad,'INVALID_LENGTH_UNIT') and beforebad==afterbad,'422 INVALID_LENGTH_UNIT; prior state preserved',bad)
  check('MODEL004 fixed Pack and warranty remain',pack['id'] in json.dumps(f2) and current(id).get('warranty_summary')==summary,'Fixed Pack reference and warranty coexist',{'fixed_values':f2,'summary':current(id).get('warranty_summary')})
  assert dim(id,0,[dict(definition_id=size['id'],role='size',values=[opt['id']])])[0]<300
  pv=preview(id)[1];g=gen(id,pv['revision'],[pv['rows'][0]['selection']]);vid=g[1]['results'][0]['variant_id'];assert gallery(id,0,[img()])[0]<300
  assert variant(id,vid,preview(id)[1]['revision'],price_vnd=115000,stock=4,active=True,default_variant_id=vid)[0]<300
  nav(p,'admin/products/'+id)
  assert p.get_by_label('Tóm tắt bảo hành').input_value()==summary
  p.get_by_role('button',name='Xem trước',exact=True).click();p.wait_for_timeout(1100)
  print('PREVIEW URL',p.url,'PREVIEW TEXT',body(p)[-5000:],flush=True)
  pp=ctx.pages[-1]
  if pp!=p:pp.wait_for_timeout(1000)
  previewtext=body(pp)
  check('G51 authorized actual preview',summary in previewtext,'Draft saved warranty in authorized product preview',previewtext[-2500:])
  pp.screenshot(path=str(D/'warranty-preview.png'),full_page=True)
  gueststatus=guest.request.get(A+'/catalog/products/'+id).status
  check('G51 draft private',gueststatus==404,'Anonymous draft product not exposed',gueststatus)
  p.reload();p.wait_for_timeout(1500)
  if p.get_by_role('button',name='Kiểm tra lại',exact=True).count():bclick(p,'Kiểm tra lại')
  print('READY TEXT',body(p)[-2200:],flush=True)
  # Normal staff publish through visible control, no alternate route if denied.
  if not p.get_by_role('button',name='Đăng bán',exact=True).is_enabled():
   note('G51 normal publication','BLOCKED','Eligible ordinary UI publication',body(p)[-2000:]);return
  bclick(p,'Đăng bán')
  print('PUBLISH TEXT',body(p)[-1500:],flush=True)
  if p.get_by_role('button',name='Xác nhận đăng bán',exact=True).count():bclick(p,'Xác nhận đăng bán')
  elif p.get_by_role('button',name='Xác nhận',exact=True).count():bclick(p,'Xác nhận')
  status=current(id).get('status');check('G51 normal publication',status=='published','Ordinary product publication when ready',status)
  if status!='published':return
  pg=guest.new_page();ub=observe_page(pg,'products/'+id,'warranty-public')
  for label in ['Tóm tắt bảo hành']:
   t=pg.get_by_text(label,exact=True)
   if t.count():t.first.click();pg.wait_for_timeout(350)
  ub['expanded_text']=body(pg);pg.screenshot(path=str(D/'warranty-public-expanded.png'),full_page=True)
  def actual_state():
   return {'aggregate':current(id),'fixed_values':get('/admin/products/'+id+'/fixed-values'),'dimensions':get('/admin/products/'+id+'/dimensions'),'gallery':get('/admin/products/'+id+'/gallery'),'variants':get('/admin/products/'+id+'/typed-variants'),'public':guest.request.get(A+'/catalog/products/'+id).json()}
  before=actual_state()
  check('G51 public warranty API/UI',before['public'].get('model',{}).get('warranty_summary')==summary and summary in ub['expanded_text'],'Published product warranty visible on public UI and API',{'public':before['public'],'text':ub['expanded_text'][-2500:]})
  rr=variant(id,vid,preview(id)[1]['revision'],price_vnd=115000,stock=2,active=True);after=actual_state()
  def essentials(x):
   agg=x['aggregate'];return {k:agg.get(k) for k in ['id','name','slug','category','description','warranty_summary','image','status','default_variant_id']}
  unchanged=essentials(before)==essentials(after) and before['fixed_values']==after['fixed_values'] and before['gallery']['media']==after['gallery']['media'] and before['dimensions']['dimensions']==after['dimensions']['dimensions']
  vv0=next(v for v in before['variants']['variants'] if v['variant_id']==vid);vv1=next(v for v in after['variants']['variants'] if v['variant_id']==vid)
  check('MODEL004 observable commercial vs authored data',rr[0]<300 and vv0['stock']==4 and vv1['stock']==2 and unchanged and vv0['sku']==vv1['sku'] and vv0['canonical']==vv1['canonical'],'Stock-only supported commerce edit changes stock without touching authored content/warranty, references, dimensions/gallery/default/identity',{'stock_before':vv0['stock'],'stock_after':vv1['stock'],'unchanged':unchanged})
  listres=guest.request.get(A+'/catalog/products').json()
  def locate_product(x):
   if isinstance(x,dict):
    if x.get('id')==id or x.get('slug')==id:yield x
    for v in x.values():yield from locate_product(v)
   elif isinstance(x,list):
    for v in x:yield from locate_product(v)
  owned_list=list(locate_product(listres))
  public_detail=after['public'];pv=next(v for v in public_detail.get('variants',[]) if v.get('id')==vid)
  rrpub=guest.request.post(A+'/catalog/products/'+id+'/resolve',data={'dimensions':pv.get('typed_selection',{})});resolved=rrpub.json()
  operational_names={'stock','inventory','warehouse','order','purchase_limit','purchase_limits','warranty_claim','warranty_claims','stock_count','order_id','warehouse_id'}
  def exposed(d,path=''):
   if isinstance(d,dict):
    for k,v in d.items():
     q=path+'/'+k
     if k.lower() in operational_names:yield (q,v)
     yield from exposed(v,q)
   elif isinstance(d,list):
    for i,v in enumerate(d):yield from exposed(v,path+'/'+str(i))
  scope={'list_product':owned_list,'detail':public_detail,'resolve':resolved};leaks={k:list(exposed(v)) for k,v in scope.items()}
  check('MODEL004 public operational fields',bool(owned_list) and rrpub.status==200 and not any(leaks.values()),'List/detail/resolve no operational fields',{'list_match':len(owned_list),'resolve':rrpub.status,'leaks':leaks,'admin_aggregate_stock':after['aggregate'].get('stock')})
  p.reload();p.wait_for_timeout(1500);p.get_by_label('Tóm tắt bảo hành').fill('');bclick(p,'Lưu thay đổi');clear=current(id)
  pg.reload();pg.wait_for_timeout(1200);clearpub=guest.request.get(A+'/catalog/products/'+id).json();cleartxt=body(pg)
  check('G51 optional clear',clear.get('warranty_summary') in (None,'') and clearpub.get('model',{}).get('warranty_summary') in (None,'') and summary not in json.dumps(clearpub,ensure_ascii=False) and summary not in cleartxt and clear.get('description')==desc,'Clear optional summary without losing description or other content',{'admin_summary':clear.get('warranty_summary'),'description':clear.get('description'),'public_summary':clearpub.get('model',{}).get('warranty_summary'),'visible_old_summary':summary in cleartxt})
  (D/'warranty-surface.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','public':ub,'before':before,'after':after,'public_list_product':owned_list,'public_resolution':resolved,'public_operational_field_paths':leaks,'preview_text':previewtext},ensure_ascii=False,indent=2))
 task('MODEL004 complete',run)
 (D/'warranty-result.json').write_text(json.dumps({'release':'ded992fde9768f2d2f95fbea86906d7ed577a2f4','cases':verdict,'evidence':evidence},ensure_ascii=False,indent=2))

