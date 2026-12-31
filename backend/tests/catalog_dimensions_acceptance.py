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
# SRS §8/9/12/18/23: same-state staff schema and Variant projection.
# Reuse the already authenticated operator's cookie jar, without inspecting it.
# These added GETs are only for this suite's own typed-table fixture.
class NoProjectionRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

projection_base=urllib.parse.urlsplit(base)
assert projection_base.scheme=='http' and projection_base.hostname in ('127.0.0.1','localhost')
assert projection_base.path=='/api/v1' and projection_base.port is not None
assert projection_base.username is None and projection_base.password is None and not projection_base.query and not projection_base.fragment
operator_jar=next(h.cookiejar for h in staff.handlers if isinstance(h,urllib.request.HTTPCookieProcessor))
projection_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoProjectionRedirect(),urllib.request.HTTPCookieProcessor(operator_jar))

def own_typed_projection(suffix):
    assert suffix in ('/dimensions','/typed-variants')
    try:
        q=urllib.request.Request(base+root+suffix,method='GET',headers={'Accept':'application/json'})
        with projection_client.open(q,timeout=10) as response:
            assert response.status==200,'typed fixture projection was not successful'
            payload=response.read(65537)
            assert len(payload)<=65536,'typed fixture projection exceeded the response cap'
        return json.loads(payload)
    except (urllib.error.URLError,OSError,ValueError):
        raise AssertionError('typed fixture projection read or JSON decoding failed') from None

expected_selections={
    v:{fid:sage['id'],sid:width(100,'cm'),pak:four['id']},
    v2:{fid:coal['id'],sid:width(1200,'mm'),pak:four['id']}
}
def own_typed_snapshot(expected_revision):
    dimensions=own_typed_projection('/dimensions')
    variants=own_typed_projection('/typed-variants')
    assert dimensions['revision']==variants['revision']==expected_revision,'typed fixture revision mismatch'
    actual_dimensions=dimensions['dimensions']
    assert [(d['definition_id'],d['role'],[x['value'] for x in d['values']]) for d in actual_dimensions]==[(d['definition_id'],d['role'],d['values']) for d in ds],'typed fixture ordered dimension values mismatch'
    actual_rows=variants['variants']
    assert len(actual_rows)==2 and {x['variant_id'] for x in actual_rows}=={v,v2},'typed fixture identity membership mismatch'
    assert all(isinstance(x[key],str) and x[key] for x in actual_rows for key in ('canonical','sku')) and len({x['canonical'] for x in actual_rows})==len({x['sku'] for x in actual_rows})==2,'typed fixture canonical or SKU identity mismatch'
    by_id={x['variant_id']:x for x in actual_rows}
    for variant_id,x in by_id.items():
        assert x['selection']==expected_selections[variant_id],'typed fixture stored selection mismatch'
        pack_details=x['pack_details']
        assert pack_details['reference_id']==four['id'] and pack_details['quantity']==4 and pack_details['selling_unit']=='bộ' and pack_details['base_unit']=='chiếc','typed fixture Pack identity or selling-unit mismatch'
    assert by_id[v2]['sku']=='typed-2','typed fixture normalized manual SKU mismatch'
    assert own_typed_projection('/dimensions')==dimensions and own_typed_projection('/typed-variants')==variants,'typed fixture repeat reads changed the same-state projection'
    return by_id

initial_typed=own_typed_snapshot(r)
assert all(x['active'] is False and x['sale_ready'] is False and x['price_vnd']==0 for x in initial_typed.values()),'new typed fixture Variants must remain inactive and not sale-ready'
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

# Public typed detail is a separate, anonymous observable read model from
# the staff schema/preview and resolver POST. Use the same ready fixture.
public_typed_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoProjectionRedirect())
def public_typed_detail():
    assert slug=='ban-kich-thuoc','public typed fixture slug mismatch'
    assert projection_base.scheme=='http' and projection_base.hostname in ('127.0.0.1','localhost') and projection_base.port is not None
    assert projection_base.path=='/api/v1' and projection_base.username is None and projection_base.password is None and not projection_base.query and not projection_base.fragment
    url=base+'/catalog/products/'+urllib.parse.quote(slug,safe='')
    try:
        q=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
        with public_typed_client.open(q,timeout=10) as response:
            status=response.status
            same_target=response.geturl()==url
            payload=response.read(131073)
    except urllib.error.HTTPError as exc:
        status=exc.code;exc.close()
        raise AssertionError('public typed detail HTTP status '+str(status)) from None
    except (urllib.error.URLError,OSError,ValueError):
        raise AssertionError('public typed detail read failed') from None
    assert status==200 and same_target,'public typed detail unexpected response'
    assert len(payload)<=131072,'public typed detail exceeded bounded fixture response'
    try: result=json.loads(payload)
    except (ValueError,UnicodeError):
        raise AssertionError('public typed detail invalid JSON') from None
    assert isinstance(result,dict),'public typed detail invalid shape'
    return result

def assert_public_typed(default_id,available_ids,available_dims):
    data=public_typed_detail()
    model=data.get('model')
    assert isinstance(model,dict) and model.get('id')==pid and model.get('slug')==slug,'public typed detail fixture model mismatch'
    prices={v:1990000,v2:2190000}
    assert model.get('default_variant_id')==default_id and model.get('price_vnd')==prices[default_id] and type(model.get('variant_count')) is int and model.get('variant_count')==len(available_ids),'public typed detail current default/price/count mismatch'
    assert data.get('dimensions')==[] and isinstance(data.get('typed_dimensions'),list),'public typed detail missing canonical dimensions'
    assert [(g['definition_id'],g['role'],[x['value'] for x in g['values']]) for g in data['typed_dimensions']]==available_dims,'public typed detail ordered available option values mismatch'
    assert isinstance(data.get('variants'),list) and len(data['variants'])==len(available_ids),'public typed detail ready Variant count mismatch'
    by_id={x['id']:x for x in data['variants']}
    assert len(by_id)==len(available_ids) and set(by_id)==set(available_ids),'public typed detail ready Variant identity mismatch'
    assert [(m['id'],m['path'],m['primary_image']) for m in data['gallery']]==[(m['id'],m['path'],m['primary_image']) for m in photo],'public typed detail ProductModel gallery order/primary mismatch'
    assert model.get('image')==photo[0]['path'],'public typed detail ProductModel primary image mismatch'
    for variant_id,x in by_id.items():
        assert x.get('sku')==initial_typed[variant_id]['sku'] and x.get('typed_selection')==expected_selections[variant_id] and x.get('price_vnd')==prices[variant_id],'public typed detail stable SKU, selection or current price mismatch'
        pack_data=x.get('pack_details')
        assert x.get('pack')==four['name'] and isinstance(pack_data,dict),'public typed detail Pack identity missing'
        assert all(pack_data.get(k)==value for k,value in {'reference_id':four['id'],'name':four['name'],'quantity':4,'selling_unit':'bộ','base_unit':'chiếc'}.items()),'public typed detail Pack composition or selling unit mismatch'
        technical=x.get('technical')
        if variant_id==v:
            assert technical==[],'public typed detail attributed technical value to wrong Variant'
            assert x.get('image')==photo[0]['path'] and x.get('gallery') is None,'public typed detail Variant without own image did not use ProductModel fallback'
        else:
            assert isinstance(technical,list) and len(technical)==1 and technical[0].get('definition_id')==tech and technical[0].get('value')=={'millimetres_scaled':200000000,'scale':1000000},'public typed detail exact scoped technical value missing'
            assert x.get('image')==photo[1]['path'] and isinstance(x.get('gallery'),list) and len(x['gallery'])==1,'public typed detail assigned Variant gallery missing'
            media=x['gallery'][0]
            assert media.get('id')==photo[1]['id'] and media.get('path')==photo[1]['path'] and media.get('primary_image') is True,'public typed detail Variant primary image assignment mismatch'
    return by_id

# Core publication endpoint is the authoritative lifecycle path with revision and readiness.
model=next(x for x in req('/admin/products') if x['id']==pid)
req(root,'PUT',{**{k:model[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')},'preserve_variants':True,'status':'published','variants':[]})
r=req(root+'/dimensions')['revision'];d=req('/catalog/products/'+slug,guest=True)
merch=req(root+'/merchandising');assert merch['status'] is None
merch=req(root+'/merchandising','PUT',{'revision':merch['revision'],'status':'bestseller'})
assert req(root+'/merchandising','PUT',{'revision':merch['revision']-1,'status':None},409)['error']=='STALE_PRODUCT_MODEL'
assert req(root+'/merchandising','PUT',{'revision':merch['revision'],'status':'flash-sale'},422)['error']=='INVALID_MERCHANDISING_STATUS'
assert req('/catalog/products/'+slug,guest=True)['model']['merchandising']=='bestseller'
before_public_typed=assert_public_typed(v,[v,v2],[(d['definition_id'],d['role'],d['values']) for d in ds])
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
after_public_typed=assert_public_typed(v2,[v2],[(fid,'finish',[coal['id']]),(sid,'size',[width(1200,'mm')]),(pak,'pack',[four['id']])])
assert all(after_public_typed[v2][key]==before_public_typed[v2][key] for key in ('sku','typed_selection','price_vnd','pack','pack_details','technical','image','gallery')),'public typed detail surviving Variant changed after default replacement'
final_typed=own_typed_snapshot(r)
for variant_id in (v,v2):
    assert all(final_typed[variant_id][key]==initial_typed[variant_id][key] for key in ('sku','canonical','selection')),'typed fixture Variant identity changed'
assert final_typed[v]['active'] is False and final_typed[v]['sale_ready'] is False and final_typed[v]['price_vnd']==0,'inactive typed fixture Variant readiness mismatch'
assert final_typed[v2]['active'] is True and final_typed[v2]['sale_ready'] is True and final_typed[v2]['price_vnd']==2190000,'replacement typed fixture Variant readiness mismatch'
print('PASS typed own-fixture staff ordered schema, same-state revisions, stable Variant identity and readiness',flush=True)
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
print('PASS public typed Catalog detail: ordered available typed options, current default/price and stable ready Variant identity, exact Pack composition, scoped technical value and assigned/fallback media, inactive option/Variant exclusion with unchanged surviving Variant.',flush=True)
print('PASS typed catalog: master/enum/number refs, exact unit equivalence, staged drafts, guarded schema revisions, stable SKU+tuple identity, selected generation w/ independent failures + retries, public default and compatible options, inactive exclusion.')
