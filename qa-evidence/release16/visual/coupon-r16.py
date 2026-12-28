import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r16');B=os.environ['QA_WEB_URL'].rstrip('/');O={'candidate':'ded992fde9768f2d2f95fbea86906d7ed577a2f4'}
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
  p.get_by_role('link',name=re.compile('^Giỏ hàng')).first.click();p.get_by_role('heading',name=re.compile('Giỏ hàng của bạn|Kiểm tra đơn hàng')).wait_for()
  O['cart']=snap(p);save()
  # Actual published cart UI, expand coupon section, no order placement.
  if not p.get_by_role('textbox',name='Mã khuyến mãi',exact=True).is_visible():p.get_by_text('Mã khuyến mãi',exact=True).first.click()
  p.wait_for_timeout(250);O['couponOpen']=snap(p);save()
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
  O['states']=[];O['keyboard']=[]
  def capture(name,w):
   p.set_viewport_size({'width':w,'height':1080 if w==1440 else 844});p.wait_for_timeout(150)
   geom=p.evaluate("""()=>({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,title:document.title,nodes:[...document.querySelectorAll('header,main h1,main h2,main aside,main button,main [role=status],main [role=alert],main summary,main input,main section,main div')].filter(e=>{let b=e.getBoundingClientRect();if(!b.width||!b.height)return false;let s=(e.innerText||'').trim();return e.tagName==='HEADER'||/^(H1|H2|ASIDE)$/.test(e.tagName)||e.matches('button,[role=status],[role=alert],summary,input')||((s.includes('GRIP10')||s.includes('Mã khuyến mãi'))&&s.length<180&&getComputedStyle(e).backgroundColor!=='rgba(0, 0, 0, 0)')}).map(e=>{let r=e.getBoundingClientRect(),c=getComputedStyle(e);return {tag:e.tagName,role:e.getAttribute('role'),text:(e.innerText||e.getAttribute('aria-label')||e.placeholder||'').trim().slice(0,180),rect:[r.x+scrollX,r.y+scrollY,r.width,r.height],bg:c.backgroundColor,fg:c.color,border:c.border,weight:c.fontWeight}}),rows:[...document.querySelectorAll('main li')].filter(e=>e.innerText.includes('Ghế băng')).map(e=>{let r=e.getBoundingClientRect(),rect=n=>{let b=n.getBoundingClientRect();return [b.x+scrollX,b.y+scrollY,b.width,b.height]};return {text:e.innerText,rect:rect(e),labels:[...e.querySelectorAll('strong,p,button,[role=group]')].filter(n=>n.offsetHeight).map(n=>({tag:n.tagName,role:n.getAttribute('role'),name:n.getAttribute('aria-label')||n.innerText,rect:rect(n)}))}}),main:document.querySelectorAll('main').length})""")
   O['states'].append({'name':name,'width':w,'ax':snap(p),'geometry':geom})
   p.screenshot(path=str(D/f'{name}-{w}.png'),full_page=(w!=1440));save()
  capture('applied',1440)
  # Actual keyboard route from quantity controls to remove / save actions, without saving or placing an order.
  def foc():
   return p.evaluate("""()=>({tag:document.activeElement.tagName,name:document.activeElement.ariaLabel||document.activeElement.innerText,outline:getComputedStyle(document.activeElement).outline,focusVisible:document.activeElement.matches(':focus-visible'),rect:[document.activeElement.getBoundingClientRect().x,document.activeElement.getBoundingClientRect().y,document.activeElement.getBoundingClientRect().width,document.activeElement.getBoundingClientRect().height]})""")
  for product in ('Ghế băng Mộc','Ghế băng Noma'):
   row=p.get_by_role('group',name='Số lượng '+product,exact=True)
   row.get_by_role('button',name='Tăng số lượng',exact=True).focus(); seq=[]
   for i in range(4):p.keyboard.press('Tab');seq.append(foc())
   O['keyboard'].append({'case':'row-tab-'+product,'sequence':seq});save()
  savebtn=p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True)
  O['saveAccessible']=savebtn.count()==1 and savebtn.is_visible() and savebtn.is_enabled()
  capture('applied',390)
  row=p.get_by_role('group',name='Số lượng Ghế băng Noma',exact=True)
  row.get_by_role('button',name='Tăng số lượng',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(900);capture('reprice-plus',390)
  row.get_by_role('button',name='Giảm số lượng',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(900);capture('reprice-back',1440)
  remove=p.get_by_role('button',name=re.compile('Xóa mã|Gỡ mã',re.I)).first
  if not remove.count():remove=p.get_by_text(re.compile('^Xóa mã$|^Gỡ mã$')).first
  remove.focus();p.keyboard.press('Enter');p.wait_for_timeout(800);capture('removed',1440)
  box=p.get_by_role('textbox',name='Mã khuyến mãi',exact=True)
  if not box.is_visible():p.get_by_text('Mã khuyến mãi',exact=True).first.click()
  box.fill('QA-NOT-VALID');p.get_by_role('button',name='Áp dụng',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(800);capture('invalid',1440);capture('invalid',390)
  box.fill('GRIP10');p.get_by_role('button',name='Áp dụng',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(800);capture('reapplied',390)
 except Exception as e:O['error']=str(e);save()
 b.close()
