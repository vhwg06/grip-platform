"""Actual R21 -> R22 upgrade and captured contact, isolated local synthetic orders only."""
import os,json,uuid,http.cookiejar,urllib.request,urllib.error,subprocess
from pathlib import Path
from urllib.parse import urlsplit
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1' and urlsplit(os.environ['DATABASE_URL']).path=='/grip_test'
phase=os.environ['QA_UPGRADE_PHASE'];state=Path(os.environ['QA_UPGRADE_STATE'])
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
customer,staff,other,guest=client(),client(),client(),client()
def req(c,method,path,body=None,want=200,key=None):
 headers={'Content-Type':'application/json'}
 if key:headers['Idempotency-Key']=key
 request=urllib.request.Request(base+path,None if body is None else json.dumps(body).encode(),headers,method=method)
 try:res=c.open(request,timeout=15)
 except urllib.error.HTTPError as e:res=e
 raw=res.read()
 assert res.status==want,(method,path,res.status,want)
 return json.loads(raw) if raw else None
req(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
def placement():
 option=next(x for x in req(customer,'GET','/checkout/options?zone=HCM')['options'] if x['method']=='pickup')
 q=req(customer,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':option['id'],'slot':option['slots'][0]})
 return {'items':items,'quote_id':q['id'],'customer_name':'Synthetic email buyer','phone':'0900000019','payment_method':'cod'}
if phase=='r21':
 body=placement();key=str(uuid.uuid4())
 old=req(customer,'POST','/orders',body,201,key)
 assert 'customer_email' not in old
 state.write_text(json.dumps({'order':old,'body':body,'key':key}))
 print('PASS prior R21 fake COD order without captured email; actual historical fixture')
else:
 f=json.loads(state.read_text())
 old=f['order'];nid=old['id']
 historical=req(customer,'GET','/orders/'+nid)
 assert historical['customer_email'] is None and {k:v for k,v in historical.items() if k!='customer_email'}==old
 replay=req(customer,'POST','/orders',f['body'],200,f['key'])
 assert replay==historical and len(req(customer,'GET','/orders'))==1
 # Invalid contact does not consume quote, order, quantity or idempotency key.
 body=placement();key=str(uuid.uuid4())
 req(customer,'POST','/orders',{**body,'customer_email':'invalid@@example.test'},422,key)
 assert len(req(customer,'GET','/orders'))==1
 placed=req(customer,'POST','/orders',{**body,'customer_email':'  QA+Case@EXAMPLE.TEST  '},201,key)
 assert placed['customer_email']=='QA+Case@example.test'
 assert req(customer,'POST','/orders',{**body,'customer_email':'QA+Case@example.test'},200,key)==placed
 req(customer,'POST','/orders',{**body,'customer_email':'other@example.test'},409,key)
 missing=req(customer,'POST','/orders',placement(),201,str(uuid.uuid4()))
 assert missing['customer_email'] is None # never infer signed-in account address
 assert len(req(customer,'GET','/orders'))==3
 assert req(customer,'GET','/orders/'+placed['id'])==placed
 staffrows=req(staff,'GET','/admin/orders')
 assert next(x for x in staffrows if x['id']==placed['id'])['customer_email']==placed['customer_email']
 assert next(x for x in staffrows if x['id']==nid)['customer_email'] is None
 req(other,'GET','/orders/'+placed['id'],want=404)
 assert not req(other,'GET','/orders')
 req(guest,'GET','/admin/orders',want=401)
 lookup=req(guest,'POST','/orders/lookup',{'reference':placed['code'],'phone':placed['phone']})
 assert lookup['code']==placed['code'] and 'customer_email' not in lookup and 'phone' not in lookup and 'customer_name' not in lookup
 assert placed['customer_email'].encode() not in json.dumps(lookup).encode()
 confirmed=req(staff,'PATCH','/admin/orders/'+placed['id'],{'status':'confirmed'})
 assert confirmed['customer_email']==placed['customer_email'] and confirmed['items']==placed['items'] and confirmed['total_vnd']==placed['total_vnd'] and confirmed['checkout_snapshot']==placed['checkout_snapshot']
 assert req(customer,'GET','/orders/'+nid)==historical
 print('PASS R22 real PG migration legacy null and replay; invalid rollback, optional/canonical capture, immutable lifecycle, owner/staff isolation, phone lookup redacted, no duplicate')

 # Verify the same immutability at the database boundary.
 db=urlsplit(os.environ['DATABASE_URL'])
 assert db.hostname=='127.0.0.1' and db.path=='/grip_test'
 base=['psql','-h',db.hostname,'-p',str(db.port),'-U','grip','-d','grip_test','-v','ON_ERROR_STOP=1','-tA','-c']
 for where in ["customer_email IS NULL","customer_email='QA+Case@example.test'"]:
  check=subprocess.run(base+["UPDATE orders SET customer_email='forbidden@example.test' WHERE "+where],capture_output=True,text=True)
  assert check.returncode!=0 and 'Order customer email is immutable' in check.stderr
 actual=subprocess.check_output(base+["SELECT count(*) FROM orders WHERE customer_email IS NULL OR customer_email='QA+Case@example.test'"],text=True)
 assert actual.strip()=='3'
 print('PASS schema-level immutable email guard on captured and historical null contacts')
