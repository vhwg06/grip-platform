import os, json, csv, re, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
D=Path('/workspace/shared/grip-qa-results/visual-r7')
S=Path('/workspace/shared/grip-qa-spec-r10')
O={'candidate':'93c9d53cd81ba9113e43922ea4b4cefa4a54a074','samples':[],'metrics':[],'interaction':{},'exceptions':[]}
def save(): (D/'results.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
def compare(filename,refname,raw):
 ref=Image.open(S/'references'/refname).convert('RGB'); act=Image.open(raw).convert('RGB').resize(ref.size,Image.Resampling.LANCZOS)
 act.save(D/(filename+'-actual.png'))
 diff=ImageChops.difference(ref,act)
 diff.point(lambda i:min(255,i*4)).save(D/(filename+'-diff4x.png'))
 pixels=list(diff.getdata()); n=len(pixels)
 O['metrics'].append({'name':filename,'reference_size':ref.size,'exact_pct':round(100*sum(max(p)==0 for p in pixels)/n,3),'different_gt10_pct':round(100*sum(max(p)>10 for p in pixels)/n,3),'mae':round(sum(sum(p) for p in pixels)/(3*n),3)})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']); O['browser']=b.version
 p=b.new_page(viewport={'width':390,'height':844},locale='vi-VN',device_scale_factor=1);p.set_default_timeout(2500)
 def go(r):
  p.goto(os.environ['QA_WEB_URL']+'/#/'+r);p.wait_for_timeout(350);p.evaluate("document.fonts.ready")
 def focus():
  return p.evaluate("""()=>({tag:document.activeElement.tagName, text:(document.activeElement.ariaLabel||document.activeElement.innerText||'').slice(0,100),main:!!document.activeElement.closest('main,[role=main]'),outline:getComputedStyle(document.activeElement).outline,title:document.title})""")
 def live():
  return p.evaluate("""()=>Array.from(document.querySelectorAll('[role=status],[role=alert],[aria-live]')).map(e=>({role:e.getAttribute('role'),live:e.getAttribute('aria-live'),text:e.textContent.trim().slice(0,240)}))""")
 def sample(route,role,w):
  p.set_viewport_size({'width':w,'height':844});go(route)
  a=p.evaluate("""()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,lang:document.documentElement.lang,title:document.title,headings:Array.from(document.querySelectorAll('h1')).filter(e=>e.getBoundingClientRect().height).map(e=>e.innerText),imagesMissing:Array.from(document.images).filter(i=>i.offsetHeight&&i.complete&&!i.naturalWidth).map(i=>i.alt),missingAlt:Array.from(document.images).filter(i=>i.offsetHeight&&!i.hasAttribute('alt')).length})""")
  a.update(route=route,role=role,main=p.get_by_role('main').count(),nameless={})
  for r in ['button','link','textbox','combobox','checkbox','radio']:
   miss=p.get_by_role(r,name='',exact=True).count()
   if miss:a['nameless'][r]=miss
  O['samples'].append(a)
  if w in (390,1440) and route in ('catalog','products/moc','checkout','admin/products','account','cart'):
   p.screenshot(path=str(D/(role+'-'+route.replace('/','-')+'-'+str(w)+'.png')),animations='disabled',full_page=False)
  save()
 try:
  p.set_viewport_size({'width':390,'height':2220});go('catalog')
  p.screenshot(path=str(D/'catalog-native.png'),clip={'x':0,'y':0,'width':390,'height':2220},animations='disabled')
  p.screenshot(path=str(D/'header-mobile-native.png'),clip={'x':0,'y':0,'width':390,'height':64},animations='disabled')
  compare('catalog','catalog-mobile-864-4562.png',D/'catalog-native.png');compare('header-mobile','header-mobile.png',D/'header-mobile-native.png')
  O['geometry']=p.evaluate("""()=>{let h=Array.from(document.querySelectorAll('h2')).find(e=>e.innerText.includes('Gợi ý theo lựa chọn')); if(!h)return null; let s=h.parentElement;while(s&&!s.querySelector('a'))s=s.parentElement;let rect=e=>{let b=e.getBoundingClientRect();let c=getComputedStyle(e);return {text:e.innerText.slice(0,100),box:[b.x,b.y+scrollY,b.width,b.height],lineHeight:c.lineHeight,fontSize:c.fontSize}}; return {section:rect(s),heading:rect(h),elements:Array.from(s.querySelectorAll('p,a')).map(rect)}}""")
  p.set_viewport_size({'width':1408,'height':844});go('catalog');p.screenshot(path=str(D/'header-desktop-native.png'),clip={'x':0,'y':0,'width':1408,'height':72},animations='disabled');compare('header-desktop','header-desktop.png',D/'header-desktop-native.png')
  save()
 except Exception as e: O['exceptions'].append({'test':'visual','error':str(e)});save()
 for w in (320,390,768,1024,1440):
  for r in ('catalog','collections','search','products/moc','cart','checkout','account','business','content','orders','admin/products'):
   try: sample(r,'anon',w)
   except Exception as e: O['exceptions'].append({'test':f'anon/{w}/{r}','error':str(e)});save()
 try:
  p.set_viewport_size({'width':390,'height':844});go('catalog')
  O['interaction']['catalogTitle']=p.title();p.get_by_role('link',name='Ghế băng Mộc',exact=True).first.focus();p.keyboard.press('Enter');p.wait_for_timeout(450);O['interaction']['pdpFocus']=focus();p.keyboard.press('Tab');O['interaction']['nextTab']=focus()
  go('catalog');O['interaction']['beforeCategory']=live();p.get_by_role('button',name='Ghế sofa',exact=True).click();p.wait_for_timeout(450);O['interaction']['afterCategory']={'live':live(),'focus':focus(),'url':p.url.split('#')[-1]}
  go('products/moc');p.keyboard.press('Tab');O['interaction']['skipBefore']=focus();p.keyboard.press('Enter');p.wait_for_timeout(100);O['interaction']['skipAfter']=focus()
  go('catalog');p.get_by_role('button',name='Mở menu').focus();p.keyboard.press('Enter');p.wait_for_timeout(100);p.keyboard.press('Tab');O['interaction']['menuTab']=focus();p.keyboard.press('Escape');p.wait_for_timeout(100);O['interaction']['menuEscape']=focus()
  go('catalog');p.get_by_role('button',name='Lọc sản phẩm').focus();p.keyboard.press('Enter');p.wait_for_timeout(100);O['interaction']['filterOpen']={'focus':focus(),'dialogs':p.get_by_role('dialog').count()};p.screenshot(path=str(D/'filter-open.png'));O['interaction']['filterTabs']=[]
  for _ in range(8):p.keyboard.press('Tab');O['interaction']['filterTabs'].append(focus())
  p.keyboard.press('Escape');p.wait_for_timeout(150);O['interaction']['filterEscape']=focus()
 except Exception as e:O['exceptions'].append({'test':'keyboard','error':str(e)})
 save()
 try:
  go('admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_timeout(650)
  O['staffLoginHeading']=p.locator('h1').all_inner_texts()
  for w in (320,390,768,1024,1440):
   for r in ('admin/products','admin/orders','admin/aftersales','admin/business','admin/promotions'):
    try:sample(r,'staff',w)
    except Exception as e:O['exceptions'].append({'test':f'staff/{w}/{r}','error':str(e)});save()
 except Exception as e: O['exceptions'].append({'test':'staff login','error':str(e)})
 b.close()
 save()
rows=list(csv.DictReader(open(S/'FIGMA-FRAMES.csv')))
with open(D/'frame-verdicts.csv','w') as f:
 w=csv.writer(f);w.writerow(['module','node_id','frame','verdict','reason'])
 for r in rows:w.writerow([r['module'],r['node_id'],r['frame'],'COMPARED' if r['node_id']=='864:4562' else 'BLOCKED','See results.json' if r['node_id']=='864:4562' else 'No original screenshot'])


