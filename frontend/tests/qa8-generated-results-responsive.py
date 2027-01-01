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
  page.get_by_role('button',name='Xem trước tổ hợp',exact=True).click()
  expect(page.get_by_role('heading',name='2 tổ hợp',exact=True)).to_be_visible()
  boxes=page.locator('.combo-list input[type=checkbox]');expect(boxes).to_have_count(2)
  for i in range(2):boxes.nth(i).check()
  page.get_by_role('button',name='Tạo 2 phiên bản đã chọn',exact=True).click()
  summary=page.get_by_text('Kết quả từng phiên bản (2)',exact=True);expect(summary).to_be_visible()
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
   assert not errors,errors
  page.close()
 b.close();staff.dispose()
