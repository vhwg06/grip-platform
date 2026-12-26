import os,json,re,datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r3');O={}
def save():(D/'cms-schedule.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(5000)
 def snap():return re.sub(r'(textbox "Mật khẩu[^"]*":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())
 def record(k):O[k]=snap();save()
 def fill(name,value):p.get_by_role('textbox',name=name,exact=True).first.fill(value)
 try:
  p.goto(os.environ['QA_WEB_URL']+'/#/admin/products');p.wait_for_timeout(350)
  p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
  p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=12000)
  p.get_by_role('link',name='Nội dung',exact=True).first.click();p.wait_for_timeout(450);p.get_by_role('link',name='Tạo nội dung',exact=True).click()
  fill('Tiêu đề','QA synthetic content accessibility');fill('Slug (đường dẫn công khai)','qa-visual-accessibility');fill('Giới thiệu','Bài viết thử nghiệm độc lập.');fill('Nội dung','Nội dung thử nghiệm về không gian sống.')
  p.get_by_role('checkbox',name='Không gian nhỏ',exact=True).check()
  p.get_by_role('combobox',name='Loại khối',exact=True).select_option(label='Tiêu đề mục');p.get_by_role('button',name='Thêm khối',exact=True).click();record('headingAdded')
  # Heading field name comes from actual browser form. Fill if present.
  for name in ('Nội dung','Tiêu đề mục','Tiêu đề'):
   l=p.get_by_role('textbox',name=name,exact=True)
   if l.count()>(1 if name in ('Tiêu đề','Nội dung') else 0):l.last.fill('Không gian thử nghiệm');break
  p.get_by_role('combobox',name='Loại khối',exact=True).select_option(label='Hình ảnh');p.get_by_role('button',name='Thêm khối',exact=True).click();record('imageAdded')
  # Record available semantic fields; use synthetic local PNG via observed file selector if available.
  O['fileInputs']=p.locator('input[type=file]').count()
  if O['fileInputs']:
   from PIL import Image
   src=D/'qa-image.png';Image.new('RGB',(120,80),(120,146,105)).save(src)
   p.locator('input[type=file]').first.set_input_files(str(src));p.wait_for_timeout(500);record('imageSelected')
  else:O['imageBlocked']='No visible native file chooser discovered; check rendered media source field evidence.'
  # Only save valid draft as currently permissible; do not simulate hidden endpoints.
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click();p.wait_for_timeout(800);record('savedDraft')
  O['scheduleControls']=[{'tag':e.evaluate('el=>el.tagName'),'type':e.get_attribute('type'),'value':e.get_attribute('value'),'label':e.get_attribute('aria-label')} for e in p.locator('input[type=date],input[type=time],input[type=datetime-local]').all()]
  p.screenshot(path=str(D/'cms-draft.png'),full_page=False);save()
  O['publishDisabledWithoutAlt']=not p.get_by_role('button',name='Xuất bản ngay',exact=True).is_enabled()
  # Fix missing alt; valid heading has already been filled above.
  fill('Mô tả thay thế','Mẫu hình chữ nhật màu xanh lá minh họa kiểm thử.')
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click();p.wait_for_timeout(850);record('validDraft')
  O['publishEnabledWithAlt']=p.get_by_role('button',name='Xuất bản ngay',exact=True).is_enabled()
  prev=p.get_by_role('link',name=re.compile('Xem trước bản đã lưu')).first
  prev.click();p.wait_for_timeout(450);record('preview')
  O['previewMain']=p.get_by_role('main').count()
  O['previewHeadings']=p.get_by_role('heading').all_inner_texts()
  O['previewImageAlts']=p.locator('main img').evaluate_all("els=>els.map(e=>e.alt)")
  p.go_back();p.wait_for_timeout(450)
  p.get_by_text('Lên lịch',exact=True).click();p.wait_for_timeout(100);record('scheduleOpened')
  O['scheduleInputs']=[e.evaluate("el=>({type:el.type,value:el.value,name:el.name,outerLabel:el.labels&&Array.from(el.labels).map(x=>x.innerText)})") for e in p.locator('input[type=date],input[type=time],input[type=datetime-local]').all()]
  save()
  from zoneinfo import ZoneInfo
  z=ZoneInfo('Asia/Bangkok')
  now=datetime.datetime.now(z); base=now.replace(second=0,microsecond=0)+datetime.timedelta(minutes=2)
  publishAt=base; unpublishAt=base+datetime.timedelta(minutes=1)
  O['clock']={'now':now.isoformat(),'publishAt':publishAt.isoformat(),'unpublishAt':unpublishAt.isoformat()}
  p.get_by_label('Giờ xuất bản',exact=True).fill(publishAt.strftime('%Y-%m-%dT%H:%M'))
  p.get_by_label('Giờ gỡ',exact=True).fill(unpublishAt.strftime('%Y-%m-%dT%H:%M'))
  p.get_by_role('button',name='Lưu lịch',exact=True).click();p.wait_for_timeout(700);record('scheduled')
  pub=b.new_page(viewport={'width':390,'height':844},locale='vi-VN')
  def public_state():
   pub.goto(os.environ['QA_WEB_URL']+'/#/content');pub.wait_for_timeout(500)
   return {'time':datetime.datetime.now(z).isoformat(),'titleVisible':pub.get_by_text('QA synthetic content accessibility',exact=True).count()>0,'ax':pub.locator('body').aria_snapshot()[:9800]}
  O['before']=public_state();save()
  p.screenshot(path=str(D/'cms-scheduled.png'))
  O['scheduleChecks']=[]
  end=unpublishAt+datetime.timedelta(seconds=30)
  while datetime.datetime.now(z)<end:
   p.wait_for_timeout(9000)
   q=public_state()
   O['scheduleChecks'].append({'time':q['time'],'titleVisible':q['titleVisible']})
   if q['titleVisible'] and 'publishedPublic' not in O:O['publishedPublic']=q;pub.screenshot(path=str(D/'cms-public.png'))
   save()
  O['after']=public_state();save()
  p.reload();p.wait_for_timeout(850);record('adminAfterSchedule')
  pub.close()
 except Exception as e:O['error']=str(e);save()
 b.close()
