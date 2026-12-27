import os,json,re,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path('/workspace/shared/grip-qa-results/visual-r9');B=os.environ['QA_WEB_URL'].rstrip('/')
O={'candidate':'14ff433ae5c65e62aafd6a1f41cb2c6da01fa176','samples':[],'layoutBaseline':[],'outcomes':[]}
def save():(D/'text-range.json').write_text(json.dumps(O,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(5000)
 def snap():return re.sub(r'(textbox "(?:Mật khẩu[^"]*|Password[^"]*)":\s*)[^\n]+',r'\1[REDACTED]',p.locator('body').aria_snapshot())[:38000]
 def record(k):O[k]=snap();save()
 def go(r):p.goto(B+'/#/'+r);p.wait_for_timeout(400)
 def select_label(label):
  for l in p.locator('select').all():
   if l.is_visible() and l.locator('option').filter(has_text=re.compile('^'+re.escape(label)+'$')).count():
    l.select_option(label=label);return True
  return False
 def fill(name,v):p.get_by_role('textbox',name=name,exact=True).first.fill(v)
 def ref(kind,code,name):
  go('admin/references');p.get_by_role('link',name='Thêm bản ghi',exact=True).click();p.get_by_role('combobox',name='Loại bản ghi',exact=True).select_option(label=kind)
  fill('Mã ổn định',code);fill('Tên hiển thị',name);record('new-'+code)
  if kind=='Định nghĩa thuộc tính':
   if not select_label('Danh sách lựa chọn'):raise Exception('Observed enum control not found')
  else:
   if not select_label('QA R12 Media Size'):raise Exception('Definition option not found')
  p.get_by_role('button',name='Lưu thay đổi',exact=True).click();p.wait_for_timeout(800);record('saved-'+code)
 def outcome(w,stage):
  p.set_viewport_size({'width':w,'height':844});p.wait_for_timeout(200)
  summary=p.locator('summary').filter(has_text=re.compile('Kết quả từng phiên bản')).first
  if summary.count() and not summary.evaluate("el=>el.parentElement.open"):
   summary.focus();p.keyboard.press('Enter');p.wait_for_timeout(120)
  data=p.evaluate("""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,title:document.title,lines:[...document.querySelectorAll('p')].filter(e=>e.offsetHeight&&/Đã tạo gr-/.test(e.innerText)).map(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e),rg=document.createRange();rg.selectNodeContents(e);let boxes=[...rg.getClientRects()].map(b=>[b.left,b.right,b.top,b.bottom]);return {text:e.innerText,bounds:[r.left,r.right,r.top,r.bottom],ranges:boxes,wrap:s.overflowWrap,break:s.wordBreak,userSelect:s.userSelect,within:boxes.every(b=>b[0]>=r.left-1&&b[1]<=r.right+1&&b[0]>=-1&&b[1]<=innerWidth+1)}})})""")
  data.update(stage=stage,main=p.get_by_role('main').count(),outcomeAX=[l for l in snap().splitlines() if 'Kết quả từng phiên bản' in l or 'Đã tạo gr-' in l])
  if data['lines']:
   # Actual browser UI triple-click selects paragraph, record browser selection, not synthetic reconstruction.
   matches=p.get_by_text(re.compile(r'^1\. Đã tạo gr-'))
   if matches.count():
    el=matches.first;el.scroll_into_view_if_needed();el.click(click_count=3);data['selectedText']=p.evaluate("()=>window.getSelection().toString()");p.evaluate("()=>window.getSelection().removeAllRanges()")
  if summary.count():
   summary.focus();p.keyboard.press('Enter');p.wait_for_timeout(100)
   data['collapse']={'openAfterEnter':summary.evaluate("el=>el.parentElement.open"),'outcomeVisible':p.get_by_text(re.compile(r'^1\. Đã tạo gr-')).first.is_visible(),'focus':summary.evaluate("el=>({active:document.activeElement===el,outline:getComputedStyle(el).outline,focusVisible:el.matches(':focus-visible')})")}
   p.keyboard.press('Enter');p.wait_for_timeout(100);data['reopen']={'open':summary.evaluate("el=>el.parentElement.open"),'outcomeVisible':p.get_by_text(re.compile(r'^1\. Đã tạo gr-')).first.is_visible()}
  O['outcomes'].append(data);save()
  p.screenshot(path=str(D/f'outcome-{stage}-{w}.png'),full_page=True)
 def sample(w):
  p.set_viewport_size({'width':w,'height':844});p.wait_for_timeout(200)
  d=p.evaluate("""()=>({w:innerWidth,sw:document.documentElement.scrollWidth,title:document.title,overflowTextRanges:(()=>{let out=[],tree=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);for(let n=tree.nextNode();n;n=tree.nextNode()){if(!n.textContent.trim())continue;let p=n.parentElement;if(!p||!p.getBoundingClientRect().height||getComputedStyle(p).visibility==='hidden')continue;let r=document.createRange();r.selectNodeContents(n);for(let b of r.getClientRects())if(b.width&&b.height&&b.right>innerWidth+1)out.push({text:n.textContent.trim().slice(0,170),parent:p.tagName,box:[b.left,b.right,b.top,b.bottom],pbox:[p.getBoundingClientRect().left,p.getBoundingClientRect().right],overflowX:getComputedStyle(p).overflowX,whiteSpace:getComputedStyle(p).whiteSpace,wordBreak:getComputedStyle(p).wordBreak,overflowWrap:getComputedStyle(p).overflowWrap});}return out.slice(0,30)})(),overflowElements:[...document.querySelectorAll('body *')].filter(e=>{let b=e.getBoundingClientRect(),s=getComputedStyle(e);return b.width&&b.height&&s.visibility==='visible'&&b.right+scrollX>innerWidth+1}).map(e=>{let b=e.getBoundingClientRect();return {tag:e.tagName,text:(e.innerText||e.ariaLabel||'').trim().slice(0,120),box:[b.left+scrollX,b.right+scrollX],sw:e.scrollWidth,cw:e.clientWidth}}).slice(0,35),h1:[...document.querySelectorAll('h1')].filter(e=>e.offsetHeight).map(e=>e.innerText),controls:[...document.querySelectorAll('main fieldset,main input,main select,main button')].filter(e=>e.getBoundingClientRect().height&&e.getBoundingClientRect().width).map(e=>{let r=e.getBoundingClientRect();return {tag:e.tagName,name:(e.ariaLabel||e.labels?.[0]?.innerText||e.querySelector('legend')?.innerText||e.innerText||'').slice(0,160),box:[r.x,r.y,r.width,r.height],cw:e.clientWidth,sw:e.scrollWidth,disabled:e.disabled}}),fieldset:[...document.querySelectorAll('fieldset')].filter(e=>e.offsetHeight&&e.innerText.includes('Gán ảnh riêng')).map(e=>{let r=e.getBoundingClientRect();return {legend:e.querySelector('legend')?.innerText,rect:[r.x,r.y,r.width,r.height],cw:e.clientWidth,sw:e.scrollWidth,text:e.innerText.slice(0,700)}}),offscreen:[...document.querySelectorAll('fieldset button,fieldset input,fieldset select')].filter(e=>{let r=e.getBoundingClientRect();return r.width&&r.height&&(r.left< -1||r.right>innerWidth+1)}).map(e=>({name:e.ariaLabel||e.labels?.[0]?.innerText||e.innerText,box:[e.getBoundingClientRect().left,e.getBoundingClientRect().right]}))})""")
  d.update(ax=snap(),main=p.get_by_role('main').count(),roleStatus=p.get_by_role('status').all_inner_texts())
  # keyboard Enter/Space normal actual row-specific control navigation
  per=p.get_by_role('checkbox',name='Gán ảnh riêng cho phiên bản',exact=True).first
  per.focus();p.keyboard.press('Tab');p.wait_for_timeout(100)
  d['tabAfterOverride']=p.evaluate("""()=>({tag:document.activeElement.tagName,text:document.activeElement.innerText,labels:[...(document.activeElement.labels||[])].map(e=>e.innerText),outline:getComputedStyle(document.activeElement).outline,focusVisible:document.activeElement.matches(':focus-visible')})""")
  O['samples'].append(d);p.screenshot(path=str(D/f'text-range-{w}.png'),full_page=True);save()
 try:
  go('admin/products');p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('heading',name='Đăng nhập quản trị',exact=True).wait_for(state='detached',timeout=15000)
  # Existing gallery paths discovered through real UI, not file/source read. Reuse only synthetic product assets in disposable test fixture.
  images=[]
  for product in ('Ghế băng Mộc','Ghế băng Noma','Ghế băng Cella'):
   go('admin/products');p.get_by_role('link',name=product,exact=True).click();p.get_by_role('textbox',name='Đường dẫn ảnh 1',exact=True).wait_for(timeout=7000)
   path=p.get_by_role('textbox',name='Đường dẫn ảnh 1',exact=True).input_value()
   if path not in images:images.append(path)
   if len(images)==2:break
  if len(images)<2:
   go('catalog');p.wait_for_timeout(450)
   for path in p.locator('img').evaluate_all("els=>els.map(e=>e.getAttribute('src')).filter(x=>x&&x.startsWith('/assets/storefront/'))"):
    if path not in images:images.append(path)
    if len(images)==2:break
  if len(images)<2:raise Exception('Two distinct actual product gallery assets unavailable')
  O['galleryPaths']=images;save()
  ref('Định nghĩa thuộc tính','qa-r12-media-size','QA R12 Media Size')
  for v in ('A','B'):ref('Giá trị lựa chọn','qa-r12-media-'+v.lower(),'QA Media '+v)
  go('admin/products');p.get_by_role('link',name='Thêm sản phẩm',exact=True).click();fill('Tên sản phẩm','QA R12 Media Visual');fill('Đường dẫn','qa-r12-media-visual');p.get_by_role('combobox',name='Danh mục',exact=True).select_option(label='Ghế băng');p.get_by_role('button',name='Tạo bản nháp',exact=True).click()
  p.get_by_role('button',name='Bắt đầu cấu hình phiên bản',exact=True).wait_for(timeout=10000);p.get_by_role('button',name='Bắt đầu cấu hình phiên bản',exact=True).click();p.wait_for_timeout(550)
  p.get_by_role('button',name='Thêm nhóm',exact=True).click();p.wait_for_timeout(250);record('groupStart')
  if not select_label('QA R12 Media Size'):raise Exception('No actual group enum option')
  select_label('Kích thước');p.wait_for_timeout(150);record('groupChosen')
  for v in ('A','B'):p.get_by_role('checkbox',name=re.compile('QA Media '+v)).check()
  p.get_by_role('button',name='Lưu nhóm',exact=True).click();p.wait_for_timeout(500);p.get_by_role('button',name='Xem trước tổ hợp',exact=True).click();p.wait_for_timeout(500);record('preview')
  checks=p.get_by_role('checkbox',name=re.compile('QA Media [AB] · Mới'))
  record('previewControls')
  for l in checks.all():
   if l.is_enabled() and not l.is_checked():l.check()
  create=p.get_by_role('button',name=re.compile('Tạo .* phiên bản đã chọn')).first
  if not create.count():raise Exception('Generate selected variants unavailable')
  create.click();p.wait_for_timeout(650);record('generated')
  for i,img in enumerate(images,1):
   p.get_by_role('button',name='Thêm ảnh',exact=True).click()
   fill('Đường dẫn ảnh '+str(i),img);p.get_by_role('textbox',name='Chú thích',exact=True).nth(i-1).fill('QA image '+str(i))
  p.get_by_role('button',name='Lưu thư viện ảnh',exact=True).click();p.wait_for_timeout(650);record('gallery')
  p.set_viewport_size({'width':320,'height':844});p.wait_for_timeout(150)
  O['layoutBaseline'].append(p.evaluate("""()=>({stage:'typed-with-gallery-before-bulk',w:innerWidth,sw:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('body *')].filter(e=>{let r=e.getBoundingClientRect();return r.width&&r.height&&r.right>innerWidth+1}).map(e=>({tag:e.tagName,text:(e.innerText||'').slice(0,75),right:e.getBoundingClientRect().right})).slice(0,15)})"""))
  for w in (320,390,768,1440):outcome(w,'before-bulk')
  p.set_viewport_size({'width':1440,'height':900})
  for l in p.get_by_role('checkbox',name=re.compile('Chọn phiên bản')).all():l.check()
  p.get_by_role('combobox',name='Thao tác',exact=True).select_option(label='Gán ảnh từ thư viện');p.wait_for_timeout(250);record('bulk')
  for l in p.get_by_role('checkbox',name='Gán ảnh riêng cho phiên bản',exact=True).all():l.check()
  p.wait_for_timeout(150);record('overrides')
  # Two actual per-row assignments with distinct primary and selected order.
  overrides=p.get_by_role('checkbox',name='Gán ảnh riêng cho phiên bản',exact=True).all()
  rows=[x.locator('xpath=ancestor::fieldset[1]') for x in overrides]
  for i,row in enumerate(rows):
   row.get_by_role('checkbox',name='QA image 1',exact=True).check()
   if i==0:row.get_by_role('checkbox',name='QA image 2',exact=True).check()
   row.get_by_role('combobox',name='Ảnh chính riêng',exact=True).select_option(label=('QA image 2' if i==0 else 'QA image 1'))
  record('configuredOverrides')
  for w in (320,390,768,1440):
   outcome(w,'bulk-selected');sample(w)
  O['header']=[]
  for w in (320,390):
   p.set_viewport_size({'width':w,'height':844});go('admin/orders')
   p.get_by_role('link',name='Khuyến mãi',exact=True).first.focus();p.keyboard.press('Tab');p.wait_for_timeout(100)
   q=p.evaluate("""()=>{let e=document.activeElement,r=e.getBoundingClientRect(),m=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);return {w:innerWidth,sw:document.documentElement.scrollWidth,text:e.innerText,rect:[r.left,r.right,r.top,r.bottom],outline:getComputedStyle(e).outline,focusVisible:e.matches(':focus-visible'),hitWithin:!!m&&e.contains(m)}}""")
   p.keyboard.press('Enter');p.wait_for_timeout(500);q['route']=p.url.split('#')[-1];O['header'].append(q);save()
  save()
 except Exception as e:O['error']=str(e);save()
 b.close()

