
### header.py

```python
import os,json,re,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r19-visual'); base=os.environ['QA_WEB_URL']; rec=[]
def save(case,p,**kw):
 f=o/(case+'.png');p.screenshot(path=str(f),animations='disabled')
 s=p.evaluate("""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,head:[...document.querySelectorAll('header a,header button,header input,header nav')].filter(e=>e.getClientRects().length).map(e=>({tag:e.tagName,txt:e.innerText,aria:e.getAttribute('aria-label'),placeholder:e.getAttribute('placeholder'),box:[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height]})),body:document.body.innerText.slice(0,1200)})""")
 rec.append(dict(case=case,sha=hashlib.sha256(f.read_bytes()).hexdigest(),state=s,**kw));(o/'header-results.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2));print(case,s['sw'],flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in [390,801,1024,1440]:
  c=b.new_context(viewport={'width':w,'height':1000});p=c.new_page();p.set_default_timeout(5000)
  p.goto(base+'/#/catalog');p.get_by_role('link',name='GRIP, trang chủ').wait_for();p.wait_for_timeout(450)
  focus=[]
  for i in range(20):
   p.keyboard.press('Tab');focus.append(p.evaluate("""()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText.slice(0,100),aria:document.activeElement.getAttribute('aria-label'),inside:!!document.activeElement.closest('header')})"""))
  p.evaluate('scrollTo(0,0)');save(str(w)+'-catalog-header',p,tabs=focus)
  menu=p.get_by_role('button',name=re.compile('menu|danh mục|điều hướng',re.I))
  if menu.count() and menu.first.is_visible():
   menu.first.click();p.wait_for_timeout(250);save(str(w)+'-menu',p)
   p.keyboard.press('Escape');p.wait_for_timeout(150)
  p.goto(base+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.wait_for_timeout(300)
  save(str(w)+'-PDP',p)
  c.close()
 b.close()

```

### qa_visual.py

```python
import os,time,json,re,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r19-visual');base=os.environ['QA_WEB_URL'];rec=[]
def save(name,**kw):
 rec.append(dict(case=name,**kw));(o/'cases.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2));print(name, json.dumps(kw,ensure_ascii=False)[:350],flush=True)
def state(p):
 return p.evaluate("""()=>({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,y:scrollY,text:document.body.innerText,active:[document.activeElement?.tagName,document.activeElement?.innerText,document.activeElement?.getAttribute('aria-label')],controls:[...document.querySelectorAll('button,a,input,[role=dialog]')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().width>0).map(e=>({text:e.getAttribute('role')==='dialog'?'DIALOG':e.innerText,aria:e.getAttribute('aria-label'),disabled:e.disabled,value:e.type==='number'?e.value:null,box:[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height],bg:getComputedStyle(e).backgroundColor})),live:[...document.querySelectorAll('[role=status],[role=alert],[aria-live]')].filter(e=>e.getClientRects().length).map(e=>[e.getAttribute('role'),e.getAttribute('aria-live'),e.innerText]),dialogs:[...document.querySelectorAll('[role=dialog]')].map(e=>[e.getAttribute('aria-modal'),e.getAttribute('aria-labelledby'),e.getAttribute('aria-label'),e.innerText])})""")
def snap(p,name):
 f=o/(name+'.png');p.screenshot(path=str(f),animations='disabled');return {'screenshot':f.name,'sha':hashlib.sha256(f.read_bytes()).hexdigest()}
def setup(b,w,h):
 c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);p=c.new_page();p.set_default_timeout(5000)
 p.goto(base+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(350);p.evaluate('scrollTo(0,0)')
 return c,p
def dialog(p):return p.get_by_role('dialog',name='Giỏ hàng')
def safe(p,case,fn):
 try:fn()
 except Exception as e:save(case+'-EXCEPTION',err=str(e)[:400],state=state(p))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,1800),(390,2600)]:
  c,p=setup(b,w,h)
  def success():
   p.evaluate("""()=>{window.qaEvents=[];let last='';new MutationObserver(()=>{let a=[...document.querySelectorAll('button,[role=status],[role=alert],[aria-live],[role=dialog]')].filter(e=>e.getClientRects().length).map(e=>e.innerText.trim()).filter(s=>/thêm|thử lại|lỗi|thất bại|giỏ hàng/i.test(s));let j=JSON.stringify(a);if(j!==last){window.qaEvents.push({t:performance.now(),texts:a});last=j}}).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true})}""")
   p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
   try:
    p.get_by_role('button',name=re.compile('Đang thêm')).wait_for(timeout=800)
    save(f'{w}-pending',state=state(p),**snap(p,f'{w}-pending-natural'))
   except Exception:save(f'{w}-pending-window-unverified',events=p.evaluate('window.qaEvents'))
   d=dialog(p);d.wait_for();p.wait_for_timeout(250);p.evaluate('scrollTo(0,0)')
   save(f'{w}-success',state=state(p),events=p.evaluate('window.qaEvents'),**snap(p,f'{w}-success'))
   d.get_by_role('button',name=re.compile('Tăng số lượng')).click();p.wait_for_timeout(400);save(f'{w}-preview-plus',text=d.inner_text())
   d.get_by_role('button',name=re.compile('Giảm số lượng')).click();p.wait_for_timeout(400);save(f'{w}-preview-minus',text=d.inner_text())
   p.keyboard.press('Tab');save(f'{w}-keyboard-tab',state=state(p))
   p.keyboard.press('Escape');p.wait_for_timeout(200);save(f'{w}-keyboard-escape',visible=d.is_visible(),state=state(p))
   if d.is_visible():d.get_by_role('button',name='Tiếp tục mua sắm').click()
   p.wait_for_timeout(150);save(f'{w}-continue',visible=d.is_visible(),state=state(p))
   p.get_by_role('link',name=re.compile('Giỏ hàng, 2 sản phẩm')).click();p.wait_for_timeout(350)
   save(f'{w}-header-cart',url=p.url,state=state(p))
  safe(p,f'{w}-success',success);c.close()
  c,p=setup(b,w,h)
  def error():
   c.set_offline(True);p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.wait_for_timeout(450);p.evaluate('scrollTo(0,0)')
   save(f'{w}-error',state=state(p),**snap(p,f'{w}-error'))
   c.set_offline(False);p.wait_for_timeout(300)
   r=p.get_by_role('button',name=re.compile('Thử lại|Thêm vào giỏ',re.I));save(f'{w}-retry-controls',options=r.all_text_contents())
   if r.count()==1:r.click()
   else:r.first.click()
   d=dialog(p);d.wait_for();p.wait_for_timeout(200);save(f'{w}-retry-success',state=state(p),**snap(p,f'{w}-retry-success'))
   d.get_by_role('button',name=re.compile('Xóa')).click();p.wait_for_timeout(400);save(f'{w}-preview-remove',state=state(p),**snap(p,f'{w}-remove'))
   if d.is_visible():d.get_by_role('button',name='Tiếp tục mua sắm').click()
   p.wait_for_timeout(100)
   save(f'{w}-after-remove',state=state(p))
  safe(p,f'{w}-error',error);c.close()
  c,p=setup(b,w,h)
  def fulfill():
   p.get_by_role('button',name=re.compile('Giao hàng')).click();p.wait_for_timeout(200);save(f'{w}-delivery',state=state(p),**snap(p,f'{w}-delivery'))
   p.keyboard.press('Escape');p.wait_for_timeout(150)
   if p.get_by_role('dialog').is_visible():
    clos=p.get_by_role('dialog').get_by_role('button',name=re.compile('Đóng|Hủy')); 
    if clos.count():clos.first.click()
   p.get_by_role('button',name=re.compile('Nhận tại cửa hàng')).click();p.wait_for_timeout(200);save(f'{w}-pickup',state=state(p),**snap(p,f'{w}-pickup'))
   p.keyboard.press('Escape');p.wait_for_timeout(100)
   if p.get_by_role('dialog').is_visible():
    clos=p.get_by_role('dialog').get_by_role('button',name=re.compile('Đóng|Hủy'));
    if clos.count():clos.first.click()
   p.get_by_role('link',name=re.compile('Ghế băng Noma')).click();p.wait_for_timeout(350)
   save(f'{w}-related',url=p.url,state=state(p))
  safe(p,f'{w}-fulfill',fulfill);c.close()
 b.close()

```

### qa_follow.py

```python
import os,time,json,re,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r19-visual');base=os.environ['QA_WEB_URL'];rec=[]
def save(name,**kw):
 rec.append(dict(case=name,**kw));(o/'follow.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2));print(name,json.dumps(kw,ensure_ascii=False)[:450],flush=True)
def active(p):return p.evaluate("""()=>({tag:document.activeElement?.tagName,text:document.activeElement?.tagName==='BODY'?'BODY':document.activeElement?.innerText,aria:document.activeElement?.getAttribute('aria-label'),in_dialog:!!document.activeElement?.closest('[role=dialog]')})""")
def safe_body(x):
 if isinstance(x,list):return [safe_body(v) for v in x]
 if isinstance(x,dict):return {k:safe_body(v) for k,v in x.items() if k in ('sku','variant_id','variant','variant_label','product_id','product_name','quantity','unit_price','unit_price_vnd','subtotal','subtotal_vnd','line_total','total_quantity','items','lines','cart','data','name','title','id','available','status','stock','total','amount','error','code') or isinstance(v,(dict,list))}
 return x if isinstance(x,(int,float,bool)) or isinstance(x,str) and len(x)<100 else None
def setup(b,w,h):
 c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(6000)
 net=[]
 def resp(r):
  if '/api/v1/' not in r.url or not re.search('/cart|/resolve|/fulfill',r.url,re.I):return
  try:net.append(dict(path=re.sub(r'\?.*','',r.url.split('/api/v1')[-1]),status=r.status,method=r.request.method,body=safe_body(r.json())))
  except:net.append(dict(path=r.url.split('/api/v1')[-1].split('?')[0],status=r.status,method=r.request.method))
 p.on('response',resp);p.goto(base+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(250);return c,p,net
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,1800),(390,2600)]:
  c,p,net=setup(b,w,h)
  try:
   p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
   d=p.get_by_role('dialog',name='Giỏ hàng');d.wait_for()
   save(f'{w}-exact-api-add',net=net,dlg=d.inner_text(),focus=active(p))
   tabs=[]
   for i in range(9):p.keyboard.press('Tab');tabs.append(active(p))
   save(f'{w}-dialog-tab-cycle',tabs=tabs)
   rem=d.get_by_role('button',name=re.compile('Xóa'));rem.focus();p.keyboard.press('Enter');p.wait_for_timeout(350)
   focus0=active(p);p.keyboard.press('Tab');focus1=active(p)
   p.keyboard.press('Escape');p.wait_for_timeout(200)
   save(f'{w}-remove-keyboard',after_remove=focus0,next_tab=focus1,after_escape=active(p),dialog_visible=d.is_visible(),net=net)
  except Exception as e:save(f'{w}-keyboard-harness',error=str(e)[:300])
  c.close()
  c,p,net=setup(b,w,h)
  try:
   p.get_by_role('button',name=re.compile('Giao hàng')).click();p.get_by_text('Chọn tỉnh thành',exact=True).wait_for();p.get_by_role('combobox').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(350)
   save(f'{w}-delivery-region',text=p.locator('body').inner_text()[:1200])
   p.get_by_role('button',name=re.compile('Nhận tại cửa hàng')).click();p.get_by_role('combobox').select_option(label='Hà Nội');p.wait_for_timeout(350)
   save(f'{w}-pickup-region',text=p.locator('body').inner_text()[:1200])
  except Exception as e:save(f'{w}-fulfill-harness',error=str(e)[:350],text=p.locator('body').inner_text()[:1400])
  c.close()
  # Immediate ordinary Add→logo click, no artificial delay/response fabrication.
  for i in range(3):
   c,p,net=setup(b,w,h)
   try:
    p.evaluate("""()=>{window.qaLive=[];let last='';new MutationObserver(()=>{let s=[...document.querySelectorAll('[aria-live],[role=status],[role=alert]')].filter(e=>e.getClientRects().length).map(e=>e.innerText);let j=JSON.stringify(s);if(j!==last){window.qaLive.push(s);last=j}}).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true})}""")
    p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
    p.get_by_role('link',name='GRIP, trang chủ').click();p.wait_for_timeout(650)
    save(f'{w}-detached-{i}',url=p.url,live=p.evaluate('window.qaLive'),net=net,visible_body=p.locator('body').inner_text()[:500],header_badge=p.get_by_role('link',name=re.compile('Giỏ hàng, 2 sản phẩm')).count(),dialog=p.get_by_role('dialog',name='Giỏ hàng').count())
   except Exception as e:save(f'{w}-detached-{i}-harness',error=str(e)[:350])
   c.close()
 b.close()

```

### qa_final.py

```python
import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r19-visual');base=os.environ['QA_WEB_URL'];rec=[]
def save(name,**kw):
 rec.append(dict(case=name,**kw));(o/'final-cases.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2));print(name,json.dumps(kw,ensure_ascii=False)[:800],flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,1800),(390,2600)]:
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.goto(base+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click()
  try:
   p.get_by_role('button',name=re.compile('Giao hàng')).click();p.get_by_role('combobox').wait_for();p.get_by_role('combobox').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(350)
   save(f'{w}-delivery-region',text=p.locator('body').inner_text()[:1100])
   p.get_by_role('button',name=re.compile('Nhận tại cửa hàng')).click();p.get_by_role('combobox').select_option(label='Hà Nội');p.wait_for_timeout(350)
   save(f'{w}-pickup-region',text=p.locator('body').inner_text()[:1100])
  except Exception as e:save(f'{w}-fulfill-harness',error=str(e)[:350])
  p.get_by_role('button',name='Thêm vào giỏ',exact=True).click()
  d=p.get_by_role('dialog',name='Giỏ hàng');d.wait_for();d.get_by_role('link',name='Xem giỏ hàng').click();p.wait_for_timeout(600)
  save(f'{w}-preview-cart-actual',url=p.url,text=p.locator('body').inner_text()[:1600])
  c.close()
 b.close()

```

### root.py

```python
import os,json,pathlib,re
from playwright.sync_api import sync_playwright
W=os.environ['QA_WEB_URL']; out=[]
def login(p,who):
 p.locator('input[type=email]:visible').fill(os.environ['QA_'+who+'_EMAIL']);p.locator('input[type=password]:visible').fill(os.environ['QA_'+who+'_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
def find_save(p,slug):
 l=p.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
 l.wait_for()
 for i in range(1,10):
  x=l.locator('xpath='+'/'.join(['..']*i))
  if x.locator('a[aria-label^="Xem "][href^="#/products/"]').count()!=1:break
  z=x.get_by_role('button',name='Lưu sản phẩm',exact=True)
  if z.count()==1:return z
 raise RuntimeError('No actual visible tile save')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for width,origin,who in [(390,'/','CUSTOMER'),(1440,'/#/','OTHER')]:
  c=b.new_context(viewport={'width':width,'height':1120});p=c.new_page();p.set_default_timeout(9000); net=[]
  def capture(r):
   if '/api/v1/' in r.url and ('/saved' in r.url or '/engagement' in r.url) and r.request.method in ['PUT','POST','DELETE']:
    net.append([r.request.method,r.status])
  p.on('response',capture);p.goto(W+origin);p.get_by_role('link',name='GRIP, trang chủ').wait_for();find_save(p,'moc').click()
  p.get_by_role('button',name='Đăng nhập để lưu',exact=True).click();p.locator('input[type=email]:visible').wait_for()
  # Only keep anonymous relative auth route, no tokens; check return path by actual return.
  login(p,who);d=p.get_by_role('dialog',name='Quay lại sản phẩm',exact=True);d.wait_for();p.wait_for_timeout(400)
  before=net[:]; path=p.url.split('#')[-1]; box=d.bounding_box(); txt=d.inner_text()
  d.get_by_text('Đổi danh sách',exact=True).focus();p.keyboard.press('Escape');p.wait_for_timeout(200)
  focus=p.evaluate("()=>document.activeElement.innerText");dismiss=not d.is_visible();p.reload();p.wait_for_timeout(600)
  hub=c.new_page();hub.goto(W+"/#/account/saved");hub.get_by_role("button",name="Xem danh sách",exact=True).wait_for();hub.get_by_role("button",name="Xem danh sách",exact=True).first.click();hub.wait_for_timeout(450); rows=hub.locator("a[aria-label^=\"Xem \"][href=\"#/products/moc\"]").count(); hubtext=hub.locator("body").inner_text();hub.close()
  out.append(dict(width=width,origin=origin,returned=path,dialog=txt,box=box,mutations_before_reload=before,mutations_after_reload=net,focus=focus,escape=dismiss,own_moc_rows=rows,own_moc_variant="Biến thể: Gỗ tự nhiên" in hubtext))
  c.close()
 b.close()
pathlib.Path('root-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))

```

### save_filter.py

```python
import os,json,pathlib,re
from playwright.sync_api import sync_playwright
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];out=[]
def login(p,who):
 p.locator('input[type=email]:visible').fill(os.environ['QA_'+who+'_EMAIL']);p.locator('input[type=password]:visible').fill(os.environ['QA_'+who+'_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
def find_save(p,slug):
 l=p.locator('a[aria-label^="Xem "][href="#/products/'+slug+'"]')
 for i in range(1,10):
  x=l.locator('xpath='+'/'.join(['..']*i))
  if x.locator('a[aria-label^="Xem "][href^="#/products/"]').count()!=1:break
  z=x.get_by_role('button',name='Lưu sản phẩm',exact=True)
  if z.count()==1:return z
 raise RuntimeError('No actual visible tile save')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 c=b.new_context(viewport={'width':390,'height':1120});p=c.new_page();p.set_default_timeout(9000);calls=[]
 p.on('response',lambda r:calls.append(r.url.split('/api/v1')[-1]) if '/api/v1/catalog/products?' in r.url else None)
 p.goto(W+'/#/catalog');p.get_by_role('button',name='Lọc sản phẩm',exact=True).click();p.get_by_role('dialog',name='Lọc sản phẩm',exact=True).get_by_text('Chất liệu',exact=True).click();p.get_by_role('dialog',name='Lọc sản phẩm',exact=True).get_by_label('Vải dệt',exact=True).check();p.get_by_role('button',name=re.compile(r'Xem \d+ sản phẩm')).click();p.wait_for_timeout(450)
 p.get_by_role('combobox').first.select_option(label='Giá: thấp đến cao');p.wait_for_timeout(400);before=calls[-1];ids0=p.locator('a[aria-label^="Xem "][href^="#/products/"]').evaluate_all("(es)=>es.map(e=>e.getAttribute('href'))")
 find_save(p,'noma').click();p.get_by_role('button',name='Đăng nhập để lưu',exact=True).click();p.locator('input[type=email]:visible').wait_for();login(p,'OTHER')
 d=p.get_by_role('dialog',name='Quay lại sản phẩm',exact=True);d.wait_for();p.wait_for_timeout(450)
 after=calls[-1];ids1=p.locator('a[aria-label^="Xem "][href^="#/products/"]').evaluate_all("(es)=>es.map(e=>e.getAttribute('href'))")
 p.get_by_role('button',name='Lọc sản phẩm',exact=True).click();p.get_by_role('button',name='Đóng bộ lọc',exact=True).click();p.wait_for_timeout(300);box=d.bounding_box()
 # Focus the actual returned panel action, then normal Escape; no mutation.
 action=d.get_by_text('Đổi danh sách',exact=True);action.focus();focused=p.evaluate("()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText})");p.keyboard.press('Escape');p.wait_for_timeout(250);esc=not d.is_visible();rest=p.evaluate("()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText})")
 out.append(dict(id='mobile-filter-selected-and-escape',before_query=before,after_query=after,ids_before=ids0,ids_after=ids1,dialog_after_filter=box,focused_action=focused,escape_dismissed=esc,focus_restored=rest,status='PASS' if before==after and ids0==ids1 and esc and rest['text']=='Đã lưu' else 'CHECK'))
 c.close()
 for width,height,who in [(1440,980,'CUSTOMER'),(390,1120,'OTHER')]:
  c=b.new_context(viewport={'width':width,'height':height});p=c.new_page();p.set_default_timeout(9000)
  p.goto(W+'/#/products/moc');p.get_by_label('Gỗ tối',exact=True).check();p.get_by_role('button',name='Tăng số lượng',exact=True).click()
  def qty():return p.locator('input:visible').evaluate_all("(es)=>es.map(e=>[e.type,e.value,e.getAttribute('aria-label'),e.labels?.[0]?.innerText])")
  beforeq=qty();p.get_by_role('button',name='Lưu sản phẩm',exact=True).click();p.get_by_role('button',name='Đăng nhập để lưu',exact=True).click();p.locator('input[type=email]:visible').wait_for();login(p,who);p.get_by_role('dialog',name='Quay lại sản phẩm',exact=True).wait_for();afterq=qty();text=p.locator('body').inner_text()
  out.append(dict(id='pdp-qty-'+str(width),before=beforeq,after=afterq,sku_dark='MOC-DARK' in text,status='PASS' if beforeq==afterq and 'MOC-DARK' in text and any(z[1]=='2' for z in afterq) else 'CHECK'))
  c.close()
 b.close()
pathlib.Path('followup-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))

```

### media.py

```python
import os,json,pathlib,re
from playwright.sync_api import sync_playwright
W=os.environ['QA_WEB_URL'];out=[]
def record(p):
 return p.evaluate("""()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,images:[...document.querySelectorAll('main img')].filter(e=>e.getClientRects().length).map(e=>({alt:e.alt,src:e.getAttribute('src'),loaded:e.complete&&e.naturalWidth>0,natural:[e.naturalWidth,e.naturalHeight],box:[e.getBoundingClientRect().x,e.getBoundingClientRect().y,e.getBoundingClientRect().width,e.getBoundingClientRect().height]})),buttons:[...document.querySelectorAll('main button')].filter(e=>e.getClientRects().length).map(e=>({label:e.getAttribute('aria-label'),text:e.innerText,disabled:e.disabled,pressed:e.getAttribute('aria-pressed')})),text:document.querySelector('main')?.innerText.slice(0,3000)})""")
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,1800),(390,2600)]:
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(8000);net=[]
  def capture(r):
   if '/api/v1/cart/eligibility' in r.url:
    try:
     v=r.json(); net.append({'status':r.status,'body':v})
    except:pass
  p.on('response',capture);p.goto(W+'/#/products/moc');p.get_by_role('radio',name='Gỗ tối').wait_for();p.wait_for_timeout(350)
  natural=record(p);p.get_by_role('radio',name='Gỗ tối').check();p.wait_for_timeout(350);dark=record(p)
  p.get_by_role('link',name='Xem tất cả đánh giá').click();p.wait_for_timeout(500)
  out.append(dict(width=w,natural=natural,dark=dark,eligibility=net,review_route=p.url.split('#')[-1],review_text=p.locator('body').inner_text()[:1200]))
  c.close()
 b.close()
pathlib.Path('media-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False))

```
