"""Actual Saved create/owner empty states on an isolated loopback fixture.
Source tier: corroborated derived components, mobile source includes own illustrative header.
No share, checkout, order or review action."""
import os,json,pathlib
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1';rows=[]
def rect(loc,parent=None):
 r=loc.bounding_box();assert r
 if parent:
  q=parent.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def owner_lists(ctx):return ctx.get(A+'/engagement/lists').json()
def fits(p):assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':900});p=c.new_page();p.set_default_timeout(15000);writes=[];errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:writes.append((r.method,r.url.split('/api/v1',1)[-1])) if '/api/v1/engagement/lists' in r.url and r.method not in ('GET','HEAD','OPTIONS') else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 created=[]
 for width in (1440,390):
  p.set_viewport_size({'width':width,'height':900});p.goto(W+'/#/saved?list=default&manage=1')
  panel=p.get_by_role('region',name='Danh sách đã lưu',exact=True);expect(panel).to_be_visible()
  expect(panel.get_by_text('DANH SÁCH MẶC ĐỊNH',exact=True)).to_be_visible();expect(panel.get_by_text('Chưa có sản phẩm đã lưu',exact=True)).to_be_visible()
  expect(panel.get_by_text('Danh sách riêng tư theo mặc định.',exact=True)).to_be_visible()
  cta=panel.get_by_role('link',name='Khám phá sản phẩm',exact=True);expect(cta).to_have_attribute('href','#/catalog')
  expected_size=(720,520) if width==1440 else (390,556)
  assert (rect(panel)['width'],rect(panel)['height'])==expected_size
  assert rect(cta)['height']==40;fits(p)
  rows.append({'width':width,'state':'empty_default','source':'1004:10478' if width==1440 else '1004:10486','panel':rect(panel),'heading':rect(panel.locator('h2'),panel),'eyebrow':rect(panel.locator('.state-eyebrow'),panel),'privacy':rect(panel.locator('.state-privacy'),panel),'cta':rect(cta,panel)})
  trigger=p.get_by_role('button',name='+ Tạo danh sách',exact=True);expect(trigger).to_be_enabled();trigger.focus();p.keyboard.press('Enter')
  dialog=p.get_by_role('dialog',name='Tạo danh sách mới',exact=True);expect(dialog).to_be_visible();field=dialog.get_by_label('Tên danh sách',exact=True);expect(field).to_be_focused()
  expect(dialog.get_by_text('Riêng tư theo mặc định',exact=True)).to_be_visible()
  cancel=dialog.get_by_role('button',name='Hủy',exact=True);submit=dialog.get_by_role('button',name='Tạo danh sách',exact=True);expect(submit).to_be_disabled()
  assert dialog.get_by_role('button').all_text_contents()==['Hủy','Tạo danh sách']
  assert (rect(dialog)['width'],rect(dialog)['height'])==expected_size
  assert rect(field)['height']==(44 if width==1440 else 40)
  assert rect(cancel)['height']==rect(submit)['height']==40;fits(p)
  rows.append({'width':width,'state':'create','source':'1004:10560' if width==1440 else '1004:10572','panel':rect(dialog),'heading':rect(dialog.get_by_role('heading'),dialog),'eyebrow':rect(dialog.locator('.state-eyebrow'),dialog),'input':rect(field,dialog),'privacy':rect(dialog.locator('.state-privacy'),dialog),'cancel':rect(cancel,dialog),'submit':rect(submit,dialog),'initial_focus':'Tên danh sách'})
  p.screenshot(path=f'{width}-create.png',full_page=True)
  starts=len(writes);field.fill('QA Hủy');p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused();assert len(writes)==starts
  trigger.click();expect(field).to_be_focused();field.fill('QA Hủy');cancel.click();expect(dialog).to_have_count(0);expect(trigger).to_be_focused();assert len(writes)==starts
  trigger.click();name='Góc đọc' if width==1440 else 'Phòng khách';field.fill(name);expect(submit).to_be_enabled()
  p.keyboard.press('Tab');expect(cancel).to_be_focused();p.keyboard.press('Tab');expect(submit).to_be_focused();p.keyboard.press('Enter')
  p.wait_for_url('**/#/saved?list=*');region=p.get_by_role('region',name=name,exact=True);expect(region).to_be_visible()
  expect(region.get_by_text('DANH SÁCH CÓ TÊN',exact=True)).to_be_visible();expect(region.get_by_text('Chưa có sản phẩm trong danh sách này',exact=True)).to_be_visible()
  expect(region.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
  row=next(x for x in owner_lists(c.request) if x['name']==name);assert row['selections']==[] and row['share_ref'] is None;created.append(row['id'])
  assert writes[starts:]==[('POST','/engagement/lists')]
  cta=region.get_by_role('link',name='Khám phá sản phẩm',exact=True);assert (rect(region)['width'],rect(region)['height'])==expected_size
  rows.append({'width':width,'state':'empty_named','source':'1013:11188' if width==1440 else '1013:11196','panel':rect(region),'heading':rect(region.locator('h2'),region),'privacy':rect(region.locator('.state-privacy'),region),'cta':rect(cta,region),'escape_and_cancel_zero_POST':True,'focus_return':True,'explicit_create_exact_one_POST':True,'private_empty':True})
  p.screenshot(path=f'{width}-empty-named.png',full_page=True)
  cta.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/catalog')
 # Preserve independently tested R26 delete behavior; only a fake named list is removed.
 p.goto(W+'/#/saved?list='+created[0]+'&manage=1')
 trigger=p.locator('.list-management').get_by_role('button',name='Xóa danh sách',exact=True);expect(trigger).to_be_enabled();trigger.click()
 dialog=p.get_by_role('dialog',name='Xóa danh sách “Góc đọc”?',exact=True);expect(dialog).to_be_visible();cancel=dialog.get_by_role('button',name='Hủy',exact=True);expect(cancel).to_be_focused()
 p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
 assert len(writes)==2
 trigger.click();dialog.get_by_role('button',name='Xóa danh sách',exact=True).click();p.wait_for_url('**/#/saved');after=owner_lists(c.request)
 assert len(after)==2 and any(x['id']=='default' and x['selections']==[] for x in after) and any(x['id']==created[1] and x['selections']==[] for x in after)
 assert writes==[('POST','/engagement/lists'),('POST','/engagement/lists'),('DELETE','/engagement/lists/'+created[0])] and not errors
 rows.append({'state':'delete regression','default_empty_unchanged':True,'other_named_empty_unchanged':True,'exact_one_delete':True,'escape_restores_focus':True})
 c.close();b.close()
print(json.dumps(rows,ensure_ascii=False,indent=2));pathlib.Path('saved-create-r30-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
