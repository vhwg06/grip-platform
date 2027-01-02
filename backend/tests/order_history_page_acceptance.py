"""Canonical own-history pagination over isolated local synthetic fixtures.
First preserve the read-only empty/invalid checks, then create four fake COD
orders through the real quote/placement APIs and verify only read operations.
"""
import os, json, urllib.parse, urllib.request, urllib.error, http.cookiejar, uuid
from datetime import datetime
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urllib.parse.urlsplit(base).hostname in ('127.0.0.1','localhost')
db=urllib.parse.urlsplit(os.environ['DATABASE_URL'])
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(path,want=200,body=None,session=client,headers=None):
    data=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json','Accept':'application/json',**(headers or {})})
    try:r=session.open(req,timeout=10)
    except urllib.error.HTTPError as e:r=e
    raw=r.read()
    assert r.status==want,(path,r.status,want)
    return json.loads(raw) if raw else None
call('/auth/login',body={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
assert call('/orders')==[]
empty={'orders':[],'next_cursor':None}
assert call('/orders/page')==empty
for limit in ('1','10','100'):
    assert call('/orders/page?limit='+limit)==empty
for limit in ('0','101','-1','wrong',''):
    call('/orders/page?limit='+limit,want=422)
for cursor in ('','bad','2026-12-28T05:00:00Z~bad'):
    call('/orders/page?'+urllib.parse.urlencode({'cursor':cursor}),422)
# This cursor is only a synthetic position, not an existing order identifier.
assert call('/orders/page?'+urllib.parse.urlencode({'limit':1,'cursor':'2026-12-28T05:00:00.123456+00:00~00000000-0000-0000-0000-000000000001'}))==empty
assert call('/orders')==[]
print('PASS bounded own-history empty page and terminal cursor, actual legacy array, valid/invalid limits/cursors; no order or review created')

# Populated canonical API acceptance: interleave a signed-in owner and a
# different guest session. Creation is solely isolated synthetic COD setup.
# Every subsequent request is a GET; no actual payment, shipment or review.
other=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
assert call('/orders',session=other)==[] and call('/orders/page',session=other)==empty
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
def place(session):
    services=call('/checkout/options?zone=HCM',session=session)['options']
    service=next(o for o in services if o['id']=='hcm-delivery')
    assert service['method']=='delivery' and service['slots']
    slot=service['slots'][0]
    quote=call('/checkout/quote',body={'items':items,'zone':'HCM','option_id':service['id'],'slot':slot},session=session)
    assert quote['id']==quote['quote_id'] and quote['snapshot']['fulfillment']['slot']==slot
    order=call('/orders',201,{'items':items,'quote_id':quote['id'],'customer_name':'QA Synthetic History','phone':'0900004321','delivery_address':'Synthetic local fixture only; do not ship','payment_method':'cod'},session,{'Idempotency-Key':str(uuid.uuid4())})
    assert order['status']=='pending' and order['payment_method']=='cod'
    assert order['total_vnd']==quote['snapshot']['total_vnd'] and order['total_vnd']>0
    assert order['checkout_snapshot']=={**quote['snapshot'],'payment':{'method':'cod','status':'cash_on_delivery','attempt_id':None}}
    assert len(order['items'])==1
    line=order['items'][0]
    assert (line['product_id'],line['variant_id'],line['quantity'])==('moc','natural',1)
    assert line['name'] and line['sku'] and line['unit_price_vnd']>0
    assert order['code']!=order['id'] and order['code'].startswith('GR-') and order['created_at']
    return order

def history_key(order):
    return (datetime.fromisoformat(order['created_at'].replace('Z','+00:00')),uuid.UUID(order['id']).int)
def cursor_key(cursor):
    timestamp,identifier=cursor.split('~',1)
    return (datetime.fromisoformat(timestamp.replace('Z','+00:00')),uuid.UUID(identifier).int)
def cursor_of(order):
    return order['created_at']+'~'+order['id']
def page(session,limit=None,cursor=None):
    params={}
    if limit is not None:params['limit']=limit
    if cursor is not None:params['cursor']=cursor
    return call('/orders/page'+('?' + urllib.parse.urlencode(params) if params else ''),session=session)

a1=place(client)
b1=place(other)
a2=place(client)
a3=place(client)
assert len({o['id'] for o in (a1,b1,a2,a3)})==4
# Nonvacuous cross-owner cursor: B was placed between A1 and A2.
assert history_key(a1)<history_key(b1)<history_key(a2)<history_key(a3)
own=sorted([a1,a2,a3],key=history_key,reverse=True)
foreign=[b1]
assert call('/orders')==own and call('/orders',session=other)==foreign
assert [o['id'] for o in own]==[a3['id'],a2['id'],a1['id']]
assert page(client)=={'orders':own,'next_cursor':None}
assert page(client,100)=={'orders':own,'next_cursor':None}
assert page(other)=={'orders':foreign,'next_cursor':None}
first=page(client,2);assert first['orders']==own[:2] and first['next_cursor']
assert cursor_key(first['next_cursor'])==history_key(a2)
last=page(client,2,first['next_cursor']);assert last=={'orders':own[2:],'next_cursor':None}
assert first['orders']+last['orders']==own
assert page(client,2)==first and page(client,2,first['next_cursor'])==last
assert page(client,2,cursor_of(a1))==empty
one=page(client,1);assert one['orders']==own[:1] and cursor_key(one['next_cursor'])==history_key(a3)
two=page(client,1,one['next_cursor']);assert two['orders']==own[1:2] and cursor_key(two['next_cursor'])==history_key(a2)
assert page(client,1,two['next_cursor'])=={'orders':own[2:],'next_cursor':None}
# A cursor is a position, not a grant: test both directions with genuine
# existing foreign keys that leave a nonempty own-history result.
assert page(other,2,first['next_cursor'])=={'orders':foreign,'next_cursor':None}
assert page(client,2,cursor_of(b1))=={'orders':[a1],'next_cursor':None}

# Canonical minimum summary: exact stored order reference/date/current
# status/items/total from the list, plus real owned fulfillment summary.
def inspect_owned(session,order):
    path='/orders/'+order['id'];assert call(path,session=session)==order
    fulfillment=call(path+'/fulfillment',session=session)
    assert len(fulfillment['groups'])==1 and len(fulfillment['history'])==1
    group=fulfillment['groups'][0];snapshot=order['checkout_snapshot']['fulfillment']
    assert (group['service_id'],group['label'],group['method'],group['slot'],group['status'])==(snapshot['id'],snapshot['label'],'delivery',snapshot['slot'],'preparing')
    assert group['allocations']==[{'line_id':order['items'][0]['line_id'],'quantity':1}]
    assert fulfillment['history'][0]['status']==order['status']=='pending'
    assert group['events'] and group['events'][0]['event']=='created' and group['events'][0]['slot']==snapshot['slot']
    return fulfillment
owned_fulfillments=[inspect_owned(client,o) for o in own]
other_fulfillment=inspect_owned(other,b1)
for order in own:
    path='/orders/'+order['id']
    assert call(path,404,session=other)=={'error':'Không tìm thấy.'}
    assert call(path+'/fulfillment',404,session=other)=={'error':'Không tìm thấy.'}
path='/orders/'+b1['id']
assert call(path,404)=={'error':'Không tìm thấy.'}
assert call(path+'/fulfillment',404)=={'error':'Không tìm thấy.'}
assert call('/orders')==own and call('/orders',session=other)==foreign
assert [inspect_owned(client,o) for o in own]==owned_fulfillments and inspect_owned(other,b1)==other_fulfillment
assert page(client,2)==first and page(client,2,first['next_cursor'])==last
print('PASS ORD-PUB-LST-001/002/003: real signed-in owner 3 + isolated guest 1 COD fixtures; exact full and newest-first 2+1/1+1+1 bounded history, foreign cursor position isolation, owned detail/fulfillment, unchanged snapshots after reads')
