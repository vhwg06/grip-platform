import os,re,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r14-approved');base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[]
def record(k,s,d):
 x={'id':k,'status':s,'observed':d};cases.append(x);print(x,flush=True);(o/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 def new(w):
  q=b.new_page(viewport={'width':w,'height':844 if w<=390 else 900});q.set_default_timeout(8000);return q
 p=new(1440)
 def go(path):p.goto(base+'/#'+path);p.wait_for_timeout(800)
 def body():return p.locator('body').inner_text()
 def lab(n):return p.get_by_label(n,exact=True)
 def btn(n):p.get_by_role('button',name=n,exact=True).click();p.wait_for_timeout(650)
 def lk(n):p.get_by_role('link',name=n,exact=True).click();p.wait_for_timeout(650)
 def snap(n):p.screenshot(path=str(o/(n+'.png')),full_page=True)
 def get(path):return p.request.get(api+path).json()
 def ctrls():return p.locator('button,input,select,a,summary').evaluate_all("es=>es.filter(e=>e.offsetWidth&&e.offsetHeight).map(e=>[e.tagName,e.type,e.labels?.[0]?.textContent.trim().slice(0,85),e.innerText?.trim().slice(0,100),e.getAttribute('aria-label'),e.getAttribute('href'),e.disabled])")
 def geom():return p.evaluate("()=>({width:innerWidth,scroll:document.documentElement.scrollWidth, headings:[...document.querySelectorAll('h1,h2,h3')].map(e=>[e.tagName,e.innerText]),img:[...document.querySelectorAll('img')].filter(e=>e.offsetWidth&&e.offsetHeight).map(e=>[e.alt,e.width,e.height,e.complete&&e.naturalWidth>0]),detail:[...document.querySelectorAll('details')].map(e=>[e.open,e.querySelector('summary')?.innerText])})")
 print('ready',flush=True)
 while True:
  try:exec(input('ACTION '))
  except (EOFError,SystemExit):break
  except Exception as e: print('ERROR',str(e)[:1800],flush=True)

