import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r7')
O={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':844},locale='vi-VN');p.set_default_timeout(2500)
 def go(route):p.goto(os.environ['QA_WEB_URL']+'/#/'+route);p.wait_for_timeout(350)
 def focus():return p.evaluate("""()=>({tag:document.activeElement.tagName,text:(document.activeElement.ariaLabel||document.activeElement.innerText||'').slice(0,90),main:!!document.activeElement.closest('main,[role=main]'),title:document.title})""")
 go('products/moc');O['skipStartURL']=p.url.split('#')[-1];p.get_by_role('link',name='Đến nội dung chính',exact=True).focus();O['skipBefore']=focus();p.keyboard.press('Enter');p.wait_for_timeout(150);O['skipAfter']=focus();O['skipEndURL']=p.url.split('#')[-1]
 go('catalog');O['contrast']=p.evaluate("""()=>Array.from(document.querySelectorAll('h1,h2,p,article strong')).filter(e=>e.offsetHeight&&e.textContent.trim()).map(e=>{let n=e,bg=null;while(n){let s=getComputedStyle(n);if(s.backgroundImage!=='none')return null;if(s.backgroundColor!=='rgba(0, 0, 0, 0)'){bg=s.backgroundColor;break}n=n.parentElement}return {txt:e.textContent.trim().slice(0,75),fg:getComputedStyle(e).color,bg:bg||'rgb(255, 255, 255)',size:getComputedStyle(e).fontSize};}).filter(Boolean)""")
 def lum(rgb):
  v=[float(i)/255 for i in re.findall(r'[0-9]+',rgb)][:3];return sum(a*b for a,b in zip((i/12.92 if i<=0.04045 else ((i+.055)/1.055)**2.4 for i in v),(.2126,.7152,.0722)))
 for r in O['contrast']:
  a,bg=sorted([lum(r['fg']),lum(r['bg'])]);r['ratio']=round((bg+.05)/(a+.05),3)
 go('admin/products');p.get_by_label('Email quản trị',exact=True).fill('qa-unknown@example.invalid');p.get_by_label('Mật khẩu quản trị',exact=True).fill('synthetic-invalid-signin');p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_timeout(3500);O['adminAlert']=p.get_by_role('alert').all_inner_texts();p.screenshot(path=str(D/'admin-validation.png'))
 p.close();b.close()
(D/'supplement.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))


