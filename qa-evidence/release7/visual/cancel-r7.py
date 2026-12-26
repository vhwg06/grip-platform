import os,json,re,datetime,subprocess,sys
from zoneinfo import ZoneInfo
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r4');Z=ZoneInfo('Asia/Bangkok');BASE=os.environ['QA_WEB_URL'].rstrip('/')
O={'candidate':'9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd','samples':[],'requests':[]}
slug='qa-r7-confirmed-cancel';title='QA R7 confirmed cancellation synthetic article'
def now():return datetime.datetime.now(Z)
def save():(D/'cancel-r7.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN',timezone_id='Asia/Bangkok');p.set_default_timeout(7000)
 def snap():return re.sub(r'(textbox "Mật khẩu[^"]*":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def visit(u):p.goto(u);p.wait_for_timeout(450)
 def record(k):O[k]=snap();save()
 def req(r):
  if '/schedule' not in r.url or r.method not in ('PUT','DELETE','POST','PATCH'):return
  data={}
  try:
   body=r.post_data_json
   if isinstance(body,dict):data={k:v for k,v in body.items() if k in ('publish_at','unpublish_at') and (v is None or isinstance(v,str))}
  except:pass
  O['requests'].append({'timestamp':now().isoformat(),'method':r.method,'path':r.url.split('?')[0],'schedule':data});save()
 try:
  visit(BASE+'/#/admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
  p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=15000);p.get_by_role('link',name='Nội dung',exact=True).first.click();p.get_by_role('link',name='Tạo nội dung',exact=True).click()
  for field,value in [('Tiêu đề',title),('Slug (đường dẫn công khai)',slug),('Giới thiệu','Bài viết thử nghiệm hủy lịch.'),('Nội dung','Nội dung thử nghiệm.')]:p.get_by_role('textbox',name=field,exact=True).fill(value)
  p.get_by_role('checkbox',name='Không gian nhỏ',exact=True).check();p.get_by_role('button',name='Lưu bản nháp',exact=True).click();p.get_by_role('button',name='Xuất bản ngay',exact=True).wait_for()
  editor=p.url;record('draft')
  p.on('request',req)
  due=now().replace(second=0,microsecond=0)+datetime.timedelta(minutes=1)
  if (due-now()).total_seconds()<25:due+=datetime.timedelta(minutes=1)
  O['dueLocal']=due.isoformat();O['dueUTC']=due.astimezone(datetime.timezone.utc).isoformat()
  if not p.get_by_label('Giờ xuất bản',exact=True).is_visible():p.get_by_text('Lên lịch',exact=True).click()
  p.get_by_label('Giờ xuất bản',exact=True).fill(due.strftime('%Y-%m-%dT%H:%M'));p.get_by_role('button',name='Lưu lịch',exact=True).click();p.get_by_role('button',name='Hủy lịch',exact=True).wait_for();record('scheduled')
  p.get_by_role('button',name='Hủy lịch',exact=True).click();p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).click();p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).wait_for(state='detached',timeout=10000);p.wait_for_timeout(650);record('cancelConfirmed')
  O['cancelTime']=now().isoformat();p.reload();p.wait_for_timeout(650);record('reloadAfterCancel')
  def public():
   c=b.new_context(viewport={'width':390,'height':844},locale='vi-VN',timezone_id='Asia/Bangkok');q=c.new_page();net=[]
   def on_response(r):
    if r.request.resource_type not in ('fetch','xhr') or r.request.method!='GET':return
    if '/api/v1/content' not in r.url:return
    t=r.text();net.append({'url':r.url.split('?')[0],'status':r.status,'containsCanceled':slug in t or title in t})
   q.on('response',on_response);q.goto(BASE+'/#/content');q.wait_for_timeout(650);ls=q.get_by_text(title,exact=True).count()>0
   q.goto('about:blank');q.goto(BASE+'/#/content/'+slug);q.wait_for_timeout(650);detail=q.get_by_role('heading',level=1).all_inner_texts();c.close()
   O['samples'].append({'local':now().isoformat(),'utc':now().astimezone(datetime.timezone.utc).isoformat(),'list':ls,'detail':detail,'network':net});save()
  public()
  # Natural elapsed time is not accelerated; run disjoint read-only browser regression during wait.
  subprocess.run([sys.executable,str(D/'qa.py')],check=False)
  public()
  while now()<due+datetime.timedelta(seconds=15):p.wait_for_timeout(5000);public()
  public();visit(editor);p.reload();p.wait_for_timeout(650);record('afterDueAdmin')
 except Exception as e:O['error']=str(e);save()
 b.close()
