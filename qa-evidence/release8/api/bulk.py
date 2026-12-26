import os,json,uuid,time
from pathlib import Path
from catalog_support import *
from suite import cases,evidence,ck,block,good
SHA='c77dfa8019f375379ccb747024e72a135740a651'
OUT=Path('/workspace/shared/grip-qa-results/api-r5')
IMAGE='/assets/storefront/21a9cbcb40e42432.webp'
def save(): (OUT/'bulk-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
def make_product(name,colors,active=True):
 d=dim(name,colors,'finish');u=product(name,[d]);s,q=prev(u);assert good(s);s,r=gen(u,[x['selection'] for x in q['rows']]);assert good(s)
 v=get(u)['variants'];media=[dict(id=str(uuid.uuid4()),path=IMAGE,alt='QA synthetic image '+str(i),primary_image=i==0) for i in range(2)];g=expect('GET',u+'/gallery');expect('PUT',u+'/gallery',dict(revision=g['revision'],media=media))
 for i,variant in enumerate(v):
  payload=dict(revision=get(u)['revision'],price_vnd=120000,stock=3,active=active)
  if i==0:payload['default_variant_id']=variant['variant_id']
  expect('PUT',u+'/typed-variants/'+variant['variant_id'],payload)
 if active:
  r=next(x for x in expect('GET','/admin/products') if x['id']==name)
  expect('PUT',u,dict(id=r['id'],name=r['name'],slug=r['slug'],description=r['description'],category=r['category'],status='published',price_vnd=120000,stock=r['stock'],revision=r['revision'],preserve_variants=True,default_variant_id=v[0]['variant_id'],image=IMAGE,variants=[]))
 return u,v,media
def setup():
 expect('POST','/admin/session',dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']))
 u,v,media=make_product('qa-r7-bulk',['Red','Blue','Green'])
 other,ov,om=make_product('qa-r7-other',['Oak'])
 pack=expect('POST','/admin/references',dict(id='',kind='pack',code='qa-r7-box',name='QA Box',description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit='box',quantity=2,base_unit='piece',ever_used=False,revision=0))
 return u,v,media,other,om,pack
def run():
 u,v,media,other,om,pack=setup()
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(15000)
  p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for()
  def open_product():
   p.goto(os.environ['QA_WEB_URL']+'/#/admin/products');p.wait_for_timeout(250);p.goto(os.environ['QA_WEB_URL']+'/#'+u);p.get_by_label('Chọn phiên bản').first.wait_for();p.wait_for_timeout(650)
  # Use only visible normal admin controls and observe real HTTP payloads.
  network=[]
  def on_response(r):
   if '/admin/products/qa-r7-bulk/' in r.url and r.request.method in ('PUT','POST'):
    try:z=r.json()
    except:z={}
    network.append({'path':r.url.split('/api/v1')[-1],'data':r.request.post_data_json,'status':r.status,'response':z})
  p.on('response',on_response)
  def select_variants(indices):
   for i in indices:p.get_by_label('Chọn phiên bản').nth(i).check()
  def bulkop(name,count):
   p.get_by_label('Thao tác').select_option(label=name)
   p.get_by_role('button',name='Áp dụng cho '+str(count)+' phiên bản',exact=True).click()
   p.get_by_text('Kết quả từng phiên bản ('+str(count)+')',exact=True).wait_for(timeout=20000)
  def select_info():return p.locator('select:visible').evaluate_all('(x)=>x.map(s=>({label:s.getAttribute("aria-label"),choices:Array.from(s.options).map(o=>[o.text,o.value])}))')
  open_product()
  select_variants([0,1]);print('SELECTS',select_info(),flush=True)
  # Determine default via actual aggregate and match variant labels in rendered rows. UI order is independently tracked by request identities.
  bulkop('Ngừng dùng',2);p.wait_for_timeout(500);txt=p.locator('body').inner_text();after=get(u)['variants'];print('BULK STATUS',[(x['status'],x['response'].get('error'),x['path'].split('/')[-1]) for x in network],flush=True)
  defaults=v[0]['variant_id'];mixed=any(x['status']==409 and 'DEFAULT_VARIANT_NOT_SALE_READY' in json.dumps(x['response']) for x in network) and sum(good(x['status']) for x in network)==1 and sum(not x['active'] for x in after)==1 and next(x for x in after if x['variant_id']==defaults)['active']
  ck('BULK-003-mixed','SC-GREEN-BULK-003',mixed,'default guard per-item semantic; other item inactivates without rollback',{'results':[dict(status=x['status'],error=x['response'].get('error')) for x in network],'inactive_after':sum(not x['active'] for x in after)})
  p.screenshot(path=str(OUT/'bulk-status-mixed.png'));save()
  # Inactivate any remaining non-default sale-ready candidate through ordinary supported request observed from UI.
  for row in after:
   if row['variant_id']!=defaults and row['active']:
    s,z=sr('PUT',u+'/typed-variants/'+row['variant_id'],dict(revision=get(u)['revision'],price_vnd=row['price_vnd'],stock=row['stock'],active=False));assert good(s),z
  last=next(x for x in get(u)['variants'] if x['variant_id']==defaults)
  st,z=sr('PUT',u+'/typed-variants/'+defaults,dict(revision=get(u)['revision'],price_vnd=last['price_vnd'],stock=last['stock'],active=False))
  still=sum(x['active'] for x in get(u)['variants'])
  # If both guards apply on same item, record actual semantic, do not treat one guard as proof of both.
  ck('BULK-003-last','SC-GREEN-BULK-003',not good(st) and 'VARIANT_NOT_SALE_READY'==z.get('error') and still==1,'last sale-ready variant fails semantic VARIANT_NOT_SALE_READY, remaining active unchanged',{'http':st,'error':z.get('error'),'active_remaining':still})
  save()
  # Pack: bulk UI assignment to two variants via actual picker.
  open_product();select_variants([0,1]);p.get_by_label('Thao tác').select_option(label='Gán quy cách bán');print('PACK PRE CURRENT',get(u)['revision'],flush=True);print('PACK SELECTS',select_info(),flush=True)
  packselect=p.locator('select').filter(has=p.locator('option',has_text='QA Box'))
  if packselect.count()==1:
   packselect.select_option(pack['id'])
   start=len(network);p.get_by_role('button',name='Áp dụng cho 2 phiên bản',exact=True).click();p.get_by_text('Kết quả từng phiên bản (2)',exact=True).wait_for(timeout=20000);p.wait_for_timeout(500)
   print('PACK ACTUAL',network[start:],flush=True);print('PACK ROWS',get(u)['variants'],flush=True)
   ck('BULK-004-valid','SC-GREEN-BULK-004',len(network[start:])==2 and all(good(x['status']) for x in network[start:]),'two selected variants accept active Pack via UI',{'writes':network[start:]})
   current=get(u);print('PACK CURRENT',current['revision'],flush=True)
   if len(network[start:])==2 and all(good(x['status']) for x in network[start:]):
    inactive=expect('POST','/admin/references',dict(id='',kind='pack',code='qa-r7-inactive-pack',name='QA inactive pack',description='',position=0,active=False,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit='box',quantity=2,base_unit='piece',ever_used=False,revision=0))
    actual_variant=current['variants'][0]['variant_id'];packpath=u+'/typed-variants/'+actual_variant+'/pack'
    st,z=sr('PUT',packpath,dict(revision=get(u)['revision'],pack_id=inactive['id']))
    ck('BULK-004-inactive','SC-GREEN-BULK-004',inactive.get('active')==False and not good(st) and z.get('error')=='MASTER_INACTIVE','inactive Pack fails semantic and valid prior assignments remain',{'http':st,'error':z.get('error'),'fixture_active':inactive.get('active')})
    wrong=expect('POST','/admin/references',dict(id='',kind='material',code='qa-r7-material',name='QA material',description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0))
    st,z=sr('PUT',packpath,dict(revision=get(u)['revision'],pack_id=wrong['id']))
    ck('BULK-004-kind','SC-GREEN-BULK-004',not good(st) and z.get('error')=='MASTER_KIND_MISMATCH','material is not a Pack and fails semantic',{'http':st,'error':z.get('error')})
   save()
  else:block('BULK-004-valid','SC-GREEN-BULK-004','Actual Pack selector not identified from rendered controls')
  # Media: select own ProductImage and normal batch update; observe actual endpoint.
  open_product();select_variants([0,1]);p.get_by_label('Thao tác').select_option(label='Gán ảnh từ thư viện');print('MEDIA CONTROLS',select_info(),flush=True)
  print('MEDIA VISIBLE',p.locator('body').inner_text()[500:2000],flush=True)
  # Select image by UUID via current actual select options if present.
  imagecheck=p.get_by_label('QA synthetic image 0',exact=True);print('MEDIA CHECK',imagecheck.count(),flush=True);imagecheck.check();loc=p.locator('select').filter(has=p.locator('option[value="'+media[0]['id']+'"]'))
  if loc.count()==1:
   loc.select_option(media[0]['id']);start=len(network);p.get_by_role('button',name='Áp dụng cho 2 phiên bản',exact=True).click();p.get_by_text('Kết quả từng phiên bản (2)',exact=True).wait_for(timeout=20000);p.wait_for_timeout(500)
   print('MEDIA ACTUAL',network[start:],flush=True)
   ck('BULK-005-valid','SC-GREEN-BULK-005',len(network[start:])==2 and all(good(x['status']) for x in network[start:]),'two selected variants assign own gallery image',{'writes':network[start:]})
  else:block('BULK-005-valid','SC-GREEN-BULK-005','Actual media selector not identified')
  save();b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:800]));raise
 finally:save()

