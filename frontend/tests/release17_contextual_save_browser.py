"""Developer regression against the local running product. No outbound sharing, email or order."""
import os,json,pathlib
from playwright.sync_api import sync_playwright,expect
base=os.environ['QA_WEB_URL'];assert base.startswith('http://127.0.0.1:');rows=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in (1440,390):
  for surface,route,product in [('pdp','/products/moc','moc'),('listing','/search?q=Noma','noma')]:
   c=b.new_context(viewport={'width':w,'height':900});p=c.new_page();p.set_default_timeout(10000);writes=[]
   p.on('request',lambda r:writes.append(r.url.split('/api/v1')[-1]) if r.method=='PUT' and '/engagement/lists/default/items/' in r.url else None)
   p.goto(base+'/#'+route)
   scope=p.locator('.contextual-save.'+surface).first
   trigger=scope.locator('.trigger');trigger.click()
   auth=scope.get_by_role('dialog',name='Đăng nhập để lưu');expect(auth).to_be_visible();assert p.url.endswith('#'+route)
   dims=auth.bounding_box();expected_w=(350 if surface=='pdp' else 342) if w==390 else 320
   expected_h=144 if w==390 else 230 if surface=='pdp' else 220
   assert dims['width']==expected_w and dims['height']==expected_h,dims
   assert dims['x']>=0 and dims['x']+dims['width']<=w and dims['y']>=0 and dims['y']+dims['height']<=900
   auth.screenshot(path=f'{w}-{surface}-auth.png')
   auth.get_by_role('button',name='Đăng nhập để lưu').click()
   p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#'+route)
   back=scope.get_by_role('dialog',name='Quay lại sản phẩm')
   expect(back).to_be_visible();expect(trigger).to_have_attribute('aria-pressed','true');assert len(writes)==1 and '/'+product+'?variant_id=' in writes[0],writes
   back.screenshot(path=f'{w}-{surface}-return.png');ret=back.bounding_box();assert ret['width']==expected_w and ret['height']==expected_h,ret
   back.get_by_role('link',name='Đổi danh sách').click();expect(p.get_by_role('button',name='Đóng quản lý')).to_be_visible()
   p.goto(base+'/#'+route);expect(trigger).to_have_attribute('aria-pressed','true')
   initial_puts=writes.copy();trigger.click();expect(trigger).to_have_attribute('aria-pressed','false')
   # Local browser disconnection only. The user's real network and backend are unchanged.
   c.set_offline(True);trigger.click();err=scope.get_by_role('dialog',name='Chưa thể lưu sản phẩm');expect(err).to_be_visible();expect(trigger).to_have_attribute('aria-pressed','false');assert p.url.endswith('#'+route)
   err.screenshot(path=f'{w}-{surface}-failure.png');err_dims=err.bounding_box();assert err_dims['height']==(180 if w==390 else expected_h),err_dims;c.set_offline(False);err.get_by_role('button',name='Thử lại').click()
   expect(trigger).to_have_attribute('aria-pressed','true');expect(err).to_have_count(0);expect(trigger).to_be_focused();assert writes==initial_puts*2,writes
   trigger.click();expect(trigger).to_have_attribute('aria-pressed','false')
   rows.append(dict(width=w,surface=surface,route=route,auth= dims,returned=ret,failure=err_dims,exact_auth_puts=initial_puts,auth_and_retry_puts=writes,asserted='auth → return to actual route → exactly one save → list manager; offline Save leaves unsaved state unchanged, explicit retry saves exactly once'));c.close()
 b.close()
print(json.dumps(rows,ensure_ascii=False));pathlib.Path('contextual-results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
