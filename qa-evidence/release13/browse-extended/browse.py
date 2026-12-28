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
  baseline=guest.request.get(A+'/catalog/products?category=Gh%E1%BA%BF%20b%C4%83ng&page=1&limit=12&sort=relevant').json()
  assert baseline['total']==3,('Unexpected fixture total',baseline['total'])
  definition=ref('definition','r13-browse-finish','R13 QA Finish',value_kind='text')
  fixtures=[]
  for i in range(10):
   # Exactly 10 disposable active products: 3 existing +10=13 across observed 12 limit.
   slug='r13-browse-qa-%02d'%i
   multi=i==1
   path=prod(slug,[dim(definition,['Oak','Ash'] if multi else ['Oak'],'finish')])
   sels=['Oak','Ash'] if multi else ['Oak']
   vs=[create(path,slug+'-'+lab.lower(),{definition['id']:lab}) for lab in sels]
   gallery(path)
   price=3500000 if i==9 else 100000*(i+1)
   for j,v in enumerate(vs):
    z=change(path,v,active=True,price_vnd=price+j*10000,stock=3,**({'default_variant_id':v['variant_id']} if j==0 else {}));assert z[0]<300,z
   z=publish(path);assert z[0]<300,z
   fixtures.append(dict(slug=slug,variants=typed(path)['variants']))
   print("FIXTURE",slug,len(vs),price,flush=True)
  (OUT/'fixture-summary.json').write_text(json.dumps(fixtures,indent=2,ensure_ascii=False))
  def do_width(width):
   c=b.new_context(viewport={'width':width,'height':900 if width==1440 else 844})
   q=c.new_page();q.set_default_timeout(9000)
   hits=[];cart_hits=[]
   def response(r):
    if '/api/v1/catalog/products' in r.url and r.request.method=='GET':
     try:
      x=r.json()
      if isinstance(x,dict) and 'items' in x:
       hits.append(dict(query=parse_qs(urlsplit(r.url).query),status=r.status,limit=x.get('limit'),page=x.get('page'),total=x.get('total'),has_more=x.get('has_more'),items=[dict(id=v['id'],slug=v.get('slug'),price_vnd=v.get('price_vnd'),category=v.get('category'),variant_count=v.get('variant_count')) for v in x['items']]))
     except:pass
    if '/api/v1/cart' in r.url:
     try:
      data=None if r.request.method=='GET' else r.request.post_data_json
      cart_hits.append(dict(path=urlsplit(r.url).path,method=r.request.method,http=r.status,data=data,response=r.json()))
     except:pass
   q.on('response',response)
   def card_ids():return q.locator('a[aria-label^="Xem "][href^="#/products/"]').evaluate_all("(els)=>els.filter(e=>e.getClientRects().length).map(e=>e.getAttribute('href').split('/').pop())")
   def tile(slug):
    a=q.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
    if a.count()!=1:return None
    return a.evaluate("(e)=>{let n=e;for(let i=0;i<10&&n;i++,n=n.parentElement){let links=Array.from(n.querySelectorAll('a[aria-label^=\"Xem \"][href^=\"#/products/\"]'));let controls=Array.from(n.querySelectorAll('button,a')).filter(a=>a.getClientRects().length).map(a=>({tag:a.tagName,text:(a.innerText||'').trim(),aria:a.getAttribute('aria-label'),href:a.getAttribute('href'),disabled:a.disabled||a.getAttribute('aria-disabled')==='true'}));if(links.length===1&&controls.some(x=>/Thêm vào giỏ|Xem chi tiết|Chọn tùy chọn|Xem sản phẩm|Hết hàng/i.test(x.text||x.aria||'')))return {text:n.innerText,controls};}return null;}")
   def snapshot(label):
    q.screenshot(path=str(OUT/(str(width)+'-'+label+'.png')),full_page=True)
   q.goto(W+'/');q.get_by_role('combobox').first.wait_for();q.wait_for_timeout(800)
   assert hits and hits[-1]['total']==13,hits
   q.get_by_role('combobox').first.select_option(label='Giá: thấp đến cao');q.wait_for_timeout(1000)
   before=card_ids();q.get_by_text('Hiển thị 12 / 13',exact=False).wait_for()
   first=hits[-1].copy();txt1=q.locator('body').inner_text();snapshot('before-more')
   more=q.get_by_role('button',name='Xem thêm',exact=True)
   assert more.count()==1 and more.is_enabled(),'Expected actual continuation control'
   more.click();q.wait_for_timeout(1000);q.get_by_text('Hiển thị 13 / 13',exact=False).wait_for()
   after=card_ids();txt2=q.locator('body').inner_text();snapshot('after-more');second=hits[-1].copy()
   sort_equal=first['query'].get('sort')==second['query'].get('sort') and first['query'].get('sort')!=['relevant']
   expected_ids=[x['id'] for x in first['items']]+[x['id'] for x in second['items']]
   prices=[x['price_vnd'] for x in first['items']+second['items']]
   continuation_good=first['page']==1 and second['page']==2 and first['limit']==second['limit']==12 and first['total']==second['total']==13 and first['has_more'] is True and second['has_more'] is False and first['query'].get('category')==second['query'].get('category')==['Ghế băng'] and sort_equal and len(before)==12 and after==expected_ids and len(after)==len(set(after))==13 and prices==sorted(prices) and 'Hiển thị 12 / 13' in txt1 and 'Hiển thị 13 / 13' in txt2 and (more.count()==0 or more.is_disabled())
   note('U-N16-'+str(width),'PASS' if continuation_good else 'FAIL',dict(first=first,second=second,visible_before=before,visible_after=after,counts=['Hiển thị 12 / 13' in txt1,'Hiển thị 13 / 13' in txt2],sort_preserved=sort_equal,final_continuation_visible=more.count()!=0))
   ready=fixtures[0]['slug'];unresolved=fixtures[1]['slug'];readytile=tile(ready);multi=tile(unresolved)
   # Identify direct Add controls only inside actual tile DOM with visible product ancestry.
   print('TILES',width,readytile,multi,flush=True)
   def scoped_action(slug,pattern):
    link=q.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
    # Locate actual nearest ancestor by visible controls and exactly one product image link.
    for level in range(1,10):
     container=link.locator('xpath='+'/'.join(['..']*level))
     if container.locator('a[aria-label^="Xem "][href^="#/products/"]').count()!=1:break
     x=container.get_by_role('button',name=pattern,exact=True)
     y=container.get_by_role('link',name=pattern,exact=True)
     if x.count()==1:return x
     if y.count()==1:return y
    return None
   ad=scoped_action(ready,'Thêm vào giỏ')
   multiadd=scoped_action(unresolved,'Thêm vào giỏ')
   detail_action=next((x for x in [scoped_action(unresolved,t) for t in ['Xem chi tiết','Chọn tùy chọn','Xem sản phẩm']] if x is not None),None)
   direct_enabled=ad is not None and ad.is_visible() and ad.is_enabled()
   multi_requires=detail_action is not None and detail_action.is_visible() and (multiadd is None or not multiadd.is_enabled())
   if not direct_enabled:
    note('U-N15-'+str(width),'FAIL' if readytile and any(x['tag']=='A' and x['href'] and '#/products/' in x['href'] for x in readytile['controls']) else 'PARTIAL',dict(ready_tile=readytile,unresolved_tile=multi,ready_fixture=fixtures[0],ready_add_enabled=False,unresolved_requires_detail=multi_requires,reason='Single visible sellable stock=3 fixture has no direct Add action; cart behavior not observed.'))
    c.close();return
   # One ordinary click only, no checkout. Inspect actual cart and exact selected variant.
   ad.click();q.wait_for_timeout(1000);post=q.locator('body').inner_text();snapshot('direct-add')
   expected=fixtures[0]['variants'][0]
   q.goto(W+'/#/cart');q.wait_for_timeout(1000);q.get_by_text(ready,exact=False).first.wait_for(timeout=7000)
   cartbody=q.locator('body').inner_text();snapshot('cart')
   print('CART',width,cartbody[:1800],flush=True)
   # Actual cart network contains exact variant identity if service exposes it.
   def scan(x):
    out=[]
    if isinstance(x,dict):
     if any(k in x for k in ['variant_id','variantId','sku','product_id','productId']) and any(k in x for k in ['quantity','qty']):out.append(x)
     for v in x.values():out+=scan(v)
    elif isinstance(x,list):
     for v in x:out+=scan(v)
    return out
   rows=[]
   for h in cart_hits:
    if h['http']<300:rows+=scan(h['response'])
   matching=[x for x in rows if x.get('variant_id',x.get('variantId'))==expected['variant_id'] or x.get('sku')==expected['sku']]
   final_qty=matching[-1].get('quantity',matching[-1].get('qty')) if matching else None
   if matching:
    grade='PASS' if final_qty==1 and multi_requires and ready in cartbody else 'FAIL'
   else:grade='PARTIAL'
   note('U-N15-'+str(width),grade,dict(ready_tile=readytile,unresolved_tile=multi,unresolved_requires_detail=multi_requires,ready_fixture=expected,cart_exact_variant_observed=bool(matching),quantity=final_qty,cart_body=cartbody,cart_feedback=post[-1800:],http=cart_hits,limit='No checkout or external action.'))
   c.close()
  for width in [390,1440]:task('browse-'+str(width),lambda w=width:do_width(w))
  (OUT/'browse-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'fixture-http.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
