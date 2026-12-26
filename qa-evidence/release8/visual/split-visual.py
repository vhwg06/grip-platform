import os,json,re,datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r5');B=os.environ['QA_WEB_URL'].rstrip('/')
O={'candidate':'c77dfa8019f375379ccb747024e72a135740a651','customer':[],'staff':[],'actions':[],'exceptions':[]}
def save():(D/'split-visual.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
fixture=os.environ.get('QA_FIXTURE_JSON','{}')
if not fixture.startswith('{'):fixture=Path(fixture).read_text()
f=json.loads(fixture);order=f['order_id'];ref=f.get('reference') or f.get('order_reference')
O['fixture']={'order_id':order,'reference':ref}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);O['browser']=b.version
 ctx=b.new_context(viewport={'width':390,'height':844},locale='vi-VN');p=ctx.new_page();p.set_default_timeout(5000)
 def go(p,r):p.goto(B+'/#/'+r);p.wait_for_timeout(450)
 def snap(p):return re.sub(r'(textbox "(?:Mật khẩu[^"]*|Password[^"]*)":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def capture(p,w,role,state):
  p.set_viewport_size({'width':w,'height':844});p.wait_for_timeout(150)
  # Individual visible actionable boxes checked, excluding off-screen outside vertical viewport and element types within scroll viewport.
  js="""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,title:document.title,
  h1:[...document.querySelectorAll('h1')].filter(e=>e.getBoundingClientRect().height).map(e=>e.innerText),
  sku:[...document.querySelectorAll('body *')].filter(e=>e.childElementCount===0&&(/MOC-(NATURAL|DARK)/.test(e.innerText||''))).map(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return {text:e.innerText,box:[r.x,r.y,r.width,r.height],scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,color:s.color,font:s.fontSize,whiteSpace:s.whiteSpace}}),
  offscreen:[...document.querySelectorAll('button,a,input,select,textarea')].filter(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.height&&r.width&&s.visibility==='visible'&&r.bottom>0&&r.top<innerHeight&&(r.right>innerWidth+1||r.left< -1)&&!e.matches('a[href="#grip-main"]')}).map(e=>({text:(e.innerText||e.getAttribute('aria-label')||'').slice(0,90),left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right}))})"""
  s=p.evaluate(js);s.update({'role':role,'state':state,'main':p.get_by_role('main').count(),'ax':snap(p)[:26000],'nameless':{r:p.get_by_role(r,name='',exact=True).count() for r in ('button','link','textbox','combobox','checkbox','radio')}})
  p.screenshot(path=str(D/f'{role}-{state}-{w}.png'),full_page=True,animations='disabled')
  O[role].append(s);save()
 def act_staff(label):
  l=p.get_by_role('button',name=label,exact=True)
  if not l.count():return False
  l.first.click();p.wait_for_timeout(200)
  c=p.get_by_role('button',name='Xác nhận',exact=True)
  if c.count():c.last.click()
  p.wait_for_timeout(700);O['actions'].append({'button':label,'ax':snap(p)[:16000]});save();return True
 try:
  go(p,'account');O['customerInitial']=snap(p)
  p.get_by_label('Email',exact=True).fill(os.environ['QA_CUSTOMER_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
  p.get_by_role('heading',name='Đăng nhập',exact=True).wait_for(state='detached',timeout=12000)
  go(p,'orders/'+str(order))
  O['customerOrder']=snap(p);save()
  for w in (320,390,768,1440):capture(p,w,'customer','initial')
 except Exception as e:O['exceptions'].append({'context':'customer','error':str(e)});save()
 sctx=b.new_context(viewport={'width':1440,'height':900},locale='vi-VN');s=sctx.new_page();s.set_default_timeout(5000)
 # staff auth must not be snapshotted until login leaves password form.
 try:
  go(s,'admin/orders');s.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);s.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);s.get_by_role('button',name='Đăng nhập',exact=True).click();s.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
  s.get_by_role('link',name=re.compile(re.escape(ref))).first.click();s.wait_for_timeout(450)
  O['staffOrder']=snap(s);save()
  for w in (320,390,768,1440):capture(s,w,'staff','initial')
  # Actual staff controls: separate confirm and group action in observed fixture.
  def click_action(label):
   l=s.get_by_role('button',name=label,exact=True)
   if not l.count():return False
   l.first.click();s.wait_for_timeout(200)
   c=s.get_by_role('button',name='Xác nhận',exact=True)
   if c.count():c.last.click()
   s.wait_for_timeout(650);O['actions'].append({'button':label,'ax':snap(s)[:18000]});save();return True
  if click_action('Đã xác nhận'):
   click_action('Đang vận chuyển');click_action('Hoàn thành')
   for w in (320,390,768,1440):capture(s,w,'staff','mixed')
   go(p,'orders/'+str(order));p.reload();p.wait_for_timeout(650)
   for w in (320,390,768,1440):capture(p,w,'customer','mixed')
  O['staffFinalControls']=s.get_by_role('button').all_text_contents()
 except Exception as e:O['exceptions'].append({'context':'staff','error':str(e)});save()
 b.close();save()
