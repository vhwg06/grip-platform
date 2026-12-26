import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r6');B=os.environ['QA_WEB_URL'].rstrip('/')
O={'candidate':'f3d56fe12b33ee1894b72a0c5526f2099f9f7a05','samples':[]}
def save():(D/'blank-keyboard.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(5000)
 def snap():return re.sub(r'(textbox "(?:Mật khẩu[^"]*|Password[^"]*)":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def go(r):p.goto(B+'/#/'+r);p.wait_for_timeout(450)
 def sample(w,state):
  p.set_viewport_size({'width':w,'height':844});p.wait_for_timeout(120)
  s=p.evaluate("""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,title:document.title,h1:[...document.querySelectorAll('h1')].filter(e=>e.getBoundingClientRect().height).map(e=>e.innerText),warnings:[...document.querySelectorAll('[role=alert],[role=status],aside p,aside li')].filter(e=>e.offsetHeight).map(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return {text:e.innerText,role:e.getAttribute('role'),rect:[r.x,r.y,r.width,r.height],clientWidth:e.clientWidth,scrollWidth:e.scrollWidth,color:s.color,font:s.fontSize}})})""")
  s.update(state=state,main=p.get_by_role('main').count(),ax=snap()[:18000]);O['samples'].append(s);p.screenshot(path=str(D/f'blank-{state}-{w}.png'),full_page=True);save()
 try:
  go('admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
  p.get_by_role('link',name='Thêm sản phẩm',exact=True).click();p.get_by_role('heading',name='Thêm sản phẩm',exact=True).wait_for()
  for w in (390,768,1440):sample(w,'create')
  p.get_by_role('textbox',name='Đường dẫn',exact=True).fill('qa-r9-blank-visual')
  p.get_by_role('combobox',name='Danh mục',exact=True).select_option(label='Ghế băng')
  # Keyboard submission of actual normal draft action. No publish or public access beyond normal browse.
  p.get_by_role('button',name='Tạo bản nháp',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(900)
  O['draft']=snap();O['draftRoute']=p.url.split('#')[-1];save()
  O['keyboard']=[]
  for w in (390,768,1440):
   sample(w,'created')
   p.get_by_role('button',name='Sửa Tên sản phẩm',exact=True).focus();p.keyboard.press('Enter');p.wait_for_timeout(200)
   O['keyboard'].append({'w':w,'focus':p.evaluate("""()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText,aria:document.activeElement.ariaLabel,labels:[...(document.activeElement.labels||[])].map(x=>x.innerText),outline:getComputedStyle(document.activeElement).outline})""")});save()
  p.get_by_role('button',name='Bắt đầu cấu hình phiên bản',exact=True).click();p.wait_for_timeout(300);O['typedStart']=snap();save()
  go('admin/products');p.get_by_role('link',name='Ghế băng Mộc',exact=True).click();p.get_by_role('group',name='Gỗ tối',exact=True).wait_for()
  for name in ('Gỗ tối','Gỗ tự nhiên'):p.get_by_role('group',name=name,exact=True).get_by_role('checkbox',name='Chọn',exact=True).check()
  O['legacyBulk']=snap();save()
  media=p.get_by_role('button',name='Gán ảnh từ thư viện',exact=True)
  if media.count():media.click();p.wait_for_timeout(250);O['legacyMedia']=snap();save()
  go('admin/references');p.get_by_role('link',name='Thêm bản ghi',exact=True).click();p.wait_for_timeout(250);O['newReference']=snap();save()
 except Exception as e:O['error']=str(e);save()
 b.close()
