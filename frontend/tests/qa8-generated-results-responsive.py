"""320px supplemental typed workspace: genuine generated SKU paragraphs must wrap.
Canonical viewport controls, keyboard summary disclosure, persisted variant count,
and bulk selection are verified against real isolated API, no SQL shortcuts.
"""
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
URL=os.environ['GRIP_TEST_WEB'];assert urlsplit(URL).hostname in ('127.0.0.1','localhost')
assert urlsplit(os.environ['DATABASE_URL']).path=='/grip_test'
BASELINE=os.environ.get('GRIP_GEOMETRY_BASELINE')=='1'
def req(ctx,method,path,data=None):
 r=ctx.fetch('/api/v1'+path,method=method,data=data)
 assert r.ok,(method,path,r.status,r.text()[:500])
 return r.json() if r.status!=204 else None
with sync_playwright() as p:
 staff=p.request.new_context(base_url=URL)
 assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
 df=req(staff,'POST','/admin/references',{'kind':'definition','code':'qa8-wrap-color','name':'Màu QA','value_kind':'text'})
 b=p.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],headless=True,args=['--no-sandbox'])
 for width in (320,390,768,1440):
  pid='qa8-generated-wrap-'+str(width);root='/admin/products/'+pid
  req(staff,'POST','/admin/products',{'id':pid,'slug':pid,'name':'QA tạo phiên bản','category':'Ghế băng','description':'Synthetic generation results wrap','price_vnd':0,'stock':0,'status':'draft','variants':[]})
  req(staff,'PUT',root+'/dimensions',{'revision':0,'dimensions':[{'definition_id':df['id'],'role':'finish','values':['Red','Blue']}]})
  page=b.new_page(viewport={'width':width,'height':900});page.set_default_timeout(15000)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  assert page.request.post(URL+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
  page.goto(URL+'/#'+root)
  opener=page.get_by_role('button',name='Xem trước tổ hợp',exact=True)
  before=req(staff,'GET',root+'/typed-variants')
  before_schema=req(staff,'GET',root+'/dimensions')
  before_parent=next(p for p in req(staff,'GET','/admin/products') if p['id']==pid)
  writes=[];mutations=[]
  def track_write(r):
   if r.method not in ('GET','HEAD','OPTIONS') and '/api/v1'+root in r.url and not r.url.endswith(root+'/combinations/preview'):
    mutations.append((r.method,r.url.split('/api/v1')[-1]))
   if r.method=='POST' and r.url.endswith(root+'/combinations/generate'):writes.append(r.post_data_json)
  page.on('request',track_write)
  opener.click()
  generation=page.get_by_role('dialog',name='Tạo từ lựa chọn',exact=True)
  expect(generation).to_be_visible()
  expect(generation.get_by_role('heading',name='Tạo từ lựa chọn',exact=True)).to_be_focused()
  expect(generation.get_by_role('heading',name='2 tổ hợp',exact=True)).to_be_visible()
  boxes=generation.locator('.combo-list input[type=checkbox]');expect(boxes).to_have_count(2)
  boxes.first.focus();page.keyboard.press('Space');expect(boxes.first).to_be_checked()
  # A native checkbox inside the parent product form must not implicitly
  # submit that outer form on Enter. Only the explicit Create button writes.
  page.keyboard.press('Enter')
  expect(generation).to_be_visible()
  expect(generation.get_by_text('1 phiên bản sẽ được tạo',exact=True)).to_be_visible()
  page.keyboard.press('Escape');expect(generation).not_to_be_visible();expect(opener).to_be_focused()
  assert not writes and not mutations and req(staff,'GET',root+'/typed-variants')==before and req(staff,'GET',root+'/dimensions')==before_schema
  assert next(p for p in req(staff,'GET','/admin/products') if p['id']==pid)==before_parent
  opener.click();expect(generation).to_be_visible()
  for i in range(2):
   expect(boxes.nth(i)).not_to_be_checked()
   boxes.nth(i).check()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(root+'/combinations/generate')) as made:
   generation.get_by_role('button',name='Tạo 2 phiên bản đã chọn',exact=True).click()
  assert made.value.status==200
  expected=req(staff,'POST',root+'/combinations/preview')['rows']
  assert mutations==[('POST',root+'/combinations/generate')]
  assert len(writes)==1 and writes[0]['revision']==before_schema['revision'] and writes[0]['selected']==[r['selection'] for r in expected]
  summary=page.get_by_text('Kết quả từng phiên bản (2)',exact=True);expect(summary).to_be_visible()
  expect(generation).not_to_be_visible();expect(summary).to_be_focused()
  results=page.locator('#product-variants details').filter(has=summary)
  expect(results.locator('p')).to_have_count(2)
  persisted=req(staff,'GET',root+'/typed-variants')['variants'];assert len(persisted)==2 and all(x['sku'].startswith('gr-') and len(x['sku'])==35 for x in persisted),persisted
  for v in persisted:expect(results.get_by_text(v['sku'],exact=False)).to_be_visible()
  for phase in ('before','after'):
   if phase=='after':
    page.get_by_label('Chọn phiên bản',exact=True).first.check()
    opener=page.get_by_role('button',name='Chỉnh sửa nhiều phiên bản',exact=True)
    expect(opener).to_be_visible();opener.click()
    dialog=page.get_by_role('dialog',name='Chỉnh sửa nhiều phiên bản',exact=True)
    expect(dialog).to_be_visible()
    if width<=600:dialog.get_by_role('button',name='Đổi giá',exact=True).click()
    expect(dialog.get_by_role('button',name='Lưu thay đổi · Áp dụng cho 1 phiên bản',exact=True)).to_be_visible()
    page.keyboard.press('Escape');expect(dialog).not_to_be_visible();expect(opener).to_be_focused()
   geometry=results.evaluate("""(el)=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth,rows:[...el.querySelectorAll('p')].map(p=>{const box=p.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(p);const rects=[...range.getClientRects()].filter(r=>r.width>0);return {text:p.innerText,box:[box.left,box.right],ranges:rects.map(r=>[r.left,r.right]),wrap:getComputedStyle(p).overflowWrap};})})""")
   print(width,phase,geometry,flush=True)
   if not BASELINE:
    assert geometry['scroll']<=width,geometry
    for row in geometry['rows']:
     assert all(left>=row['box'][0]-1 and right<=row['box'][1]+1 and right<=width for left,right in row['ranges']),row
     assert 'Đã tạo gr-' in row['text'] and any(v['sku'] in row['text'] for v in persisted),row
  if not BASELINE:
   # Verify native summary retains accessible keyboard disclosure, exact texts.
   summary.focus();expect(summary).to_be_focused();page.keyboard.press('Space')
   assert not results.evaluate('(e)=>e.open')
   page.keyboard.press('Enter');assert results.evaluate('(e)=>e.open')
   for v in persisted:expect(results.get_by_text(v['sku'],exact=False)).to_be_visible()
   assert req(staff,'GET',root+'/typed-variants')['variants']==persisted
   if width==390:
    # A genuine separate authorized schema mutation after selection must
    # cause one stale CAS rejection, not re-create or retry selected rows.
    def extend(values):
     current=req(staff,'GET',root+'/dimensions')
     return req(staff,'PUT',root+'/dimensions',{'revision':current['revision'],'dimensions':[{'definition_id':df['id'],'role':'finish','values':values}]})
    extend(['Red','Blue','Green'])
    page.reload()
    preview_opener=page.get_by_role('button',name='Xem trước tổ hợp',exact=True)
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(root+'/combinations/preview')) as opened:
     preview_opener.click()
    old=opened.value.json();assert opened.value.status==200 and old['total']==3
    expect(generation).to_be_visible()
    expect(boxes).to_have_count(3)
    assert boxes.evaluate_all('xs=>xs.map(x=>x.disabled)')==[True,True,False]
    generation.get_by_role('checkbox',name='Green · Mới',exact=True).check()
    selected=next(r['selection'] for r in old['rows'] if r['status']=='new')
    fresh=extend(['Red','Blue','Green','Yellow'])
    unchanged=req(staff,'GET',root+'/typed-variants')
    parent_after_external=next(p for p in req(staff,'GET','/admin/products') if p['id']==pid)
    assert fresh['revision']>old['revision'] and unchanged['variants']==persisted
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(root+'/combinations/generate')) as rejected:
     generation.get_by_role('button',name='Tạo 1 phiên bản đã chọn',exact=True).click()
    assert rejected.value.status==409 and rejected.value.json()['error']=='STALE_PRODUCT_MODEL'
    expect(generation).not_to_be_visible()
    stale=page.get_by_role('alert').filter(has_text='STALE_PRODUCT_MODEL')
    expect(stale).to_be_visible();expect(stale).to_be_focused()
    assert req(staff,'GET',root+'/typed-variants')==unchanged
    assert next(p for p in req(staff,'GET','/admin/products') if p['id']==pid)==parent_after_external
    assert len(writes)==2 and writes[1]=={'revision':old['revision'],'selected':[selected]}
    assert mutations==[('POST',root+'/combinations/generate')]*2
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(root+'/combinations/preview')) as readback:
     preview_opener.click()
    actual=readback.value.json()
    assert readback.value.status==200 and actual['revision']==fresh['revision'] and actual['total']==4
    assert [r['selection'][df['id']] for r in actual['rows'] if r['status']=='new']==['Green','Yellow']
    expect(generation).to_be_visible();expect(boxes).to_have_count(4)
    for name in ('Red','Blue'):expect(generation.get_by_role('checkbox',name=name+' · Đã có',exact=True)).to_be_disabled()
    for name in ('Green','Yellow'):
     option=generation.get_by_role('checkbox',name=name+' · Mới',exact=True)
     expect(option).to_be_enabled();expect(option).not_to_be_checked()
    page.keyboard.press('Escape');expect(generation).not_to_be_visible();expect(preview_opener).to_be_focused()
    assert mutations==[('POST',root+'/combinations/generate')]*2 and req(staff,'GET',root+'/typed-variants')==unchanged
    print('PASS actual stale generation 409, no retry or parent writes, authoritative two existing and two fresh candidates',flush=True)
   assert not errors,errors
  page.close()
 b.close();staff.dispose()
