import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r4')
O={'transitions':[],'cms':{}}
def save(): (D/'transitions.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
def sanitize(s):return re.sub(r'(textbox "Mật khẩu[^"]*":\s*)[^\n]+',r'\1[REDACTED]',s)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 def go(p,r):p.goto(os.environ['QA_WEB_URL']+'/#/'+r);p.wait_for_timeout(350)
 for w in (390,768,1440):
  for dest in ('catalog','cart'):
   p=b.new_page(viewport={'width':w,'height':844},locale='vi-VN');p.set_default_timeout(4000)
   row={'width':w,'dest':dest}
   try:
    go(p,'products/moc')
    p.evaluate("""()=>{window.qaTransitions=[];let prev='';let capture=()=>{let texts=Array.from(document.querySelectorAll('[role=status],[role=alert],[aria-live]')).filter(e=>e.getBoundingClientRect().height).map(e=>({role:e.getAttribute('role'),live:e.getAttribute('aria-live'),text:e.innerText.trim()}));let s={route:location.hash,notices:texts,cart:[...document.querySelectorAll('a')].filter(a=>a.getAttribute('aria-label')?.includes('Giỏ hàng')).map(a=>a.getAttribute('aria-label')),focus:document.activeElement?.tagName,scrollWidth:document.documentElement.scrollWidth};let k=JSON.stringify(s);if(k!==prev){prev=k;window.qaTransitions.push({ms:performance.now(),...s})}};new MutationObserver(capture).observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['aria-label','aria-live','role','class','hidden']});window.qaTimer=setInterval(capture,30);capture()}""")
    p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
    nav=p.get_by_role('link',name='GRIP, trang chủ',exact=True).first if dest=='catalog' else p.get_by_role('link',name=re.compile('^Giỏ hàng')).first
    nav.click();p.wait_for_timeout(2000)
    row['events']=p.evaluate("()=>{clearInterval(window.qaTimer);return window.qaTransitions}")
    if dest!='cart':p.get_by_role('link',name=re.compile('^Giỏ hàng')).first.click();p.wait_for_timeout(300)
    row['cart']=sanitize(p.locator('body').aria_snapshot())
   except Exception as e:row['error']=str(e)
   O['transitions'].append(row);p.close();save()
 p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(6000)
 try:
  go(p,'admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
  p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
  O['cms']['staff']=sanitize(p.locator('body').aria_snapshot())[:12000]
  l=p.get_by_role('link',name=re.compile('Nội dung|Content',re.I))
  if l.count():
   l.first.click();p.wait_for_timeout(600);O['cms']['inventory']=sanitize(p.locator('body').aria_snapshot())[:20000]
  else:O['cms']['blocked']='No content link visible in successful staff navigation'
 except Exception as e:O['cms']['error']=str(e)
 save();b.close()

