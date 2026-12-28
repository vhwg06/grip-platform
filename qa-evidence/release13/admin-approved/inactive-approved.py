import os,json,pathlib
from playwright.sync_api import sync_playwright
W=os.environ['QA_WEB_URL']; A=os.environ['QA_API_URL'];D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r13-approved');events=[];cases=[]
NAME='QA R13 Disposable Inactive Studio'
def note(n,status,actual):
 row=dict(case=n,status=status,actual=actual);cases.append(row);print(n,status,str(actual)[:1000],flush=True)
def chk(n,ok,actual):note(n,'PASS' if ok else 'FAIL',actual)
def body(p):return p.locator('body').inner_text()
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(1100)
def login(p,key,entry):
 nav(p,entry)
 p.locator('input[type=email]').fill(os.environ['QA_'+key+'_EMAIL'])
 p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_timeout(1450)
def cap(r):
 if '/api/v1/' in r.url and 'membership' in r.url and 'session' not in r.url:
  try:j=r.json()
  except:j=None
  # All observed product records in isolated fixture are synthetic; no session or secret headers.
  events.append(dict(method=r.request.method,path=r.url.split('/api/v1')[-1],status=r.status,response=j))
def latest(path):
 return next(x['response'] for x in reversed(events) if x['path']==path and x['method']=='GET' and x['status']==200)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 own=b.new_context(viewport={'width':1440,'height':900});p=own.new_page();p.set_default_timeout(5000);p.on('response',cap)
 st=b.new_context(viewport={'width':1440,'height':900});s=st.new_page();s.set_default_timeout(5000);s.on('response',cap)
 try:
  login(s,'STAFF','admin/products');nav(s,'admin/membership')
  prior=latest('/admin/membership/businesses')
  print('INITIAL STAFF',body(s),flush=True)
  if any(x.get('name')==NAME for x in prior):raise ValueError('Existing disposable name collision; stop')
  login(p,'CUSTOMER','account');nav(p,'account/membership')
  print('OWNER INITIAL',body(p),flush=True)
  # Owner's ordinary create form, only the new named synthetic profile.
  field=p.get_by_label('Tên doanh nghiệp mới',exact=True)
  if not field.count():
   trigger=p.get_by_role('button',name='Tạo hồ sơ doanh nghiệp',exact=True)
   if trigger.count()!=1:raise ValueError('No unique ordinary create control; stop')
   trigger.click();p.wait_for_timeout(500)
  print('CREATE FORM',body(p),flush=True)
  print('CREATE CONTROLS',p.locator('input:visible,button:visible').evaluate_all('(es)=>es.map(e=>[e.tagName,e.labels?.[0]?.innerText,e.placeholder,e.innerText])'),flush=True)
  field=p.get_by_label('Tên doanh nghiệp mới',exact=True)
  if field.count()!=1:
   field=p.get_by_placeholder('Tên doanh nghiệp',exact=True)
  if field.count()!=1:raise ValueError('No unique named ordinary business field; stop')
  field.fill(NAME)
  available=p.locator('button:visible').all_text_contents()
  print('BUTTONS',available,flush=True)
  names=[n for n in ['Tạo doanh nghiệp','Tạo hồ sơ doanh nghiệp','Tạo hồ sơ'] if n in available]
  if len(names)!=1:raise ValueError('No unique ordinary create submission; stop')
  p.get_by_role('button',name=names[0],exact=True).click();p.wait_for_timeout(900)
  print('AFTER CREATE',body(p),flush=True)
  s.reload();s.wait_for_timeout(1000);rows=latest('/admin/membership/businesses')
  new=next((x for x in rows if x.get('name')==NAME),None)
  if new is None:raise ValueError('New synthetic business not created; stop')
  chk('new synthetic business active',new['status']=='active' and new['id'] not in [x['id'] for x in prior],new)
  if new['status']!='active':raise ValueError('Unexpected state; stop')
  p.reload();p.wait_for_timeout(1100)
  print('OWNER UPDATED',body(p),flush=True)
  # Deactivate only when exact own newly named profile is unambiguous in visible owner UI.
  label=p.get_by_text(NAME,exact=True)
  if label.count()!=1:
   raise ValueError('Cannot uniquely identify new business in owner UI; stop')
  # An actual visible button associated with an ancestor section that contains no prior business name.
  safe=label.evaluate('(e)=>{while(e&&e.tagName!=="BODY"){let bs=[...e.querySelectorAll("button")].filter(b=>b.innerText==="Ngừng hoạt động doanh nghiệp"&&b.getBoundingClientRect().width>0);if(bs.length===1)return {tag:e.tagName,text:e.innerText};e=e.parentElement}return null}')
  print('DEACTIVATION SCOPE',safe,flush=True)
  if not safe or any(x.get('name','') in safe['text'] for x in prior if x.get('name')) or p.get_by_role('button',name='Ngừng hoạt động doanh nghiệp',exact=True).count()!=1:
   raise ValueError('Cannot unambiguously scope action to new disposable profile; stop')
  p.get_by_role('button',name='Ngừng hoạt động doanh nghiệp',exact=True).click();p.wait_for_timeout(650)
  print('AFTER DEACTIVATE CONTROL',body(p),flush=True)
  # Some ordinary UI uses confirmation; inspect actual visible text and use only unambiguous explicit control.
  dialogs=p.get_by_role('dialog')
  if dialogs.count()==1:
   dia=dialogs.first;dt=dia.inner_text();print('DIALOG',dt,flush=True)
   if NAME not in dt and 'Ngừng hoạt động' not in dt:raise ValueError('Unexpected dialog; stop')
   buttons=[x for x in dia.get_by_role('button').all_text_contents() if x.strip() in ('Xác nhận','Ngừng hoạt động','Ngừng hoạt động doanh nghiệp')]
   if len(buttons)!=1:raise ValueError('No unique confirmation; stop')
   dia.get_by_role('button',name=buttons[0].strip(),exact=True).click();p.wait_for_timeout(850)
  else:
   confirm=p.get_by_role('button',name='Xác nhận',exact=True)
   if confirm.count()==1 and 'Ngừng hoạt động' in body(p):
    confirm.click();p.wait_for_timeout(850)
  s.reload();s.wait_for_timeout(1000);rows=latest('/admin/membership/businesses')
  item=next((x for x in rows if x['id']==new['id']),None)
  chk('raw inactive enum',item is not None and item.get('status')=='inactive',item)
  chk('prior businesses unchanged',all(any(y==x for y in rows) for x in prior),{'prior':prior,'current':rows})
  if not item or item.get('status')!='inactive':raise ValueError('No confirmed inactive state; no further mutations')
  for w in [1440,390]:
   s.set_viewport_size({'width':w,'height':900});nav(s,'admin/membership')
   s.get_by_placeholder('Tên doanh nghiệp').fill(NAME);s.wait_for_timeout(500)
   txt=body(s);g=s.evaluate('()=>({width:innerWidth,scroll:document.documentElement.scrollWidth})')
   # Match localized status as actual words; never infer separately from member roles.
   zh=any(x in txt for x in ['Ngừng hoạt động','Không hoạt động','Đã ngừng hoạt động'])
   chk('inactive list '+str(w),NAME in txt and zh and 'inactive' not in txt.replace(NAME,''),{'body':txt,'geometry':g})
   s.screenshot(path=str(D/('inactive-list-'+str(w)+'.png')),full_page=True)
   s.get_by_role('link',name=NAME,exact=True).click();s.wait_for_timeout(850)
   txt=body(s);g=s.evaluate('()=>({width:innerWidth,scroll:document.documentElement.scrollWidth})')
   zh=any(x in txt for x in ['Ngừng hoạt động','Không hoạt động','Đã ngừng hoạt động'])
   chk('inactive detail '+str(w),NAME in txt and zh and 'chỉ đọc' in txt and 'QA Customer · Chủ sở hữu' in txt,{'body':txt,'geometry':g})
   s.screenshot(path=str(D/('inactive-detail-'+str(w)+'.png')),full_page=True)
  detail=latest('/admin/membership/businesses/'+new['id'])
  chk('detail canonical enums',detail['business']['status']=='inactive' and any(x['role']=='owner' for x in detail['members']),detail)
  # Staff trace and ordinary owner separated through already observed read-only route.
  nav(p,'admin/membership')
  records=own.request.get(A+'/admin/membership/businesses');one=own.request.get(A+'/admin/membership/businesses/'+new['id'])
  chk('ordinary owner separate internal staff views',records.status in (401,403) and one.status in (401,403) and NAME not in body(p),dict(list_status=records.status,detail_status=one.status,body=body(p)))
 except Exception as e:
  note('remaining inactive workflow','BLOCKED',str(e))
 (D/'inactive-result.json').write_text(json.dumps({'release':'62817142841b09a52be9623484fde964145579b5','tree':'1a89cd9472d0e8376080d67a1ae7baf972cd98d7','cases':cases,'observed':events},indent=2,ensure_ascii=False))

