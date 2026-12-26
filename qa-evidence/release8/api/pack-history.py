import os,json,uuid
from pathlib import Path
from suite import *
from catalog_support import staff as catstaff,expect,dim,product,prev,gen,get
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def run():
 login();dl,pu=options()
 expect('POST','/admin/session',dict(email=os.environ['QA_STAFF_EMAIL'],password=os.environ['QA_STAFF_PASSWORD']))
 def ref(kind,code,name,**kw):
  x=dict(id='',kind=kind,code=code,name=name,description='',position=0,active=True,parent_id=None,value_kind=None,unit=None,target_kind=None,swatch=None,selling_unit=None,quantity=None,base_unit=None,ever_used=False,revision=0);x.update(kw);return expect('POST','/admin/references',x)
 pack=ref('pack','qa-r8-box','QA R8 Box',selling_unit='box',quantity=4,base_unit='piece')
 pd=ref('definition','qa-r8-fixed-pack','QA R8 Fixed Pack',value_kind='master_reference',target_kind='pack')
 d=dim('R8PackColor',['Oak'],'finish');pid='qa-r8-packbench';u=product(pid,[d])
 aggregate=lambda:next(x for x in expect('GET','/admin/products') if x['id']==pid)
 expect('PUT',u+'/fixed-values/'+pd['id'],dict(revision=aggregate()['revision'],value=pack['id']))
 s,q=prev(u);assert good(s);s,z=gen(u,[q['rows'][0]['selection']]);assert good(s);v=get(u)['variants'][0];vid=v['variant_id']
 im='/assets/storefront/21a9cbcb40e42432.webp';g=expect('GET',u+'/gallery');expect('PUT',u+'/gallery',dict(revision=g['revision'],media=[dict(id=str(uuid.uuid4()),path=im,alt='QA isolated pack bench',primary_image=True)]))
 expect('PUT',u+'/typed-variants/'+vid,dict(revision=get(u)['revision'],price_vnd=125000,stock=8,active=True,default_variant_id=vid))
 def update(status,title,price):
  r=aggregate();return expect('PUT',u,dict(id=r['id'],name=title,slug=r['slug'],description=r['description'],category=r['category'],status=status,price_vnd=price,stock=r['stock'],revision=r['revision'],preserve_variants=True,default_variant_id=vid,image=im,variants=[]))
 title='QA R8 Pack Bench';update('published',title,125000)
 s,pdp=req(guest,'GET','/catalog/products/'+pid);assert good(s);vv=next(x for x in pdp['variants'] if x['id']==vid)
 ck('R8-PACK-PUBLIC','Catalog pack-vs-qty / ORD-SNP-001',vv.get('pack')==pack['name'],'fixed Pack master before generation projects actual Pack label onto public selected variant',{'product_title':pdp.get('name'),'sku':vv['sku'],'variant_label':vv['label'],'pack':vv.get('pack'),'pack_pieces':4,'unit_price':vv['price_vnd']})
 bb=body(dl,2,pid);bb['items'][0]['variant_id']=vid;s,z=quote(customer,bb);assert good(s);snap=z['snapshot'];line=snap['lines'][0]
 ck('R8-QUOTE-PACK','ORD-SNP-001 / C-I04 / Catalog §4',line.get('pack')==vv.get('pack') and line.get('name')==title and line.get('variant_label')==vv['label'] and line.get('sku')==vv['sku'] and line.get('quantity')==2 and snap['total_vnd']==2*vv['price_vnd']+dl['fee_vnd'],'authoritative accepted quote preserves exact catalog title/selection/Pack/SKU, purchase quantity two packs not eight pieces',{'quote_line':line,'total':snap['total_vnd'],'expected':2*vv['price_vnd']+dl['fee_vnd']})
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(12000)
  p.goto(os.environ['QA_WEB_URL']+'/#/products/'+pid);p.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for();print('PDP BUTTONS',p.locator('button:visible').evaluate_all('(x)=>x.map(e=>[e.innerText,e.getAttribute("aria-label")])'),flush=True);p.locator('button:visible').filter(has_text='+').first.click();p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.get_by_text('Xem giỏ hàng',exact=False).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/cart');p.get_by_text(title,exact=False).first.wait_for();p.wait_for_timeout(500);t=p.locator('body').inner_text()
  ck('R8-CART-PACK','Catalog §4 / SF06',pack['name'] in t and '250.000' in t,'actual cart shows authoritative fixed Pack label and commercial total for two purchase units',{'pack_visible':pack['name'] in t,'expected_subtotal_visible':'250.000' in t,'body_excerpt':t[-1800:]})
  p.screenshot(path=str(OUT/'pack-cart.png'));b.close()
 s,o=place(customer,ob(z,bb));assert good(s);oid=o['id'];h=req(customer,'GET','/orders/'+oid)[1];old=h['checkout_snapshot']
 ck('R8-ORDER-PACK','ORD-SNP-001/003',old['lines']==snap['lines'] and old['commercial']==snap['commercial'] and h['total_vnd']==snap['total_vnd'],'actual order+own history reflect full accepted quote including unchanged Pack/title/variant and quantity',{'order_total':h['total_vnd'],'line':old['lines'][0],'same_accepted_lines':old['lines']==snap['lines'],'same_commercial':old['commercial']==snap['commercial']})
 expect('PUT',u+'/typed-variants/'+vid,dict(revision=get(u)['revision'],price_vnd=180000,stock=6,active=True))
 update('published','QA R8 Pack Bench Renamed',180000)
 s,new=req(guest,'GET','/catalog/products/'+pid);hs,h2=req(customer,'GET','/orders/'+oid)
 ck('Order:AS-02','ORD-SNP-002',s==200 and 'QA R8 Pack Bench Renamed' in json.dumps(new,ensure_ascii=False) and next(x for x in new['variants'] if x['id']==vid)['price_vnd']==180000 and hs==200 and h2['checkout_snapshot']==old,'current title and price changed through supported operator, historical purchase snapshot unchanged',{'public_http':s,'new_title_present':'QA R8 Pack Bench Renamed' in json.dumps(new,ensure_ascii=False),'old_total':h2['total_vnd'],'same_snapshot':h2['checkout_snapshot']==old})
 update('archived','QA R8 Pack Bench Renamed',180000);s,_=req(guest,'GET','/catalog/products/'+pid);hs,h3=req(customer,'GET','/orders/'+oid)
 ck('Order:AS-03','ORD-SNP-002',s==404 and hs==200 and h3['checkout_snapshot']==old,'archived product no public detail, original historical typed purchase survives',{'public_http':s,'order_http':hs,'same_snapshot':h3['checkout_snapshot']==old})
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'pack-history-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
