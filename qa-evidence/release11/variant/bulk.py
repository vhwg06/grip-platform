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
   headings=p.get_by_role('heading').all_text_contents()
   result_lines=[line.strip() for line in txt.splitlines() if any(token.lower() in line.lower() for token in ['Kết quả từng phiên bản','Đã cập nhật','Bỏ qua','Thất bại','updated','skipped','failed'])]
   return dict(writes=calls,ui=txt[-5500:],enabled=enabled,input_valid=valid,headings=headings,result_lines=result_lines)
  def one():
   path,vs=setup('r11-bulk-price',['Red','Blue','Green'])
   a=bulk(path,[v['variant_id'] for v in vs],price=400000);rd=typed(path)['variants']
   good=len(a['writes'])==3 and all(x['http']<300 for x in a['writes']) and all(v['price_vnd']==400000 for v in rd) and a['ui'].count('Đã cập nhật')>=3
   note(bid(1),'PASS' if good else 'FAIL',dict(batch=a,readback=rd))
  task(bid(1),one)
  def two():
   path,vs=setup('r11-bulk-mixed',['Red','Blue','Green'])
   for v in vs[1:]:assert change(path,v,active=False,price_vnd=120000,stock=3)[0]<300
   ids=[v['variant_id'] for v in vs[:2]]
   a=bulk(path,ids,price=0);rd={x['variant_id']:x for x in typed(path)['variants']};calls={x['path'].split('/')[-1]:x for x in a['writes']}
   if len(calls)!=2:note(bid(2),'BLOCKED',dict(batch=a,readback=rd));return
   failed=calls[ids[0]];updated=calls[ids[1]]
   good=failed['http']>=400 and failed['response'].get('error') in ['VARIANT_NOT_SALE_READY','DEFAULT_VARIANT_NOT_SALE_READY'] and updated['http']<300 and rd[ids[0]]['price_vnd']==120000 and rd[ids[1]]['price_vnd']==0 and 'Đã cập nhật' in a['ui'] and 'Thất bại' in a['ui']
   note(bid(2),'PASS' if good else 'FAIL',dict(batch=a,readback=rd))
  task(bid(2),two)
  def three():
   path,vs=setup('r11-bulk-status',['Red','Blue','Green'])
   ids=[v['variant_id'] for v in vs];a=bulk(path,ids[:2],op='Ngừng dùng');rd={x['variant_id']:x for x in typed(path)['variants']};calls={x['path'].split('/')[-1]:x for x in a['writes']}
   assert len(calls)==2,a
   mixed=calls[ids[0]]['http']==409 and calls[ids[0]]['response'].get('error')=='DEFAULT_VARIANT_NOT_SALE_READY' and calls[ids[1]]['http']<300 and rd[ids[0]]['active'] and not rd[ids[1]]['active'] and 'Thất bại' in a['ui'] and 'Đã cập nhật' in a['ui']
   assert change(path,vs[2],active=False,price_vnd=120000,stock=3)[0]<300
   # Final sale-ready default selected together with already inactive variant, normal batch.
   final=bulk(path,ids[:2],op='Ngừng dùng');after=typed(path)['variants'];last=next((x for x in final['writes'] if x['path'].endswith(ids[0])),None)
   good=mixed and last is not None and last['http']==409 and last['response'].get('error')=='VARIANT_NOT_SALE_READY' and sum(v['active'] for v in after)==1
   note(bid(3),'PASS' if good else 'FAIL',dict(mixed=a,after_mixed=rd,final_batch=final,after=after))
  task(bid(3),three)
  def four():
   path,vs=setup('r11-bulk-pack',['Red','Blue','Green'])
   ids=[v['variant_id'] for v in vs[:2]]
   pack=ref('pack','bulk-pack1','Bulk QA Box',selling_unit='box',quantity=2,base_unit='piece')
   a=bulk(path,ids,op='Gán quy cách bán',pack_id=pack['id'],pack_label=pack['name']);rd={x['variant_id']:x for x in typed(path)['variants']}
   valid=len(a['writes'])==2 and all(w['http']<300 for w in a['writes']) and all(rd[i]['pack']==pack['name'] for i in ids) and a['ui'].count('Đã cập nhật')>=2
   badpack=ref('pack','bulk-pack2','Bulk QA Inactive Box',selling_unit='box',quantity=2,base_unit='piece')
   def deact():
    now=next(x for x in ok('GET','/admin/references') if x['id']==badpack['id']);z=req('PUT','/admin/references/'+badpack['id'],dict(now,active=False));assert z[0]<300,z
   inactive=bulk(path,ids,op='Gán quy cách bán',pack_id=badpack['id'],pack_label=badpack['name'],pre_submit=deact)
   # Wrong kind via normal per-item Pack write observed from real batch UI.
   wrong=ref('material','bulk-wrong','Bulk QA Material');assert a['writes'];packpath=a['writes'][0]['path']
   x=req('PUT',packpath,dict(revision=typed(path)['revision'],pack_id=wrong['id']));after={v['variant_id']:v for v in typed(path)['variants']}
   badwrites=inactive['writes'];good=valid and len(badwrites)==2 and all(w['http']>=400 and w['response'].get('error')=='MASTER_INACTIVE' for w in badwrites) and err(x,'MASTER_KIND_MISMATCH') and all(after[i]['pack']==pack['name'] for i in ids)
   note(bid(4),'PASS' if good else 'FAIL',dict(batch=a,readback=rd,inactive_batch=inactive,wrong_kind=x,after=after))
  task(bid(4),four)
  (OUT/'bulk-r11-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False))
  b.close()
try:run()
finally:(OUT/'bulk-r11-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
