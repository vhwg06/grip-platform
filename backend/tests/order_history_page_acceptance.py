"""Read-only canonical own-history pagination on a fresh local synthetic account.
No orders or reviews created; populated continuation covered only by pure tests.
"""
import os, json, urllib.parse, urllib.request, urllib.error, http.cookiejar
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urllib.parse.urlsplit(base).hostname in ('127.0.0.1','localhost')
client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def call(path,want=200,body=None):
    data=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json','Accept':'application/json'})
    try:r=client.open(req,timeout=10)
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
