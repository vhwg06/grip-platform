"""Actual read-only native catalog filter options and disclosure state; no cart writes."""
import json,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
rows=[]
def props(loc):
 return loc.evaluate('''e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:r.x,y:r.y,width:r.width,height:r.height,bg:s.backgroundColor,outline:s.outlineStyle,outlineWidth:s.outlineWidth,visibility:s.visibility,transform:s.transform}}''')
def current_cart(p):
 return p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
def result(p,body):
 expect(p.locator('.toolbar p')).to_have_text(str(body['total'])+' sản phẩm')
 cards=p.locator('.catalog-results article.catalog-card');expect(cards).to_have_count(len(body['items']))
 assert [x.inner_text() for x in cards.locator('h3').all()]==[r['name'] for r in body['items']]
 if body['total']==0:expect(p.get_by_role('heading',name='Chưa có sản phẩm phù hợp',exact=True)).to_be_visible()
 assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
def changed(p,action,query):
 def matches(r):
  if r.request.method!='GET' or urlsplit(r.url).path!='/api/v1/catalog/products':return False
  a=parse_qs(urlsplit(r.url).query)
  return all((a.get(k,[None])[0])==v for k,v in query.items())
 with p.expect_response(matches) as response:action()
 res=response.value;assert res.ok;body=res.json();result(p,body)
 return body
def current_query(category='Ghế băng',material=None,max_price=None):
 return {'category':category,'material':material,'max_price':max_price}
def selected(radio,source_width=None,source_height=None):
 expect(radio).to_be_checked();row=radio.locator('..');check=row.locator('.option-check')
 expect(check).to_be_visible();a=props(row);b=props(check)
 assert a['bg']=='rgb(242, 229, 206)',a
 assert b['width']==24 and b['height']==24 and abs(b['x']+24-(a['x']+a['width']-12))<0.1,(a,b)
 assert abs((b['y']+12)-(a['y']+a['height']/2))<0.1,(a,b)
 if source_width is not None:assert abs(a['width']-source_width)<0.1 and a['height']==source_height,a
 assert row.locator('input').get_attribute('type')=='radio'
 assert row.locator('input').get_attribute('name')
 return a,b
def unselected(radio):
 expect(radio).not_to_be_checked();row=radio.locator('..');expect(row.locator('.option-check')).not_to_be_visible();assert props(row)['bg']=='rgba(0, 0, 0, 0)'
def open_group(scope,name):
 summary=scope.get_by_text(name,exact=True);glyph=summary.locator('.facet-chevron')
 assert props(glyph)['transform']=='none' and props(glyph)['width']==24 and props(glyph)['height']==24
 summary.focus();summary.press('Enter');expect(summary.locator('..')).to_have_attribute('open','')
 assert props(glyph)['transform']=='matrix(-1, 0, 0, -1, 0, 0)',props(glyph)
 return summary
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 for width,height in ((390,2220),(1440,2360)):
  p=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1);p.set_default_timeout(15000);write=[];errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:write.append(r.url) if r.method not in ('GET','HEAD','OPTIONS') and any(seg in urlsplit(r.url).path for seg in ('/cart','/orders','/engagement/lists')) else None)
  p.goto(W+'/#/catalog');expect(p.locator('.toolbar p')).to_have_text('3 sản phẩm')
  assert current_cart(p)==[]
  if width==390:
   trigger=p.get_by_role('button',name='Lọc sản phẩm',exact=True);trigger.focus();p.keyboard.press('Enter');scope=p.get_by_role('dialog',name='Lọc sản phẩm',exact=True);expect(scope.get_by_role('button',name='Đóng bộ lọc')).to_be_focused()
  else:scope=p.get_by_role('complementary',name='Bộ lọc máy tính')
  summary=open_group(scope,'Danh mục')
  bench=scope.get_by_role('radio',name='Ghế băng',exact=True);sofa=scope.get_by_role('radio',name='Ghế sofa',exact=True);allcat=scope.get_by_role('radio',name='Tất cả',exact=True)
  a,check=selected(bench,310 if width==390 else 220,36 if width==390 else 32)
  unselected(sofa);unselected(allcat)
  p.evaluate('document.fonts.ready');scope.screenshot(path=f'filter-{width}.png',animations='disabled');p.screenshot(path=f'page-{width}.png',full_page=True,animations='disabled')
  bench.locator('..').screenshot(path=f'selected-row-{width}.png',animations='disabled')
  bench.locator('..').locator('.option-check').screenshot(path=f'check-{width}.png',animations='disabled')
  scope.get_by_text('Chất liệu',exact=True).locator('.facet-chevron').screenshot(path=f'chevron-{width}.png',animations='disabled')
  bench.focus();expect(bench).to_be_focused();assert props(bench.locator('..'))['outline']=='solid' and props(bench.locator('..'))['outlineWidth']=='2px'
  data=changed(p,lambda:p.keyboard.press('ArrowRight'),current_query('Ghế sofa'));assert data['total']==0
  expect(sofa).to_be_focused();selected(sofa);unselected(bench)
  expect(scope.get_by_text('Danh mục · 1',exact=True)).to_be_visible()
  if width==390:expect(scope.get_by_role('button',name='Xem 0 sản phẩm',exact=True)).to_be_visible()
  assert changed(p,lambda:p.keyboard.press('ArrowLeft'),current_query())['total']==3
  expect(bench).to_be_focused();selected(bench)
  changed(p,lambda:p.keyboard.press('ArrowLeft'),current_query(None));expect(allcat).to_be_focused();selected(allcat)
  changed(p,lambda:scope.get_by_role('button',name='Xóa bộ lọc',exact=True).click(),current_query());selected(bench)
  material=open_group(scope,'Chất liệu');wood=scope.get_by_role('radio',name='Gỗ',exact=True);wood.focus()
  changed(p,lambda:p.keyboard.press('Space'),current_query(material='Gỗ'));selected(wood);selected(bench)
  assert wood.get_attribute('name')!=bench.get_attribute('name')
  changed(p,lambda:scope.get_by_role('button',name='Xóa bộ lọc',exact=True).click(),current_query());unselected(wood);selected(bench)
  price=open_group(scope,'Giá');cap=scope.get_by_role('radio',name='Đến 2.500.000₫',exact=True);cap.focus()
  data=changed(p,lambda:p.keyboard.press('Space'),current_query(max_price='2500000'));assert data['total']==1 and data['items'][0]['name']=='Ghế băng Noma';selected(cap);selected(bench)
  if width==390:
   expect(scope.get_by_role('button',name='Xem 1 sản phẩm',exact=True)).to_be_visible()
   p.keyboard.press('Escape');expect(scope).to_be_hidden();expect(trigger).to_be_focused();expect(p.locator('.toolbar p')).to_have_text('1 sản phẩm')
   trigger.click();expect(scope.get_by_role('button',name='Xem 1 sản phẩm',exact=True)).to_be_visible();selected(cap)
   scope.get_by_role('button',name='Đóng bộ lọc').click();expect(scope).to_be_hidden();expect(trigger).to_be_focused();trigger.click()
   scope.get_by_role('button',name='Xem 1 sản phẩm',exact=True).click();expect(scope).to_be_hidden();expect(p.locator('.toolbar p')).to_have_text('1 sản phẩm')
   trigger.click()
  changed(p,lambda:scope.get_by_role('button',name='Xóa bộ lọc',exact=True).click(),current_query());selected(bench)
  if width==390:scope.get_by_role('button',name='Đóng bộ lọc').click();expect(trigger).to_be_focused()
  assert not write and not errors and current_cart(p)==[],(write,errors,current_cart(p))
  rows.append({'width':width,'height':height,'dpr':1,'state':'expanded default selected bench','source':'924:243' if width==390 else '924:112','selected_row':a,'check':check,'instant_sofa_zero':True,'native_arrows_space':True,'clear_price_reset':True,'no_cart_writes':True})
  p.close()
 for width,height in ((320,844),(390,844)):
  p=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1);p.set_default_timeout(15000);p.goto(W+'/#/catalog');expect(p.locator('.toolbar p')).to_have_text('3 sản phẩm')
  trigger=p.get_by_role('button',name='Lọc sản phẩm',exact=True);trigger.click();scope=p.get_by_role('dialog',name='Lọc sản phẩm',exact=True);expect(scope.get_by_role('button',name='Đóng bộ lọc')).to_be_focused()
  for name in ('Danh mục','Chất liệu','Giá'):open_group(scope,name)
  cap=scope.get_by_role('radio',name='Đến 2.500.000₫',exact=True);data=changed(p,lambda:cap.check(),current_query(max_price='2500000'));assert data['total']==1;selected(cap)
  apply=scope.get_by_role('button',name='Xem 1 sản phẩm',exact=True);apply.scroll_into_view_if_needed();r=apply.bounding_box();d=scope.bounding_box()
  assert r and d and d['x']>=0 and d['x']+d['width']<=width and d['y']>=0 and d['y']+d['height']<=height
  assert r['x']>=d['x'] and r['x']+r['width']<=d['x']+d['width'] and r['y']>=d['y'] and r['y']+r['height']<=height
  assert scope.evaluate('(e)=>e.scrollWidth<=e.clientWidth') and p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
  apply.focus();expect(apply).to_be_focused();p.screenshot(path=f'short-{width}.png',animations='disabled');p.keyboard.press('Escape');expect(scope).to_be_hidden();expect(trigger).to_be_focused()
  expect(p.locator('.toolbar p')).to_have_text('1 sản phẩm');assert current_cart(p)==[]
  rows.append({'width':width,'height':height,'state':'all groups expanded selected price and scrolled to view','dialog':d,'apply':r,'no_overflow':True,'escape_focus':True})
  p.close()
 Path('result.json').write_text(json.dumps(rows,indent=2)+'\n');print('PASS exact native selected rows/chevrons, genuine API zero/instant/material/price/reset, keyboard/focus/short viewport, zero cart writes')
 b.close()
