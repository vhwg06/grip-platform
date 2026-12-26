import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
os.environ['PLAYWRIGHT_BROWSERS_PATH']='/workspace/shared/grip-qa-results/visual-r3/browser-tools'
D=Path('/workspace/shared/grip-qa-results/visual-r3')
O={'samples':[],'journeys':[],'errors':[]}
with sync_playwright() as pw:
 try:
  b=pw.firefox.launch(headless=True);O['browser']=b.version
  for w in (320,390,720,768,1440):
   p=b.new_page(viewport={'width':w,'height':800},locale='vi-VN');p.set_default_timeout(4000)
   def go(r):p.goto(os.environ['QA_WEB_URL']+'/#/'+r);p.wait_for_timeout(450)
   def view():
    s=p.evaluate("""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,title:document.title,focus:document.activeElement?.tagName,focusText:(document.activeElement?.ariaLabel||document.activeElement?.innerText||'').slice(0,80),broken:Array.from(document.images).filter(i=>i.offsetHeight&&i.complete&&!i.naturalWidth).length})""")
    s['main']=p.get_by_role('main').count();s['h1']=p.get_by_role('heading',level=1).all_inner_texts()
    s['nameless']={r:p.get_by_role(r,name='',exact=True).count() for r in ('button','link','textbox','combobox','radio','checkbox')};return s
   try:
    for route in ('catalog','products/moc','cart','checkout','account'):
     go(route);O['samples'].append({'route':route,**view()})
    go('catalog');p.get_by_role('button',name='Lọc sản phẩm').focus();p.keyboard.press('Enter');p.wait_for_timeout(100);o={'w':w,'filterOpen':view(),'dialog':p.get_by_role('dialog').count()};p.keyboard.press('Escape');p.wait_for_timeout(120);o['filterClosed']=view()
    p.get_by_role('link',name='Ghế băng Mộc',exact=True).first.focus();p.keyboard.press('Enter');p.wait_for_timeout(400);o['pdp']=view()
    p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.wait_for_timeout(800);p.get_by_role('link',name=re.compile('^Giỏ hàng')).first.click();p.wait_for_timeout(500);o['cart']=view();o['cartText']=p.get_by_role('main').inner_text()[:600];O['journeys'].append(o)
    if w in (390,720,1440):p.screenshot(path=str(D/f'firefox-cart-{w}.png'),animations='disabled')
   except Exception as e:O['errors'].append({'w':w,'error':str(e)})
   p.close()
  b.close()
 except Exception as e:O['launchError']=str(e)
(D/'firefox.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
