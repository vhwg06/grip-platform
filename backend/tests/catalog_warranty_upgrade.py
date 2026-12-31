"""Actual R10→R11 nullable authored warranty migration, no historic record edits."""
import os,sys,uuid,json,urllib.request,urllib.error,http.cookiejar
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
phase=os.environ['QA_UPGRADE_PHASE'];state=Path(os.environ['QA_UPGRADE_STATE'])
staff,customer,guest=Client(),Client(),Client()
call(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
call(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
if phase=='r10':
 pid,slug,name,vid,sku,packid=seed(staff);item={'product_id':pid,'variant_id':vid,'quantity':2}
 op=next(x for x in call(customer,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-pickup')
 q=call(customer,'POST','/checkout/quote',{'items':[item],'zone':'HCM','option_id':op['id'],'slot':op['slots'][0]})
 order=call(customer,'POST','/orders',{'items':[item],'quote_id':q['id'],'customer_name':'Synthetic warranty upgrade','phone':'0900000000','payment_method':'cod'},201,headers={'Idempotency-Key':str(uuid.uuid4())})
 old=call(guest,'GET','/catalog/products/'+slug);assert 'warranty_summary' not in old['model'] and old['variants'][0]['pack_details']['reference_id']==packid
 state.write_text(json.dumps({'pid':pid,'slug':slug,'old':old,'order':order}))
 print('PASS genuine R10 typed product and placed order, no warranty_summary field',flush=True)
else:
 f=json.loads(state.read_text());pid=f['pid'];slug=f['slug'];path='/admin/products/'+pid
 current=call(guest,'GET','/catalog/products/'+slug);assert current['model']['warranty_summary'] is None
 # Preserve the R10 contract while allowing explicitly additive fields from
 # later migrations. A legacy order must still have no captured buyer email.
 comparable={k:v for k,v in current.items() if k!='measurements'}
 comparable['model']={k:v for k,v in current['model'].items() if k!='warranty_summary'}
 comparable['variants']=[{k:v for k,v in variant.items() if k!='gallery'} for variant in current['variants']]
 assert comparable==f['old'],{k:(f['old'].get(k),comparable.get(k)) for k in f['old'].keys()|comparable.keys() if f['old'].get(k)!=comparable.get(k)}
 historical=call(customer,'GET','/orders/'+f['order']['id'])
 assert historical.get('customer_email') is None
 assert {k:v for k,v in historical.items() if k!='customer_email'}==f['order']
 def product():return next(p for p in call(staff,'GET','/admin/products') if p['id']==pid)
 def update(extra):
  p=product();body={k:p[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id','status')}
  return call(staff,'PUT',path,{**body,'preserve_variants':True,'variants':[],**extra})
 text='Bảo hành thử nghiệm 12 tháng theo điều kiện sản phẩm.'
 assert update({'warranty_summary':text})['warranty_summary']==text
 assert call(guest,'GET','/catalog/products/'+slug)['model']['warranty_summary']==text
 assert update({'description':'Synthetic updated model description'})['warranty_summary']==text
 assert update({'warranty_summary':None})['warranty_summary'] is None
 assert call(customer,'GET','/orders/'+f['order']['id'])==historical
 print('PASS R11 migration preserves old product/Pack/order and nullable warranty, authors/omit-preserve/explicit clear correct',flush=True)
