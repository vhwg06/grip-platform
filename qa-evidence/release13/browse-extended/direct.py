import os,json,uuid,pathlib
from playwright.sync_api import sync_playwright
A=os.environ['QA_API_URL']; W=os.environ['QA_WEB_URL']; OUT=pathlib.Path.cwd(); evidence=[]
from urllib.parse import urlsplit,parse_qs
assert urlsplit(A).hostname=='127.0.0.1' and urlsplit(W).hostname=='127.0.0.1', 'Local isolated QA runtime only'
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
  # Smaller fresh fixture only for actual direct add. Do not rerun continuation.
  definition=ref('definition','r13-ready-finish','R13 Ready Finish',value_kind='text')
  fixtures=[]
  for slug,sels,price in [('r13-ready-qa',['Oak'],100000),('r13-needs-choice-qa',['Oak','Ash'],200000)]:
   path=prod(slug,[dim(definition,sels,'finish')]);vs=[create(path,slug+'-'+lab.lower(),{definition['id']:lab}) for lab in sels];gallery(path)
   for j,v in enumerate(vs):
    z=change(path,v,active=True,price_vnd=price+j*10000,stock=3,**({'default_variant_id':v['variant_id']} if j==0 else {}));assert z[0]<300,z
   assert publish(path)[0]<300
   fixtures.append(dict(slug=slug,variants=typed(path)['variants']))
  (OUT/'direct-fixtures.json').write_text(json.dumps(fixtures,indent=2,ensure_ascii=False))
  def do_width(width):
   c=b.new_context(viewport={'width':width,'height':900 if width==1440 else 844});q=c.new_page();q.set_default_timeout(9000)
   hits=[];phase='initial'
   def cap(r):
    if '/api/v1/cart/' in r.url and r.request.method=='POST':
     try:hits.append(dict(phase=phase,path=urlsplit(r.url).path,http=r.status,data=r.request.post_data_json,response=r.json()))
     except:pass
   q.on('response',cap)
   ready=fixtures[0]['slug'];multi=fixtures[1]['slug'];expected=fixtures[0]['variants'][0]
   def action(slug,name,role):
    link=q.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
    for level in range(1,10):
     box=link.locator('xpath='+'/'.join(['..']*level))
     if box.locator('a[aria-label^="Xem "][href^="#/products/"]').count()!=1:break
     x=box.get_by_role(role,name=name,exact=True)
     if x.count()==1:return x
    return None
   def browse():
    q.goto(W+'/');q.get_by_role('combobox').first.wait_for();q.wait_for_timeout(650);q.get_by_role('combobox').first.select_option(label='Giá: thấp đến cao');q.wait_for_timeout(650)
   def badge():
    g=q.get_by_role('link',name='Giỏ hàng',exact=True)
    return [x.inner_text() for x in g.all() if x.is_visible()]
   browse();before_badge=badge();multi_button=action(multi,'Thêm vào giỏ','button');detail=action(multi,'Xem chi tiết','link')
   multi_safe=(multi_button is None or not multi_button.is_enabled()) and detail is not None and detail.is_visible()
   assert multi_safe,'Unresolved tile lacks correct direct-add gating'
   phase='unresolved-detail';detail.click();q.wait_for_timeout(750);q.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for()
   detail_path=q.url.replace(W,'');detail_body=q.locator('body').inner_text();detail_badge=badge();choice_opened=detail_path.endswith('#/products/'+multi) and 'Oak' in detail_body and 'Ash' in detail_body and detail_badge==before_badge
   phase='browse-ready';browse();ready_before=badge();q.wait_for_timeout(200)
   ad=action(ready,'Thêm vào giỏ','button');assert ad is not None and ad.is_enabled()
   # Actual observed public sole variant and commerce eligibility, not hidden state.
   pub=guest.request.get(A+'/catalog/products/'+ready).json();assert len(pub['variants'])==1 and pub['variants'][0]['id']==expected['variant_id'] and pub['variants'][0]['sku']==expected['sku']
   phase='click';ad.click();q.get_by_text('Đã thêm vào giỏ hàng.',exact=False).filter(visible=True).first.wait_for();q.wait_for_timeout(300);feedback=q.locator('body').inner_text();post_badge=badge()
   q.screenshot(path=str(OUT/(str(width)+'-feedback.png')),full_page=True)
   phase='cart';q.goto(W+'/#/cart');q.get_by_role('heading',name='Giỏ hàng của bạn',exact=True).wait_for();q.wait_for_timeout(450)
   cartbody=q.locator('body').inner_text();controls=q.locator('input,button,select').evaluate_all("(es)=>es.filter(e=>e.getClientRects().length).map(e=>[e.tagName,e.getAttribute('aria-label'),e.innerText,e.value])")
   q.screenshot(path=str(OUT/(str(width)+'-cart.png')),full_page=True)
   sku_eligibility=[x for x in hits if x['phase']=='click' and x['http']==200 and x['data'].get('variant_id')==expected['variant_id'] and x['data'].get('product_id')==ready and x['data'].get('requested_qty')==1 and x['response'].get('eligible') is True]
   # Guest cart stores local public state; exact unique variant correlation uses
   # public sole variant + actual click eligibility ID + displayed cart selection/quantity.
   exact=bool(sku_eligibility) and ready in cartbody and 'Oak' in cartbody and '1 sản phẩm trong giỏ hàng' in cartbody and (ready+'× 1') in cartbody and '100.000' in cartbody and multi not in cartbody and 'Đã thêm vào giỏ hàng' in feedback
   note('U-N15-'+str(width),'PASS' if exact and multi_safe and choice_opened else 'FAIL',dict(fixture_expected=expected,public_only_variant=pub['variants'][0],unresolved_detail_path=detail_path,unresolved_choices_visible=choice_opened,before_badge=before_badge,detail_badge=detail_badge,ready_before_badge=ready_before,post_click_badge=post_badge,click_eligibility=sku_eligibility,cart_body=cartbody,visible_cart_controls=controls,result_feedback=feedback[:3500],evidence_note='Guest local cart has no separate mutation HTTP; exact identity proven by same unique public and admin SKU/ID, actual post-click eligibility request, and actual cart product/selection/one unit. Stop at cart.'))
   c.close()
  for width in [390,1440]:task('U-N15-'+str(width),lambda w=width:do_width(w))
  (OUT/'direct-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'direct-fixture-http.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
