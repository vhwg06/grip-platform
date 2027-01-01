"""Named-list deletion presentation, focus and exact mutation on ordinary local fake saved data."""
import os,json,pathlib,hashlib
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
results=[]
def req(ctx,m,path,data=None,want=200):
 r=ctx.fetch(A+path,method=m,**({'data':data} if data is not None else {}));assert r.status==want,(m,path,r.status,want);return r.json() if want!=204 else None
def lists(ctx):return req(ctx,'GET','/engagement/lists')
def refs(row):return {(v['product_id'],v['variant_id']) for v in row['selections']}
def local_rect(loc,parent=None):
 b=loc.bounding_box();assert b
 if parent:
  p=parent.bounding_box();b['x']-=p['x'];b['y']-=p['y']
 return {k:round(v,2) for k,v in b.items()}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':900});p=c.new_page();p.set_default_timeout(15000);errors=[];deletes=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:deletes.append(r.url.split('/api/v1',1)[1]) if r.method=='DELETE' and '/engagement/lists/' in r.url else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 api=c.request
 for pid,variant in [('moc','dark'),('noma','natural')]:req(api,'PUT','/engagement/lists/default/items/'+pid+'?variant_id='+variant,want=204)
 targets={}
 for name,pid,variant in [('Góc đọc','moc','dark'),('Góc làm việc','moc','dark'),('Giữ lại','noma','natural')]:
  ident=req(api,'POST','/engagement/lists',{'name':name},201)['id'];targets[name]=ident
  req(api,'PUT','/engagement/lists/'+ident+'/items/'+pid+'?variant_id='+variant,want=204)
 before={r['id']:refs(r) for r in lists(api)}
 assert before['default']=={('moc','dark'),('noma','natural')}
 p.goto(W+'/#/saved?list=default&manage=1');expect(p.get_by_role('button',name='Đóng quản lý',exact=True)).to_be_visible()
 expect(p.get_by_role('button',name='Xóa danh sách',exact=True)).to_have_count(0)
 p.locator('.hub-cards article').filter(has=p.get_by_role('heading',name='Ghế băng Mộc',exact=True)).get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click()
 expect(p.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
 def cart_snapshot():
  p.set_viewport_size({'width':1440,'height':900})
  # Both snapshots must observe the same fully bound authoritative quote, not
  # the temporary 'Đang xác nhận…' text while the live cart is pricing.
  with p.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/promotions/quote' and r.request.method=='POST') as pricing:
   p.goto(W+'/#/cart')
  response=pricing.value;assert response.ok,response.status
  assert response.request.post_data_json=={'items':[{'product_id':'moc','variant_id':'dark','quantity':1}],'coupon_code':None}
  quote=response.json();assert len(quote['lines'])==1
  line=quote['lines'][0]
  assert (line['product_id'],line['variant_id'],line['quantity'],line['base_unit_vnd'],line['effective_unit_vnd'],line['coupon_vnd'])==('moc','dark',1,3190000,3190000,0)
  assert (quote['regular_merchandise_vnd'],quote['automatic_discount_vnd'],quote['coupon_discount_vnd'],quote['total_vnd'])==(3190000,0,0,3190000)
  expect(p.get_by_role('button',name='Xóa Ghế băng Mộc',exact=True)).to_be_visible()
  # Require the expected rendered amount in every originally compared price
  # location rather than dropping, masking or normalizing dynamic content.
  amount='3.190.000 ₫'
  expect(p.locator('.cartline .line-total strong')).to_have_text(amount)
  expect(p.locator('.summary .summary-items strong')).to_have_text(amount)
  expect(p.locator('.summary .rows > div').filter(has=p.get_by_text('Tạm tính',exact=True)).locator('dd')).to_have_text(amount)
  expect(p.locator('.summary .rows .total dd')).to_have_text(amount)
  return p.locator('body').inner_text()
 cart_before=cart_snapshot()
 for width,height,name,source in [(1440,900,'Góc đọc','1004:10506'),(390,844,'Góc làm việc','1004:10526')]:
  ident=targets[name];p.set_viewport_size({'width':width,'height':height});p.goto(W+'/#/saved?list='+ident+'&manage=1')
  trigger=p.locator('.list-management').get_by_role('button',name='Xóa danh sách',exact=True);expect(trigger).to_be_visible();expect(trigger).to_be_enabled()
  trigger.focus();p.keyboard.press('Enter')
  dialog=p.get_by_role('dialog',name='Xóa danh sách “'+name+'”?',exact=True);expect(dialog).to_be_visible()
  expect(dialog.get_by_text('Sản phẩm không bị xóa khỏi Catalog.',exact=True)).to_be_visible()
  cancel=dialog.get_by_role('button',name='Hủy',exact=True);confirm=dialog.get_by_role('button',name='Xóa danh sách',exact=True)
  expect(cancel).to_be_focused();assert dialog.get_by_role('button').all_text_contents()==['Hủy','Xóa danh sách']
  r=local_rect(dialog);assert r['width']==(640 if width==1440 else 350) and r['height']==(240 if width==1440 else 218),r
  assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
  p.screenshot(path=f'{width}-delete-dialog.png',full_page=True)
  before_delete_count=len(deletes)
  results.append({'phase':'confirmation geometry','width':width,'reference':source,'panel':r,'heading':local_rect(dialog.get_by_role('heading'),dialog),'eyebrow':local_rect(dialog.locator('.delete-eyebrow'),dialog),'description':local_rect(dialog.locator('#delete-list-description'),dialog),'cancel':local_rect(cancel,dialog),'confirm':local_rect(confirm,dialog),'initial_focus':'Hủy'})
  # Escape and explicit cancel are non-mutating and return focus to opener.
  p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
  assert len(deletes)==before_delete_count and {r['id']:refs(r) for r in lists(api)}==before
  trigger.click();expect(cancel).to_be_focused();cancel.click();expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
  assert len(deletes)==before_delete_count and {r['id']:refs(r) for r in lists(api)}==before
  trigger.click();expect(cancel).to_be_focused();p.keyboard.press('Tab');expect(confirm).to_be_focused()
  p.keyboard.press('Enter');p.wait_for_url('**/#/saved')
  assert deletes[before_delete_count:]==['/engagement/lists/'+ident]
  del before[ident]
  fresh={r['id']:refs(r) for r in lists(api)};assert fresh==before
  results.append({'phase':'safe cancel/confirm','width':width,'escape_zero_delete':True,'cancel_zero_delete':True,'focus_restored':True,'tab_confirm_exact_one_delete':True,'default_and_other_memberships_unchanged':True})
 assert cart_snapshot()==cart_before
 assert req(api,'GET','/products/moc')['name']=='Ghế băng Mộc'
 assert req(api,'GET','/products/noma')['name']=='Ghế băng Noma'
 assert not errors,errors
 results.append({'phase':'invariants','cart_visible_snapshot_unchanged':True,'catalog_products_available':True,'default_saved_count':2,'retained_named_selection_count':1,'total_delete_count':len(deletes)})
 c.close();b.close()
print(json.dumps(results,ensure_ascii=False,indent=2));pathlib.Path('named-delete-r26-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
