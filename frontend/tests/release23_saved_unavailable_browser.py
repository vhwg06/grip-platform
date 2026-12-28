"""Actual owner-only differentiation of unavailable saved selections (isolated localhost)."""
import os,json,pathlib
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL']
assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
results=[]
def credentials(role):return {'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']}
def req(ctx,method,path,data=None,want=200):
 r=ctx.fetch(A+path,method=method,**({'data':data} if data is not None else {}))
 assert r.status==want,(method,path,r.status,want)
 return r.json() if want!=204 else None
def selections(ctx):
 rows=req(ctx,'GET','/engagement/lists')
 return {(v['product_id'],v['variant_id']) for v in next(r for r in rows if r['id']=='default')['selections']}
def login(p,role):
 p.goto(W+'/#/account/sign-in')
 p.locator('input[type=email]:visible').fill(credentials(role)['email']);p.locator('input[type=password]:visible').fill(credentials(role)['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
 p.wait_for_url('**/#/account')
def hub(p):
 target=W+'/#/saved?list=default&manage=1'
 if p.url==target:p.reload()
 else:p.goto(target)
 expect(p.get_by_role('button',name='Đóng quản lý',exact=True)).to_be_visible()
 expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0)
def unavailable(p):
 cards=p.locator('.hub-cards article')
 expect(cards).to_have_count(2);expect(cards.get_by_role('heading',name='Sản phẩm không còn khả dụng',exact=True)).to_have_count(2)
 expect(cards.get_by_role('button',name='Thêm vào giỏ hàng',exact=True)).to_have_count(0);expect(cards.locator('a[href*="/products/"]')).to_have_count(0)
 assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
 return cards
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 staff=pw.request.new_context();req(staff,'POST','/admin/session',credentials('STAFF'),204)
 public=pw.request.new_context();contexts=[]
 expected={('moc','natural'),('noma','natural')}
 # Two independent customers save actual public products through the UI before terminal status.
 for width,role in [(390,'CUSTOMER'),(1440,'OTHER')]:
  c=b.new_context(viewport={'width':width,'height':900});p=c.new_page();p.set_default_timeout(15000);errors=[];deletes=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:deletes.append(r.url.split('/api/v1',1)[1]) if r.method=='DELETE' and '/engagement/lists/default/items/' in r.url else None)
  login(p,role);assert selections(c.request)==set()
  for pid in ('moc','noma'):
   p.goto(W+'/#/products/'+pid);scope=p.locator('.contextual-save.pdp')
   scope.get_by_role('button',name='Lưu sản phẩm',exact=True).click()
   expect(scope.locator('.trigger')).to_have_attribute('aria-pressed','true')
  hub(p);expect(p.locator('.hub-cards article').get_by_role('button',name='Thêm vào giỏ hàng',exact=True)).to_have_count(2)
  assert selections(c.request)==expected
  contexts.append((width,c,p,errors,deletes))
 # Staff uses the ordinary one-way Active→Discontinued transition on disposable fake catalog.
 for pid in ('moc','noma'):
  model=next(m for m in req(staff,'GET','/admin/products') if m['id']==pid)
  req(staff,'PUT','/admin/products/'+pid,{**model,'status':'archived','preserve_variants':True})
  req(public,'GET','/products/'+pid,want=404)
  req(public,'GET','/catalog/products/'+pid,want=404)
 for width,c,p,errors,deletes in contexts:
  hub(p);cards=unavailable(p);assert selections(c.request)==expected
  labels=[]
  for pid in ('moc','noma'):
   r='Sản phẩm '+pid+' · Biến thể natural'
   card=cards.filter(has_text='Tham chiếu đã lưu: '+r)
   expect(card).to_have_count(1);exact='Xóa khỏi danh sách: '+r
   expect(card.get_by_role('button',name=exact,exact=True)).to_be_visible();labels.append(exact)
  assert labels[0]!=labels[1]
  results.append({'width':width,'phase':'terminal saved selection', 'references':['moc / natural','noma / natural'],'distinct_visible':True,'distinct_accessible_remove':True,'membership_count':2,'purchase_cta_count':0,'product_link_count':0})
 # Read-only share view still intentionally generic, with no owner-only references or remove controls.
 width,c,p,errors,deletes=contexts[0]
 p.get_by_role('button',name='Chia sẻ',exact=True).click();p.get_by_role('button',name='Bật chia sẻ chỉ đọc',exact=True).click()
 expect(p.get_by_text('Đã bật chia sẻ.',exact=False)).to_be_visible();p.get_by_role('button',name='Chia sẻ',exact=True).click()
 href=p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href');assert href.startswith('#/saved?share=')
 guest=b.new_context(viewport={'width':390,'height':900});g=guest.new_page();g.goto(W+'/'+href)
 expect(g.locator('.hub-cards article').get_by_role('heading',name='Sản phẩm không còn khả dụng',exact=True)).to_have_count(2)
 expect(g.locator('.saved-reference')).to_have_count(0);expect(g.get_by_role('button',name='Xóa khỏi danh sách',exact=False)).to_have_count(0)
 expect(g.locator('.hub-cards article a[href*="/products/"]')).to_have_count(0);expect(g.get_by_role('button',name='Thêm vào giỏ hàng',exact=True)).to_have_count(0)
 guest.close();p.get_by_role('button',name='Thu hồi liên kết',exact=True).click();expect(p.get_by_text('Đã thu hồi liên kết.',exact=True)).to_be_visible()
 results.append({'phase':'synthetic local read-only share','owner_refs_visible':False,'remove_controls':0,'purchase_controls':0})
 # Remove one exact selection at each viewport and re-read persisted owner membership.
 for i,(width,c,p,errors,deletes) in enumerate(contexts):
  target='moc' if width==390 else 'noma';remain='noma' if width==390 else 'moc'
  hub(p)
  p.get_by_role('button',name='Xóa khỏi danh sách: Sản phẩm '+target+' · Biến thể natural',exact=True).click()
  expect(p.get_by_text('Đã xóa lựa chọn khỏi danh sách.',exact=True)).to_be_visible()
  expect(p.locator('.hub-cards article')).to_have_count(1)
  expect(p.get_by_text('Tham chiếu đã lưu: Sản phẩm '+remain+' · Biến thể natural',exact=True)).to_be_visible()
  assert selections(c.request)=={(remain,'natural')}
  assert deletes==['/engagement/lists/default/items/'+target+'?variant_id=natural'],deletes
  if i==0:assert selections(contexts[1][1].request)==expected
  assert not errors,errors
  results.append({'width':width,'phase':'exact remove','removed':target+' / natural','remaining':remain+' / natural','delete_count':1,'other_owner_unchanged':True if i==0 else None})
 for _,c,_,_,_ in contexts:c.close()
 b.close();staff.dispose();public.dispose()
print(json.dumps(results,ensure_ascii=False,indent=2))
pathlib.Path('r23-saved-unavailable-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
