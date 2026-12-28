from playwright.sync_api import sync_playwright
import os, re, json, traceback, hashlib, csv
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r22-address');W=os.environ['QA_WEB_URL']
M={x['node_id']:x for x in csv.DictReader(open('/workspace/shared/grip-private-source-intake/direct-frame-manifest.csv')) if x['owner']=='qa_account'}
results=[]
for m in json.loads((Path('/workspace/shared/grip-qa-results/account-r18-visual/new-raster-manifest.json')).read_text()):M[m['node_id']]=m
class App:
 def __init__(s,b,role=None,route='/account'):
  s.ctx=b.new_context(viewport={'width':1440,'height':900});s.p=s.ctx.new_page();s.p.set_default_timeout(12000);s.net=[];s.p.on('response',lambda r:s.net.append([r.request.method,r.status,r.url.split('/api/v1/')[-1]]) if '/api/v1/' in r.url else None)
  if role:
   s.goto(route);s.p.locator('input[type=email]').first.fill(os.environ['QA_'+role+'_EMAIL']);s.p.locator('input[type=password]').first.fill(os.environ['QA_'+role+'_PASSWORD']);s.click('Đăng nhập');s.p.locator('input[type=password]').first.wait_for(state='hidden',timeout=18000)
 def goto(s,p):s.p.goto(W+'/#'+p);s.p.wait_for_timeout(750)
 def btn(s,t):return s.p.get_by_role('button',name=t,exact=True)
 def click(s,t):s.btn(t).first.click();s.p.wait_for_timeout(650)
 def fill(s,l,t):s.p.get_by_label(l).first.fill(t)
 def wait(s,t):s.p.get_by_text(t,exact=False).filter(visible=True).first.wait_for(timeout=18000)
 def body(s):return s.p.locator('body').inner_text()
 def confirm(s):
  if s.btn('Xác nhận').count():s.click('Xác nhận')
 def links(s):return [(e.inner_text(),e.get_attribute('href')) for e in s.p.get_by_role('link').all() if e.is_visible()]
 def reload(s):s.p.reload();s.p.wait_for_timeout(1000)
def snap(a,id,state):
 m=M[id];w=int(m['native_width']);h=int(m['native_height']);a.p.set_viewport_size({'width':w,'height':h});a.p.wait_for_timeout(950);a.p.evaluate('window.scrollTo(0,0)');a.p.wait_for_timeout(350)
 path=D/(id.replace(':','-')+'.png')
 a.p.screenshot(path=str(path),animations='disabled')
 fp=D/(id.replace(':','-')+'-full.png');a.p.screenshot(path=str(fp),full_page=True,animations='disabled')
 sizes=a.p.evaluate("()=>({width:innerWidth,height:innerHeight,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight})")
 route=re.sub(r'[a-f0-9-]{24,}','SYN-ID',a.p.url.split('#')[-1])
 row={'id':id,'state':state,'route':route,'viewport':[w,h],'sizes':sizes,'screenshot_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'full_sha256':hashlib.sha256(fp.read_bytes()).hexdigest()}
 print('CAPTURE',json.dumps(row,ensure_ascii=False),flush=True);print('VISIBLE',id,a.body()[:2000],flush=True)
 ts=a.p.get_by_text('Tiến trình yêu cầu',exact=True).filter(visible=True)
 if ts.count():
  t=ts.first.evaluate_handle("e=>e.closest('section')||e.parentElement").as_element()
  print('TIMELINE',id,json.dumps({'text':t.inner_text(),'markers':t.evaluate("e=>Array.from(e.querySelectorAll('[aria-current],[aria-selected],[data-current]')).map(x=>[x.innerText,x.getAttribute('aria-current'),x.getAttribute('aria-selected'),x.getAttribute('data-current')])"),'items':t.evaluate("e=>Array.from(e.querySelectorAll('li')).map(x=>[x.innerText,x.getAttribute('class'),x.getAttribute('aria-current')])")},ensure_ascii=False),flush=True)
 results.append(row);(D/'capture-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
def pair(a,ids,state):
 for i in ids:snap(a,i,state)
def run(k,f):
 try:f()
 except Exception as e:print('BLOCKED',k,str(e)[:350],flush=True)


with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);a=App(b,'CUSTOMER');s=App(b,'STAFF','/admin')
 cases=[];obs={};fake_email='qa-r22-checkout-c@example.invalid'
 def ck(k,ok,detail=''):
  row=[k,'PASS' if ok else 'FAIL',detail];cases.append(row);print('CASE',json.dumps(row,ensure_ascii=False),flush=True);(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
 def note(k,d):
  obs[k]=d;print(k,json.dumps(d,ensure_ascii=False),flush=True);(D/'observations.json').write_text(json.dumps(obs,ensure_ascii=False,indent=2))
 def shoot(x,tag):
  x.p.screenshot(path=str(D/(tag+'.png')),full_page=True,animations='disabled');print('SCREEN',tag,hashlib.sha256((D/(tag+'.png')).read_bytes()).hexdigest(),flush=True)
 def get(x,pat):
  paths=[z[2] for z in x.net if z[0]=='GET' and re.fullmatch(pat,z[2])]
  assert paths,'No observed GET '+pat
  return x.p.evaluate("async p=>{let r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1])
 def addr_summary(j):
  return [j[0],[{k:v for k,v in z.items() if k in ['label','address','is_default','default','name']} for z in j[1]]] if isinstance(j[1],list) else [j[0],list(j[1].keys())]
 def own_addresses(app):
  app.goto('/account/delivery');app.p.wait_for_timeout(700);return get(app,r'me/addresses')
 def add_addr(name,contact,address,default):
  a.goto('/account/delivery');a.click('Thêm địa chỉ');a.fill('Tên địa chỉ',name);a.fill('Người nhận và liên hệ',contact);a.p.get_by_label('Địa chỉ',exact=True).fill(address);a.p.get_by_label('Đặt làm mặc định').set_checked(default);a.click('Lưu địa chỉ');a.wait(name)
 def start(app):
  app.goto('/products/moc');app.wait('Ghế băng Mộc');app.click('Thêm vào giỏ');app.goto('/cart');app.wait('Ghế băng Mộc');names=[n for n in ['Tiếp tục','Tiếp tục đặt hàng'] if app.btn(n).count()];assert names;app.click(names[0]);app.p.wait_for_timeout(650)
 def formvalues(app):
  return {k:app.p.get_by_label(k,exact=True).first.input_value() for k in ['Họ tên','Địa chỉ giao hàng','Người nhận (nếu khác người mua)'] if app.p.get_by_label(k,exact=True).count()}
 def snapshot(o):
  fields=['id','code','status','total_vnd','items','customer_name','customer_email','delivery_address','checkout_snapshot','payment_method']
  return {k:o[k] for k in fields if k in o}
 def summary(o):
  q=snapshot(o);return {'sha256':hashlib.sha256(json.dumps(q,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'keys':list(q),'delivery_is_C':q.get('delivery_address')=='303 QA Checkout Only C','captured_email_matches':q.get('customer_email')==fake_email,'name_is_C':q.get('customer_name')=='QA Checkout C','items_count':len(q.get('items',[])),'total_vnd':q.get('total_vnd'),'sku_moc': 'MOC-' in json.dumps(q.get('items',[]),ensure_ascii=False).upper()}
 def test():
  add_addr('QA Default A','QA Contact A 0900000221','101 QA Default A',True);add_addr('QA Saved B','QA Contact B 0900000222','202 QA Selected B',False)
  j=own_addresses(a);note('SAVED_BEFORE',addr_summary(j));shoot(a,'addresses-before')
  ck('two saved entries default A only',j[0]==200 and len(j[1])==2 and any(x.get('label')=='QA Default A' and x.get('is_default',x.get('default')) for x in j[1]))
  start(a);shoot(a,'checkout-default-A');note('CHECKOUT_PREFILL_A',formvalues(a));ck('actual Checkout prefilled saved default A',a.p.get_by_label('Địa chỉ giao hàng',exact=True).input_value()=='101 QA Default A')
  sel=next((e for e in a.p.locator('select:visible').all() if 'QA Saved B' in e.inner_text()),None)
  if sel:
   opt=next(t for t in sel.locator('option').all_text_contents() if 'QA Saved B' in t);sel.select_option(label=opt)
  else:
   target=a.p.get_by_text('QA Saved B',exact=False).filter(visible=True)
   if target.count():target.first.click()
   else:print('CHECKOUT_COPY_CONTROLS',a.p.locator('button,select,input').evaluate_all("es=>es.filter(x=>x.offsetWidth||x.offsetHeight).map(x=>[x.tagName,x.innerText,x.labels?.[0]?.innerText])"),flush=True);raise Exception('Actual choose B control unavailable')
  a.p.wait_for_timeout(500);shoot(a,'checkout-copy-choice')
  if a.btn('Dùng địa chỉ này').count():a.click('Dùng địa chỉ này')
  a.p.wait_for_timeout(700);note('CHECKOUT_COPIED_B',formvalues(a));ck('actual explicit B copy',a.p.get_by_label('Địa chỉ giao hàng',exact=True).input_value()=='202 QA Selected B')
  a.p.get_by_label('Họ tên',exact=True).fill('QA Checkout C');a.p.get_by_label('Email (không bắt buộc)',exact=True).fill(fake_email);a.p.get_by_label('Số điện thoại',exact=True).fill('0900000223');a.p.get_by_label('Người nhận (nếu khác người mua)',exact=True).fill('QA Checkout C');a.p.get_by_label('Địa chỉ giao hàng',exact=True).fill('303 QA Checkout Only C')
  for lab in ['Khu vực nhận hàng','Hình thức nhận hàng','Lịch khả dụng']:
   el=a.p.get_by_label(re.compile('^'+lab))
   if el.count():el.first.select_option(index=1);a.p.wait_for_timeout(650)
  for e in a.p.locator('select:visible').all():
   if not e.input_value():e.select_option(index=1);a.p.wait_for_timeout(500)
  # Confirm separate actual own Account read while draft open; no saved C.
  other=App(b,'CUSTOMER');j2=own_addresses(other);note('SAVED_DURING_CHECKOUT_C',addr_summary(j2));ck('C draft does not mutate A/B before order',addr_summary(j)==addr_summary(j2) and a.p.get_by_label('Địa chỉ giao hàng',exact=True).input_value()=='303 QA Checkout Only C')
  a.click('Tiếp tục thanh toán');a.p.get_by_label('Thanh toán khi nhận hàng',exact=False).first.check()
  for e in a.p.locator('input[type=checkbox]:visible').all():e.check()
  a.click('Xem lại đơn hàng');a.p.wait_for_timeout(750);shoot(a,'checkout-review-C')
  ck('review exact checkout-only C', '303 QA Checkout Only C' in a.body() and 'Thanh toán khi nhận hàng' in a.body())
  assert a.btn('Đặt hàng').is_enabled(),'actual intended local confirmation unavailable'
  # Exactly one ordinary approved local fake COD. Never resubmit after ambiguity.
  a.click('Đặt hàng');a.wait('Đặt hàng thành công');a.p.wait_for_timeout(800);shoot(a,'placed-once');note('PLACEMENT_RESPONSES',[z for z in a.net if z[0]=='POST' and z[2]=='orders'])
  link=a.p.get_by_role('link',name='Xem đơn hàng',exact=True)
  if link.count():link.first.click()
  else:
   opts=[e for e in a.p.get_by_role('link').all() if e.is_visible() and re.search('/orders/[^/?]+$',e.get_attribute('href') or '')]
   if len(opts)==1:opts[0].click()
   else:a.goto('/orders')
  a.p.wait_for_timeout(850)
  if not re.search('/orders/[^/?]+$',a.p.url.split('#')[-1]):
   a.goto('/orders');a.p.wait_for_timeout(650);opts=[e for e in a.p.get_by_role('link').all() if e.is_visible() and re.search('/orders/[^/?]+$',e.get_attribute('href') or '') and 'track' not in (e.get_attribute('href') or '')];assert len(opts)==1;opts[0].click()
  a.wait('CHI TIẾT ĐƠN HÀNG');shoot(a,'order-C-before-delete')
  pth=[z[2] for z in a.net if z[0]=='GET' and re.fullmatch('orders/[^/?]+',z[2])][-1];j3=get(a,r'orders/[^/?]+');assert j3[0]==200;before=j3[1];sm=summary(before);note('PLACED_C_BEFORE_SAFE',sm)
  # Existing purchaser own canonical readback C and email are required for continuation. No arbitrary member-path requirement.
  ck('actual canonical order C and optional email captured',sm['delivery_is_C'] and sm['captured_email_matches'] and sm['sku_moc'] and sm['items_count']==1)
  assert sm['delivery_is_C'] and sm['captured_email_matches'],'Canonical C/email not established; no delete or repeat order'
  print('PRECHANGE_CHECKPOINT_READY',flush=True);a.p.wait_for_timeout(12000)
  # Delete currently default A only via actual target card and guarded confirm, B retained.
  j4=own_addresses(a);note('SAVED_AFTER_ORDER_C',addr_summary(j4));ck('checkout C not implicitly saved and A/B unchanged',addr_summary(j4)==addr_summary(j))
  x=a.p.get_by_text('QA Default A',exact=True).filter(visible=True).first
  row=x.evaluate_handle("""e=>{let n=e;while(n&&n!==document.body){if(n.querySelector('button')&&Array.from(n.querySelectorAll('button')).some(b=>/Xóa/.test(b.innerText||b.getAttribute('aria-label')||'')))return n;n=n.parentElement}return e.parentElement}""").as_element()
  btn=next((b for b in row.query_selector_all('button') if re.search('Xóa',b.inner_text() or b.get_attribute('aria-label') or '')),None);assert btn
  btn.click();a.p.wait_for_timeout(500);d=a.p.get_by_role('dialog');assert d.count() and 'QA Default A' in d.inner_text()
  note('DEFAULT_DELETE_CONFIRM_TEXT',d.inner_text());shoot(a,'default-A-delete-confirm');a.click('Xóa thông tin');a.reload()
  j5=get(a,r'me/addresses');note('SAVED_AFTER_DEFAULT_DELETE',addr_summary(j5));ck('default A removed only, B retained',j5[0]==200 and len(j5[1])==1 and j5[1][0].get('label')=='QA Saved B' and j5[1][0].get('address')=='202 QA Selected B')
  no_default=not any(z.get('is_default',z.get('default')) for z in j5[1]);ck('no implicit default replacement',no_default)
  # Fresh own session, ordinary Account orders and canonical historical order without guessing path.
  fresh=App(b,'CUSTOMER');j6=own_addresses(fresh);note('FRESH_SAVED_AFTER_DELETE',addr_summary(j6));ck('fresh Account same saved B and no default',addr_summary(j6)==addr_summary(j5) and no_default)
  fresh.goto('/orders');fresh.p.wait_for_timeout(650);opts=[e for e in fresh.p.get_by_role('link').all() if e.is_visible() and re.search('/orders/[^/?]+$',e.get_attribute('href') or '') and 'track' not in (e.get_attribute('href') or '')];assert len(opts)==1;opts[0].click();fresh.wait('CHI TIẾT ĐƠN HÀNG');shoot(fresh,'order-C-after-default-delete');k=get(fresh,r'orders/[^/?]+');assert k[0]==200
  sm2=summary(k[1]);note('PLACED_C_AFTER_SAFE',sm2);ck('historical placed C, email, SKU and total exact unchanged',snapshot(before)==snapshot(k[1]))
  # Fresh Checkout can select B, but no silent default prefill. No second order.
  start(fresh);shoot(fresh,'fresh-checkout-after-default-delete');val=formvalues(fresh);note('FRESH_CHECKOUT_NO_DEFAULT',val)
  ck('fresh Checkout no arbitrary surviving B prefill',val.get('Địa chỉ giao hàng','')=='')
  j7=own_addresses(fresh);note('SAVED_AFTER_FRESH_CHECKOUT',addr_summary(j7));ck('fresh checkout initiation does not mutate Account saved B/default',addr_summary(j7)==addr_summary(j6))
 run('R22 actual saved default deletion and canonical historical copy isolation',test)
