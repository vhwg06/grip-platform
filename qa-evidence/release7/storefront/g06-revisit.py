import os,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
o=Path('/workspace/shared/grip-qa-results/storefront-r4');base=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[]
def record(k,s,d):
 r=dict(case=k,status=s,observed=d);cases.append(r);print(r,flush=True);(o/'g06-revisit-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
def go(p,path):p.goto(base+'/#'+path);p.wait_for_timeout(500)
def body(p):return p.locator('body').inner_text()
def snap(p,k):p.screenshot(path=str(o/(k+'.png')),full_page=True)
def signin(p,key):
 p.get_by_role('textbox',name=re.compile('Email',re.I)).fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,key in [(390,'CUSTOMER'),(1440,'OTHER')]:
  c=b.new_context(viewport={'width':w,'height':844 if w==390 else 900});p=c.new_page();p.set_default_timeout(8000)
  try:
   go(p,'/catalog');t=body(p);p.get_by_role('button',name='Ghế sofa',exact=True).click();p.wait_for_timeout(350);t2=body(p);record(f'{w}-SF01','PASS' if 'Chọn ghế sofa phù hợp' in t2 and 'Ghế băng có thể chọn' in t else 'FAIL',t2[:450]);go(p,'/products/moc');p.get_by_role('radio',name='Gỗ tối').check();p.get_by_role('button',name='Tăng số lượng').click();p.get_by_role('button',name='Lưu sản phẩm',exact=True).click();p.wait_for_timeout(500);print('save-auth',w,p.url,body(p)[:700],flush=True);signin(p,key);p.get_by_role('radio',name='Gỗ tối').wait_for(timeout=20000);p.wait_for_timeout(800);t=body(p);spin=p.get_by_role('spinbutton').input_value();record(f'{w}-G06-save-return','PASS' if '#/products/moc' in p.url and p.get_by_role('radio',name='Gỗ tối').is_checked() and spin=='2' and 'MOC-DARK' in t else 'FAIL',{'route':p.url,'quantity':spin,'body':t[:650]});snap(p,f'{w}-G06-return')
   go(p,'/account/saved');p.wait_for_timeout(800);t=body(p);print('saved',w,t[:950],flush=True);snap(p,f'{w}-G06-saved');record(f'{w}-G06-one-save','PASS' if 'Gỗ tối' in t and len(re.findall('Ghế băng Mộc',t))==1 else 'FAIL',t[-900:])
   links=p.get_by_role('link',name=re.compile('Ghế băng Mộc|Xem chi tiết và lựa chọn'));link=[x for x in links.all() if x.is_visible() and '/products/moc' in (x.get_attribute('href') or '')]
   if link:
    link[0].click();p.get_by_role('radio',name='Gỗ tối').wait_for(timeout=8000);record(f'{w}-G06-saved-revisit','PASS' if p.get_by_role('radio',name='Gỗ tối').is_checked() else 'FAIL',{'route':p.url,'body':body(p)[:500]})
   else:record(f'{w}-G06-saved-revisit','BLOCKED',{'links':p.get_by_role('link').evaluate_all("es=>es.map(e=>[e.innerText,e.getAttribute('href')])")})
  except Exception as e:record(f'{w}-G06-harness','BLOCKED',str(e)[:750]);snap(p,f'{w}-G06-blocker')
  c.close()
 b.close()
