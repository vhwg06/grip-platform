"""Public Catalog HTTP acceptance; only a disposable, local grip_test database may be changed."""
import json, os, subprocess, urllib.parse, urllib.request, urllib.error
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urllib.parse.urlparse(base).hostname in ['127.0.0.1','localhost']
dsn=urllib.parse.urlparse(os.environ['DATABASE_URL'])
assert dsn.hostname in ['127.0.0.1','localhost'] and dsn.path=='/grip_test'
def mutate(sql):
    subprocess.run(['psql','-h',dsn.hostname,'-p',str(dsn.port),'-U',dsn.username,'-d',dsn.path[1:],'-v','ON_ERROR_STOP=1','-q','-c',sql],check=True,stdout=subprocess.DEVNULL)
def req(path,data=None,expect=200):
    request=urllib.request.Request(base+path,headers={'Content-Type':'application/json'},data=None if data is None else json.dumps(data).encode())
    try:r=urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=8)
    except urllib.error.HTTPError as e:r=e
    raw=r.read();assert r.status==expect,(path,r.status,raw[:200]);return json.loads(raw)
def keys(data):
    if isinstance(data,dict):
        for k,v in data.items():yield k;yield from keys(v)
    elif isinstance(data,list):
        for v in data:yield from keys(v)
def safe(data):
    assert not set(keys(data)).intersection({'inventory','stock','warehouse','qty','quantity','orders','purchase_limit','warranty_claim'})
url='/catalog/products'; p=lambda query='':req(url+query)
with_pages=p('?page=1&limit=2'); rest=p('?page=2&limit=2')
assert with_pages['total']==rest['total']==3 and with_pages['has_more'] and not rest['has_more']
assert [x['id'] for x in with_pages['items']+rest['items']]==['moc','noma','cella'];safe(with_pages)
assert p('?category='+urllib.parse.quote('Ghế băng')+'&max_price=2500000')['items'][0]['id']=='noma'
assert [x['id'] for x in p('?material='+urllib.parse.quote('Gỗ'))['items']]==['moc','cella']
assert [x['id'] for x in p('?sort=price-asc')['items']][:1]==['noma'];assert p('?q=CELLA')['total']==1;assert [x['id'] for x in p('?q=ghe%20moc')['items']]==['moc']
req(url+'?page=0',expect=422);req(url+'?sort=unknown',expect=422)
mutate("UPDATE products SET category='Ghế sofa' WHERE id='cella'")
assert [x['id'] for x in p('?category='+urllib.parse.quote('Ghế sofa')+'&limit=1')['items']]==['cella']
assert set(req('/catalog/categories'))=={'Ghế sofa','Ghế băng'}
mutate("UPDATE products SET category='Ghế băng' WHERE id='cella'")
detail=p('/moc');safe(detail);assert detail['model']['default_variant_id']=='natural'
assert detail['gallery'][0]['primary_image'] and detail['related'] and detail['information'] and detail['variants'][0]['id']=='natural'
assert [v['key'] for v in detail['dimensions']]==['finish']
recs=p('/moc/recommendations');assert [r['model']['id'] for r in recs]==['noma','cella'] and all(r['reason'] for r in recs)
def eligibility(n,variant='natural'):return req('/cart/eligibility',{'product_id':'moc','variant_id':variant,'requested_qty':n})
assert eligibility(1)=={'eligible':True,'reason':None}
assert eligibility(100)['reason']=='quantity_limit'
assert eligibility(20)['reason']=='insufficient_quantity'
assert eligibility(1,'nonexistent')['reason']=='unavailable'
mutate("UPDATE inventory SET qty=0 WHERE product_id='moc' AND variant_id='dark'")
assert eligibility(1,'dark')['reason']=='out_of_stock'
# Inventory does not suppress a catalog model/variant; only the cart advisory changes.
assert len(p('/moc')['variants'])==2
resolve=lambda dims:req(url+'/moc/resolve',{'dimensions':dims})
assert resolve({'finish':'Gỗ tối'})['variant']['id']=='dark'
for dims in ({},{'a':'1'},{'finish':'unknown'},{'finish':'Gỗ tối','pack':'99'}):assert resolve(dims)['variant'] is None
mutate("""UPDATE sellable_variants SET size_label='100 cm',pack='Bộ 4 chiếc' WHERE product_id='moc';
-- Explicit ProductImage identity belongs to Mộc before attachment.
INSERT INTO catalog_product_image_owner(media_id,product_id) VALUES ('side','moc');
INSERT INTO catalog_product_media VALUES ('moc','side','/assets/side.png','Side',1,false);
INSERT INTO catalog_variant_media VALUES ('moc','dark','side',0,true);
UPDATE products SET slug='stable-moc' WHERE id='moc';""")
req(url+'/moc',expect=404);rc=lambda extra:req(url+'/stable-moc/resolve',{'dimensions':extra})
v=rc({'finish':' GỖ TỐI ','size':'1 m','pack':'Bộ 4 chiếc'})['variant'];assert v['id']=='dark' and v['image']=='/assets/side.png';safe(v)
assert rc({'finish':'Gỗ tự nhiên','size':'1000 mm','pack':'Bộ 4 chiếc'})['variant']['image']==detail['gallery'][0]['path']
assert rc({'finish':'Gỗ tối','size':'900 mm','pack':'Bộ 4 chiếc'})['variant'] is None
mutate("UPDATE sellable_variants SET active=false WHERE product_id='moc' AND variant_id='dark'")
assert rc({'finish':'Gỗ tối','size':'1 m','pack':'Bộ 4 chiếc'})['variant'] is None
assert len(p('/stable-moc')['variants'])==1
mutate("UPDATE sellable_variants SET price_vnd=0 WHERE product_id='moc' AND variant_id='natural'")
assert p()['total']==2;req(url+'/stable-moc',expect=404)
mutate("UPDATE products SET status='draft' WHERE id='noma'")
assert p()['total']==1;req(url+'/noma',expect=404);req(url+'/noma/resolve',{'dimensions':{}},expect=404)
assert p('/cella')['related']==[]
mutate("UPDATE products SET status='archived' WHERE id='cella'");assert p()['total']==0;req(url+'/cella',expect=404) 
print('PASS public catalog: deterministic pages, filters, safe DTO, stable slug, readiness, default, ordered gallery, selected-image fallback, exact/canonical resolution, active-only recommendations.')
