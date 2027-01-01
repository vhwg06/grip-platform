"""Current fixed and dimensional Pack labels on exact saved contextual cards.
Real staff reference edit, PDP Save, member saved screen and saved Add. No
historical snapshot modification or pieces-to-order-quantity multiplication.
"""
import os,uuid
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from qa5_pack_fixture import seed,req
URL=os.environ['GRIP_TEST_WEB'];assert urlsplit(URL).hostname in ('127.0.0.1','localhost')
assert urlsplit(os.environ['DATABASE_URL']).path=='/grip_test'
def dimension(staff,packid):
 suffix=uuid.uuid4().hex[:6];pid='qa-dimension-pack-'+suffix;name='Ghế QA bộ theo phiên bản '+suffix
 d=req(staff,'POST','/admin/references',{'kind':'definition','code':'q7-dim-finish-'+suffix,'name':'Hoàn thiện','value_kind':'enum'})
 red=req(staff,'POST','/admin/references',{'kind':'option','code':'q7-dim-red-'+suffix,'name':'Red','parent_id':d['id']})
 pd=req(staff,'POST','/admin/references',{'kind':'definition','code':'q7-dim-pack-'+suffix,'name':'Quy cách','value_kind':'master_reference','target_kind':'pack'})
 image='/assets/storefront/21a9cbcb40e42432.webp';root='/admin/products/'+pid
 req(staff,'POST','/admin/products',{'id':pid,'slug':pid,'name':name,'category':'Ghế băng','description':'Synthetic QA7 Pack dimension','price_vnd':0,'stock':0,'status':'draft','image':image,'variants':[]})
 schema=req(staff,'PUT',root+'/dimensions',{'revision':0,'dimensions':[{'definition_id':d['id'],'role':'finish','values':[red['id']]},{'definition_id':pd['id'],'role':'pack','values':[packid]}]})
 made=req(staff,'POST',root+'/variants/create',{'revision':schema['revision'],'selection':{d['id']:red['id'],pd['id']:packid},'sku':'QA7-DIM-'+suffix})
 vid=made['variant_id'];req(staff,'PUT',root+'/typed-variants/'+vid,{'revision':made['revision'],'price_vnd':120000,'stock':9,'active':True,'default_variant_id':vid})
 req(staff,'PUT',root+'/gallery',{'revision':0,'media':[{'id':pid+'-primary','path':image,'alt':'QA7','primary_image':True}]})
 m=next(x for x in req(staff,'GET','/admin/products') if x['id']==pid)
 req(staff,'PUT',root,{**{k:m[k] for k in ('id','name','slug','category','description','price_vnd','stock','image','revision','default_variant_id')},'preserve_variants':True,'status':'published','variants':[]})
 return pid,pid,name,vid
with sync_playwright() as p:
 staff=p.request.new_context(base_url=URL)
 assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
 pid,slug,name,vid,sku,packid=seed(staff);items=[(pid,slug,name,vid),dimension(staff,packid)]
 b=p.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],headless=True,args=['--no-sandbox'])
 for width,count in ((390,5),(1440,6)):
  page=b.new_page(viewport={'width':width,'height':900});page.set_default_timeout(15000)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(URL+'/#/account/sign-in?returnTo=%2Fsaved');page.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL']);page.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);page.get_by_role('button',name='Đăng nhập',exact=True).click()
  expect(page.get_by_role('heading',name='Đã lưu',exact=True,level=1)).to_be_visible()
  for i,s,n,v in items:
   page.goto(URL+'/#/products/'+s)
   expect(page.get_by_role('heading',name=n,level=1)).to_be_visible()
   if width==390:
    page.get_by_role('button',name='Lưu sản phẩm',exact=True).click();expect(page.get_by_role('button',name='Đã lưu',exact=True)).to_have_attribute('aria-pressed','true')
   else:expect(page.get_by_role('button',name='Đã lưu',exact=True)).to_have_attribute('aria-pressed','true')
  old=req(staff,'GET','/admin/references');ref=next(x for x in old if x['id']==packid);label='Bộ QA đổi '+str(count)
  req(staff,'PUT','/admin/references/'+packid,{**{k:ref[k] for k in ('kind','code','name','description','position','active','selling_unit','base_unit','revision')},'name':label,'quantity':count})
  page.goto(URL+'/#/saved');expect(page.get_by_role('heading',name='Đã lưu',exact=True,level=1)).to_be_visible()
  # The hub is a collapsed preview; its actual list-detail control reveals
  # every exact contextual card and the purchase actions (including on mobile).
  manage=page.get_by_role('button',name='Xem danh sách',exact=True)
  expect(manage).to_have_attribute('aria-expanded','false');manage.click()
  expect(page.get_by_role('button',name='Đóng quản lý',exact=True)).to_have_attribute('aria-expanded','true')
  expect(page).to_have_url(URL+'/#/saved')
  before=page.request.get(URL+'/api/v1/engagement/lists').json()
  for i,s,n,v in items:
   card=page.locator('article').filter(has=page.get_by_role('heading',name=n,exact=True));expect(card).to_have_count(1)
   expect(card.get_by_text('Biến thể: Red',exact=True)).to_be_visible()
   expect(card.get_by_text('Quy cách: '+label+' · 1 bộ gồm '+str(count)+' chiếc',exact=True)).to_be_visible()
   assert card.inner_text().count(label)==1,card.inner_text()
   assert 'Bộ 4 QA' not in card.inner_text()
   add=card.get_by_role('button',name='Thêm vào giỏ hàng',exact=True);expect(add).to_be_enabled();add.click()
   expect(page.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
  lines=page.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart")
  assert len(lines)==2
  for i,s,n,v in items:
   l=next(l for l in lines if l['id']==i);assert l['variantId']==v and l['quantity']==1 and l['price']==120000 and l['pack']==label
   assert l['packDetails']=={'reference_id':packid,'name':label,'selling_unit':'bộ','base_unit':'chiếc','quantity':count},l
  after=page.request.get(URL+'/api/v1/engagement/lists').json()
  assert before==after,'Saved list membership must remain unchanged after viewing and adding'
  assert not errors,errors
  print('PASS saved current fixed + dimension Pack',width,'label exactly once; composition current; stable selections and qty1 cart; membership unchanged',flush=True)
  page.close()
 b.close();staff.dispose()
