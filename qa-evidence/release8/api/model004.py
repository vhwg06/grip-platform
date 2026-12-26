import os,json,uuid
from pathlib import Path
from suite import req,client,guest,good,cases,evidence,ck
from catalog_support import staff,expect,sr,dim,product,prev,gen,get
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def run():
 expect('POST','/admin/session',dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']))
 def ref(kind,code,name,**kw):
  v=dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,unit_family=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);v.update(kw);return expect('POST','/admin/references',v)
 length=ref('definition','qa-r8-m004-length','QA R8 Length',value_kind='number',unit='mm',unit_family='length')
 warranty=ref('definition','qa-r8-m004-warranty','QA R8 Warranty',value_kind='text')
 pack=ref('pack','qa-r8-m004-pack','Bộ 4 QA R8',selling_unit='box',base_unit='piece',quantity=4)
 packdef=ref('definition','qa-r8-m004-packdef','QA R8 Pack',value_kind='master_reference',target_kind='pack')
 pid='qa-r8-model004';p='/admin/products/'+pid
 expect('POST','/admin/products',dict(id=pid,name='QA R8 Model 004',slug=pid,description='Before update',category='Ghế băng',status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
 agg=lambda:next(x for x in expect('GET','/admin/products') if x['id']==pid)
 r=agg();desc='QA R8 content updated';expect('PUT',p,dict(id=pid,name=r['name'],slug=r['slug'],description=desc,category=r['category'],status='draft',price_vnd=0,stock=0,revision=r['revision'],preserve_variants=False,variants=[]))
 def setv(d,val):return sr('PUT',p+'/fixed-values/'+d['id'],dict(revision=agg()['revision'],value=val))
 def getv():return expect('GET',p+'/fixed-values')
 def find(d,key):
  if isinstance(d,dict):
   if d.get('definition_id')==key:return d
   if key in d and isinstance(d[key],dict):return d[key]
   for v in d.values():
    r=find(v,key)
    if r is not None:return r
  elif isinstance(d,list):
   for v in d:
    r=find(v,key)
    if r is not None:return r
  return None
 def eqnorm(o):
  return {k:eqnorm(v) for k,v in o.items() if k not in ('revision','schema_revision')} if isinstance(o,dict) else [eqnorm(v) for v in o] if isinstance(o,list) else o
 s,z=setv(length,{'amount':200,'unit':'mm'});assert good(s),(s,z);rv1=getv();v1=find(rv1,length['id'])
 s,z=setv(length,{'amount':20,'unit':'cm'});assert good(s),(s,z);rv2=getv();v2=find(rv2,length['id'])
 assert v1 is not None and v2 is not None,(rv1,rv2)
 ck('MODEL004-canonical','SC-GREEN-MODEL-004',eqnorm(v1)==eqnorm(v2) and ('200' in json.dumps(v1)),'200mm and 20cm normal saves store same canonical length',{'first':v1,'second':v2})
 s,z=setv(warranty,'Bảo hành 12 tháng QA R8');assert good(s),(s,z)
 s,z=setv(packdef,pack['id']);assert good(s),(s,z);valid=getv();print('FIXED VALUES',json.dumps(valid,ensure_ascii=False)[:1800],flush=True)
 s,z=setv(length,{'amount':5,'unit':'kg'});t,y=setv(packdef,'qa-r8-absent-pack');after=getv()
 ck('MODEL004-invalid-values','SC-GREEN-MODEL-004',s==422 and z.get('error')=='INVALID_LENGTH_UNIT' and t==422 and y.get('error')=='INVALID_REFERENCE_ID' and eqnorm(valid)==eqnorm(after),'incompatible length unit and missing Pack ref semantic reject without altering persisted content',{'http':[s,t],'errors':[z.get('error'),y.get('error')],'unchanged':eqnorm(valid)==eqnorm(after)})
 s,pr=sr('GET',p+'/storefront-preview');assert good(s)
 data=json.dumps(pr,ensure_ascii=False)
 forbidden={'inventory','inventory_state','warehouse','warehouse_id','warehouse_state','order','order_id','order_state','warranty_claim','warranty_claim_id','warranty_claim_state','warranty-claim'}
 def keys(o):
  if isinstance(o,dict):return set(o).union(*(keys(v) for v in o.values()))
  if isinstance(o,list):return set().union(*(keys(v) for v in o))
  return set()
 ck('MODEL004-preview','SC-GREEN-MODEL-004',desc in data and 'Bảo hành 12 tháng QA R8' in data and pack['name'] in data and not (keys(pr)&forbidden),'draft current Catalog preview exposes saved description/length/Pack/warranty but no inventory/warehouse/order/warranty-claim objects',{'description':desc in data,'warranty': 'Bảo hành 12 tháng QA R8' in data,'pack':pack['name'] in data,'forbidden_keys_present':sorted(keys(pr)&forbidden),'length_record':v2})
 # Publish same normal owning model with only Finish dimension; confirm fixed Pack not a selection dimension, and public PDP typed projection.
 d=dim('R8Model004Color',['Oak'],'finish');expect('PUT',p+'/dimensions',dict(revision=get(p)['revision'],dimensions=[d]));s,q=prev(p);assert good(s);s,z=gen(p,[q['rows'][0]['selection']]);assert good(s);v=get(p)['variants'][0];vid=v['variant_id']
 im='/assets/storefront/21a9cbcb40e42432.webp';g=expect('GET',p+'/gallery');expect('PUT',p+'/gallery',dict(revision=g['revision'],media=[dict(id=str(uuid.uuid4()),path=im,alt='QA R8 semantic content fixture',primary_image=True)]));expect('PUT',p+'/typed-variants/'+vid,dict(revision=get(p)['revision'],price_vnd=125000,stock=8,active=True,default_variant_id=vid));r=agg()
 expect('PUT',p,dict(id=pid,name=r['name'],slug=r['slug'],description=desc,category=r['category'],status='published',price_vnd=125000,stock=r['stock'],revision=r['revision'],preserve_variants=True,default_variant_id=vid,image=im,variants=[]))
 s,pub=req(guest,'GET','/catalog/products/'+pid);assert good(s);pv=next(x for x in pub['variants'] if x['id']==vid)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':900});page.set_default_timeout(12000);page.goto(os.environ['QA_WEB_URL']+'/#/products/'+pid);page.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for();page.wait_for_timeout(400)
  # Open the actually rendered product-info disclosure if collapsed.
  t=page.locator('body').inner_text();print('PDP',t[-1800:],flush=True)
  if 'QA R8 Warranty' not in t:
   target=page.get_by_text('Đặc điểm sản phẩm',exact=True).filter(visible=True)
   if target.count():target.first.click();page.wait_for_timeout(350)
  t=page.locator('body').inner_text()
  ck('MODEL004-public-semantics','SC-GREEN-MODEL-004',pv.get('pack')==pack['name'] and '200 mm' in t and 'Bảo hành 12 tháng QA R8' in t and pack['name'] in t and len(pv.get('typed_selection') or {})==1,'public typed fixed measurement/warranty/Pack projected on same aggregate, Pack does not become selection dimension',{'pack':pv.get('pack'),'typed_selection':pv.get('typed_selection'),'length_visible':'200 mm' in t,'warranty_visible':'Bảo hành 12 tháng QA R8' in t,'pack_visible':pack['name'] in t,'body_excerpt':t[-1800:]})
  page.screenshot(path=str(OUT/'model004-content.png'));b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:800]));raise
 finally:(OUT/'model004-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
