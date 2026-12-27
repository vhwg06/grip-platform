import os,json,time,re
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r11');url=os.environ['QA_WEB_URL'];cases=[]
def record(k,s,d):
 r=dict(case=k,status=s,observed=d);cases.append(r);print(r,flush=True);(o/'pending-latency-settled-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def go(p,path):p.goto(url+'/#'+path);p.wait_for_timeout(350)
def body(p):return p.locator('body').inner_text()
def snap(p,k):p.screenshot(path=str(o/(k+'.png')),full_page=True)
def setup(b,w):
 c=b.new_context(viewport={'width':w,'height':844 if w==390 else 900});p=c.new_page();p.set_default_timeout(5000);go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(250);return c,p
def correct(t):return 'Gỗ tối' in t and '6.380.000' in t and '2 sản phẩm' in t
def messages(p):
 return p.locator('[role=status],[role=alert],[aria-live]').evaluate_all("es=>es.map(e=>({role:e.getAttribute('role'),live:e.getAttribute('aria-live'),text:e.innerText.trim(),visible:!!e.getClientRects().length}))")
def click_destination(p,w,route):
 if route=='logo':p.get_by_role('link',name=re.compile('GRIP, trang chủ')).click()
 elif route=='cart':p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click()
 else:
  if w==390:
   menu=p.get_by_role('button',name=re.compile('menu|trình đơn|danh mục|điều hướng',re.I));menu.first.click()
  p.get_by_role('link',name=('Tài khoản' if route=='account' else 'Về GRIP'),exact=True).first.click()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in [390,1440]:
  for route in ['logo','content','account']:
   i=sum(x['case'].startswith(f'{w}-{route}-') for x in cases);key=f'{w}-latency-settled-{route}-{i}';c,p=setup(b,w)
   # Observe accessible DOM only (not code). MutationObserver records changes to live-region text and roles
   p.evaluate("""()=>{window.qaLive=[];let last='';new MutationObserver(()=>{let n=[...document.querySelectorAll('[role=status],[role=alert],[aria-live]')].map(e=>[e.getAttribute('role'),e.getAttribute('aria-live'),e.innerText.trim()]);let s=JSON.stringify(n);if(s!==last){window.qaLive.push(n);last=s}}).observe(document.body,{childList:true,subtree:true,attributes:true,characterData:true})}""")
   cdp=c.new_cdp_session(p);cdp.send('Network.enable');cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':650,'downloadThroughput':2000000,'uploadThroughput':1000000});start=time.monotonic();p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();pending=p.get_by_role('button',name='Đang thêm…').count()
   try:click_destination(p,w,route)
   except Exception as e:record(key,'BLOCKED',{'selector_error':str(e)[:500],'links':p.get_by_role('link').evaluate_all("es=>es.filter(e=>e.offsetWidth&&e.offsetHeight).map(e=>[e.innerText,e.getAttribute('aria-label'),e.getAttribute('href')])")});c.close();continue
   ms=round((time.monotonic()-start)*1000);p.wait_for_timeout(4200);t=body(p);live=messages(p);history=p.evaluate('window.qaLive');snap(p,key+'-destination');suc=[x for x in live if x['role'] in ('status','alert') or x['live'] in ('polite','assertive')];success=[x for x in suc if 'Đã thêm' in x['text']];visible_count=t.count('Đã thêm vào giỏ')
   if route!='cart':record(key+'-announce','PASS' if pending and len(success)==1 else 'FAIL',{'pending':pending,'click_ms':ms,'route':p.url,'live':live,'history':history[-8:],'visible_success_count':visible_count})
   else:record(key+'-cart-notice','PASS' if visible_count<=1 and len(success)<=1 else 'FAIL',{'pending':pending,'live':live,'history':history[-8:]})
   if '#/cart' not in p.url:p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click();p.get_by_text('Gỗ tối',exact=True).first.wait_for(timeout=12000)
   t=body(p);record(key+'-cart','PASS' if correct(t) else 'FAIL',t[-600:]);snap(p,key+'-cart')
   p.get_by_role('button',name='Tiếp tục đặt hàng').click() if p.get_by_role('button',name='Tiếp tục đặt hàng').count() else None;p.get_by_role('heading',name='Thông tin người mua & giao hàng').wait_for(timeout=12000);record(key+'-checkout-notice','PASS' if body(p).count('Đã thêm vào giỏ')<=1 and len([r for r in messages(p) if 'Đã thêm' in r['text']])<=1 else 'FAIL',{'route':p.url,'live':messages(p)})
   c.close()
 b.close()

