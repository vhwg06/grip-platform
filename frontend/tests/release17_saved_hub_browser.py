import os, json, pathlib, argparse
from playwright.sync_api import sync_playwright,expect
base=os.environ['QA_WEB_URL']; assert base.startswith('http://127.0.0.1:')
parser=argparse.ArgumentParser()
parser.add_argument('--width',type=int,choices=(390,1440),default=1440)
width=parser.parse_args().width
viewport={'width':width,'height':1120 if width==390 else 980}
result={'journey_width':width}
writes=[]
errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 p=b.new_page(viewport=viewport);p.set_default_timeout(15000)
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.on('request',lambda request:writes.append(request.url.split('/api/v1',1)[1]) if request.method=='PUT' and '/engagement/lists/default/items/' in request.url else None)
 p.goto(base+'/#/products/moc')
 p.get_by_role('button',name='Lưu sản phẩm',exact=True).click()
 prompt=p.get_by_role('dialog',name='Đăng nhập để lưu')
 expect(prompt).to_be_visible(timeout=15000)
 assert p.url.endswith('#/products/moc'),p.url
 prompt.get_by_role('button',name='Đăng nhập để lưu').click()
 p.wait_for_url('**/#/account/sign-in?returnTo=*')
 p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click()
 p.wait_for_url('**/#/products/moc')
 returned=p.get_by_role('dialog',name='Quay lại sản phẩm')
 expect(returned).to_be_visible()
 expect(returned.get_by_role('button',name='Đã lưu',exact=True)).to_be_visible()
 assert writes==['/engagement/lists/default/items/moc?variant_id=natural'],writes
 result['exact_auth_return']={'route':'/products/moc','writes':writes.copy()}
 p.goto(base+'/#/products/noma');p.get_by_role('button',name='Lưu sản phẩm',exact=True).click();p.get_by_role('button',name='Đã lưu',exact=True).wait_for()
 p.goto(base+'/#/account/saved')
 created_ids=set()
 expected_default=[{'product_id':'moc','variant_id':'natural'},{'product_id':'noma','variant_id':'natural'}]
 for name in ['Phòng khách','Bàn làm việc']:
  p.get_by_role('button',name='+ Tạo danh sách',exact=True).click()
  dialog=p.get_by_role('dialog',name='Tạo danh sách mới',exact=True);dialog.get_by_label('Tên danh sách').fill(name)
  # The earlier wildcard also matched #/saved?list=default on the second
  # iteration. Wait for the real successful create response and its exact
  # unique named-list route before returning to the default hub.
  with p.expect_response(lambda r:r.request.method=='POST' and r.url==base+'/api/v1/engagement/lists') as created:
   dialog.get_by_role('button',name='Tạo danh sách',exact=True).click()
  response=created.value;assert response.status==201
  result_list=response.json();list_id=result_list['id']
  assert result_list['name']==name and not result_list['is_default'] and list_id and list_id!='default' and list_id not in created_ids
  created_ids.add(list_id)
  expect(p).to_have_url(base+'/#/saved?list='+list_id)
  rail=p.get_by_role('navigation',name='Danh sách')
  named=rail.locator('a[href="#/saved?list='+list_id+'"]')
  expect(named).to_have_attribute('aria-current','page');expect(named).to_contain_text(name)
  expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0)
  r=p.request.get(base+'/api/v1/engagement/lists');assert r.ok
  lists=r.json();new=next(x for x in lists if x['id']==list_id)
  assert new['name']==name and new['selections']==[] and new['share_ref'] is None
  default=rail.get_by_role('link',name='Đã lưu')
  default.click();expect(p).to_have_url(base+'/#/saved?list=default')
  expect(default).to_have_attribute('aria-current','page')
  expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0)
  r=p.request.get(base+'/api/v1/engagement/lists');assert r.ok
  assert next(x for x in r.json() if x['id']=='default')['selections']==expected_default
  expect(p.locator('.hub-cards article h3')).to_have_text(['Ghế băng Mộc','Ghế băng Noma'])
 for w,h in [(1440,980),(390,1120)]:
  p.set_viewport_size({'width':w,'height':h});p.get_by_role('heading',name='Ghế băng Mộc').wait_for()
  expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0);p.evaluate('document.fonts.ready');imgs=p.locator('.hub-cards article:visible img');expect(imgs).to_have_count(2 if w==1440 else 1)
  assert imgs.evaluate_all('(a)=>a.every(i=>i.complete && i.naturalWidth>0)')
  assert p.locator('body').evaluate('(b)=>b.scrollWidth <= innerWidth')
  result[str(w)]={'firstImage':imgs.first.bounding_box(),'listRail':p.locator('.hub-rail').bounding_box(),'visible':imgs.count()}
  p.screenshot(path=str(w)+'hub.png')
 p.set_viewport_size(viewport)
 if width==390:p.get_by_role('button',name='+ 1 sản phẩm khác').click()
 expect(p.locator('.hub-cards article:visible')).to_have_count(2)
 p.get_by_role('button',name='Xem danh sách').click()
 card=p.locator('.hub-cards article').filter(has_text='Ghế băng Mộc')
 card.get_by_label('Thêm vào danh sách khác').select_option(label='Phòng khách')
 expect(p.get_by_text('Đã thêm vào danh sách.',exact=True)).to_be_visible();rail=p.get_by_role('navigation',name='Danh sách');rail.get_by_role('link',name='Phòng khách').click();expect(p.locator('.hub-cards article:visible')).to_have_count(1);expect(p.locator('.hub-cards article:visible')).to_contain_text('Ghế băng Mộc')
 p.get_by_role('button',name='Xem danh sách').click();p.get_by_role('button',name='Chia sẻ',exact=True).click();expect(p.get_by_text('Danh sách riêng tư.',exact=False)).to_be_visible()
 # Enable only a disposable localhost list link. No email, message or external destination.
 p.get_by_role('button',name='Bật chia sẻ chỉ đọc').click();expect(p.get_by_text('Đã bật chia sẻ.',exact=False)).to_be_visible();p.get_by_role('button',name='Chia sẻ',exact=True).click()
 href=p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href');assert href.startswith('#/saved?share=')
 c2=b.new_context(viewport=viewport);q=c2.new_page();q.goto(base+'/'+href)
 expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible();expect(q.get_by_role('button',name='Xóa khỏi danh sách')).to_have_count(0)
 q.get_by_role('link',name='Đăng nhập để sao chép danh sách').click();q.locator('input[type=email]').fill(os.environ['QA_OTHER_EMAIL']);q.locator('input[type=password]').fill(os.environ['QA_OTHER_PASSWORD']);q.get_by_role('button',name='Đăng nhập',exact=True).click()
 q.get_by_role('button',name='Sao chép danh sách').click();q.get_by_label('Tên danh sách').fill('Bản sao nội bộ');q.get_by_role('button',name='Lưu',exact=True).click()
 q.wait_for_url('**/#/saved?list=*');expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible()
 p.get_by_role('button',name='Thu hồi liên kết').click();expect(p.get_by_text('Đã thu hồi liên kết.',exact=True)).to_be_visible()
 q.reload();expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible()
 q.goto(base+'/'+href);expect(q.get_by_role('alert')).to_contain_text('thu hồi');c2.close()
 result['local_share']='localhost fake accounts: read-only view → independent copy → revoke; copy retained and revoked URL no longer opens'
 result['assignment']='exact saved Mộc retained in Phòng khách; private sharing panel observed; no external sharing'
 assert not errors,errors
 print(json.dumps(result,ensure_ascii=False));pathlib.Path('hub-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));b.close()
