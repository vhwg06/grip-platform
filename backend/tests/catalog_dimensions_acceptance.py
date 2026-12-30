"""Typed catalog domain integration. All mutations are confined to a disposable LOCAL grip_test database."""
import os,json,uuid,urllib.request,urllib.parse,urllib.error,http.cookiejar,subprocess
base=os.environ['GRIP_TEST_API'];u=urllib.parse.urlparse(os.environ['DATABASE_URL'])
assert u.hostname in ['localhost','127.0.0.1'] and u.path=='/grip_test' and urllib.parse.urlparse(base).hostname in ['localhost','127.0.0.1']
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,public=client(),client()
def req(path,method='GET',data=None,code=200,guest=False):
    h={'Content-Type':'application/json'};q=urllib.request.Request(base+path,method=method,headers=h,data=json.dumps(data).encode() if data is not None else None)
    try:r=(public if guest else staff).open(q,timeout=10)
    except urllib.error.HTTPError as e:r=e
    raw=r.read();assert r.status in (code if isinstance(code,tuple) else (code,)),(method,path,r.status,raw[:200],code)
    return json.loads(raw) if raw else None
def sql(s):subprocess.run(['psql','-h',u.hostname,'-p',str(u.port),'-U',u.username,'-d','grip_test','-q','-v','ON_ERROR_STOP=1','-c',s],check=True,stdout=subprocess.DEVNULL)
req('/admin/session','POST',{'token':os.environ['ADMIN_TOKEN']},(200,204))
add_ref=lambda **data:req('/admin/references','POST',data)
finish=add_ref(kind='definition',code='finish',name='Hoàn thiện',value_kind='enum')
sage=add_ref(kind='option',code='sage',name='Sage',parent_id=finish['id'])
coal=add_ref(kind='option',code='coal',name='Than',parent_id=finish['id'])
size=add_ref(kind='definition',code='width',name='Chiều rộng',value_kind='number',unit='mm')
pack=add_ref(kind='definition',code='packs',name='Quy cách',value_kind='master_reference',target_kind='pack')
four=add_ref(kind='pack',code='set4',name='Bộ 4 chiếc',quantity=4,selling_unit='bộ',base_unit='chiếc')
pid='typed-table';root='/admin/products/'+pid
# Product creation applies category authority in normal API; staff-only fixture values.
created_model=req('/admin/products','POST',{'id':pid,'name':'Bàn kích thước','category':'Ghế băng','description':'Mẫu thử','price_vnd':0,'stock':0,'status':'draft','image':'/assets/storefront/21a9cbcb40e42432.webp','variants':[]},(200,201))
slug=created_model['slug'];assert slug=='ban-kich-thuoc' and slug!=pid
req(root+'/dimensions',guest=True,code=(401,403));assert req(root+'/dimensions')['revision']==0
fid,sid,pak=finish['id'],size['id'],pack['id']
dimension=lambda d,r,vals:{'definition_id':d,'role':r,'values':vals}
width=lambda n,unit:{'amount':n,'unit':unit}
ds=[dimension(fid,'finish',[sage['id'],coal['id']]),dimension(sid,'size',[width(100,'cm'),width(1200,'mm')]),dimension(pak,'pack',[four['id']])]
bad={**ds[1],'values':[width(100,'cm'),width(1000,'mm')]}
assert req(root+'/dimensions','PUT',{'revision':0,'dimensions':[bad]},422)['error']=='INVALID_DIMENSION_VALUE'
assert req(root+'/dimensions','PUT',{'revision':0,'dimensions':[dimension(fid,'finish',[four['id']])]},422)['error']=='ATTRIBUTE_OPTION_NOT_FOUND'
r=req(root+'/dimensions','PUT',{'revision':0,'dimensions':ds})['revision'];assert r==1
assert req(root+'/dimensions','PUT',{'revision':r,'dimensions':ds+[ds[0]]},422)['error']=='VARIANT_DIMENSION_DUPLICATED'
det=req(root+'/dimensions');assert [x['definition_id'] for x in det['dimensions']]==[fid,sid,pak]
preview=req(root+'/combinations/preview','POST',{});assert preview['total']==4 and all(row['status']=='new' for row in preview['rows'])
assert req(root+'/typed-variants')['variants']==[]
one={fid:sage['id'],sid:width(1000,'mm'),pak:four['id']};two={fid:coal['id'],sid:width(120,'cm'),pak:four['id']}
out=req(root+'/combinations/generate','POST',{'revision':r,'selected':[one,{fid:coal['id']},one]});r=out['revision']
assert [x['status'] for x in out['results']]==['created','failed','existing'] and out['results'][1]['error']=='MISSING_DIMENSION_VALUE'
assert req(root+'/combinations/generate','POST',{'revision':1,'selected':[one]})['results'][0]['status']=='existing'
v=out['results'][0]['variant_id'];assert v==out['results'][2]['variant_id']
assert req(root+'/variants/create','POST',{'revision':r,'selection':one,'sku':'TYPED-1'},409)['error']=='DUPLICATE_VARIANT_COMBINATION'
created=req(root+'/variants/create','POST',{'revision':r,'selection':two,'sku':'TYPED-2'});r=created['revision'];v2=created['variant_id']
other={fid:sage['id'],sid:width(120,'cm'),pak:four['id']}
assert req(root+'/variants/create','POST',{'revision':r,'selection':other,'sku':' TYPED-2 '},409)['error']=='SKU_ALREADY_EXISTS'
assert req(root+'/variants/create','POST',{'revision':r,'selection':{**two,'abcdef':'unexpected'},'sku':'test-extra'},422)['error']=='UNEXPECTED_DIMENSION_VALUE'
row=req(root+'/typed-variants')['variants'];assert len(row)==2 and all(not x['active'] and x['price_vnd']==0 for x in row)
req('/catalog/products/'+slug,guest=True,code=404)
assert req(root+'/dimensions','PUT',{'revision':0,'dimensions':ds},409)['error']=='STALE_PRODUCT_MODEL'
assert req(root+'/dimensions','PUT',{'revision':r,'dimensions':ds[1:]},409)['error']=='VARIANT_DIMENSION_LOCKED'
assert req(root+'/dimensions','PUT',{'revision':r,'dimensions':[ds[0],dimension(sid,'size',[width(100,'cm')]),ds[2]]},409)['error']=='VARIANT_DIMENSION_LOCKED'
r=req(root+'/typed-variants/'+v,'PUT',{'revision':r,'price_vnd':1990000,'stock':7,'active':True,'default_variant_id':v})['revision']
r=req(root+'/typed-variants/'+v2,'PUT',{'revision':r,'price_vnd':2190000,'stock':2,'active':True})['revision']
# Media and technical values use their declared scopes and do not change canonical identity.
tech=add_ref(kind='definition',code='height',name='Chiều cao',value_kind='number',unit='mm')['id']
assert req(root+'/technical-definitions','PUT',{'revision':r,'definition_ids':[fid]},422)['error']=='ATTRIBUTE_SCOPE_CONFLICT'
r=req(root+'/technical-definitions','PUT',{'revision':r,'definition_ids':[tech]})['revision']
r=req(root+'/typed-variants/'+v2+'/technical','PUT',{'revision':r,'values':{tech:width(20,'cm')}})['revision']
assert req(root+'/typed-variants/'+v2+'/technical','PUT',{'revision':r,'values':{sid:width(12,'cm')}},422)['error']=='INVALID_VARIANT_TECHNICAL_VALUE'
photo=[{'id':'main','path':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Main','primary_image':True},{'id':'alternate','path':'/assets/storefront/d17bb3947f042c85.webp','alt':'Side','primary_image':False}]
g=req(root+'/gallery','PUT',{'revision':0,'media':photo})['revision']
assert req(root+'/typed-variants/'+v2+'/gallery','PUT',{'revision':g,'images':[{'media_id':'missing','primary_image':True}]},422)['error']=='INVALID_VARIANT_MEDIA_ASSIGNMENT'
g=req(root+'/typed-variants/'+v2+'/gallery','PUT',{'revision':g,'images':[{'media_id':'alternate','primary_image':True}]})['revision']
r=req(root+'/dimensions')['revision']
preview=req(root+'/storefront-preview');assert preview['model']['status']=='draft' and preview['default_variant']['id']==v
assert preview['typed_dimensions'][1]['definition_id']==sid and preview['gallery'][0]['id']=='main'
assert next(x for x in preview['variants'] if x['id']==v2)['technical'][0]['definition_id']==tech
req(root+'/storefront-preview',guest=True,code=(401,403));req('/catalog/products/'+slug,guest=True,code=404)
assert 'stock' not in str(list(preview['model'])) and all('stock' not in x for x in preview['variants'])
# Core publication endpoint is the authoritative lifecycle path with revision and readiness.
model=next(x for x in req('/admin/products') if x['id']==pid)
req(root,'PUT',{**{k:model[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')},'preserve_variants':True,'status':'published','variants':[]})
r=req(root+'/dimensions')['revision'];d=req('/catalog/products/'+slug,guest=True)
merch=req(root+'/merchandising');assert merch['status'] is None
merch=req(root+'/merchandising','PUT',{'revision':merch['revision'],'status':'bestseller'})
assert req(root+'/merchandising','PUT',{'revision':merch['revision']-1,'status':None},409)['error']=='STALE_PRODUCT_MODEL'
assert req(root+'/merchandising','PUT',{'revision':merch['revision'],'status':'flash-sale'},422)['error']=='INVALID_MERCHANDISING_STATUS'
assert req('/catalog/products/'+slug,guest=True)['model']['merchandising']=='bestseller'
r=req(root+'/dimensions')['revision']
assert [g['role'] for g in d['typed_dimensions']]==['finish','size','pack'] and d['dimensions']==[] and len(d['variants'])==2
reso=lambda s:req('/catalog/products/'+slug+'/resolve','POST',{'dimensions':s},guest=True)
assert reso(two)['variant']['technical'][0]['value']=={'millimetres_scaled':200000000,'scale':1000000}
assert reso(two)['variant']['image']==photo[1]['path'];assert reso(one)['variant']['id']==v;assert reso({**one,sid:width(100,'cm')})['variant']['id']==v
assert reso({**one,sid:width(120,'cm')})['variant'] is None
selection=reso({fid:coal['id']});assert selection['variant'] is None
w=next(g for g in selection['typed_compatible'] if g['definition_id']==sid);assert len(w['values'])==1 and w['values'][0]['value']==width(1200,'mm')
assert req(root+'/typed-variants/'+v,'PUT',{'revision':r,'price_vnd':0,'stock':7,'active':False},409)['error']=='DEFAULT_VARIANT_NOT_SALE_READY'
r=req(root+'/typed-variants/'+v,'PUT',{'revision':r,'price_vnd':0,'stock':7,'active':False,'default_variant_id':v2})['revision']
assert reso(one)['variant'] is None and req('/catalog/products/'+slug,guest=True)['model']['default_variant_id']==v2
# Real limits use independent Cartesian and persisted counts; the first rejected batch writes nothing.
limit_id='typed-limits';rr='/admin/products/'+limit_id
req('/admin/products','POST',{'id':limit_id,'name':'Thử giới hạn','category':'Ghế băng','price_vnd':0,'stock':0,'status':'draft','variants':[]},(200,201))
a=add_ref(kind='definition',code='limit-a',name='Limit A',value_kind='text')['id'];b=add_ref(kind='definition',code='limit-b',name='Limit B',value_kind='text')['id']
def limit_schema(n,m,revision):return req(rr+'/dimensions','PUT',{'revision':revision,'dimensions':[dimension(a,'other',[str(i) for i in range(n)]),dimension(b,'other',[str(i) for i in range(m)])]})['revision']
lim=limit_schema(10,10,0);assert req(rr+'/combinations/preview','POST',{})['warning'] is None
lim=limit_schema(23,22,lim);preview=req(rr+'/combinations/preview','POST',{});assert preview['warning']=='VARIANT_COMBINATION_WARNING' and preview['total']==506
assert req(rr+'/combinations/generate','POST',{'revision':lim,'selected':[i['selection'] for i in preview['rows']]},422)['error']=='VARIANT_COMBINATION_LIMIT_EXCEEDED'
assert req(rr+'/typed-variants')['variants']==[]
# Persist precisely 499 combinations; 2 more is rejected atomically.
chosen=[x['selection'] for x in preview['rows']]
g=req(rr+'/combinations/generate','POST',{'revision':lim,'selected':chosen[:499]});lim=g['revision'];assert sum(x['status']=='created' for x in g['results'])==499
assert req(rr+'/combinations/generate','POST',{'revision':lim,'selected':chosen[499:501]},422)['error']=='VARIANT_COMBINATION_LIMIT_EXCEEDED'
assert len(req(rr+'/typed-variants')['variants'])==499
# New dimension values expand the same schema without changing existing combinations.

lim=limit_schema(32,32,lim);assert req(rr+'/combinations/preview','POST',{},422)['error']=='VARIANT_COMBINATION_LIMIT_EXCEEDED'
print('PASS typed catalog: master/enum/number refs, exact unit equivalence, staged drafts, guarded schema revisions, stable SKU+tuple identity, selected generation w/ independent failures + retries, public default and compatible options, inactive exclusion.')
