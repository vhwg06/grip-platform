"""ENG-SHR-003/004/005 actual shared-list recipient shopping and independent Save.

Only a disposable loopback GRIP test stack and the two CI synthetic accounts.
The opaque shared link stays in process memory; do not print it or send it.
"""
import os
from urllib.parse import urlsplit,parse_qs
from uuid import UUID
from copy import deepcopy
from playwright.sync_api import sync_playwright,expect,Error

W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL']
w,a=urlsplit(W),urlsplit(A)
assert w.scheme==a.scheme=='http' and w.hostname==a.hostname=='127.0.0.1'
assert w.port is not None and w.port==a.port and w.netloc==a.netloc
assert all(x is None for x in (w.username,w.password,a.username,a.password))
assert not any((w.query,a.query,w.fragment,a.fragment))
assert W in (f'http://127.0.0.1:{w.port}',f'http://127.0.0.1:{w.port}/')
W=W.rstrip('/')
assert A==W+'/api/v1'
EP='/engagement/lists';PID='moc';VID='dark'
PAIR={'product_id':PID,'variant_id':VID}
NAME='Synthetic recipient shopping list'
SAVE_PATH='/api/v1/engagement/lists/default/items/moc'
EXPECTED_SAVE=('PUT',SAVE_PATH,{'variant_id':[VID]})
share_token=None

def record_engagement(page):
 mutations=[]
 def record(r):
  u=urlsplit(r.url)
  if r.method in ('PUT','POST','PATCH','DELETE') and (u.path=='/api/v1/engagement' or u.path.startswith('/api/v1/engagement/')):
   # Keep only known exact own-Save request details; any other mutation is
   # still recorded and fails, without retaining a share token or query.
   if u.path==SAVE_PATH and parse_qs(u.query,keep_blank_values=True)=={'variant_id':[VID]}:
    mutations.append((r.method,SAVE_PATH,{'variant_id':[VID]}))
   else:
    mutations.append((r.method,'/api/v1/engagement/<redacted>'))
 page.on('request',record)
 return mutations

def credentials(role):
 return {'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']}

def req(ctx,method,path,data=None,want=200):
 opts={'method':method}
 if data is not None:opts['data']=data
 try:r=ctx.fetch(A+path,**opts)
 except Error:raise AssertionError('loopback API request failed') from None
 # Do not include a shared reference or account data in diagnostic output.
 assert r.status==want,('unexpected API status',method,r.status,want)
 return None if r.status==204 else r.json()

def cart(p):
 return p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")

def go_shared(p,route):
 try:p.goto(route)
 except Error:raise AssertionError('shared route navigation failed') from None

def login(p,role):
 p.get_by_label('Email',exact=True).fill(credentials(role)['email'])
 p.get_by_label('Mật khẩu',exact=True).fill(credentials(role)['password'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click()

def shared_card(p,authenticated=False):
 expect(p.get_by_role('heading',name='Danh sách được chia sẻ',level=1,exact=True)).to_be_visible()
 expect(p.locator('.list-head h2')).to_contain_text(NAME)
 result=p.locator('.hub-cards article')
 expect(result).to_have_count(1)
 expect(result.get_by_role('heading',name='Ghế băng Mộc',exact=True)).to_be_visible()
 expect(result.get_by_text('Biến thể: Gỗ tối',exact=True)).to_be_visible()
 expect(result.get_by_role('button',name='Thêm vào giỏ hàng',exact=True)).to_be_enabled()
 for label in ('Đổi tên','Xóa danh sách','Xóa khỏi danh sách','Chia sẻ','Bật chia sẻ chỉ đọc','Thu hồi liên kết','+ Tạo danh sách'):
  expect(p.get_by_role('button',name=label,exact=True)).to_have_count(0)
 expect(p.get_by_label('Thêm vào danh sách khác',exact=True)).to_have_count(0)
 expect(p.get_by_role('navigation',name='Danh sách',exact=True)).to_have_count(0)
 expect(p.get_by_role('button',name='Lưu vào danh sách của tôi',exact=True)).to_have_count(1 if authenticated else 0)
 assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
 return result

def add_current(p,card,variant):
 assert cart(p)==[]
 resolve='/api/v1/catalog/products/moc/resolve'
 with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==resolve) as resolved:
  with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/api/v1/cart/eligibility') as eligible:
   card.get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click()
 r=resolved.value;e=eligible.value
 assert r.ok and e.ok
 actual=r.json()['variant'];assert actual['id']==VID and actual['sku']==variant['sku']
 assert actual['price_vnd']==variant['price_vnd'] and actual.get('pack_details')==variant.get('pack_details')
 assert e.request.post_data_json=={'product_id':PID,'variant_id':VID,'requested_qty':1}
 assert e.json()['eligible'] is True
 expect(p.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
 rows=cart(p);assert len(rows)==1
 line=rows[0];assert (line['id'],line['variantId'],line['quantity'],line['price'])==(PID,VID,1,variant['price_vnd'])
 assert line.get('packDetails')==variant.get('pack_details')
 assert (line.get('pack') or '')==(variant.get('pack') or '')
 return rows

try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
  owner=b.new_context(viewport={'width':1440,'height':980},device_scale_factor=1);op=owner.new_page()
  op.goto(W+'/#/saved');login(op,'CUSTOMER')
  expect(op.get_by_role('heading',name='Đã lưu',level=1,exact=True)).to_be_visible()
  owner_id=req(owner.request,'GET','/me')['id']
  # The source list is a real authenticated fixture, private before opt-in.
  created=req(owner.request,'POST',EP,{'name':NAME},201)
  assert created['name']==NAME and not created['is_default'] and created['share_ref'] is None
  lid=created['id'];assert lid and lid!='default'
  req(owner.request,'PUT',EP+'/'+lid+'/items/moc?variant_id=dark',want=204)
  token=req(owner.request,'PUT',EP+'/'+lid+'/share',{'enabled':True})['share_ref']
  assert isinstance(token,str) and token
  try:assert str(UUID(token))==token
  except ValueError:raise AssertionError('shared reference was not a canonical UUID') from None
  share_token=token
  shared_path='/engagement/shared/'+token
  route=W+'/#/saved?share='+token
  source_before=req(owner.request,'GET',EP)
  source=next(x for x in source_before if x['id']==lid)
  assert source['name']==NAME and source['selections']==[PAIR] and source['share_ref']==token
  owner_cart_before=cart(op)
  public=pw.request.new_context()
  projection=req(public,'GET',shared_path)
  assert projection=={'name':NAME,'selections':[PAIR]}
  req(public,'GET',EP,want=401)
  detail=req(public,'GET','/catalog/products/moc')
  variant=next(x for x in detail['variants'] if x['id']==VID)
  assert variant['sku']=='MOC-DARK' and variant['price_vnd']>0
  for width in (390,1440):
   viewport={'width':width,'height':1120 if width==390 else 980}
   # Anonymous recipient may shop, never manage or save to an owner list.
   guest=b.new_context(viewport=viewport,device_scale_factor=1);g=guest.new_page()
   guest_mutations=record_engagement(g)
   guest_errors=[];g.on('pageerror',lambda e:guest_errors.append(str(e)))
   go_shared(g,route);gcard=shared_card(g)
   req(guest.request,'GET',EP,want=401)
   guest_cart=add_current(g,gcard,variant)
   assert guest_mutations==[]
   assert req(owner.request,'GET',EP)==source_before and cart(op)==owner_cart_before
   assert req(public,'GET',shared_path)==projection
   # Independent account, independent browser/cart. Real contextual sign-in to
   # the same shared route; do not accidentally copy/modify the source list.
   recipient=b.new_context(viewport=viewport,device_scale_factor=1);p=recipient.new_page()
   errors=[];mutations=record_engagement(p)
   p.on('pageerror',lambda e:errors.append(str(e)))
   go_shared(p,route);shared_card(p)
   p.get_by_role('link',name='Đăng nhập để sao chép danh sách',exact=True).click()
   login(p,'OTHER')
   card=shared_card(p,True)
   assert p.url==route, 'contextual sign-in did not return to the exact shared route'
   assert req(recipient.request,'GET','/me')['id']!=owner_id
   recipient_lists=req(recipient.request,'GET',EP)
   assert all(x['id']!=lid for x in recipient_lists)
   default_before=next(x for x in recipient_lists if x['is_default'])
   assert default_before['selections']==([] if width==390 else [PAIR])
   assert default_before['items']==([] if width==390 else [PID])
   expected_lists=deepcopy(recipient_lists)
   expected_default=next(x for x in expected_lists if x['is_default'])
   expected_default['selections']=[PAIR]
   expected_default['items']=[PID]
   assert mutations==[]
   save=card.get_by_role('button',name='Lưu vào danh sách của tôi',exact=True)
   for _ in range(2):
    expect(save).to_be_enabled()
    with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==SAVE_PATH and parse_qs(urlsplit(r.url).query,keep_blank_values=True)=={'variant_id':[VID]}) as saved:
     save.click()
    assert saved.value.status==204
    expect(p.get_by_text('Đã lưu sản phẩm vào danh sách của bạn.',exact=True)).to_be_visible()
    expect(save).to_be_enabled()
    assert req(recipient.request,'GET',EP)==expected_lists
    assert req(owner.request,'GET',EP)==source_before and req(public,'GET',shared_path)==projection
   saved_lists=req(recipient.request,'GET',EP)
   assert saved_lists==expected_lists
   assert mutations==[EXPECTED_SAVE]*2 and guest_mutations==[]
   recipient_cart=add_current(p,card,variant)
   assert req(recipient.request,'GET',EP)==saved_lists
   assert req(owner.request,'GET',EP)==source_before and cart(op)==owner_cart_before
   assert req(public,'GET',shared_path)==projection and cart(g)==guest_cart
   assert mutations==[EXPECTED_SAVE]*2 and guest_mutations==[]
   assert not errors and not guest_errors
   if width==1440:
    # Existing owner-only revoke is real. The individual recipient Save and
    # Cart intent survive revocation, old shared access does not.
    req(owner.request,'PUT',EP+'/'+lid+'/share',{'enabled':False})
    req(public,'GET',shared_path,want=404)
    try:p.reload()
    except Error:raise AssertionError('revoked shared route refresh failed') from None
    expect(p.get_by_role('alert')).to_contain_text('Không tìm thấy danh sách được chia sẻ.')
    assert req(recipient.request,'GET',EP)==expected_lists and cart(p)==recipient_cart
    assert mutations==[EXPECTED_SAVE]*2 and guest_mutations==[]
    after=req(owner.request,'GET',EP)
    original=next(x for x in after if x['id']==lid)
    assert original['selections']==[PAIR] and original['share_ref'] is None
    expected_owner=deepcopy(source_before)
    next(x for x in expected_owner if x['id']==lid)['share_ref']=None
    assert after==expected_owner
    assert cart(op)==owner_cart_before and cart(g)==guest_cart
   print('PASS shared recipient actual read-only, guest/current Cart, independent exact Save idempotency and own Cart',width,flush=True)
   recipient.close();guest.close()
  owner.close();public.dispose();b.close()
except Exception as exc:
 # Expect/Playwright diagnostics can include the route; redact before any
 # exception reaches the runner, preserving the original assertion location.
 message=str(exc)
 for secret in (share_token,*(os.environ.get('QA_'+role+'_'+key) for role in ('CUSTOMER','OTHER') for key in ('EMAIL','PASSWORD'))):
  if secret:message=message.replace(secret,'<redacted>')
 raise AssertionError(message).with_traceback(exc.__traceback__) from None
