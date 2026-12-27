import os,json,pathlib
from playwright.sync_api import sync_playwright
W=os.environ['QA_WEB_URL']; A=os.environ['QA_API_URL']; D=pathlib.Path('/workspace/shared/grip-qa-results/admin-r13')
cases=[];observed=[]
def nav(p,r):p.goto(W+'/#/'+r);p.wait_for_timeout(1300)
def body(p):return p.locator('body').inner_text()
def note(name,status,expected,actual):
 d=dict(case=name,status=status,expected=expected,actual=actual);cases.append(d);print(name,status,str(actual)[:700],flush=True)
def check(name,ok,expected,actual):note(name,'PASS' if ok else 'FAIL',expected,actual)
def login(p,key,entry):
 nav(p,entry)
 p.locator('input[type=email]').fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_timeout(1500)
def shape(p):return p.evaluate('()=>({inner:innerWidth,scroll:document.documentElement.scrollWidth})')
def cap(r):
 if r.request.method=='GET' and '/api/v1/' in r.url and ('membership' in r.url or 'businesses' in r.url) and 'session' not in r.url:
  try:j=r.json()
  except:j=None
  observed.append(dict(path=r.url.split('/api/v1')[-1],status=r.status,response=j))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':1440,'height':1000});p=ctx.new_page();p.on('response',cap);p.set_default_timeout(6000)
 login(p,'STAFF','admin/products');nav(p,'admin/membership')
 rows=next(x['response'] for x in observed if x['path']=='/admin/membership/businesses' and x['status']==200)
 model=next(x for x in rows if x['name']=='QA Three Member Studio')
 id=model['id'];detailpath='/admin/membership/businesses/'+id;route='admin/membership/'+id
 for w in [1440,390]:
  p.set_viewport_size({'width':w,'height':900});nav(p,'admin/membership')
  txt=body(p);check(f'MEM04 list active {w}',model['name'] in txt and 'Hoạt động' in txt and '3 thành viên' in txt and not 'status: active' in txt,'Vietnamese current business active label and count',{'body':txt,'geometry':shape(p)})
  p.screenshot(path=str(D/f'staff-list-{w}.png'),full_page=True)
  field=p.get_by_placeholder('Tên doanh nghiệp')
  field.fill('QA Three Member Studio');p.wait_for_timeout(600)
  exact=body(p);field.fill('QA No Such Business R13');p.wait_for_timeout(600);nomatch=body(p)
  field.fill('QA Three Member Studio');p.wait_for_timeout(600)
  check(f'MEM04 exact business-name search {w}',model['name'] in exact and model['name'] not in nomatch and model['name'] in body(p),'Exact known name found and no-match removed; recovery restores row',{'matched':model['name'] in exact,'no_match':nomatch,'restored':model['name'] in body(p)})
  p.get_by_role('link',name=model['name'],exact=True).click();p.wait_for_timeout(900)
  txt=body(p);buttons=p.locator('button:visible,input:visible,select:visible').evaluate_all('(es)=>es.map(e=>[e.tagName,e.innerText,e.getAttribute("aria-label")])')
  check(f'MEM04 staff detail roles {w}',all(t in txt for t in ['QA Customer · Chủ sở hữu','QA Other Customer · Quản trị viên','QA Third Customer · Thành viên','Hoạt động','chỉ đọc']) and not any('owner'==x.strip() or 'admin'==x.strip() or 'member'==x.strip() for x in txt.splitlines()),'Vietnamese labels for canonical three roles, active and read-only',{'body':txt,'geometry':shape(p),'controls':buttons})
  check(f'MEM04 no staff membership mutation controls {w}',not any(x[0] in ['INPUT','SELECT'] or (x[0]=='BUTTON' and x[1] not in ['Đăng xuất']) for x in buttons),'No unrestricted membership role editor, invitation or status action on staff detail',buttons)
  p.screenshot(path=str(D/f'staff-detail-{w}.png'),full_page=True)
 detail=next(x['response'] for x in reversed(observed) if x['path']==detailpath and x['status']==200)
 roles={x['display_name']:x['role'] for x in detail['members']}
 check('MEM04 raw API canonical enums',model.get('status')=='active' and detail['business'].get('status')=='active' and roles=={'QA Customer':'owner','QA Other Customer':'admin','QA Third Customer':'member'},'API raw business state active and member roles owner/admin/member; UI localization only',{'list':model,'detail':detail})
 if not any(x.get('status')=='inactive' for x in rows):note('MEM04 inactive business status','BLOCKED','Inactive existing business fixture must be observable; no new status mutation','Fixture lists only active business; no existing inactive record')
 note('MEM04 member status','BLOCKED' if any('status' not in x for x in detail['members']) else 'OBSERVED','Separate member status only if DTO contains canonical status',{'member_keys':[sorted(x.keys()) for x in detail['members']]})
 # Existing actual ordinary member/customer identities; no invite or changes.
 for key,role,display in [('CUSTOMER','Chủ sở hữu','QA Customer'),('OTHER','Quản trị viên','QA Other Customer'),('THIRD','Thành viên','QA Third Customer')]:
  c=b.new_context(viewport={'width':390,'height':900});q=c.new_page();q.set_default_timeout(6000);q.on('response',cap)
  try:
   login(q,key,'account')
   print('ACCOUNT',key,q.url,body(q),flush=True)
   links=q.locator('a:visible').evaluate_all('(es)=>es.map(e=>[e.innerText,e.getAttribute("href")])')
   print('ACCOUNT LINKS',key,links,flush=True)
   entry=q.get_by_role('link',name='Doanh nghiệp',exact=True)
   if not entry.count():
    entry=q.get_by_role('link',name='Doanh nghiệp',exact=False)
   if entry.count():entry.first.click();q.wait_for_timeout(950)
   txt=body(q);print('BUSINESS',key,q.url,txt,flush=True)
   # If account page has one business card, use the actual visible named card/link.
   link=q.get_by_role('link',name=model['name'],exact=False)
   if link.count():link.first.click();q.wait_for_timeout(700)
   txt=body(q)
   check('ordinary '+key+' own membership',model['name'] in txt and role in txt,'Existing named synthetic account can see its own business and correct role',{'body':txt,'path':q.url.split('#')[-1]})
   if key=='THIRD':
    actions=q.locator('button:visible,input:visible,select:visible').evaluate_all('(es)=>es.map(e=>[e.tagName,e.innerText,e.getAttribute("aria-label")])')
    note('ordinary Member control projection','PASS' if not any('Mời thành viên' in str(x) or 'Xóa thành viên' in str(x) or 'Chuyển quyền' in str(x) for x in actions) else 'FAIL','Member no management action on observed business surface',actions)
   q.screenshot(path=str(D/f'customer-{key}-membership.png'),full_page=True)
   # Normal staff route navigation by existing user, no mutation/probing.
   nav(q,'admin/membership');txt=body(q)
   r=c.request.get(A+'/admin/membership/businesses')
   ri=c.request.get(A+detailpath)
   check('ordinary '+key+' separate admin route',r.status in (401,403) and ri.status in (401,403) and model['name'] not in txt,'Ordinary business membership does not yield GRIP internal admin access',{'staff_list_status':r.status,'staff_detail_status':ri.status,'body':txt})
  except Exception as e:note('ordinary '+key+' access','BLOCKED','Normal account/member route',str(e))
  finally:c.close()
 (D/'members-r13-result.json').write_text(json.dumps({'release':'62817142841b09a52be9623484fde964145579b5','tree':'1a89cd9472d0e8376080d67a1ae7baf972cd98d7','fixture':'members','cases':cases,'observed':observed},ensure_ascii=False,indent=2))
