"""Actual staff human contact lookup on a disposable local fake-data R22 sandbox."""
import os,uuid,json
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL']
assert urlsplit(base).hostname==urlsplit(api).hostname=='127.0.0.1'
assert os.environ['QA_FIXTURE_PROFILE']=='split'
legacy_id=json.loads(os.environ['QA_FIXTURE_JSON'])['order_id']
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True,args=['--no-sandbox'])
 def login(role,endpoint='/auth/login',width=1440):
  c=b.new_context(viewport={'width':width,'height':900})
  r=c.request.post(api+endpoint,data={'email':os.environ[f'QA_{role}_EMAIL'],'password':os.environ[f'QA_{role}_PASSWORD']})
  assert r.ok
  return c
 customer=login('OTHER')
 choice=next(x for x in customer.request.get(api+'/checkout/options?zone=HCM').json()['options'] if x['method']=='pickup')
 items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
 q=customer.request.post(api+'/checkout/quote',data={'items':items,'zone':'HCM','option_id':choice['id'],'slot':choice['slots'][0]});assert q.ok
 phone='090 000 0042';email='Buyer+Case@example.test'
 body={'items':items,'quote_id':q.json()['id'],'customer_name':'Synthetic contact buyer','phone':phone,'customer_email':'  Buyer+Case@EXAMPLE.TEST  ','payment_method':'cod'}
 key=str(uuid.uuid4())
 resp=customer.request.post(api+'/orders',headers={'Idempotency-Key':key},data=body)
 assert resp.status==201,resp.text()
 order=resp.json();assert order['customer_email']==email
 replay=customer.request.post(api+'/orders',headers={'Idempotency-Key':key},data={**body,'customer_email':email})
 assert replay.status==200 and replay.json()==order
 assert len(customer.request.get(api+'/orders').json())==1
 for w in (390,1440):
  staff=login('STAFF','/admin/session',w);p=staff.new_page();p.set_default_timeout(10000)
  rows=staff.request.get(api+'/admin/orders').json()
  assert len(rows)==2 and next(x for x in rows if x['id']==legacy_id)['customer_email'] is None
  assert next(x for x in rows if x['id']==order['id'])['customer_email']==email
  p.goto(base+'/#/admin/orders')
  expect(p.locator('.queue-row')).to_have_count(2)
  search=p.get_by_role('searchbox')
  for term in ('BUYER+CASE@EXAMPLE.TEST','buyer+case','0900000042','090 (000) 0042','+84 90 000 0042',order['code'].lower()):
   search.fill(term);expect(p.locator('.queue-row')).to_have_count(1);expect(p.locator('.queue-row .row-name')).to_have_text(order['code'])
  # Search matches captured buyer contact only, not any account login email.
  search.fill(os.environ['QA_OTHER_EMAIL']);expect(p.get_by_role('heading',name='Không tìm thấy đơn hàng',exact=True)).to_be_visible()
  search.fill(os.environ['QA_CUSTOMER_EMAIL']);expect(p.get_by_role('heading',name='Không tìm thấy đơn hàng',exact=True)).to_be_visible()
  search.fill('buyer+case');p.locator('.queue-row .row-name').click()
  expect(p.get_by_text('Email đặt hàng: '+email,exact=True)).to_be_visible()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  staff.close()
  another=login('CUSTOMER',width=w)
  assert another.request.get(api+'/orders/'+order['id']).status==404
  assert another.request.get(api+'/admin/orders').status in (401,403)
  assert [x['id'] for x in another.request.get(api+'/orders').json()]==[legacy_id]
  another.close()
  print('PASS actual staff captured email case/partial, phone formats/ref, legacy null and no account inference, own access guard',w,flush=True)
 guest=b.new_context()
 lookup=guest.request.post(api+'/orders/lookup',data={'reference':order['code'],'phone':phone})
 assert lookup.ok and lookup.json()['code']==order['code']
 assert 'customer_email' not in lookup.json() and 'phone' not in lookup.json() and email not in lookup.text()
 assert guest.request.get(api+'/orders/'+order['id']).status==404
 b.close()
 print('PASS public verified phone lookup redacted and no duplicate local placement',flush=True)
