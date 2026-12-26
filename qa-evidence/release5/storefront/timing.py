import os,json,re,time
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r2');base=os.environ['QA_WEB_URL'];results=[]
def case(k,status,detail):
 r=dict(case=k,status=status,observed=detail);results.append(r);print(r,flush=True);(o/'timing-cases.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
def go(p,path):p.goto(base+'/#'+path);p.wait_for_timeout(500)
def body(p):return p.locator('body').inner_text()
def save(p,k):p.screenshot(path=str(o/(k+'.png')),full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w in [390,1440]:
  for i in range(1):
   ctx=b.new_context(viewport={'width':w,'height':844});p=ctx.new_page();p.set_default_timeout(3500);net=[];p.on('response',lambda r: net.append((r.status,r.request.method,r.url.split('/api/v1/')[-1].split('?')[0])) if '/api/v1/' in r.url else None);go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.wait_for_timeout(250);start=time.monotonic();p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();click_ms=round((time.monotonic()-start)*1000);pending=p.get_by_role('button',name='Đang thêm…').count();p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click();nav_ms=round((time.monotonic()-start)*1000);p.wait_for_timeout(2000);text=body(p);okay='Gỗ tối' in text and '6.380.000' in text;k=f'{w}-quick-cart-{i}';case(k,'PASS' if okay else 'FAIL',{'body':text[-380:],'network':net[-12:],'elapsed_add_click_ms':click_ms,'elapsed_cart_click_ms':nav_ms,'pending_before_cart':pending});save(p,k);ctx.close()
 p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(3500);go(p,'/account');print('account controls',body(p)[:1000],p.locator('input').evaluate_all("es=>es.map(e=>[e.type,e.labels?.[0]?.textContent,e.placeholder])"),flush=True)
 try:
  email=p.get_by_role('textbox',name=re.compile('Email',re.I));email.fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=15000);print('after login',body(p)[:350],flush=True)
  go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=8000);go(p,'/cart');text=body(p);p.reload();p.wait_for_timeout(750);case('signed-in-cart-refresh','PASS' if 'Gỗ tối' in text and 'Gỗ tối' in body(p) else 'FAIL',body(p)[-450:]);save(p,'signed-in-cart-refresh');go(p,'/account');print('account signed in',body(p)[:700],flush=True)
  p.get_by_role('button',name='Đăng xuất',exact=True).click();p.wait_for_timeout(700);go(p,'/account');p.get_by_role('textbox',name=re.compile('Email',re.I)).fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=15000);go(p,'/cart');case('signed-in-cart-relogin','PASS' if 'Gỗ tối' in body(p) and '6.380.000' in body(p) else 'FAIL',body(p)[-600:]);save(p,'signed-in-cart-relogin')
 except Exception as e:case('signed-in-harness','BLOCKED',str(e));save(p,'signed-in-blocker')
 b.close()
