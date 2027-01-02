"""R10 actual stable Master Pack projection through fixed, dimensional and explicit assignment paths."""
import os,sys,uuid,json,urllib.request,urllib.error,urllib.parse,http.cookiejar
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'frontend/tests'))
from qa5_pack_fixture import seed
base=os.environ['GRIP_TEST_API'].removesuffix('/api/v1')
assert base.startswith('http://127.0.0.1:') and os.environ['DATABASE_URL'].endswith('/grip_test')
def call(c,method,path,data=None,want=200,headers=None):
 r=c.fetch('/api/v1'+path,method=method,**({'data':data} if data is not None else {}),headers=headers)
 assert r.status==want,(method,path,r.status,want,r.text()[:400])
 return r.json() if r.status!=204 else None
class Response:
 def __init__(self,r):self.status=r.status;self.ok=200<=r.status<300;self.raw=r.read()
 def json(self):return json.loads(self.raw)
 def text(self):return self.raw.decode(errors='replace')
class Client:
 def __init__(self):self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def fetch(self,path,method='GET',data=None,headers=None):
  h={'Accept':'application/json',**(headers or {})}
  if data is not None:h['Content-Type']='application/json'
  req=urllib.request.Request(base+path,method=method,headers=h,data=json.dumps(data).encode() if data is not None else None)
  try:r=self.opener.open(req,timeout=10)
  except urllib.error.HTTPError as e:r=e
  return Response(r)
staff,customer,guest=Client(),Client(),Client()
call(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
call(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
pid,slug,name,vid,sku,packid=seed(staff)
refs=call(staff,'GET','/admin/references')
packdef=next(r for r in refs if r.get('target_kind')=='pack')
finish=next(r for r in refs if r['name']=='Hoàn thiện QA');red=next(r for r in refs if r['parent_id']==finish['id'])
def typed_model(kind):
 suffix=uuid.uuid4().hex[:8];pid='qa-'+kind+'-'+suffix;name='QA '+kind+' '+suffix;root='/admin/products/'+pid
 model=call(staff,'POST','/admin/products',{'id':pid,'name':name,'category':'Ghế băng','description':'Synthetic reference projection','price_vnd':0,'stock':0,'status':'draft','image':'/assets/storefront/21a9cbcb40e42432.webp','variants':[]},201)
 dims=[{'definition_id':finish['id'],'role':'finish','values':[red['id']]}];selection={finish['id']:red['id']}
 if kind=='dimension':
  dims.append({'definition_id':packdef['id'],'role':'pack','values':[packid]});selection[packdef['id']]=packid
 elif kind=='assigned':
  # Fixed value initially points to a different master; explicit assignment must take precedence.
  alt=call(staff,'POST','/admin/references',{'kind':'pack','code':'qa-alt-'+suffix,'name':'Hộp khác '+suffix,'quantity':3,'selling_unit':'hộp','base_unit':'chiếc'})
  call(staff,'PUT',root+'/fixed-values/'+packdef['id'],{'value':alt['id'],'revision':model['revision']})
 revision=call(staff,'GET',root+'/dimensions')['revision']
 rev=call(staff,'PUT',root+'/dimensions',{'revision':revision,'dimensions':dims})['revision']
 created=call(staff,'POST',root+'/variants/create',{'revision':rev,'selection':selection,'sku':'qa-'+suffix})
 v=created['variant_id'];rev=created['revision']
 if kind=='assigned':
  rev=call(staff,'PUT',root+'/typed-variants/'+v+'/pack',{'revision':rev,'pack_id':packid})['revision']
 call(staff,'PUT',root+'/typed-variants/'+v,{'revision':rev,'price_vnd':120000,'stock':20,'active':True,'default_variant_id':v})
 gallery=call(staff,'GET',root+'/gallery')
 call(staff,'PUT',root+'/gallery',{'revision':gallery['revision'],'media':[{'id':'qa-media-'+suffix,'path':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic','primary_image':True}]})
 fresh=next(x for x in call(staff,'GET','/admin/products') if x['id']==pid)
 call(staff,'PUT',root,{**{k:fresh[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')},'preserve_variants':True,'status':'published','variants':[]})
 return (pid,fresh['slug'],v,selection)
fixed=(pid,slug,vid,{finish['id']:red['id']});dim=typed_model('dimension');assigned=typed_model('assigned')
models=[fixed,dim,assigned]
def line_check(l,label,n):
 assert l['pack']==label and l['pack_details']=={'reference_id':packid,'name':label,'selling_unit':'bộ','base_unit':'chiếc','quantity':n},l
def projections(label,n):
 # Read all-list cache first, then fresh detail/resolve and staff typed variants.
 allp=call(guest,'GET','/products');admin=call(staff,'GET','/admin/products')
 for pid,slug,vid,sel in models:
  public=call(guest,'GET','/catalog/products/'+slug);v=next(v for v in public['variants'] if v['id']==vid);line_check(v,label,n)
  resolved=call(guest,'POST','/catalog/products/'+slug+'/resolve',{'dimensions':sel});line_check(resolved['variant'],label,n)
  for collection in (allp,admin):
   p=next(p for p in collection if p['id']==pid);line_check(next(v for v in p['variants'] if v['id']==vid),label,n)
  p=call(guest,'GET','/products/'+pid);line_check(next(v for v in p['variants'] if v['id']==vid),label,n)
  preview=call(staff,'GET','/admin/products/'+pid+'/storefront-preview');line_check(next(v for v in preview['variants'] if v['id']==vid),label,n)
  tv=call(staff,'GET','/admin/products/'+pid+'/typed-variants');line_check(next(v for v in tv['variants'] if v['variant_id']==vid),label,n)
  if pid==dim[0]:assert label in v['label']
def quote(c,model,extra=None):
 pid,slug,vid,_=model;items=[{'product_id':pid,'variant_id':vid,'quantity':2}]
 op=next(x for x in call(c,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-pickup')
 q=call(c,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':op['id'],'slot':op['slots'][0],**(extra or {})})
 return items,q
def place(c,items,q,ack=None,want=201):
 body={'items':items,'quote_id':q['id'],'customer_name':'Synthetic Pack','phone':'0900000000','payment_method':'cod'}
 if ack is not None:body['handoff_revalidation_accepted']=ack
 return call(c,'POST','/orders',body,want,headers={'Idempotency-Key':str(uuid.uuid4())})
projections('Bộ 4 QA',4)
# Genuine historical order and accepted B2B quote before reference mutation.
items,q=quote(customer,dim);old_order=place(customer,items,q);line_check(old_order['items'][0],'Bộ 4 QA',4)
biz=call(customer,'POST','/membership/businesses',{'name':'QA Pack drift business'},201)['id']
rid=call(customer,'POST','/business/requests',{'business_id':biz,'request_type':'order_assistance','summary':'Pack drift','requirements':'Synthetic fixed qty2'},201)['id'];path='/business/requests/'+rid
proposal=call(staff,'POST','/admin'+path+'/proposal',{'summary':'Fixed Pack','items':[{'product_id':fixed[0],'variant_id':fixed[2],'quantity':2}]})['proposals'][0]
issued=call(staff,'POST','/admin'+path+'/quotation',{'proposal_id':proposal['id']})['quotations'][0]
accepted=call(customer,'POST',path+'/accept',{'quotation_id':issued['id']});historic=accepted['quotations'][0]['lines'];line_check(historic[0],'Bộ 4 QA',4)
def mutate(label,n):
 ref=next(r for r in call(staff,'GET','/admin/references') if r['id']==packid)
 v={k:ref[k] for k in ('kind','code','description','position','active','selling_unit','base_unit','revision')};v.update(name=label,quantity=n)
 call(staff,'PUT','/admin/references/'+packid,v)
mutate('Bộ tên mới QA',4);projections('Bộ tên mới QA',4)
for model in models:
 items,q=quote(guest,model);line_check(q['snapshot']['lines'][0],'Bộ tên mới QA',4)
 old_q=q;old_items=items
# Quantity-only drift must invalidate a previously accepted checkout snapshot even when label stays same.
mutate('Bộ tên mới QA',6);projections('Bộ tên mới QA',6)
place(guest,old_items,old_q,want=409)
for model in models:
 items,q=quote(guest,model);line_check(q['snapshot']['lines'][0],'Bộ tên mới QA',6);assert q['snapshot']['total_vnd']==240000
 direct=place(guest,items,q);line_check(direct['items'][0],'Bộ tên mới QA',6);assert direct['items'][0]['quantity']==2
current=call(customer,'GET',path+'/handoff/current');line_check(current['lines'][0],'Bộ tên mới QA',6)
items,q=quote(customer,fixed,{'business_id':biz,'handoff_id':accepted['handoff']['id']})
assert q['snapshot']['handoff']['pack_revalidation'][0]['reason']=='changed' and q['snapshot']['handoff']['lines']==historic
place(customer,items,q,False,409);order=place(customer,items,q,True);line_check(order['items'][0],'Bộ tên mới QA',6)
assert order['items'][0]['quantity']==2 and order['total_vnd']==240000
assert call(customer,'GET',path)['quotations'][0]['lines']==historic
receipt=call(customer,'GET','/orders/'+old_order['id']+'/receipt');line_check(receipt['items'][0],'Bộ 4 QA',4)
print('PASS stable current Pack ID fixed/dimensional/assigned precedence, warm cache/public/resolve/preview/staff, isolated label and quantity mutations, direct order, stale quote conflict, B2B ack and immutable history',flush=True)

# ORD-SNP-002: mutate only the existing historical dimensional model after
# all old Pack, direct order and B2B assertions. Current Catalog is not
# purchase-time authority, including when it is explicitly discontinued.
historical_path='/orders/'+old_order['id']
historical_order=call(customer,'GET',historical_path)
historical_list=call(customer,'GET','/orders')
historical_fulfillment=call(customer,'GET',historical_path+'/fulfillment')
assert historical_order==old_order and any(o==historical_order for o in historical_list)
assert receipt['items']==old_order['items'] and receipt['snapshot']==old_order['checkout_snapshot'] and receipt['total_vnd']==old_order['total_vnd']
historic_pid,historic_slug,historic_vid,_=dim
root='/admin/products/'+historic_pid
typed=call(staff,'GET',root+'/typed-variants')
before_variant=next(v for v in typed['variants'] if v['variant_id']==historic_vid)
assert before_variant['price_vnd']==120000 and before_variant['active']
call(staff,'PUT',root+'/typed-variants/'+historic_vid,{'revision':typed['revision'],'price_vnd':150000})
fresh=next(p for p in call(staff,'GET','/admin/products') if p['id']==historic_pid)
assert fresh['status']=='published' and fresh['name']==old_order['items'][0]['name'] and fresh['slug']==historic_slug
new_title=fresh['name']+' QA giá hiện tại'
body={k:fresh[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')}
call(staff,'PUT',root,{**body,'name':new_title,'preserve_variants':True,'status':'published','variants':[]})
public=call(guest,'GET','/catalog/products/'+historic_slug)
assert public['model']['id']==historic_pid and public['model']['name']==new_title and public['model']['price_vnd']==150000
current_variant=next(v for v in public['variants'] if v['id']==historic_vid)
assert current_variant['price_vnd']==150000 and current_variant['sku']==old_order['items'][0]['sku']
line_check(current_variant,'Bộ tên mới QA',6)
assert call(customer,'GET',historical_path)==historical_order
assert call(customer,'GET',historical_path+'/receipt')==receipt
# ORD-ENG-002: the historical order is still pending while current Catalog
# is published; an actual owner query must not infer review eligibility.
def eligibility_read(actor,product,want=200):
 try:return call(actor,'GET','/engagement/products/'+product+'/eligibility',want=want)
 except Exception:raise AssertionError('fixture review eligibility read failed') from None
no_review={'eligible':False,'already_submitted':False}
assert historical_order['status']=='pending'
assert eligibility_read(customer,historic_pid)==no_review
# Published -> archived is the ordinary terminal lifecycle transition;
# preserve variants and use a fresh revision of this exact synthetic model.
fresh=next(p for p in call(staff,'GET','/admin/products') if p['id']==historic_pid)
assert fresh['status']=='published' and fresh['name']==new_title
catalog_query=urllib.parse.urlencode({'q':new_title,'page':1,'limit':12})
assert any(p['id']==historic_pid for p in call(guest,'GET','/catalog/products?'+catalog_query)['items'])
body={k:fresh[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')}
call(staff,'PUT',root,{**body,'preserve_variants':True,'status':'archived','variants':[]})
archived=next(p for p in call(staff,'GET','/admin/products') if p['id']==historic_pid)
assert archived['status']=='archived' and archived['name']==new_title and archived['slug']==historic_slug
assert call(guest,'GET','/catalog/products/'+historic_slug,want=404)=={'error':'Không tìm thấy.'}
assert all(p['id']!=historic_pid for p in call(guest,'GET','/catalog/products?'+catalog_query)['items'])
assert call(customer,'GET',historical_path)==historical_order
assert call(customer,'GET','/orders')==historical_list
assert call(customer,'GET',historical_path+'/fulfillment')==historical_fulfillment
assert call(customer,'GET',historical_path+'/receipt')==receipt
assert historical_order['items'][0]['unit_price_vnd']==120000 and historical_order['items'][0]['name']!=new_title
line_check(historical_order['items'][0],'Bộ 4 QA',4)
print('PASS ORD-SNP-002: real Catalog renamed/repriced and terminal archived/public unavailable; own historical Order/list/fulfillment/receipt exactly unchanged, no additional Order',flush=True)

# ORD-ENG-002: only progress this already-owned pickup group's real lifecycle
# after all prior archive/immutable-purchase assertions. Catalog stays archived.
# No new Order, quote, review, or handoff mutation is introduced.
def owned_fixture_read(actor,route):
 try:return call(actor,'GET',route)
 except Exception:raise AssertionError('fixture historical read failed') from None
def advance_pickup(group,status):
 try:return call(staff,'POST','/admin'+historical_path+'/fulfillments/'+group['id']+'/transition',{'version':group['version'],'status':status})
 except Exception:raise AssertionError('fixture pickup transition failed') from None

before_owner=owned_fixture_read(customer,'/orders')
assert before_owner==historical_list and len(before_owner)==2
assert all(row['status']=='pending' for row in before_owner)
assert {row['id'] for row in before_owner}=={old_order['id'],order['id']}
other_order_path='/orders/'+order['id']
other_before={suffix:owned_fixture_read(customer,other_order_path+suffix) for suffix in ('','/fulfillment','/receipt')}
assert other_before['']==order
guest_before=owned_fixture_read(guest,'/orders')
assert len(guest_before)==len(models) and all(row['status']=='pending' for row in guest_before)
assert owned_fixture_read(customer,historical_path)==historical_order
assert owned_fixture_read(customer,historical_path+'/fulfillment')==historical_fulfillment
assert owned_fixture_read(customer,historical_path+'/receipt')==receipt
assert eligibility_read(customer,historic_pid)==no_review
assert eligibility_read(customer,fixed[0])==no_review
eligibility_read(guest,historic_pid,401)
assert old_order['items'][0]['product_id']==historic_pid and order['items'][0]['product_id']==fixed[0] and historic_pid!=fixed[0]
assert len(historical_fulfillment['groups'])==1
original_group=historical_fulfillment['groups'][0]
assert original_group['service_id']=='hcm-pickup' and original_group['method']=='pickup' and original_group['status']=='preparing'
assert historical_order['can_cancel'] is True and historical_order['can_return'] is False

def assert_pickup_step(prior,projection,status):
 assert len(projection['groups'])==1
 current=projection['groups'][0]
 assert current['id']==prior['id'] and current['status']==status and current['version']==prior['version']+1
 assert current['reschedule_slots']==[]
 assert len(current['events'])==len(prior['events'])+1 and current['events'][:-1]==prior['events']
 last=current['events'][-1]
 assert set(last)=={'event','slot','created_at'} and last['event']==status and last['slot']==prior['slot']
 assert isinstance(last['created_at'],str) and last['created_at']
 mutable={'status','version','events','reschedule_slots'}
 assert {k:v for k,v in current.items() if k not in mutable}=={k:v for k,v in prior.items() if k not in mutable}
 return current

ready=advance_pickup(original_group,'ready')
assert ready==owned_fixture_read(customer,historical_path+'/fulfillment')
ready_group=assert_pickup_step(original_group,ready,'ready')
assert ready['history']==historical_fulfillment['history']
assert owned_fixture_read(customer,historical_path)=={**historical_order,'can_cancel':False}
assert eligibility_read(customer,historic_pid)==no_review

completed=advance_pickup(ready_group,'completed')
assert completed==owned_fixture_read(customer,historical_path+'/fulfillment')
assert_pickup_step(ready_group,completed,'completed')
assert completed['history'][:-1]==historical_fulfillment['history'] and len(completed['history'])==len(historical_fulfillment['history'])+1
assert completed['history'][-1]['status']=='delivered'
assert set(completed['history'][-1])=={'status','created_at'}
delivered=owned_fixture_read(customer,historical_path)
assert delivered=={**historical_order,'status':'delivered','can_cancel':False,'can_return':True}
assert eligibility_read(customer,historic_pid)=={'eligible':True,'already_submitted':False}
assert eligibility_read(customer,fixed[0])==no_review
eligibility_read(guest,historic_pid,401)
assert call(guest,'GET','/catalog/products/'+historic_slug,want=404)=={'error':'Không tìm thấy.'}
assert all(p['id']!=historic_pid for p in call(guest,'GET','/catalog/products?'+catalog_query)['items'])
assert next(p for p in call(staff,'GET','/admin/products') if p['id']==historic_pid)==archived
assert owned_fixture_read(customer,historical_path+'/receipt')==receipt
assert owned_fixture_read(customer,'/orders')==[delivered if row['id']==old_order['id'] else row for row in before_owner]
assert {suffix:owned_fixture_read(customer,other_order_path+suffix) for suffix in ('','/fulfillment','/receipt')}==other_before
assert owned_fixture_read(guest,'/orders')==guest_before
assert eligibility_read(customer,historic_pid)=={'eligible':True,'already_submitted':False}
print('PASS ORD-ENG-002 historical archived-product pickup pending/ready not eligible, actual completed historical line eligible, immutable purchase and other Orders unchanged, no new Order/review',flush=True)
