from playwright.sync_api import sync_playwright
import os, re, json, traceback, hashlib, csv
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r22-membership');W=os.environ['QA_WEB_URL']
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
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);owner=App(b,'CUSTOMER');buyer=App(b,'THIRD');staff=App(b,'STAFF','/admin')
 cases=[];state={};aliases={}
 def ck(k,ok,detail=''):
  row=[k,'PASS' if ok else 'FAIL',detail];cases.append(row);print('CASE',json.dumps(row,ensure_ascii=False),flush=True);(D/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
 def redact(v):
  if isinstance(v,dict):return {k:redact(z) for k,z in v.items() if not re.search('email|phone|address|token|password|contact|recipient',k,re.I)}
  if isinstance(v,list):return [redact(x) for x in v]
  if isinstance(v,str):
   if re.fullmatch('[a-fA-F0-9-]{24,}',v):
    if v not in aliases:aliases[v]='SYN-ID-'+str(len(aliases)+1)
    return aliases[v]
   return re.sub(r'[a-fA-F0-9-]{24,}',lambda m:redact(m.group(0)),v)
  return v
 def evidence(k,d):
  state[k]=redact(d);print(k,json.dumps(state[k],ensure_ascii=False),flush=True);(D/'observations.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
 def shoot(x,tag):
  x.p.screenshot(path=str(D/(tag+'.png')),full_page=True,animations='disabled');print('SCREEN',tag,hashlib.sha256((D/(tag+'.png')).read_bytes()).hexdigest(),flush=True)
 def observed_get(x,pat):
  paths=[z[2] for z in x.net if z[0]=='GET' and re.fullmatch(pat,z[2])]
  if not paths:raise Exception('No actual observed normal GET for '+pat)
  j=x.p.evaluate("async p=>{let r=await fetch('/api/v1/'+p,{credentials:'include'});return [r.status,await r.json()]}",paths[-1]);return j
 def project_own(obj):
  # Only purchase-time historical commercial/business/quote fields; explicitly no buyer contacts.
  keys=['id','order_ref','number','status','total_vnd','items','business','business_context','business_ref','quote','quotation','quotation_ref','buyer_account_id','account_id','member_id','acting_member_id','acting_account_id','checkout_snapshot','commercial_snapshot']
  out={k:obj[k] for k in keys if k in obj}
  if isinstance(out.get('checkout_snapshot'),dict):
   ss=out['checkout_snapshot'];out['checkout_snapshot']={k:ss[k] for k in ss if any(q in k.lower() for q in ['business','member','buyer_account','quote','commercial','handoff','line','total','price','promotion'])}
  def collect_email(v,path=''):
   vals={}
   if isinstance(v,dict):
    for key,value in v.items():
     pp=path+'.'+key
     if 'email' in key.lower() and isinstance(value,str):vals[pp]=value
     elif isinstance(value,(dict,list)):vals.update(collect_email(value,pp))
   elif isinstance(v,list):
    for i,z in enumerate(v):vals.update(collect_email(z,path+'.'+str(i)))
   return vals
  out['__captured_email_fields']=collect_email(obj)
  return out
 def stable_hash(proj):
  return hashlib.sha256(json.dumps(proj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
 def summarize(proj):
  def find(v,kword,p=''):
   out=[]
   if isinstance(v,dict):
    for k,z in v.items():
     q=p+'.'+k
     if kword in k.lower():out.append(q)
     out+=find(z,kword,q)
   elif isinstance(v,list):
    for i,z in enumerate(v):out+=find(z,kword,p+'.'+str(i))
   return out
  j=json.dumps(proj,ensure_ascii=False)
  return {'sha256':stable_hash(proj),'keys':list(proj.keys()),'business_name_present':'QA Three Member Studio' in j,'sku_present':'MOC-DARK' in j.upper(),'total_vnd':proj.get('total_vnd'),'member_field_paths':find(proj,'member'),'business_field_paths':find(proj,'business'),'quote_field_paths':find(proj,'quote')+find(proj,'quotation'),'captured_email_field_paths':list(proj.get('__captured_email_fields',{})),'captured_email_matches_synthetic':os.environ['QA_THIRD_EMAIL'] in proj.get('__captured_email_fields',{}).values()}
 def quote():
  buyer.goto('/account/membership');buyer.wait('QA Three Member Studio');ck('buyer current authorized member and read-only membership','Thành viên' in buyer.body() and buyer.btn('Mời thành viên').count()==0)
  owner.goto('/account/membership');owner.wait('QA Three Member Studio');ck('owner valid role and current management','Chủ sở hữu' in owner.body() and owner.btn('Mời thành viên').count()==1)
  evidence('BEFORE_BUYER_MEMBERSHIP',observed_get(buyer,r'membership/businesses'));shoot(buyer,'member-before')
  buyer.goto('/business/new?type=planning')
  for k,v in [('Nhu cầu chính','QA R22 Historical Business Purchase'),('Yêu cầu chi tiết','QA isolated synthetic membership history'),('Không gian / mục đích sử dụng','QA workspace'),('Số lượng / quy mô','1'),('Ngân sách dự kiến','5000000'),('Liên hệ ưu tiên','In-app QA only')]:buyer.fill(k,v)
  buyer.click('Gửi yêu cầu');buyer.wait('Đã tiếp nhận yêu cầu')
  staff.goto('/admin/business');staff.wait('QA R22 Historical Business Purchase');opts=[e for e in staff.p.get_by_role('link').all() if e.is_visible() and '/admin/business/' in (e.get_attribute('href') or '')];opts[0].click();staff.wait('QA R22 Historical Business Purchase')
  staff.fill('Tóm tắt đề xuất','QA R22 actual historical quote');staff.fill('Số lượng','1')
  opts=staff.p.get_by_label('Phiên bản đang bán').locator('option').all_text_contents();opt=next((v for v in opts if 'Mộc' in v and 'Gỗ tối' in v),opts[0]);staff.p.get_by_label('Phiên bản đang bán').select_option(label=opt)
  staff.click('Thêm vào đề xuất');staff.click('Lưu đề xuất nháp');staff.click('Chia sẻ đề xuất');staff.confirm();staff.p.get_by_label('Phiên bản đề xuất').select_option(index=1);staff.fill('Hiệu lực đến','2028-12-31T10:30');staff.click('Lưu báo giá nháp');staff.click('Phát hành báo giá');staff.confirm()
  buyer.goto('/business');buyer.wait('QA R22 Historical Business Purchase')
  links=[x for x in buyer.p.get_by_role('link').all() if x.is_visible() and '/business/request/' in (x.get_attribute('href') or '')];links[0].click();buyer.wait('Chấp nhận báo giá');shoot(buyer,'quote-issued')
  buyer.click('Chấp nhận báo giá');buyer.confirm();buyer.wait('Tiếp tục mua từ báo giá');shoot(buyer,'quote-accepted')
  buyer.click('Tiếp tục mua từ báo giá');buyer.wait('Từ báo giá');shoot(buyer,'handoff-cart');ck('accepted quote actual current business handoff','QA Three Member Studio' in buyer.body() and 'Ghế băng Mộc' in buyer.body())
  # No external payment or shipment; disposable local COD only.
  buyer.click('Tiếp tục');buyer.p.wait_for_timeout(650);print('DELIVERY_CONTROLS',buyer.p.locator('input,select,textarea,button').evaluate_all("es=>es.filter(x=>x.offsetWidth||x.offsetHeight).map(x=>[x.tagName,x.type,x.innerText?.slice(0,100),x.labels?.[0]?.innerText])"),flush=True)
  for e in buyer.p.locator('input:visible,textarea:visible').all():
   label=str(e.evaluate("x=>[x.type,x.labels?.[0]?.innerText]")).lower()
   if 'họ tên' in label or 'họ và tên' in label or 'người nhận' in label:e.fill('QA R22 Synthetic Member')
   elif 'điện thoại' in label:e.fill('0900000022')
   elif 'địa chỉ' in label:e.fill('QA 22 sandbox avenue')
   elif e.get_attribute('type')=='email':e.fill(os.environ['QA_THIRD_EMAIL'])
  for lab in ['Khu vực nhận hàng','Hình thức nhận hàng','Lịch giao nhận','Khung giờ giao nhận','Ngày giao hàng']:
   f=buyer.p.get_by_label(re.compile('^'+lab))
   if f.count():
    el=f.first;labels=el.locator('option').all_text_contents();idx=2 if lab=='Hình thức nhận hàng' else 1
    el.select_option(index=idx);buyer.p.wait_for_timeout(750)
  for i in range(buyer.p.locator('select:visible').count()):
   e=buyer.p.locator('select:visible').nth(i)
   if not e.input_value():e.select_option(index=1);buyer.p.wait_for_timeout(600)
  print('CHECKOUT_VISIBLE',buyer.body()[:2500],flush=True);shoot(buyer,'checkout-delivery')
  nexts=[n for n in ['Tiếp tục thanh toán','Tiếp tục'] if buyer.btn(n).count()]
  assert nexts,'No actual normal buyer continuation'
  buyer.click(nexts[0]);buyer.p.wait_for_timeout(650);print('PAYMENT_CONTROLS',buyer.p.locator('input,select,textarea,button').evaluate_all("es=>es.filter(x=>x.offsetWidth||x.offsetHeight).map(x=>[x.tagName,x.type,x.innerText?.slice(0,100),x.labels?.[0]?.innerText])"),flush=True)
  for e in buyer.p.locator('input[type=radio]:visible').all():
   if any(v in str(e.evaluate("x=>[x.value,x.labels?.[0]?.innerText]")).lower() for v in ['cod','khi nhận']):e.check()
  for e in buyer.p.locator('input[type=checkbox]:visible').all():e.check()
  nexts=[n for n in ['Xem lại đơn hàng','Kiểm tra đơn hàng','Tiếp tục'] if buyer.btn(n).count()]
  assert nexts,'No actual normal payment continuation'
  buyer.click(nexts[0]);buyer.p.wait_for_timeout(700);print('CHECKOUT_REVIEW',buyer.body()[:2800],flush=True);shoot(buyer,'checkout-review')
  for e in buyer.p.locator('input[type=checkbox]:visible').all():e.check()
  print('FINAL_CONTROLS',buyer.p.locator('button:visible').all_text_contents(),flush=True)
  choices=[n for n in ['Xác nhận đặt hàng','Đặt hàng','Xác nhận & đặt hàng'] if buyer.btn(n).count() and buyer.btn(n).is_enabled()]
  assert choices,'actual intended synthetic COD confirm unavailable'
  # Exactly one ordinary placement; never repeat even if UI readback ambiguous.
  buyer.click(choices[0]);buyer.wait('Đặt hàng thành công');buyer.p.wait_for_timeout(900);shoot(buyer,'placed-once')
  print('ACTUAL_SUCCESS_LINKS',[(x.inner_text(),redact(x.get_attribute('href') or '')) for x in buyer.p.get_by_role('link').all() if x.is_visible()],flush=True)
  evidence('PLACEMENT_RESPONSES',[z for z in buyer.net if z[0]=='POST' and 'orders' in z[2]])
  # Current exact actual receipt label Xem đơn hàng. If changed, use observed own order link or normal Account order listing, never resubmit.
  candidates=[x for x in buyer.p.get_by_role('link').all() if x.is_visible() and re.search(r'/orders/[^/?]+',x.get_attribute('href') or '')]
  if candidates:candidates[0].click()
  else:
   button=buyer.p.get_by_role('button',name='Xem đơn hàng',exact=True)
   link=buyer.p.get_by_role('link',name='Xem đơn hàng',exact=True)
   if link.count():link.first.click()
   elif button.count():button.first.click()
   else:buyer.goto('/orders')
  buyer.p.wait_for_timeout(900)
  if not re.search(r'/orders/[^/?]+$',buyer.p.url.split('#')[-1]):
   buyer.goto('/orders');buyer.p.wait_for_timeout(900);opts=[x for x in buyer.p.get_by_role('link').all() if x.is_visible() and re.search(r'/orders/[^/?]+$',x.get_attribute('href') or '') and 'track' not in (x.get_attribute('href') or '')]
   print('ACTUAL_OWN_ORDER_LINKS_COUNT',len(opts),flush=True)
   if len(opts)!=1:raise Exception('Canonical one own order link not verified; stop, no mutation or duplicate placement')
   opts[0].click()
  buyer.p.wait_for_timeout(1100);buyer.wait('CHI TIẾT ĐƠN HÀNG');shoot(buyer,'historical-own-order-before')
  j=observed_get(buyer,r'orders/[^/?]+');assert j[0]==200
  raw=j[1];proj=project_own(raw);summary=summarize(proj);evidence('ORDER_BEFORE_SAFE_SUMMARY',summary);evidence('ORDER_TOP_LEVEL_KEYS',list(raw.keys()))
  ck('actual canonical own historical order business+member+quote+SKU+total captured',summary['business_name_present'] and summary['sku_present'] and summary['total_vnd']==3190000 and bool(summary['member_field_paths']) and bool(summary['quote_field_paths']))
  ck('captured synthetic member checkout email present',summary['captured_email_matches_synthetic'])
  assert summary['business_name_present'] and summary['sku_present'] and summary['total_vnd']==3190000 and bool(summary['member_field_paths']) and bool(summary['quote_field_paths']),'Missing exact pre-change snapshot; stop/no mutation'
  print('PRECHANGE_CHECKPOINT_READY',flush=True)
  buyer.p.wait_for_timeout(10000)
  return proj
 def removal_and_history(before):
  owner.goto('/account/membership');owner.wait('QA Third Customer')
  x=owner.p.get_by_text('QA Third Customer',exact=True).filter(visible=True).first
  row=x.evaluate_handle("""e=>{let n=e;while(n&&n!==document.body){if(n.querySelector('button')&&Array.from(n.querySelectorAll('button')).some(b=>b.innerText==='Xóa'))return n;n=n.parentElement}return e.parentElement}""").as_element()
  act=next((z for z in row.query_selector_all('button') if z.inner_text().strip()=='Xóa'),None);assert act,'member remove not offered by owner'
  act.click();owner.p.wait_for_timeout(500);d=owner.p.get_by_role('dialog');assert d.count() and 'QA Third Customer' in d.inner_text()
  shoot(owner,'member-removal-confirm');owner.click('Xóa thành viên');owner.reload();ck('ordinary authorized purchaser member removed and owner retained','QA Third Customer' not in owner.body() and 'QA Customer' in owner.body())
  # Fresh own synthetic purchaser session, no foreign order ID navigation.
  fresh=App(b,'THIRD');fresh.goto('/account/membership');shoot(fresh,'member-removed-fresh');j=observed_get(fresh,r'membership/businesses');evidence('AFTER_MEMBER_REMOVAL',j);ck('fresh purchaser no current business membership, personal Account survives',j[0]==200 and len(j[1] if isinstance(j[1],list) else j[1].get('businesses',[]))==0)
  fresh.goto('/orders');fresh.p.wait_for_timeout(600);shoot(fresh,'own-orders-removed')
  refs=[e for e in fresh.p.get_by_role('link').all() if e.is_visible() and re.search(r'/orders/[^/?]+$',e.get_attribute('href') or '') and not 'track' in (e.get_attribute('href') or '')];assert refs,'own historical order link not present'
  refs[0].click();fresh.wait('CHI TIẾT ĐƠN HÀNG');shoot(fresh,'historical-own-order-after-removal');k=observed_get(fresh,r'orders/[^/?]+');after=project_own(k[1]);evidence('ORDER_AFTER_REMOVAL_SAFE_SUMMARY',summarize(after))
  ck('historical own placed order exact business/member/quote/SKU/total snapshot unchanged after removal',k[0]==200 and before==after)
  # Optional owner deactivation only when actual normal policy offers.
  owner.goto('/account/membership')
  if owner.btn('Ngừng hoạt động doanh nghiệp').count():
   owner.click('Ngừng hoạt động doanh nghiệp');owner.p.wait_for_timeout(500)
   d=owner.p.get_by_role('dialog')
   if d.count():
    print('DEACTIVATE_MODAL',d.inner_text(),flush=True);shoot(owner,'business-deactivate-confirm')
    opts=[e for e in d.get_by_role('button').all() if e.is_visible() and re.search('ngừng|xác nhận',e.inner_text(),re.I)]
    if opts:opts[0].click();owner.p.wait_for_timeout(650);owner.reload()
   else:
    print('DEACTIVATE_CONTEXT',owner.body()[:1500],flush=True)
    if owner.btn('Xác nhận').count():owner.click('Xác nhận');owner.reload()
   e=observed_get(owner,r'membership/businesses');evidence('OWNER_MEMBERSHIP_AFTER_DEACTIVATION',e)
   ck('ordinary inactive context owner actual persisted inactive','inactive' in json.dumps(e).lower() or 'Không hoạt động' in owner.body())
   fresh.reload();fresh.wait('CHI TIẾT ĐƠN HÀNG');k=observed_get(fresh,r'orders/[^/?]+');after=project_own(k[1]);evidence('ORDER_AFTER_INACTIVITY_SAFE_SUMMARY',summarize(after))
   ck('historical own order exact snapshot unchanged after business inactivity',k[0]==200 and before==after)
  else:print('OPTIONAL_DEACTIVATION_NOT_OFFERED',flush=True)
  # staff ordinary canonical order list, not direct foreign endpoint.
  staff.goto('/admin/orders');staff.p.wait_for_timeout(650);shoot(staff,'staff-orders-after');opts=[e for e in staff.p.get_by_role('link').all() if e.is_visible() and '/admin/orders/' in (e.get_attribute('href') or '')]
  if opts:
   opts[0].click();staff.p.wait_for_timeout(700);shoot(staff,'staff-historical-order-after');txt=staff.body();ck('staff actual canonical order preserves business and product context','QA Three Member Studio' in txt and ('Mộc' in txt or 'MOC-DARK' in txt))
   try:
    jj=observed_get(staff,r'admin/orders/[^/?]+');evidence('STAFF_ORDER_AFTER_SAFE_SUMMARY',summarize(project_own(jj[1])))
   except Exception as ex:print('STAFF_ORDER_API_NOT_OBSERVED',str(ex)[:150],flush=True)
  else:print('STAFF_ORDER_LINK_NOT_OBSERVED',flush=True)
 try:
  before=quote()
 except Exception as e:
  print('BLOCKED BEFORE/ON PLACEMENT DO NOT RETRY WITHOUT CHECKPOINT',str(e)[:700],flush=True)
 else:
  run('historical member removal and inactive context actual',lambda:removal_and_history(before))
