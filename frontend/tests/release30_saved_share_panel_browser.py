"""Owner local share-panel presence/layout and enable/revoke only.
Never inspect href/token, copy to clipboard, open a share link, or use a recipient."""
import os,json,pathlib
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1';rows=[]
def rect(loc,relative=None):
 r=loc.bounding_box();assert r
 if relative:
  q=relative.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def fits(p):assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':900});p=c.new_page();p.set_default_timeout(15000);errors=[];share_writes=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:share_writes.append(r.method) if r.method=='PUT' and '/engagement/lists/' in r.url and r.url.endswith('/share') else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 r=c.request.post(A+'/engagement/lists',data={'name':'Góc đọc'});assert r.status==201;ident=r.json()['id']
 p.goto(W+'/#/saved?list='+ident+'&manage=1')
 trigger=p.get_by_role('button',name='Chia sẻ',exact=True);expect(trigger).to_be_enabled()
 for w in (1440,390):
  p.set_viewport_size({'width':w,'height':900});trigger.click()
  private=p.get_by_role('region',name='Chia sẻ danh sách',exact=True);expect(private).to_be_visible()
  expect(private.get_by_text('Danh sách riêng tư. Hiện chỉ mình bạn xem được.',exact=True)).to_be_visible();expect(private.get_by_text('Chia sẻ chỉ mở quyền xem danh sách.',exact=True)).to_be_visible()
  enable=private.get_by_role('button',name='Bật chia sẻ chỉ đọc',exact=True);close=private.get_by_role('button',name='Đóng',exact=True)
  expect(private.get_by_role('button',name='Sao chép liên kết',exact=True)).to_have_count(0);expect(private.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)).to_have_count(0)
  assert (rect(private)['width'],rect(private)['height'])==((720,520) if w==1440 else (390,620))
  assert rect(enable)['width']>=224 and rect(enable)['height']==44;fits(p)
  rows.append({'width':w,'state':'private','reference':'1001:9466' if w==1440 else '1001:9468','panel':rect(private),'heading':rect(private.locator('h3'),private),'explanation':rect(private.locator('.share-explanation'),private),'enable':rect(enable,private),'copy_present':False,'access_present':False})
  close.focus();p.keyboard.press('Enter');expect(private).to_have_count(0);expect(trigger).to_be_focused()
  trigger.click();start=len(share_writes);enable.click()
  expect(p.get_by_text('Đã bật chia sẻ.',exact=False)).to_be_visible();assert len(share_writes)==start+1
  expect(p.get_by_text('Danh sách đang cho phép xem bằng liên kết.',exact=True)).to_be_visible()
  trigger.click();enabled=p.get_by_role('region',name='Đã bật chia sẻ',exact=True);expect(enabled).to_be_visible()
  expect(enabled.get_by_text('Người có liên kết có thể xem danh sách.',exact=True)).to_be_visible()
  expect(enabled.get_by_text('Họ không thể đổi tên, thêm hoặc xóa sản phẩm.',exact=True)).to_be_visible()
  copy=enabled.get_by_role('button',name='Sao chép liên kết',exact=True)
  access=enabled.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)
  revoke=enabled.get_by_role('button',name='Thu hồi liên kết',exact=True)
  expect(copy).to_be_visible();expect(copy).to_be_enabled();expect(access).to_be_visible();expect(revoke).to_be_visible()
  # Presence and focus only: do NOT read href, link, token, clipboard, or click copy/access.
  copy.focus();expect(copy).to_be_focused();p.keyboard.press('Tab');expect(revoke).to_be_focused()
  assert len(share_writes)==start+1
  assert (rect(enabled)['width'],rect(enabled)['height'])==((720,520) if w==1440 else (390,620))
  assert rect(copy)['height']==rect(revoke)['height']==44;fits(p)
  rows.append({'width':w,'state':'enabled','reference':'1001:9467' if w==1440 else '1001:9469','panel':rect(enabled),'heading':rect(enabled.locator('h3'),enabled),'explanation':rect(enabled.locator('.share-explanation'),enabled),'copy_control':rect(copy,enabled),'revoke':rect(revoke,enabled),'read_only_control_present':True,'copy_control_focused_only':True,'link_or_clipboard_read':False,'enable_put_count':1})
  p.keyboard.press('Enter');expect(p.get_by_text('Đã thu hồi liên kết.',exact=True)).to_be_visible();assert len(share_writes)==start+2
  expect(p.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
  trigger.click();expect(private).to_be_visible();expect(private.get_by_role('button',name='Sao chép liên kết',exact=True)).to_have_count(0);expect(private.get_by_role('link',name='Mở liên kết chỉ đọc',exact=True)).to_have_count(0)
  private.get_by_role('button',name='Đóng',exact=True).click();expect(trigger).to_be_focused()
  rows.append({'width':w,'state':'revoked','revoke_put_count':1,'private_controls_restored':True,'focus_return':True,'no_access_or_copy_action':True})
 assert not errors,errors
 c.close();b.close()
print(json.dumps(rows,ensure_ascii=False,indent=2));pathlib.Path('saved-share-r30-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
