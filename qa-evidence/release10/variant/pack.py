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
  color=ref('definition','pack-color','Pack QA Color',value_kind='text')
  pk=ref('pack','pack-projection','Pack QA Box',selling_unit='box',quantity=4,base_unit='piece')
  pd=ref('definition','pack-definition','Pack QA Definition',value_kind='master_reference',target_kind='pack')
  def checkout_for(ctx,slug,selection_label=None):
   q=ctx.new_page();q.set_default_timeout(12000);q.goto(W+'/#/products/'+slug);q.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for()
   if selection_label:
    red=q.get_by_label(selection_label,exact=True)
    if red.count():red.check()
   q.wait_for_timeout(400)
   body=q.locator('body').inner_text()
   q.get_by_label('Số lượng',exact=True).fill('2')
   placed=[]
   def cap(r):
    if r.request.method=='POST' and r.url.endswith('/orders') and r.status==201:
     o=r.json();placed.append(o['id'])
   q.on('response',cap)
   def btn(name):q.get_by_role('button',name=name,exact=True).last.click();q.wait_for_timeout(400)
   btn('Thêm vào giỏ');q.goto(W+'/#/checkout');q.wait_for_timeout(500)
   q.get_by_label('Họ tên').fill('QA Pack Projection');q.get_by_label('Số điện thoại').fill('0901234567');q.get_by_label('Địa chỉ giao hàng').fill('Synthetic QA Street');q.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');q.wait_for_timeout(450);q.get_by_label('Hình thức nhận hàng').select_option(index=1);q.get_by_label('Lịch khả dụng').select_option(index=1)
   btn('Tiếp tục thanh toán');q.get_by_label('Thanh toán khi nhận hàng').check();q.locator('input[type=checkbox]').check();btn('Kiểm tra đơn hàng');btn('Xác nhận đặt hàng');q.get_by_text('Xem chi tiết đơn hàng',exact=True).wait_for();q.get_by_text('Xem chi tiết đơn hàng',exact=True).click();q.wait_for_timeout(600)
   assert placed,'No synthetic order returned'
   q.close();return placed[-1],body
  def order_lines(ctx,oid):
   r=ctx.request.get(A+'/orders/'+oid);assert r.status==200,r.status;x=r.json()
   return x.get('items') or x.get('checkout_snapshot',{}).get('lines') or x.get('snapshot',{}).get('lines')
  def pack_test():
   fixtures=[]
   for kind in ['fixed','dimension','explicit']:
    slug='r10-pack-'+kind
    path=prod(slug,[dim(pd,[pk['id']],'pack')] if kind=='dimension' else [dim(color,['black'],'finish')])
    if kind=='fixed':assert fixed(path,pd,pk['id'])[0]<300
    v=create(path,'r10-pack-'+kind)
    if kind=='explicit':
     a=req('PUT',path+'/typed-variants/'+v['variant_id']+'/pack',dict(revision=typed(path)['revision'],pack_id=pk['id']));assert a[0]<300,a
    v=typed(path)['variants'][0]
    gallery(path);a=change(path,v,active=True,price_vnd=125000,stock=8,default_variant_id=v['variant_id']);assert a[0]<300,a;assert publish(path)[0]<300
    fixtures.append(dict(kind=kind,path=path,slug=slug,variant=v))
   def reads():
    out=[]
    for f in fixtures:
     a=typed(f['path'])['variants'][0]
     r=guest.request.get(A+'/catalog/products/'+f['slug']);assert r.status==200,r.status
     p2=r.json()
     z=guest.request.post(A+'/catalog/products/'+f['slug']+'/resolve',data={'dimensions':f['variant']['selection']});assert z.status==200,z.status
     out.append(dict(kind=f['kind'],admin=a,public=p2['variants'][0],resolve=z.json().get('variant'),fixed=p2.get('fixed_values'),dimensions=p2.get('typed_dimensions')))
    return out
   bef=reads();oldctx=b.new_context(viewport={'width':1440,'height':1000})
   old_id,old_pdp=checkout_for(oldctx,fixtures[0]['slug'],'black');old_line=order_lines(oldctx,old_id);assert old_line
   now=next(x for x in ok('GET','/admin/references') if x['id']==pk['id'])
   rn=ok('PUT','/admin/references/'+pk['id'],dict(now,name='Pack QA Box Renamed',quantity=6,selling_unit='box',base_unit='piece'))
   aft=reads();master=next(x for x in ok('GET','/admin/references') if x['id']==pk['id'])
   newctx=b.new_context(viewport={'width':1440,'height':1000});new_id,new_pdp=checkout_for(newctx,fixtures[0]['slug'],'black');new_line=order_lines(newctx,new_id)
   old_after_rename=order_lines(oldctx,old_id)
   current_ok=all(x['admin']['pack']=='Pack QA Box' and x['public']['pack']=='Pack QA Box' and x['resolve']['pack']=='Pack QA Box' for x in bef) and all(x['admin']['pack']=='Pack QA Box Renamed' and x['public']['pack']=='Pack QA Box Renamed' and x['resolve']['pack']=='Pack QA Box Renamed' for x in aft)
   same=all(x['admin']['variant_id']==y['admin']['variant_id'] and x['admin']['canonical']==y['admin']['canonical'] and x['admin']['selection']==y['admin']['selection'] for x,y in zip(bef,aft))
   history=old_line==old_after_rename and old_line[0]['pack']=='Pack QA Box' and new_line[0]['pack']=='Pack QA Box Renamed' and old_line[0]['quantity']==new_line[0]['quantity']==2 and old_line[0]['unit_price_vnd']==new_line[0]['unit_price_vnd']==125000
   note('R10-PACK-RENAME-CURRENT','PASS' if current_ok and same and master['id']==pk['id'] and master['quantity']==6 and history else 'FAIL',dict(before=bef,rename=rn,after=aft,master=master,prior_order_line=old_line,new_order_line=new_line,prior_order_after_rename=old_after_rename,history_unchanged=history,identity_unchanged=same))
   off=ok('PUT','/admin/references/'+pk['id'],dict(master,active=False))
   read_admin=[dict(kind=f['kind'],variant=typed(f['path'])['variants'][0]) for f in fixtures]
   # New reference commands via established real API; no direct storage changes.
   fresh=prod('r10-pack-new',[dim(color,['red'])]);bad=fixed(fresh,pd,pk['id'])
   u=prod('r10-pack-new-explicit',[dim(color,['blue'])]);vv=create(u,'r10-pack-new-explicit')
   x=req('PUT',u+'/typed-variants/'+vv['variant_id']+'/pack',dict(revision=typed(u)['revision'],pack_id=pk['id']))
   prior_after=order_lines(oldctx,old_id);new_after=order_lines(newctx,new_id)
   historical=all(z['variant']['pack']=='Pack QA Box Renamed' and z['variant']['variant_id']==f['variant']['variant_id'] and z['variant']['canonical']==f['variant']['canonical'] for z,f in zip(read_admin,fixtures))
   note('R10-PACK-INACTIVE-HISTORY','PASS' if historical and err(bad,'MASTER_INACTIVE') and err(x,'MASTER_INACTIVE') and prior_after==old_line and new_after==new_line else 'FAIL',dict(deactivate=off,refs_after=read_admin,denied_fixed=bad,denied_explicit=x,prior_history=prior_after,new_history=new_after))
  task('R10-PACK harness',pack_test)
  (OUT/'pack-r7-verdicts.json').write_text(json.dumps(verdict,indent=2,ensure_ascii=False));b.close()
try:run()
finally:(OUT/'pack-r7-trace.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
