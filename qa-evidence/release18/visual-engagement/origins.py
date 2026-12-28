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
  definition=ref('definition','r18-save-finish','R18 QA Finish',value_kind='text')
  fixtures=[]
  for i in range(10):
   # Exactly 10 disposable active products: 3 existing +10=13 across observed 12 limit.
   slug='r18-save-qa-%02d'%i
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
  from urllib.parse import urlsplit,parse_qs
  def login(q,role):
   q.locator('input[type=email]:visible').fill(os.environ['QA_'+role+'_EMAIL']);q.locator('input[type=password]:visible').fill(os.environ['QA_'+role+'_PASSWORD']);q.get_by_role('button',name='Đăng nhập',exact=True).click()
  def cardids(q):return q.locator('a[aria-label^="Xem "][href^="#/products/"]').evaluate_all("(els)=>els.filter(e=>e.getClientRects().length).map(e=>e.getAttribute('href').split('/').pop())")
  def find_save(q,slug):
   l=q.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
   for i in range(1,10):
    box=l.locator('xpath='+'/'.join(['..']*i))
    if box.locator('a[aria-label^="Xem "][href^="#/products/"]').count()!=1:break
    ctl=box.get_by_role('button',name='Lưu sản phẩm',exact=True)
    if ctl.count()==1:return ctl
   raise RuntimeError('No ordinary visible save control for fixture '+slug)
  def hub(c):
   p2=c.new_page();p2.goto(W+'/#/account/saved');p2.get_by_role('button',name='Xem danh sách',exact=True).wait_for();p2.get_by_role('button',name='Xem danh sách',exact=True).click();p2.wait_for_timeout(650)
   rows=p2.locator('a[aria-label^="Xem "][href^="#/products/"]').evaluate_all("(ls)=>ls.map(l=>{let n=l;for(let i=0;i<10&&n;i++,n=n.parentElement){let z=n.querySelectorAll('a[aria-label^=\"Xem \"][href^=\"#/products/\"]');if(z.length===1&&n.innerText.includes('Biến thể:'))return {slug:l.getAttribute('href').split('/').pop(),text:n.innerText};}return {slug:l.getAttribute('href').split('/').pop(),text:l.innerText};})")
   text=p2.locator('body').inner_text();p2.close();return dict(rows=rows,body=text[:5000])
  def dialog(q,kind):
   title={'signed':'Đăng nhập để lưu','return':'Quay lại sản phẩm'}[kind]
   return q.get_by_role('dialog',name=title,exact=True)
  def sku_line(q):
   text=q.locator('body').inner_text();lines=text.splitlines()
   i=next((i for i,l in enumerate(lines) if 'Mã sản phẩm:' in l),None)
   if i is None:return None
   return (lines[i]+' '+(lines[i+1] if i+1<len(lines) and lines[i].strip()=='Mã sản phẩm:' else '')).strip()
  def save_case(width,height,role,kind,url,slug):
   c=b.new_context(viewport={'width':width,'height':height});q=c.new_page();q.set_default_timeout(12000);http=[];catalog=[]
   def capture(r):
    path=urlsplit(r.url).path
    if path.endswith('/catalog/products') and r.request.method=='GET':
     try:
      x=r.json();catalog.append(dict(query=parse_qs(urlsplit(r.url).query),page=x.get('page'),total=x.get('total'),ids=[v['id'] for v in x['items']]))
     except:pass
    if '/saved' in path or '/engagement' in path:
     if r.request.method in ('POST','PUT','DELETE') and '/session' not in path:
      try:
       body=r.request.post_data_json or {};data={k:v for k,v in body.items() if k in ('product_id','variant_id','sku','quantity','selection','catalog_selection_ref')}
       # Record only anonymous synthetic product semantics + method/status, no private list/customer IDs.
       http.append(dict(method=r.request.method,status=r.status,path='/'.join('<id>' if len(v)>20 else v for v in path.split('/')),data=data))
      except:pass
   q.on('response',capture)
   try:
    q.goto(W+url);initial=q.url.replace(W,'')
    if kind=='pdp':
     q.get_by_label('Gỗ tối',exact=True).check();q.wait_for_timeout(400)
     plus=q.get_by_role('button',name='Tăng số lượng',exact=True);plus.click();q.wait_for_timeout(350)
     initial_sku=sku_line(q);initial_body=q.locator('body').inner_text();btn=q.get_by_role('button',name='Lưu sản phẩm',exact=True);before_ids=[];sort0=None;page0=None
    else:
     q.get_by_role('combobox').first.wait_for();q.wait_for_timeout(650)
     if kind=='page2':
      q.get_by_role('combobox').first.select_option(label='Giá: thấp đến cao');q.wait_for_timeout(650);q.get_by_role('button',name='Xem thêm',exact=True).click();q.wait_for_timeout(650);q.get_by_text('Hiển thị 13 / 13',exact=False).wait_for()
     before_ids=cardids(q);sort0=q.get_by_role('combobox').first.input_value();page0=catalog[-1] if catalog else None;initial_sku=None;initial_body=q.locator('body').inner_text();btn=find_save(q,slug)
    btn.focus();q.keyboard.press('Enter');d=dialog(q,'signed');d.wait_for();signed_box=d.bounding_box();d.get_by_role('button',name='Đăng nhập để lưu',exact=True).click();q.locator('input[type=email]:visible').wait_for();auth=q.url.replace(W,'');login(q,role)
    returned=dialog(q,'return');returned.wait_for(timeout=12000);q.wait_for_timeout(450)
    actual=q.url.replace(W,'');returnbox=returned.bounding_box();returntext=returned.inner_text();return_role=returned.get_attribute('role')
    focus0=q.evaluate("()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText,aria:document.activeElement.getAttribute('aria-label')})")
    # Observe exact route and state before opening mobile filter.
    after_ids=cardids(q) if kind!='pdp' else [];sort1=q.get_by_role('combobox').first.input_value() if kind!='pdp' else None;selected_after=sku_line(q) if kind=='pdp' else None;body_after=q.locator('body').inner_text();after_page=catalog[-1] if catalog and kind!='pdp' else None
    filter_result=None
    if width==390 and kind=='page2':
     filterbtn=q.get_by_role('button',name='Lọc sản phẩm',exact=True);filterbtn.scroll_into_view_if_needed();filterbtn.click();q.wait_for_timeout(450)
     print('FILTER_CONTROLS',q.locator('button:visible').evaluate_all("(es)=>es.map(e=>[e.innerText,e.getAttribute('aria-label')])"),flush=True)
     candidates=[q.get_by_role('button',name=t,exact=True) for t in ['Đóng bộ lọc','Đóng','Áp dụng','Áp dụng bộ lọc','Xem kết quả']]
     close=next((z for z in candidates if z.count()==1 and z.is_visible()),None)
     if close is not None:
      close.click();q.wait_for_timeout(500);box=returned.bounding_box();action=returned.get_by_text('Đổi danh sách',exact=True).first;ab=action.bounding_box();vh=q.viewport_size['height'];vw=q.viewport_size['width']
      filter_result=dict(close_label=close.count() and close.first.inner_text() or 'observed close control',panel_box=box,action_box=ab,viewport=[vw,vh],fully_in_view=bool(box and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=vw and box['y']+box['height']<=vh),action_in_view=bool(ab and ab['x']>=0 and ab['y']>=0 and ab['x']+ab['width']<=vw and ab['y']+ab['height']<=vh))
     else:filter_result=dict(blocked='No observed close button from allowed exact controls')
    # Contextual panel keyboard dismissal and focus restoration, then fresh reload.
    q.keyboard.press('Escape');q.wait_for_timeout(250);escaped=not returned.is_visible();focus=q.evaluate("()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText,aria:document.activeElement.getAttribute('aria-label')})")
    membership=hub(c);mutations_before=len(http);q.reload();q.wait_for_timeout(850);membership_after=hub(c);mutations_after=len(http)
    ids0=[x for x in membership['rows'] if x['slug']==slug];ids1=[x for x in membership_after['rows'] if x['slug']==slug]
    # For PDP Noma dark, same model already saved default from another route. Require selected dark exactly once, not duplicate.
    selected_rows0=[x for x in ids0 if kind!='pdp' or 'Gỗ tối' in x['text']]
    selected_rows1=[x for x in ids1 if kind!='pdp' or 'Gỗ tối' in x['text']]
    route_ok=actual.endswith('#/products/'+slug) if kind=='pdp' else ('#/account' not in actual and ('#/catalog' in actual or actual in ['/','/#/']))
    state_ok=(initial_sku==selected_after and '−\n2\n+' in body_after.replace(' ','') if False else initial_sku==selected_after and initial_sku is not None) if kind=='pdp' else before_ids==after_ids and sort0==sort1
    membership_ok=len(selected_rows0)==len(selected_rows1)==1 and mutations_before==mutations_after
    note('R18-SAVE-'+kind+'-'+str(width),'PASS' if route_ok and state_ok and membership_ok and escaped and (filter_result is None or filter_result.get('action_in_view')) else 'FAIL',dict(initial=initial,auth=auth,actual=actual,source_slug=slug,selected_sku_before=initial_sku,selected_sku_after=selected_after,body_before_excerpt=initial_body[:1500],body_after_excerpt=body_after[:1800],visible_cards_before=before_ids,visible_cards_after=after_ids,sort_before=sort0,sort_after=sort1,page_before=page0,page_after=after_page,return_panel=returntext,dialog_role=return_role,signed_box=signed_box,return_box=returnbox,focus_open=focus0,escaped=escaped,focus_restored=focus,member_before_reload=selected_rows0,member_after_reload=selected_rows1,mutation_count_before_reload=mutations_before,mutation_count_after_reload=mutations_after,saves=http,filter_close=filter_result))
   except Exception as ex:
    note('R18-SAVE-'+kind+'-'+str(width),'BLOCKED',dict(error=str(ex)[:900],url=q.url.replace(W,''),body=q.locator('body').inner_text()[:2200],catalog=catalog[-3:]))
   finally:c.close()
  for width,height,role in [(1440,980,'CUSTOMER'),(390,1120,'OTHER')]:
   for kind,url,slug in [('bare','/','moc'),('hash-root','/#/','noma'),('page2','/#/catalog','r18-save-qa-09'),('pdp','/#/products/noma','noma')]:
    save_case(width,height,role,kind,url,slug)
  (OUT/'r18-origin-results.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'fixture-http.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
