"""Developer regression on isolated real GRIP: canonical landing aliases and exact Save context."""
import os,json,pathlib
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
WEB=os.environ['QA_WEB_URL'];API=os.environ['QA_API_URL']
assert urlsplit(WEB).hostname==urlsplit(API).hostname=='127.0.0.1'
rows=[]
with sync_playwright() as pw:
 staff=pw.request.new_context(base_url=API)
 def req(method,path,data=None):
  r=staff.fetch(API+path,method=method,**({'data':data} if data is not None else {}))
  assert r.ok,(method,path,r.status)
  return r.json() if r.status!=204 else None
 req('POST','/admin/session',{'email':os.environ['QA_STAFF_EMAIL'],'password':os.environ['QA_STAFF_PASSWORD']})
 # Fresh fake products only. Real catalog results, price filter and second page.
 for i in range(1,15):
  pid=f'qa18-root-{i}';name=f'QA18 Root {i:02d}';price=10000*i
  req('POST','/admin/products',dict(id=pid,slug=pid,name=name,category='Ghế băng',description='Synthetic root-return fixture',price_vnd=price,stock=5,status='draft',image='/assets/storefront/21a9cbcb40e42432.webp',default_variant_id='natural',variants=[dict(id='natural',sku=pid+'-natural',label='Gỗ tự nhiên',finish='Gỗ tự nhiên',size='',pack='',stock=5,price_vnd=price)]))
  model=next(m for m in req('GET','/admin/products') if m['id']==pid)
  req('PUT','/admin/products/'+pid,{**model,'status':'published','preserve_variants':False})
 staff.dispose()
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1440):
  for label,entry,expected in [('bare','/','/catalog'),('root-hash','/#/','/catalog'),('canonical','/#/catalog','/catalog'),('search','/#/search?q=QA18%20Root','/search?q=QA18%20Root'),('pdp','/#/products/moc','/products/moc')]:
   c=b.new_context(viewport={'width':w,'height':980});p=c.new_page();p.set_default_timeout(15000);errors=[];writes=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.on('request',lambda r:writes.append(r.url.split('/api/v1',1)[1]) if r.method=='PUT' and '/engagement/lists/default/items/' in r.url else None)
   p.goto(WEB+entry)
   if label=='pdp':
    p.get_by_role('radio',name='Gỗ tối',exact=True).check();p.locator('#purchase-quantity').fill('2')
    scope=p.locator('.contextual-save.pdp');pid='moc';variant='dark'
   else:
    p.locator('.catalog-card').first.wait_for()
    if label!='search':
     if w==390:
      p.get_by_role('button',name='Lọc sản phẩm',exact=True).click()
      filterset=p.get_by_role('dialog',name='Lọc sản phẩm')
     else:filterset=p.get_by_role('complementary',name='Bộ lọc máy tính')
     filterset.locator('summary').filter(has_text='Giá').click()
     filterset.get_by_label('Đến 2.500.000₫').check()
     if w==390:filterset.get_by_role('button',name='Xem 15 sản phẩm').click()
    p.locator('.sort select').select_option('price-asc')
    expect(p.locator('.catalog-card').first.get_by_role('heading')).to_have_text('QA18 Root 01')
    p.get_by_role('button',name='Xem thêm',exact=True).click()
    target='QA18 Root 14' if w==390 else 'QA18 Root 13'
    pid='qa18-root-'+('14' if w==390 else '13');variant='natural'
    card=p.locator('.catalog-card').filter(has=p.get_by_role('heading',name=target,exact=True));scope=card.locator('.contextual-save.listing');scope.wait_for()
    expect(p.locator('.catalog-card')).to_have_count(14 if label=='search' else 15)
   scope.get_by_role('button',name='Lưu sản phẩm',exact=True).click()
   auth=scope.get_by_role('dialog',name='Đăng nhập để lưu')
   expect(auth).to_be_visible()
   auth.get_by_role('button',name='Đăng nhập để lưu').click();p.wait_for_url('**/#/account/sign-in?returnTo=*')
   login_return=parse_qs(urlsplit(p.url).fragment.split('?',1)[1])['returnTo'][0]
   assert login_return==expected,(label,entry,login_return,expected)
   p.get_by_label('Email',exact=True).fill(os.environ['QA_CUSTOMER_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
   p.wait_for_url('**/#'+expected)
   panel=scope.get_by_role('dialog',name='Quay lại sản phẩm');expect(panel).to_be_visible();expect(scope.locator('.trigger')).to_have_attribute('aria-pressed','true')
   rect=panel.bounding_box();assert rect and rect['x']>=0 and rect['x']+rect['width']<=w and rect['y']>=0 and rect['y']+rect['height']<=980,rect
   extra={}
   if w==390 and label=='bare':
    p.get_by_role('button',name='Lọc sản phẩm',exact=True).click()
    modal=p.get_by_role('dialog',name='Lọc sản phẩm');expect(modal).to_be_visible()
    assert modal.evaluate('(d)=>d.contains(document.activeElement)')
    modal.get_by_role('button',name='Đóng bộ lọc').click();expect(modal).not_to_be_visible()
    # Native dialog restores focus to the toolbar and scrolls the anchor well offscreen.
    # The still-open contextual popover must stay inside viewport, and its button clickable.
    after=panel.bounding_box()
    assert after and after['x']>=0 and after['x']+after['width']<=w and after['y']>=0 and after['y']+after['height']<=980,after
    extra['after_mobile_filter_close']=after
   if label=='root-hash':
    panel.get_by_role('button',name='Đã lưu',exact=True).focus()
    p.keyboard.press('Escape');extra['keyboard_dismiss']='Escape'
   else:panel.get_by_role('button',name='Đã lưu',exact=True).click();extra['keyboard_dismiss']='button'
   expect(panel).to_have_count(0)
   expect(scope.locator('.trigger')).to_be_focused()
   extra['focus_restored']=True
   if label=='pdp':
    expect(p.get_by_role('radio',name='Gỗ tối',exact=True)).to_be_checked();expect(p.locator('#purchase-quantity')).to_have_value('2')
   else:
    expect(p.locator('.sort select')).to_have_value('price-asc');expect(p.locator('.catalog-card')).to_have_count(14 if label=='search' else 15)
    if label=='search':expect(p.get_by_label('Từ khóa')).to_have_value('QA18 Root')
    else:
     if w==390:
      p.get_by_role('button',name='Lọc sản phẩm',exact=True).click()
      filterset=p.get_by_role('dialog',name='Lọc sản phẩm')
     else:filterset=p.get_by_role('complementary',name='Bộ lọc máy tính')
     if filterset.locator('summary').filter(has_text='Giá').get_attribute('aria-expanded')=='false':filterset.locator('summary').filter(has_text='Giá').click()
     if not filterset.get_by_label('Đến 2.500.000₫').is_visible():filterset.locator('summary').filter(has_text='Giá').click()
     expect(filterset.get_by_label('Đến 2.500.000₫')).to_be_checked()
     if w==390:filterset.get_by_role('button',name='Đóng bộ lọc').click()
   exact=f'/engagement/lists/default/items/{pid}?variant_id={variant}'
   assert writes==[exact],(label,w,writes,exact)
   lists=p.request.get(API+'/engagement/lists').json()
   selections=next(x['selections'] for x in lists if x['id']=='default')
   assert sum(s['product_id']==pid and s['variant_id']==variant for s in selections)==1
   # Visiting the same route again must not replay Save.
   p.reload()
   expect(p.get_by_role('dialog',name='Quay lại sản phẩm')).to_have_count(0)
   assert writes==[exact] and not errors,(writes,errors)
   rows.append(dict(width=w,entry=entry,after_auth=expected,exact_put=exact,exact_membership=1,return_panel=True,context='dark qty2' if label=='pdp' else 'price-asc page2; query' if label=='search' else 'price-asc page2; maximum price filter',**extra))
   print('PASS',json.dumps(rows[-1],ensure_ascii=False),flush=True);c.close()
 b.close()
pathlib.Path('r18-root-return-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
