import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r6');B=os.environ['QA_WEB_URL'].rstrip('/');O={}
def save():(D/'admin-discover.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(5000)
 def snap():return re.sub(r'(textbox "(?:Mật khẩu[^"]*|Password[^"]*)":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def go(r):p.goto(B+'/#/'+r);p.wait_for_timeout(450)
 try:
  go('admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
  p.get_by_role('link',name='Thêm sản phẩm',exact=True).click();p.wait_for_timeout(500);O['newDraft']=snap();save();p.screenshot(path=str(D/'new-draft.png'),full_page=True)
  go('admin/products');p.get_by_role('link',name='Ghế băng Mộc',exact=True).click();p.wait_for_timeout(500);O['currentMoc']=snap();save()
  # Observe real selectable row controls, do not read app sources.
  boxes=p.get_by_role('checkbox',name=re.compile('Chọn phiên bản'))
  O['rowBoxes']=boxes.count()
  for i in range(min(2,boxes.count())):boxes.nth(i).check()
  p.wait_for_timeout(250);O['bulkSelected']=snap();save()
  media=p.get_by_role('button',name='Gán ảnh từ thư viện',exact=True)
  if media.count():media.click();p.wait_for_timeout(300);O['bulkMedia']=snap();save();p.screenshot(path=str(D/'bulk-media.png'),full_page=True)
 except Exception as e:O['error']=str(e);save()
 b.close()
