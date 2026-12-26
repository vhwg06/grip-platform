import os,json,uuid
from pathlib import Path
from suite import *
from catalog_support import staff as catstaff,expect,dim,prev,gen,get
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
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
  b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:800]));raise
 finally:(OUT/'category-promo-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))

