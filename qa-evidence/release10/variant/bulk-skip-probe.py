import os,json,uuid,pathlib
from playwright.sync_api import sync_playwright
A=os.environ['QA_API_URL']; W=os.environ['QA_WEB_URL']; OUT=pathlib.Path.cwd(); evidence=[]
def run():
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']); ctx=b.new_context(viewport={'width':1440,'height':1000}); guest=b.new_context(); p=ctx.new_page(); p.set_default_timeout(5000)
  p.goto(W+'/#/admin/products');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for()
  api=ctx.request
  auth=api.post(A+'/admin/session',data=dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']));print('API login',auth.status,flush=True)
  def req(m,path,data=None):
   r=api.fetch(A+path,method=m,data=data) if data is not None else api.fetch(A+path,method=m)
   try:x=r.json()
   except:x=r.text()
   evidence.append(dict(method=m,path=path,status=r.status,payload=data,response=x));return r.status,x
  def ok(m,path,data=None):
   s,r=req(m,path,data);assert s<300,(s,r);return r
  def ref(kind,code,name,**kw):
   d=dict(id='',kind=kind,code='vqa-'+code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);d.update(kw);return ok('POST','/admin/references',d)
  def prod(id,dims):
   path='/admin/products/'+id;ok('POST','/admin/products',dict(id=id,name=id,slug=id,description='Variant QA',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]));ok('PUT',path+'/dimensions',dict(revision=0,dimensions=dims));return path
  def dim(d,values,role='other'):return dict(definition_id=d['id'],role=role,values=values)
  verdict=[]
  def note(n,status,detail):
   v=dict(id=n,status=status,detail=detail);verdict.append(v);print("CASE",json.dumps(v,ensure_ascii=False),flush=True)
  def task(n,f):
   try:f()
   except Exception as e:note(n,'BLOCKED',str(e)[:1500])
  def typed(path):return ok('GET',path+'/typed-variants')
  def pv(path):return ok('POST',path+'/combinations/preview',{})
  def change(path,v,**kw):return req('PUT',path+'/typed-variants/'+v['variant_id'],dict(revision=typed(path)['revision'],**kw))
  def manual(path,sel,sku,**kw):return req('POST',path+'/variants/create',dict(revision=typed(path)['revision'],selection=sel,sku=sku,label=None,**kw))
  def gen(path,sel):return req('POST',path+'/combinations/generate',dict(revision=typed(path)['revision'],selected=[sel]))
  def create(path,sku,sel=None):
   if sel is None:sel=pv(path)['rows'][0]['selection']
   r=manual(path,sel,sku);assert r[0]<300,r
   return next(v for v in typed(path)['variants'] if v['variant_id']==r[1]['variant_id'])
  def err(r,c):return r[0]>=400 and isinstance(r[1],dict) and r[1].get('error')==c
  def current(path):return next(x for x in ok('GET','/admin/products') if x['id']==path.split('/')[-1])
  def publish(path):
   model=current(path); data={k:model[k] for k in ['id','name','slug','description','category','status','price_vnd','stock','revision','default_variant_id','image'] if k in model};data.update(status='published',preserve_variants=True,variants=[])
   return req('PUT',path,data)
  def gallery(path):return ok('PUT',path+'/gallery',dict(revision=0,media=[dict(id=str(uuid.uuid4()),path='/assets/storefront/21a9cbcb40e42432.webp',alt='VQA one',primary_image=True)]))
  def dims(path,ds):return req('PUT',path+'/dimensions',dict(revision=typed(path)['revision'],dimensions=ds))
  def fixed(path,df,value):return req('PUT',path+'/fixed-values/'+df['id'],dict(revision=current(path)['revision'],value=value))
  def nav(path):p.goto(W+'/#'+path);p.wait_for_timeout(900)
  def observe(path):
   nav(path);return p.locator('body').inner_text()
  def variant_g(n):return 'SC-GREEN-VARIANT-%03d'%n
  c=ref('definition','bulk-color','Bulk Color',value_kind='text')
  def bid(n):return 'SC-GREEN-BULK-%03d'%n
  def setup(name,labels,active=True):
   path=prod(name,[dim(c,labels,'finish')]);vs=[create(path,name+'-'+lab.lower(),{c['id']:lab}) for lab in labels];gallery(path)
   if active:
    for i,v in enumerate(vs):
     r=change(path,v,active=True,price_vnd=120000,stock=3,**({'default_variant_id':v['variant_id']} if i==0 else {}));assert r[0]<300,r
    assert publish(path)[0]<300
   return path,vs
  def open_product(path):
   p.goto(W+'/#/admin/products');p.wait_for_timeout(200);nav(path)
   p.get_by_label('Chọn phiên bản').first.wait_for();p.wait_for_timeout(550)
  def select_for(path,ids):
   # Actual UI row ancestor with SKU and its own checkbox, no implementation inspection.
   open_product(path);rows=typed(path)['variants'];boxes=p.get_by_label('Chọn phiên bản')
   assert boxes.count()==len(rows),(boxes.count(),len(rows))
   selected=[]
   for i in range(boxes.count()):
    cb=boxes.nth(i);labels=cb.evaluate("(el)=>{let n=el;for(let i=0;i<8&&n;i++,n=n.parentElement){let t=n.innerText||'';if(t.includes('SKU:')&&n.querySelectorAll('input[aria-label=\"Chọn phiên bản\"],input[type=checkbox]').length<=1)return t;}return '';}")
    # use identity matching from visible text, fallback only if displayed SKU verified.
    m=next((r for r in rows if ('SKU: '+r['sku']) in labels),None)
    if m and m['variant_id'] in ids:cb.check();selected.append(m['variant_id'])
   if len(selected)!=len(ids):
    raise RuntimeError('Could not reliably map variant controls to displayed SKU: '+str(selected))
  def bulk(path,ids,op=None,price=None,pack_id=None,pack_label=None,pre_submit=None):
   select_for(path,ids)
   if op:p.get_by_label('Thao tác').select_option(label=op)
   if price is not None:p.get_by_label('Giá hàng loạt (₫)',exact=True).fill(str(price))
   if pack_id is not None:
    chooser=p.locator('select').filter(has=p.locator('option',has_text=pack_label))
    assert chooser.count()==1,chooser.count();chooser.select_option(pack_id)
   calls=[]
   def capture(r):
    if path+'/' in r.url and '/typed-variants/' in r.url and r.request.method in ('PUT','POST'):
     try:calls.append(dict(path=r.url.split('/api/v1')[-1],http=r.status,payload=r.request.post_data_json,response=r.json()))
     except:pass
   p.on('response',capture)
   if pre_submit:pre_submit()
   btn=p.get_by_role('button',name='Áp dụng cho '+str(len(ids))+' phiên bản',exact=True)
   enabled=btn.is_enabled();valid=None
   if price is not None:valid=p.get_by_label('Giá hàng loạt (₫)',exact=True).evaluate('(e)=>e.checkValidity()')
   if enabled:
    btn.click();p.get_by_text('Kết quả từng phiên bản ('+str(len(ids))+')',exact=True).wait_for(timeout=20000);p.wait_for_timeout(450)
   txt=p.locator('body').inner_text();p.remove_listener('response',capture)
   return dict(writes=calls,ui=txt[-4500:],enabled=enabled,input_valid=valid)
  def result_rows(batch):
   ui=batch['ui']
   return [ln.strip() for ln in ui.splitlines() if re.match(r'^\d+\. ',ln.strip())] if False else [ln.strip() for ln in ui.splitlines() if '. ' in ln and ln.strip()[:1].isdigit()]
  def exercise():
   # Legitimate, ordinary bulk price handling: one last active default blocked at zero,
   # another inactive variant changes to zero, third inactive already zero (natural no-op).
   path,vs=setup('r10-bulk-skip',['Red','Blue','Green'])
   for v in vs[1:]:assert change(path,v,active=False,price_vnd=120000,stock=3)[0]<300
   assert change(path,vs[2],active=False,price_vnd=0,stock=3)[0]<300
   ids=[v['variant_id'] for v in vs]
   before=typed(path)
   mixed=bulk(path,ids,price=0)
   after=typed(path)
   repeated=bulk(path,ids,price=0)
   final=typed(path)
   reports=[result_rows(mixed),result_rows(repeated)]
   def summary(b):
    return [dict(path=x['path'],http=x['http'],error=x['response'].get('error'),status=x['response'].get('status'),revision=x['response'].get('revision')) for x in b['writes']]
   skip_seen=any('bỏ qua' in r.lower() or 'skipped' in r.lower() for rows in reports for r in rows)
   # The canonical scenario states three outcome categories but does not define
   # a trigger for skipped; this ordinary no-op probe does not invent one.
   note(bid(2),'PASS' if skip_seen else 'PARTIAL',dict(
    canonical_given='Select one eligible and one ineligible variant for the requested price; results updated/skipped/failed',
    extra_legitimate_probe='Included a third inactive variant whose price already equals request (no-op), then repeated same UI batch',
    before=before,after=after,final=final,
    mixed=summary(mixed),repeated=summary(repeated),visible_result_rows=reports,
    mixed_ui=mixed['ui'],repeated_ui=repeated['ui'],skipped_observed=skip_seen,
    limit='No definitive skipped trigger defined by canonical BDD; unchanged eligible price is a legitimate probe, not assumed normative trigger.'))
  task(bid(2),exercise)
  (OUT/'bulk-skip-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'bulk-skip-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
