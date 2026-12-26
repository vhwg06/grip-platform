import os,json,uuid
from pathlib import Path
from suite import *
from catalog_support import staff as catstaff,expect,dim,prev,gen,get
from playwright.sync_api import sync_playwright
SHA='9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd';OUT=Path('/workspace/shared/grip-qa-results/api-r4')
def run():
 login();dl,pu=options()
 expect('POST','/admin/session',dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']))
 cat=expect('POST','/admin/references',dict(id='',kind='category',code='qa-r7-category',name='QA Desk Category',description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0))
 name='qa-r7-other-category';u='/admin/products/'+name
 expect('POST','/admin/products',dict(id=name,name=name,slug=name,description='Synthetic independent promo fixture',category=cat['name'],status='draft',price_vnd=0,stock=0,preserve_variants=False,variants=[]))
 d=dim('QA-other-category',['Oak'],'finish');expect('PUT',u+'/dimensions',dict(revision=0,dimensions=[d]));s,z=prev(u);assert good(s);s,z=gen(u,[z['rows'][0]['selection']]);assert good(s);v=get(u)['variants'][0];vid=v['variant_id']
 im='/assets/storefront/21a9cbcb40e42432.webp';g=expect('GET',u+'/gallery');expect('PUT',u+'/gallery',dict(revision=g['revision'],media=[dict(id=str(uuid.uuid4()),path=im,alt='QA synthetic',primary_image=True)]))
 expect('PUT',u+'/typed-variants/'+vid,dict(revision=get(u)['revision'],price_vnd=300000,stock=3,active=True,default_variant_id=vid));r=next(x for x in expect('GET','/admin/products') if x['id']==name)
 expect('PUT',u,dict(id=r['id'],name=r['name'],slug=r['slug'],description=r['description'],category=r['category'],status='published',price_vnd=300000,stock=r['stock'],revision=r['revision'],preserve_variants=True,default_variant_id=vid,image=im,variants=[]))
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(12000)
  p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Khuyến mãi',exact=True).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/admin/promotions');p.get_by_text('Tạo khuyến mãi',exact=True).last.click()
  p.locator('input[type=text]').nth(0).fill('QA Category Coupon');p.locator('input[type=text]').nth(1).fill('QACATEGORY');p.locator('select').last.select_option('categories')
  p.get_by_text('Ghế băng',exact=True).last.click()
  sent=[];p.on('response',lambda r:sent.append(dict(path=r.url.split('/api/v1')[-1],http=r.status,body=r.request.post_data_json)) if '/api/v1/admin/promotions' in r.url and r.request.method=='POST' else None)
  p.get_by_text('Lưu',exact=True).last.click();p.get_by_role('button',name='Kích hoạt',exact=True).click();p.get_by_text('Xác nhận',exact=True).last.click();p.get_by_role('button',name='Tắt khuyến mãi',exact=True).wait_for()
  ba=body(dl,model='moc',coupon='QACATEGORY');bb=body(dl,model=name,coupon='QACATEGORY');bb['items'][0]['variant_id']=vid
  s,z=quote(customer,ba);t,w=quote(customer,bb);u0,m=quote(customer,dict(ba,items=ba['items']+bb['items']))
  ck('G07-category','Promotions §5',s==200 and z['snapshot']['total_vnd']==2951000 and t==409 and u0==200 and m['snapshot']['total_vnd']==3251000,'actual staff category-target coupon applies to eligible category only, unrelated category rejected, mixed basket includes only eligible discount',{'http':[s,t,u0],'eligible_total':(z or {}).get('snapshot',{}).get('total_vnd'),'mixed_total':(m or {}).get('snapshot',{}).get('total_vnd'),'admin_mutations':sent})
  # Second code via normal staff contract.
  s,z=req(staff,'POST','/admin/promotions',dict(name='QA second coupon',kind='coupon',code='QASECOND',effect='percent',value=20,apply_to='all',target_ids=[],minimum_vnd=0,usage_limit=None,valid_from=None,valid_until=None));assert good(s)
  s,_=req(staff,'POST','/admin/promotions/'+z['id']+'/activate');assert good(s)
  # Real shopper cart, actual promo apply/replace/remove via rendered controls.
  page=b.new_page(viewport={'width':1440,'height':900});page.set_default_timeout(12000);page.goto(os.environ['QA_WEB_URL']+'/#/products/moc')
  page.get_by_role('button',name='Thêm vào giỏ',exact=True).click();page.get_by_text('Xem giỏ hàng',exact=False).last.wait_for();page.goto(os.environ['QA_WEB_URL']+'/#/cart');page.get_by_text('Mã khuyến mãi',exact=True).last.wait_for()
  print('CART BEFORE',page.locator('body').inner_text()[-1600:],flush=True)
  print('CART FIELDS',page.locator('input:visible,button:visible').evaluate_all('(x)=>x.map(t=>[t.tagName,t.type,t.placeholder,t.innerText,t.getAttribute("aria-label")])'),flush=True)
  if page.locator('input[placeholder]').count()==0:page.get_by_text('Mã khuyến mãi',exact=True).last.click()
  print('CART READY',page.locator('body').inner_text()[-1100:],flush=True)
  print('CART FIELDS',page.locator('input:visible,button:visible').evaluate_all('(x)=>x.map(t=>[t.tagName,t.type,t.placeholder,t.innerText,t.getAttribute("aria-label")])'),flush=True)
  field=page.locator('input[placeholder]').filter(visible=True).last
  traces=[];page.on('response',lambda res:traces.append({'path':res.url.split('/api/v1')[-1],'http':res.status,'body':res.request.post_data_json}) if '/api/v1/promotions/quote' in res.url else None)
  field.fill('QACATEGORY');page.get_by_role('button',name='Áp dụng',exact=True).click();page.wait_for_timeout(650)
  first=page.locator('body').inner_text();print('AFTER FIRST',first[-1300:],flush=True)
  # The UI may show a remove-only applied state by design. Remove then apply second code.
  buttons=page.get_by_role('button').all_text_contents();print('BUTTONS',buttons,flush=True)
  removed=page.get_by_role('button',name='Bỏ mã',exact=True)
  if not removed.count():removed=page.get_by_role('button',name='Xóa mã',exact=True)
  if not removed.count():removed=page.get_by_role('button',name='Gỡ mã',exact=True)
  if not removed.count():removed=page.get_by_role('button',name='Loại bỏ',exact=True)
  if removed.count():
   removed.click();page.wait_for_timeout(450);middle=page.locator('body').inner_text()
   page.locator('input[placeholder]').filter(visible=True).last.fill('QASECOND');page.get_by_role('button',name='Áp dụng',exact=True).click();page.wait_for_timeout(650)
   last=page.locator('body').inner_text();print('AFTER SECOND',last[-1200:],flush=True)
   ck('G07-one-code-ui','PRO-I03',('QACATEGORY' in first and '2.871.000' in first and 'QACATEGORY' not in middle and '3.190.000' in middle and 'QASECOND' in last and 'QACATEGORY' not in last and '2.552.000' in last),'real cart applies one coupon, removes and recalculates, next coupon only',{'first_discounted':'2.871.000' in first,'removed_restored':'3.190.000' in middle,'second_only':'QASECOND' in last and 'QACATEGORY' not in last,'second_price':'2.552.000' in last,'requests':traces})
  else:block('G07-one-code-ui','PRO-I03','Applied coupon remove control not identified: '+str(buttons))
  b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:800]));raise
 finally:(OUT/'category-promo-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
