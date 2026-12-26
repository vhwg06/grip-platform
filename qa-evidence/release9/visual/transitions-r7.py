import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r6')
O={'candidate':'f3d56fe12b33ee1894b72a0c5526f2099f9f7a05','transitions':[],'navNoise':[]}
def save(): (D/'transitions.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
def sanitize(s):return re.sub(r'(textbox "Mật khẩu[^"]*":\s*)[^\n]+',r'\1[REDACTED]',s)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 def go(p,r):p.goto(os.environ['QA_WEB_URL']+'/#/'+r);p.wait_for_timeout(350)
 for w in (390,768,1440):
  for dest in ('catalog','cart','content','account'):
   p=b.new_page(viewport={'width':w,'height':844},locale='vi-VN');p.set_default_timeout(4000)
   row={'width':w,'dest':dest}
   try:
    go(p,'products/moc')
    p.evaluate("""()=>{window.qaTransitions=[];let prev='';let capture=()=>{let texts=Array.from(document.querySelectorAll('[role=status],[role=alert],[aria-live]')).filter(e=>e.getBoundingClientRect().height).map(e=>({role:e.getAttribute('role'),live:e.getAttribute('aria-live'),text:e.innerText.trim()}));let s={route:location.hash,notices:texts,cart:[...document.querySelectorAll('a')].filter(a=>a.getAttribute('aria-label')?.includes('Giỏ hàng')).map(a=>a.getAttribute('aria-label')),focus:document.activeElement?.tagName,scrollWidth:document.documentElement.scrollWidth};let k=JSON.stringify(s);if(k!==prev){prev=k;window.qaTransitions.push({ms:performance.now(),...s})}};new MutationObserver(capture).observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['aria-label','aria-live','role','class','hidden']});window.qaTimer=setInterval(capture,30);capture()}""")
    p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
    if dest=='catalog':nav=p.get_by_role('link',name='GRIP, trang chủ',exact=True).first
    elif dest=='cart':nav=p.get_by_role('link',name=re.compile('^Giỏ hàng')).first
    else:
     if w<800:
      menu=p.get_by_role('button',name='Mở menu',exact=True)
      if menu.count():menu.click()
     nav=p.get_by_role('link',name='Về GRIP' if dest=='content' else 'Tài khoản',exact=True).first
    nav.click();p.wait_for_timeout(2200)
    row['events']=p.evaluate("()=>{clearInterval(window.qaTimer);return window.qaTransitions}")
    if dest!='cart':p.get_by_role('link',name=re.compile('^Giỏ hàng')).first.click();p.wait_for_timeout(300)
    row['cart']=sanitize(p.locator('body').aria_snapshot());row['cartStatusAfter']=p.get_by_role('status').all_inner_texts()
   except Exception as e:row['error']=str(e)
   O['transitions'].append(row);p.close();save()
 for w in (390,1440):
  p=b.new_page(viewport={'width':w,'height':844},locale='vi-VN');p.set_default_timeout(4500)
  for route in ('catalog','content','account','cart','checkout'):
   go(p,route);O['navNoise'].append({'width':w,'route':route,'title':p.title(),'status':p.get_by_role('status').all_inner_texts(),'main':p.get_by_role('main').count()})
  p.close();save()
 b.close()

