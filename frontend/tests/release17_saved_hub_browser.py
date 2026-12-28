import os, json, pathlib
from playwright.sync_api import sync_playwright,expect
base=os.environ['QA_WEB_URL']; assert base.startswith('http://127.0.0.1:')
result={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1440,'height':980})
 p.goto(base+'/#/products/moc')
 p.get_by_role('button',name='Lưu sản phẩm',exact=True).click()
 prompt=p.get_by_role('dialog',name='Đăng nhập để lưu');
 if prompt.is_visible():prompt.get_by_role('button',name='Đăng nhập để lưu').click()
 p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('button',name='Đã lưu',exact=True).wait_for()
 p.goto(base+'/#/products/noma');p.get_by_role('button',name='Lưu sản phẩm',exact=True).click();p.get_by_role('button',name='Đã lưu',exact=True).wait_for()
 p.goto(base+'/#/account/saved')
 for name in ['Phòng khách','Bàn làm việc']:
  p.get_by_role('button',name='Tạo danh sách').click();p.get_by_label('Tên danh sách').fill(name);p.get_by_role('button',name='Lưu',exact=True).click();p.wait_for_url('**/#/saved?list=*');p.get_by_role('navigation',name='Danh sách').get_by_role('link',name='Đã lưu').click()
 for w,h in [(1440,980),(390,1120)]:
  p.set_viewport_size({'width':w,'height':h});p.get_by_role('heading',name='Ghế băng Mộc').wait_for()
  expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0);p.evaluate('document.fonts.ready');imgs=p.locator('.hub-cards article:visible img');expect(imgs).to_have_count(2 if w==1440 else 1)
  assert imgs.evaluate_all('(a)=>a.every(i=>i.complete && i.naturalWidth>0)')
  assert p.locator('body').evaluate('(b)=>b.scrollWidth <= innerWidth')
  result[str(w)]={'firstImage':imgs.first.bounding_box(),'listRail':p.locator('.hub-rail').bounding_box(),'visible':imgs.count()}
  p.screenshot(path=str(w)+'hub.png')
 p.get_by_role('button',name='+ 1 sản phẩm khác').click();expect(p.locator('.hub-cards article:visible')).to_have_count(2)
 p.get_by_role('button',name='Xem danh sách').click()
 card=p.locator('.hub-cards article').filter(has_text='Ghế băng Mộc')
 card.get_by_label('Thêm vào danh sách khác').select_option(label='Phòng khách')
 expect(p.get_by_text('Đã thêm vào danh sách.',exact=True)).to_be_visible();rail=p.get_by_role('navigation',name='Danh sách');rail.get_by_role('link',name='Phòng khách').click();expect(p.locator('.hub-cards article:visible')).to_have_count(1);expect(p.locator('.hub-cards article:visible')).to_contain_text('Ghế băng Mộc')
 p.get_by_role('button',name='Xem danh sách').click();p.get_by_role('button',name='Chia sẻ',exact=True).click();expect(p.get_by_text('Danh sách riêng tư.',exact=False)).to_be_visible()
 # Enable only a disposable localhost list link. No email, message or external destination.
 p.get_by_role('button',name='Bật chia sẻ chỉ đọc').click();expect(p.get_by_text('Đã bật chia sẻ.',exact=False)).to_be_visible();p.get_by_role('button',name='Chia sẻ',exact=True).click()
 href=p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href');assert href.startswith('#/saved?share=')
 c2=b.new_context(viewport={'width':390,'height':900});q=c2.new_page();q.goto(base+'/'+href)
 expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible();expect(q.get_by_role('button',name='Xóa khỏi danh sách')).to_have_count(0)
 q.get_by_role('link',name='Đăng nhập để sao chép danh sách').click();q.locator('input[type=email]').fill(os.environ['QA_OTHER_EMAIL']);q.locator('input[type=password]').fill(os.environ['QA_OTHER_PASSWORD']);q.get_by_role('button',name='Đăng nhập',exact=True).click()
 q.get_by_role('button',name='Sao chép danh sách').click();q.get_by_label('Tên danh sách').fill('Bản sao nội bộ');q.get_by_role('button',name='Lưu',exact=True).click()
 q.wait_for_url('**/#/saved?list=*');expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible()
 p.get_by_role('button',name='Thu hồi liên kết').click();expect(p.get_by_text('Đã thu hồi liên kết.',exact=True)).to_be_visible()
 q.reload();expect(q.get_by_role('heading',name='Ghế băng Mộc')).to_be_visible()
 q.goto(base+'/'+href);expect(q.get_by_role('alert')).to_contain_text('thu hồi');c2.close()
 result['local_share']='localhost fake accounts: read-only view → independent copy → revoke; copy retained and revoked URL no longer opens'
 result['assignment']='exact saved Mộc retained in Phòng khách; private sharing panel observed; no external sharing'
 print(json.dumps(result,ensure_ascii=False));pathlib.Path('hub-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));b.close()
