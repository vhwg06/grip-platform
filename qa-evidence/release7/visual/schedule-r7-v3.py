import os,json,re,datetime,time
from zoneinfo import ZoneInfo
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r4');Z=ZoneInfo('Asia/Bangkok')
O={'candidate':'9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd','cases':{},'samples':[],'payloadTimes':[]}
def now():return datetime.datetime.now(Z)
def stamp():return {'local':now().isoformat(),'utc':now().astimezone(datetime.timezone.utc).isoformat()}
def save():(D/'schedule-r7.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
BASE=os.environ['QA_WEB_URL'].rstrip('/')
slugs={'control':'qa-r7-control','publish':'qa-r7-publish-only','paired':'qa-r7-paired','cancel':'qa-r7-cancel'}
titles={k:'QA R7 '+k+' synthetic article' for k in slugs}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);O['browser']=b.version
 staff=b.new_context(viewport={'width':1440,'height':900},locale='vi-VN',timezone_id='Asia/Bangkok');p=staff.new_page();p.set_default_timeout(5000)
 def snap():return re.sub(r'(textbox "Mật khẩu[^"]*":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def fill(name,value):p.get_by_role('textbox',name=name,exact=True).first.fill(value)
 def visit(url):p.goto(url);p.wait_for_timeout(450)
 def save_case(k,name,value):O['cases'].setdefault(k,{})[name]=value;save()
 # Record only explicit date/time values in actual UI mutation payloads; never credentials, headers or arbitrary request bodies.
 def request(req):
  if req.method not in ('POST','PUT','PATCH'):return
  try: d=req.post_data_json
  except:return
  def walk(v,path=''):
   if isinstance(v,dict):
    for k,x in v.items():yield from walk(x,path+'.'+k)
   elif isinstance(v,list):
    for i,x in enumerate(v):yield from walk(x,path+'.'+str(i))
   elif isinstance(v,str) and re.fullmatch(r'20\d\d-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?',v):yield {'field':path,'value':v}
  vals=list(walk(d))
  if vals:O['payloadTimes'].append({**stamp(),'method':req.method,'path':req.url.split('?')[0],'dates':vals});save()
 try:
  visit(BASE+'/#/admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
  p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=15000)
  p.get_by_role('link',name='Nội dung',exact=True).first.click();p.wait_for_timeout(450);inventory=p.url
  p.on('request',request)
  urls={}
  for k in slugs:
   visit(inventory);p.get_by_role('link',name='Tạo nội dung',exact=True).click()
   fill('Tiêu đề',titles[k]);fill('Slug (đường dẫn công khai)',slugs[k]);fill('Giới thiệu','Bài viết kiểm thử lịch tổng hợp.');fill('Nội dung','Nội dung thử nghiệm không gian sống.')
   p.get_by_role('checkbox',name='Không gian nhỏ',exact=True).check()
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click();p.get_by_role('button',name='Xuất bản ngay',exact=True).wait_for(timeout=10000);p.wait_for_timeout(300)
   urls[k]=p.url;save_case(k,'draft',{'url':p.url,'snapshot':snap()})
   if k=='control':
    p.get_by_role('button',name='Xuất bản ngay',exact=True).click();p.get_by_role('region',name='Xác nhận thao tác').get_by_role('button',name='Xác nhận',exact=True).click();p.get_by_text('Đã xuất bản',exact=True).first.wait_for(timeout=12000);p.wait_for_timeout(500);save_case(k,'manualPublish',snap())
  # Establish public list/detail route and exact response interface using normal links on a real manually published control.
  def capture_public(page,network,label):
   def response(r):
    if r.request.resource_type not in ('fetch','xhr') or r.request.method!='GET':return
    try:
     txt=r.text();hit={k:(titles[k] in txt or slugs[k] in txt) for k in slugs}
    except:hit={}
    network.append({'surface':label,'url':r.url.split('?')[0],'status':r.status,'syntheticPresence':hit})
   page.on('response',response);return response
  ctx=b.new_context(viewport={'width':390,'height':844},locale='vi-VN',timezone_id='Asia/Bangkok');pub=ctx.new_page();network=[];capture_public(pub,network,'control-list')
  pub.goto(BASE+'/#/content');pub.wait_for_timeout(1200);O['controlListProbe']={'ax':pub.locator('body').aria_snapshot(),'network':network.copy()};save();pub.get_by_role('link',name=re.compile(re.escape(titles['control']))).first.wait_for(timeout=10000)
  control=pub.get_by_role('link',name=re.compile(re.escape(titles['control']))).first;href=control.get_attribute('href');O['controlList']={'href':href,'network':network.copy(),'ax':pub.locator('body').aria_snapshot()[:10000]}
  control.click();pub.wait_for_timeout(800);O['controlDetail']={'url':pub.url,'network':network.copy(),'main':pub.get_by_role('main').inner_text()[:1500]}
  # The observed real public control path must contain the slug before applying the same canonical path contract.
  if slugs['control'] not in pub.url:raise ValueError('Actual public detail route does not expose slug; cannot infer detail URL')
  detail_template=pub.url.replace(slugs['control'],'{slug}');ctx.close();save()
  # All three schedules created in same clock window, with enough lead time for setup.
  publishAt=now().replace(second=0,microsecond=0)+datetime.timedelta(minutes=2)
  removeAt=publishAt+datetime.timedelta(minutes=1)
  O['clock']={'start':stamp(),'publishLocal':publishAt.isoformat(),'publishUTC':publishAt.astimezone(datetime.timezone.utc).isoformat(),'removeLocal':removeAt.isoformat(),'removeUTC':removeAt.astimezone(datetime.timezone.utc).isoformat()};save()
  for k in ('publish','paired','cancel'):
   visit(urls[k]);
   if not p.get_by_label('Giờ xuất bản',exact=True).is_visible():p.get_by_text('Lên lịch',exact=True).click()
   p.get_by_label('Giờ xuất bản',exact=True).fill(publishAt.strftime('%Y-%m-%dT%H:%M'))
   if k=='paired':p.get_by_label('Giờ gỡ',exact=True).fill(removeAt.strftime('%Y-%m-%dT%H:%M'))
   p.get_by_role('button',name='Lưu lịch',exact=True).click();p.wait_for_timeout(250);confirm=p.get_by_role('region',name='Xác nhận thao tác').get_by_role('button',name='Xác nhận',exact=True);
   if confirm.count():confirm.click()
   p.wait_for_timeout(1000);save_case(k,'scheduled',{'time':stamp(),'snapshot':snap()})
   if k=='cancel':
    p.get_by_role('button',name='Hủy lịch',exact=True).click();p.wait_for_timeout(250);confirm=p.get_by_role('region',name='Xác nhận thao tác').get_by_role('button',name='Xác nhận',exact=True);
    if confirm.count():confirm.click()
    p.wait_for_timeout(1000);save_case(k,'canceled',{'time':stamp(),'snapshot':snap()})
  p.screenshot(path=str(D/'cancel-editor.png'))
  def sample():
   # Every sample establishes fresh anonymous context, true document load and actual GET.
   c=b.new_context(viewport={'width':390,'height':844},locale='vi-VN',timezone_id='Asia/Bangkok');q=c.new_page();net=[];row={'start':stamp(),'detail':{},'admin':{},'network':net}
   listener=capture_public(q,net,'list');q.goto(BASE+'/#/content');q.wait_for_timeout(750)
   row['list']={k:q.get_by_text(titles[k],exact=True).count()>0 for k in slugs};row['listText']=q.get_by_role('main').inner_text()[:1800]
   q.remove_listener('response',listener)
   for k in ('publish','paired','cancel'):
    q.goto('about:blank');listener=capture_public(q,net,k+'-detail');q.goto(detail_template.format(slug=slugs[k]));q.wait_for_timeout(850)
    # new page route load after list; verify actual network events in evidence, no synthetic proxy.
    row['detail'][k]={'title':q.title(),'heading':q.get_by_role('heading',level=1).all_inner_texts(),'visible':q.get_by_text(titles[k],exact=True).count()>0,'main':q.get_by_role('main').inner_text()[:600]}
    q.remove_listener('response',listener)
   c.close()
   for k in ('publish','paired','cancel'):
    visit(urls[k]);p.reload();p.wait_for_timeout(600);row['admin'][k]=p.get_by_role('main').inner_text()[:280]
   row['end']=stamp()
   O['samples'].append(row);save()
  sample()
  while now()<removeAt+datetime.timedelta(seconds=40):
   p.wait_for_timeout(5000);sample()
  O['finished']=stamp();save()
 except Exception as e:O['error']=str(e);save()
 b.close()
