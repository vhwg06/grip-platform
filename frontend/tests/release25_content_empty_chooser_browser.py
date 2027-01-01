"""Actual local Content component geometry and navigation. No save/publish/mutations.
Targets are native-size derived composite states, not direct originals/full-shell goldens.
864:3853 720x520; 864:3861 390x600; 864:4359 720x560;
876:7502 720x620 and 876:7526 390x760.
"""
import os,json,pathlib
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];assert urlsplit(W).hostname=='127.0.0.1';rows=[]
def rect(locator):
 a=locator.bounding_box();assert a;return {k:round(v,2) for k,v in a.items()}
def relative(child,parent):
 # Read the two visible boxes in one browser evaluation. Scroll anchoring and
 # the responsive shell can move both between separate Playwright RPCs.
 handle=parent.element_handle()
 try:
  pair=child.evaluate('(el,parent)=>{const c=el.getBoundingClientRect(),p=parent.getBoundingClientRect();return {child:{x:c.x,y:c.y,width:c.width,height:c.height},parent:{x:p.x,y:p.y,width:p.width,height:p.height}}}',handle)
 finally:handle.dispose()
 c={k:round(v,2) for k,v in pair['child'].items()};p={k:round(v,2) for k,v in pair['parent'].items()}
 assert c['width']>0 and c['height']>0 and p['width']>0 and p['height']>0,(c,p)
 c['x']=round(c['x']-p['x'],2);c['y']=round(c['y']-p['y'],2);return c
def fits(p):
 assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
def shot(p,width,state,data):
 fits(p);rows.append(dict(width=width,state=state,**data));p.screenshot(path=f'{width}-{state}.png',full_page=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(320,760),(390,760),(720,800),(1440,900)]:
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(12000);errors=[];writes=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:writes.append(r.method) if '/api/v1/' in r.url and '/content' in r.url and r.method not in ('GET','HEAD','OPTIONS') else None)
  p.goto(W+'/#/content?tag=Ph%C3%B2ng%20kh%C3%A1ch')
  expect(p.get_by_role('heading',name='Chưa có nội dung phù hợp',exact=True)).to_be_visible()
  empty=p.locator('.empty');inset=empty.locator('.empty-message');clear=empty.get_by_role('link',name='Xóa bộ lọc',exact=True)
  expect(clear).to_be_visible();expect(p.get_by_role('link',name='Xóa bộ lọc',exact=True)).to_have_count(1)
  assert rect(inset)['height']>=150 and rect(clear)['height']>=40
  assert rect(empty)['height']>=(600 if w<=480 else 520)
  shot(p,w,'public-filtered-empty',{'reference':'864:3861' if w<=480 else '864:3853','panel':rect(empty),'heading':relative(empty.locator('h2'),empty),'support':relative(inset,empty),'clear':relative(clear,empty)})
  clear.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/content')
  expect(p.get_by_role('heading',name='Chưa có nội dung',exact=True)).to_be_visible();expect(p.get_by_role('link',name='Xóa bộ lọc',exact=True)).to_have_count(0);fits(p)
  # Existing missing-content route remains truthful and links back to Ideas.
  p.goto(W+'/#/content/qa-missing-content');expect(p.get_by_role('heading',name='Nội dung không khả dụng',exact=True)).to_be_visible();p.get_by_role('link',name='Trở lại Ý tưởng',exact=True).click();p.wait_for_url('**/#/content')
  p.goto(W+'/#/admin');p.locator('input[type=email]:visible').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]:visible').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_text('QA admin',exact=True).wait_for()
  p.goto(W+'/#/admin/content');expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  panel=p.locator('.inventory-initial');msg=panel.locator('.inventory-empty-message');action=panel.get_by_role('link',name='Tạo nội dung từ kho trống',exact=True)
  assert rect(msg)['height']>=148 and rect(action)['height']==40 and rect(action)['width']==160
  assert action.inner_text()=='Tạo nội dung';expect(p.get_by_role('link',name='Tạo nội dung',exact=True)).to_have_count(1)
  if w>=720:assert rect(panel)['height']>=560
  shot(p,w,'admin-empty-inventory',{'reference':'864:4359 (desktop structural only)' if w>=720 else '864:4359 responsive adaptation','panel':rect(panel),'heading':relative(panel.locator('h2'),panel),'support':relative(msg,panel),'action':relative(action,panel)})
  action.focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  chooser=p.locator('.type-chooser');cards=chooser.locator('.type-card');expect(cards).to_have_count(3)
  head=p.locator('.choose-head');main=p.locator('main');crumb=head.get_by_role('link',name='Nội dung',exact=True);cancel=head.get_by_role('link',name='Hủy',exact=True)
  expected_top=112 if w<=480 else 92
  # Wait for the actual chooser route and exact relative geometry, returning
  # that one atomic sample; never re-read merely to construct the error.
  p.wait_for_url('**/#/admin/content/new')
  measured=p.wait_for_function('''expected=>{const el=document.querySelector('.type-chooser'),main=document.querySelector('main');
   if (!el||!main) return false;
   const c=el.getBoundingClientRect(),m=main.getBoundingClientRect(),y=c.y-m.y;
   return c.width>0&&c.height>0&&m.width>0&&m.height>0&&y===expected?{x:c.x-m.x,y,width:c.width,height:c.height}:false;}''',arg=expected_top).json_value()
  assert measured['y']==expected_top,(w,measured)
  assert rect(head)['height']==(92 if w<=480 else 64)
  assert rect(cancel)['width']==(70 if w<=480 else 86) and rect(cancel)['height']==38
  if w<=480:assert relative(cancel,head)['y']>relative(crumb,head)['y']
  else:assert relative(cancel,head)['x']>relative(crumb,head)['x']
  assert head.evaluate('(e)=>getComputedStyle(e).backgroundColor')!='rgba(0, 0, 0, 0)'
  geom=[]
  for a in cards.all():
   card=rect(a);cta=relative(a.locator('span'),a);geom.append({'card':relative(a,chooser),'action':cta})
   if w<=480:
    assert card['height']>=150 and cta['x']<48 and cta['y']>90,(card,cta)
   else:assert card['height']>=110 and cta['x']>card['width']*.7,(card,cta)
  shot(p,w,'editor-chooser',{'reference':'876:7526' if w<=480 else '876:7502','panel':rect(chooser),'heading':relative(chooser.locator('h1'),chooser),'cards':geom,'panel_from_main':relative(chooser,main),'head':relative(head,main),'breadcrumb':relative(crumb,head),'cancel':relative(cancel,head)})
  # Breadcrumb and filled Cancel both remain real navigable links with normal Tab order.
  crumb.focus();p.keyboard.press('Tab');expect(cancel).to_be_focused();p.keyboard.press('Enter')
  expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  crumb.focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
  p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  # Actual linked chooser retains keyboard and pointer selection, no persistence.
  for label,heading in [('Chọn Bài viết ý tưởng','Biên tập bài viết ý tưởng'),('Chọn Hướng dẫn','Biên tập hướng dẫn'),('Chọn Trang biên tập','Biên tập trang biên tập')]:
   p.get_by_role('link',name=label,exact=True).focus();p.keyboard.press('Enter');expect(p.get_by_role('heading',name=heading,exact=True)).to_be_visible();expect(p.get_by_role('button',name='Lưu bản nháp',exact=True).first).to_be_visible();fits(p)
   p.get_by_role('link',name='← Kho nội dung',exact=True).click();expect(p.get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible();p.locator('.inventory-initial').get_by_role('link',name='Tạo nội dung từ kho trống',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung')).to_be_visible()
  assert not errors and not writes,(errors,writes)
  rows.append({'width':w,'state':'navigation regression','clear_route':True,'missing_content_back':True,'breadcrumb_keyboard_back':True,'filled_cancel_keyboard_back':True,'three_editor_keyboard_entries':True,'content_writes':0})
  c.close()
 b.close()
pathlib.Path('content-r25-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps(rows,ensure_ascii=False))
