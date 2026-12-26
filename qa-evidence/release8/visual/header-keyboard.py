import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r5');B=os.environ['QA_WEB_URL'].rstrip('/')
O={'widths':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':844},locale='vi-VN');p.set_default_timeout(5000)
 def go(route):p.goto(B+'/#/'+route);p.wait_for_timeout(500)
 def focus():
  return p.evaluate("""()=>{let e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e),x=(Math.max(r.left,0)+Math.min(r.right,innerWidth))/2,y=(r.top+r.bottom)/2,h=document.elementFromPoint(x,y);return {tag:e.tagName,text:(e.innerText||e.ariaLabel||'').slice(0,90),rect:[r.left,r.right,r.top,r.bottom],outline:s.outline,focusVisible:e.matches(':focus-visible'),hit:h?.textContent?.trim()?.slice(0,80),hitWithin:!!h&&e.contains(h),title:document.title,main:!!e.closest('main')}}""")
 go('admin/orders');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
 for w in (320,390):
  p.set_viewport_size({'width':w,'height':844});go('admin/orders');p.get_by_role('link',name='Khuyến mãi',exact=True).first.focus();p.keyboard.press('Tab');p.wait_for_timeout(100)
  r={'w':w,'topTab':focus()}
  p.screenshot(path=str(D/f'header-tab-{w}.png'))
  p.keyboard.press('Enter');p.wait_for_timeout(600);r['topEnter']={'url':p.url.split('#')[-1],'title':p.title()}
  go('admin/orders');n=p.get_by_role('navigation',name='Nghiệp vụ quản trị');l=n.get_by_role('link',name='Hậu mãi',exact=True);l.focus();p.keyboard.press('Tab');p.wait_for_timeout(100);r['duplicateTab']=focus()
  p.keyboard.press('Enter');p.wait_for_timeout(600);r['duplicateEnter']={'url':p.url.split('#')[-1],'title':p.title()}
  O['widths'].append(r)
 b.close()
(D/'header-keyboard.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
