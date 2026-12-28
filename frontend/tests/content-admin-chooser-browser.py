"""Native viewport type chooser geometry and keyboard navigation in local synthetic GRIP."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (320,390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000})
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page(); errors=[]; p.on('pageerror',lambda e:errors.append(str(e)))
  for label,kind in [('Bài viết ý tưởng','article'),('Hướng dẫn','guide'),('Trang biên tập','landing')]:
   p.goto(base+'/#/admin/content/new')
   expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
   expect(p.locator('.type-card')).to_have_count(3)
   link=p.get_by_role('link',name='Chọn '+label,exact=True)
   # Confirm each action's actual DOM text occupies one fully visible line.
   boxes=link.evaluate("""(el)=>{let span=el.querySelector('span'),r=document.createRange();r.selectNodeContents(span);
   let t=[...r.getClientRects()],c=el.getBoundingClientRect();
   return {lines:t.length,fits:t.every(b=>b.width>0&&b.left>=c.left&&b.right<=c.right&&b.top>=c.top&&b.bottom<=c.bottom&&b.left>=0&&b.right<=innerWidth)};}""")
   assert boxes=={'lines':1,'fits':True},(width,label,boxes)
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
   link.focus();expect(link).to_be_focused();p.keyboard.press('Enter')
   expect(p).to_have_url(base+'/#/admin/content/new?kind='+kind)
   expect(p.get_by_role('combobox',name='Loại nội dung',exact=True)).to_have_value(kind)
  assert not errors,errors
  print('PASS',width,'all three chooser actions single-line and contained, keyboard route selects actual semantic type',flush=True)
  ctx.close()
 browser.close()
