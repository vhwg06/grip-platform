"""R23 actual isolated HTTP: truthful exact accepted Pack shortage and retry; no order placement."""
import os,sys,uuid,json,subprocess,secrets,urllib.request,urllib.error,http.cookiejar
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
staff,customer,other=Client(),Client(),Client()
call(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
call(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
pid,slug,name,variant,sku,packid=seed(staff)
item={'product_id':pid,'variant_id':variant,'quantity':2}
business=call(customer,'POST','/membership/businesses',{'name':'QA Pack business'},201)['id']
rid=call(customer,'POST','/business/requests',{'business_id':business,'request_type':'order_assistance','summary':'QA Pack purchase','requirements':'Synthetic fixed Pack quote'},201)['id'];path='/business/requests/'+rid;admin='/admin'+path
prop=call(staff,'POST',admin+'/proposal',{'summary':'Fixed Pack proposal','items':[item],'draft':True})['proposals'][0]
def expected(line,quantity,price):
 assert line['variant_id']==variant and line['sku']==sku and line['quantity']==2 and line['pack']=='Bộ 4 QA'
 assert line['pack_details']=={'reference_id':packid,'name':'Bộ 4 QA','selling_unit':'bộ','base_unit':'chiếc','quantity':quantity},line
 assert line.get('quoted_unit_price_vnd',line.get('current_unit_price_vnd',line.get('unit_price_vnd')))==price,line
expected(prop['lines'][0],4,120000)
shared=call(staff,'POST',admin+'/proposal/'+prop['id']+'/share')['proposals'][0]
expected(shared['lines'][0],4,120000)
quote=call(staff,'POST',admin+'/quotation',{'proposal_id':prop['id'],'draft':True})['quotations'][0]
expected(quote['lines'][0],4,120000)
issued=call(staff,'POST',admin+'/quotation/'+quote['id']+'/issue')['quotations'][0]
expected(issued['lines'][0],4,120000);assert issued['total_vnd']==240000
accepted=call(customer,'POST',path+'/accept',{'quotation_id':quote['id']})
historical=accepted['quotations'][0]['lines'];expected(historical[0],4,120000)
handoff=accepted['handoff']['id']
assert call(customer,'GET',path+'/handoff/current')['current_merchandise_vnd']==240000
call(other,'GET',path+'/handoff/current',want=401)
def stock():return call(staff,'GET','/admin/products/'+pid+'/dimensions')['revision']
def change_price(stockqty=8):
 call(staff,'PUT','/admin/products/'+pid+'/typed-variants/'+variant,{'revision':stock(),'price_vnd':150000,'stock':stockqty,'active':True,'default_variant_id':variant})
change_price()
current=call(customer,'GET',path+'/handoff/current')
expected(current['lines'][0],4,150000);assert current['quoted_total_vnd']==240000 and current['current_merchandise_vnd']==300000
# Supplier definition composition changes while accepted quote remains immutable.
ref=next(x for x in call(staff,'GET','/admin/references') if x['id']==packid)
call(staff,'PUT','/admin/references/'+packid,{k:ref[k] for k in ('kind','code','name','description','position','active','selling_unit','base_unit','revision')}|{'quantity':5})
current=call(customer,'GET',path+'/handoff/current');expected(current['lines'][0],5,150000)
assert call(customer,'GET',path)['quotations'][0]['lines']==historical
outsider=Client()
password=secrets.token_hex(20)
subprocess.run([os.environ['GRIP_PROVISION_BIN'],'shortage-outsider@example.test','Synthetic outsider'],input=password.encode(),stdout=subprocess.DEVNULL,check=True)
call(outsider,'POST','/auth/login',{'email':'shortage-outsider@example.test','password':password})
before=call(customer,'GET',path)
for quantity in (1,0):
 change_price(quantity)
 shortage=call(customer,'GET',path+'/handoff/current',want=409)
 assert shortage['code']=='HANDOFF_INSUFFICIENT_STOCK'
 assert shortage['shortages']==[{'product_id':pid,'variant_id':variant,'name':name,'sku':sku,'label':current['lines'][0]['label'],'pack':'Bộ 4 QA','pack_details':current['lines'][0]['pack_details'],'required_quantity':2,'available_quantity':quantity}],shortage
 assert 'lines' not in shortage and 'current_merchandise_vnd' not in shortage
 assert call(customer,'GET',path)==before
 anonymous=call(other,'GET',path+'/handoff/current',want=401)
 assert 'shortages' not in anonymous
 forbidden=call(outsider,'GET',path+'/handoff/current',want=403)
 assert 'shortages' not in forbidden
change_price(2)
restored=call(customer,'GET',path+'/handoff/current')
expected(restored['lines'][0],5,150000)
assert restored['quoted_total_vnd']==240000 and restored['current_merchandise_vnd']==300000
assert call(customer,'GET',path)==before
assert not call(customer,'GET','/orders')
print('PASS exact selling-unit Pack shortage 1 then 0, authorized quoted line only, no mutation/order, restore exact qty2/current terms')
