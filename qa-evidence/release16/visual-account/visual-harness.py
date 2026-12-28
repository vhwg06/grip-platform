from playwright.sync_api import sync_playwright
import os, re, json, traceback, hashlib, csv
from pathlib import Path
D=Path('/workspace/shared/grip-qa-results/account-r16-visual');W=os.environ['QA_WEB_URL']
M={x['node_id']:x for x in csv.DictReader(open('/workspace/shared/grip-private-source-intake/direct-frame-manifest.csv')) if x['owner']=='qa_account'}
results=[]
class App:
 def __init__(s,b,role=None,route='/account'):
  s.ctx=b.new_context(viewport={'width':1440,'height':900});s.p=s.ctx.new_page();s.p.set_default_timeout(12000)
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
 results.append(row);(D/'capture-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
def pair(a,ids,state):
 for i in ids:snap(a,i,state)
def run(k,f):
 try:f()
 except Exception as e:print('BLOCKED',k,str(e)[:350],flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 guest=App(b);a=App(b,'CUSTOMER');s=App(b,'STAFF','/admin')
 def account():
  guest.goto('/account');snap(guest,'838:1442','normal sign-in default')
  a.goto('/orders');pair(a,['838:1454','840:2210'],'actual own order projection, fixture empty unless seed')
  a.goto('/account/membership')
  a.click('Tạo hồ sơ doanh nghiệp');a.fill('Tên doanh nghiệp mới','QA Visual Studio');a.click('Tạo doanh nghiệp')
  a.click('Tạo hồ sơ doanh nghiệp');a.fill('Tên doanh nghiệp mới','QA Visual Office');a.click('Tạo doanh nghiệp')
  a.reload();pair(a,['1079:20978','1109:1004'],'actual two business memberships; context chooser inside Account')
 def intake():
  a.goto('/business/new');pair(a,['1105:423','1105:431'],'default request intake chooser')
  a.goto('/business/new?type=planning');pair(a,['1105:475','1105:510'],'planning request form two-business context')
  a.goto('/business/new?type=order');pair(a,['1105:542','1105:577'],'order assistance request form two-business context')
  # only actual entry affordances discover from product and Content
  a.goto('/products/moc');print('ENTRY_PDP_LINKS',a.links(),flush=True)
  opts=[e for e in a.p.get_by_role('link').all() if e.is_visible() and '/business/' in (e.get_attribute('href') or '')]
  if opts:
   opts[0].click();a.p.wait_for_timeout(800);pair(a,['1101:192','1101:193'],'actual linked PDP business request entry')
  a.goto('/content');print('ENTRY_CONTENT_LINKS',a.links(),flush=True)
  opts=[e for e in a.p.get_by_role('link').all() if e.is_visible() and '/content/' in (e.get_attribute('href') or '')]
  if opts:
   opts[0].click();a.p.wait_for_timeout(600);print('ENTRY_GUIDE_LINKS',a.links(),flush=True)
   opts=[e for e in a.p.get_by_role('link').all() if e.is_visible() and '/business/' in (e.get_attribute('href') or '')]
   if opts:opts[0].click();a.p.wait_for_timeout(700);pair(a,['1101:194','1101:195'],'actual linked Guide business request entry')
 def create_request(title):
  a.goto('/business/new?type=planning')
  selectors=a.p.locator('select:visible')
  for e in selectors.all():
   if 'QA Visual Studio' in e.locator('option').all_text_contents():e.select_option(label='QA Visual Studio')
  for k,v in [('Nhu cầu chính',title),('Yêu cầu chi tiết','QA consultation layout 2m x 3m'),('Không gian / mục đích sử dụng','Văn phòng'),('Số lượng / quy mô','2'),('Ngân sách dự kiến','9000000'),('Liên hệ ưu tiên','In-app QA only')]:a.fill(k,v)
  a.click('Gửi yêu cầu');a.wait('Đã tiếp nhận yêu cầu')
 def open_staff(title):
  s.goto('/admin/business')
  # actual visible list first newest request, confirm own title
  row=s.p.get_by_text(title,exact=True).filter(visible=True).first
  l=row.locator('..').get_by_role('link')
  if l.count():l.first.click()
  else:s.p.get_by_role('link',name='Mở yêu cầu',exact=True).first.click()
  s.wait(title)
 def open_customer(title):
  a.goto('/business')
  title_obj=a.p.get_by_text(title,exact=True).filter(visible=True).first
  links=title_obj.locator('..').get_by_role('link')
  if links.count():links.first.click()
  else:
   opts=[e for e in a.p.get_by_role('link').all() if '#/business/request/' in (e.get_attribute('href') or '')];opts[0].click()
  a.wait(title)
 def issue(v):
  s.fill('Tóm tắt đề xuất','QA Phương án '+str(v));s.fill('Số lượng','2');s.click('Thêm vào đề xuất');s.click('Lưu đề xuất nháp')
  if v==1:pair(s,['1106:795','1106:815'],'actual proposal draft saved with synthetic Catalog line')
  s.click('Chia sẻ đề xuất');s.confirm();opts=s.p.get_by_label('Phiên bản đề xuất').locator('option').all_text_contents()
  ix=next((i for i,x in enumerate(opts) if 'QA Phương án '+str(v) in x),len(opts)-1)
  s.p.get_by_label('Phiên bản đề xuất').select_option(index=ix);s.fill('Hiệu lực đến','2028-12-31T10:30');s.click('Lưu báo giá nháp');s.click('Phát hành báo giá');s.confirm()
 def life():
  create_request('QA Tư vấn văn phòng')
  pair(a,['1105:609','1105:625'],'actual submitted request confirmation')
  a.goto('/business');pair(a,['1100:4','1100:5'],'actual request list one active fixture')
  open_customer('QA Tư vấn văn phòng');pair(a,['1100:6','1100:7'],'actual active submitted request detail, prior proposal/quotation absent')
  s.goto('/admin/business');pair(s,['1106:674','1106:682'],'actual admin loaded queue one synthetic request')
  open_staff('QA Tư vấn văn phòng')
  s.fill('Tóm tắt đề xuất','QA Phương án 1');s.fill('Số lượng','2');s.click('Thêm vào đề xuất')
  pair(s,['1106:712','1106:720'],'actual editable proposal draft before save')
  s.click('Lưu đề xuất nháp');pair(s,['1106:795','1106:815'],'actual saved draft')
  s.click('Chia sẻ đề xuất');s.confirm();s.p.get_by_label('Phiên bản đề xuất').select_option(index=1);s.fill('Hiệu lực đến','2028-12-31T10:30');s.click('Lưu báo giá nháp');s.click('Phát hành báo giá');s.confirm()
  pair(s,['1166:881','1167:1248'],'actual staff quotation issued')
  s.goto('/admin/business');s.click('Chờ khách');pair(s,['1143:2','1143:48'],'actual filtered waiting customer queue')
  open_customer('QA Tư vấn văn phòng');pair(a,['1100:6','1100:7'],'actual active issued quotation request')
  a.click('Yêu cầu điều chỉnh');pair(a,['1167:920','1167:974'],'actual revision request form open')
  a.fill('Nội dung cần điều chỉnh','QA adjust layout');a.click('Gửi yêu cầu điều chỉnh');a.wait('Đã yêu cầu điều chỉnh');pair(a,['1167:1128','1167:1185'],'actual submitted revision request')
  open_staff('QA Tư vấn văn phòng');issue(2)
  open_customer('QA Tư vấn văn phòng');a.click('Từ chối báo giá');a.confirm();a.reload();pair(a,['1167:1021','1167:1075'],'actual declined quotation request')
  s.goto('/admin/business');s.click('Hoàn tất');pair(s,['1143:25','1143:68'],'actual completed filtered queue after decline')
 run('account states',account);run('intake and contexts',intake);run('request/proposal/quote lifecycle',life)
