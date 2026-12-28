import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r13');B=os.environ['QA_WEB_URL'].rstrip('/');O={'candidate':'62817142841b09a52be9623484fde964145579b5'}
def save():(D/'coupon-applied-active.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);O['browser']=b.version;customer=b.new_context(viewport={'width':1440,'height':1080},locale='vi-VN',device_scale_factor=1);p=customer.new_page();p.set_default_timeout(5000)
 def snap(p):return re.sub(r'(textbox "(?:Mật khẩu[^"]*|Password[^"]*)":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def go(p,r):p.goto(B+'/#/'+r);p.wait_for_timeout(450)
 try:
  for slug,qty in [('moc',1),('noma',2)]:
   go(p,'products/'+slug)
   p.get_by_role('button',name='Thêm vào giỏ',exact=True).wait_for(timeout=12000)
   for _ in range(qty-1):p.get_by_role('button',name='Tăng số lượng',exact=True).click()
   p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.wait_for_timeout(800)
  p.get_by_role('link',name=re.compile('^Giỏ hàng')).first.click();p.get_by_role('heading',name='Giỏ hàng của bạn',exact=True).wait_for()
  O['cart']=snap(p);save()
  # Actual published cart UI, expand coupon section, no order placement.
  p.get_by_text('Mã khuyến mãi',exact=True).first.click();p.wait_for_timeout(250);O['couponOpen']=snap(p);save()
  p.screenshot(path=str(D/'coupon-open-1440.png'))
  staff=b.new_context(viewport={'width':1440,'height':1080},locale='vi-VN');q=staff.new_page();q.set_default_timeout(5000)
  go(q,'admin/promotions');q.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);q.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);q.get_by_role('button',name='Đăng nhập',exact=True).click();q.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=15000)
  O['promotionList']=snap(q);save()
  if 'GRIP10' not in O['promotionList']:
   q.get_by_role('link',name='Tạo khuyến mãi',exact=True).first.click();q.get_by_role('textbox',name='Tên nội bộ',exact=True).fill('QA Figma coupon pilot')
   q.get_by_role('textbox',name='Mã khuyến mãi',exact=True).fill('GRIP10');q.get_by_role('spinbutton',name='Giá trị giảm (%)',exact=True).fill('5')
   # Use actual browser timezone-local native datetime inputs; synthetic short active test window only.
   from datetime import datetime,timedelta
   now=datetime.now();start=(now-timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M');end=(now+timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
   q.get_by_role('textbox',name='Bắt đầu',exact=True).fill(start);q.get_by_role('textbox',name='Kết thúc',exact=True).fill(end)
   q.get_by_role('button',name='Lưu',exact=True).click();q.wait_for_timeout(800);O['promotionSaved']=snap(q);save()
   confirm=q.get_by_role('button',name='Xác nhận',exact=True)
   if confirm.count():confirm.first.click();q.wait_for_timeout(800);O['promotionConfirmed']=snap(q);save()
  activate=q.get_by_role('button',name='Kích hoạt',exact=True)
  if activate.count():
   activate.first.click();q.wait_for_timeout(300)
   confirm=q.get_by_role('button',name='Xác nhận',exact=True)
   if confirm.count():confirm.first.click()
   q.wait_for_timeout(900);O['promotionActivated']=snap(q);save()
  p.get_by_role('textbox',name='Mã khuyến mãi',exact=True).fill('GRIP10')
  p.get_by_role('button',name='Áp dụng',exact=True).click();p.wait_for_timeout(900);O['applied']=snap(p);save()
  O['geometry']=p.evaluate("""()=>({width:innerWidth,height:innerHeight,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,title:document.title,headings:[...document.querySelectorAll('h1,h2')].filter(e=>e.offsetHeight).map(e=>({text:e.innerText,rect:[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height]})),coupon:[...document.querySelectorAll('main input,main button,main summary,[role=status],[role=alert]')].filter(e=>e.getBoundingClientRect().height&&(e.innerText.includes('GRIP10')||/mã|Áp dụng|Tiếp tục/.test(e.getAttribute('aria-label')||e.labels?.[0]?.innerText||e.innerText||''))).map(e=>({text:e.getAttribute('aria-label')||e.labels?.[0]?.innerText||e.innerText,rect:[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height],role:e.getAttribute('role')}))})""")
  p.screenshot(path=str(D/'coupon-applied-1440.png'));save()
 except Exception as e:O['error']=str(e);save()
 b.close()
