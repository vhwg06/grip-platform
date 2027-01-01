"""Actual read-only native catalog filter options and disclosure state; no cart writes."""
import json,os,hashlib,re,base64,math
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from xml.etree import ElementTree as ET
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
# Full pinned Figma source selected facet rows: include the illustrative count
# instead of hiding the missing live per-option count. The result toolbar total
# is authoritative for the current query, not a complete facet-count projection.
REPO=Path(__file__).resolve().parents[2]
CHECK_PATH=REPO/'frontend/src/lib/foundation/assets/check.png'
CHECK_DEV_PATH='/src/lib/foundation/assets/check.png'
CHECK_GIT='229ef4f0d02322dbaedb8bae9ac97f70ceb99f33'
CHECK_SHA256='c4f970fe086fc04b8b57b8ce1dd516e0e0a48697d872517c57fa2a4204151ddf'
SOURCE={
 1440:('924:112','State-Public-catalog-Browse-Filter-applied-Group-expanded-Desktop-1440__924-112.svg','b8cc66cd50c7023e16999e0fa5b48e38089147cc',19217558,(1440,2360),(48,904,220,32),'pattern16_924_112','image10_924_112'),
 390:('924:243','State-Public-catalog-Browse-Filter-open-Mobile-390__924-243.svg','3690a17858d523783d72552133ecded5305ea53a',12904278,(390,2220),(40,200,310,36),'pattern11_924_243','image9_924_243'),
}
native_evidence=[]
def png_evidence(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def check_asset_bytes():
 data=CHECK_PATH.read_bytes()
 assert len(data)==382 and hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==CHECK_GIT
 assert hashlib.sha256(data).hexdigest()==CHECK_SHA256
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and [int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]==[24,24]
 return data
def source_capture(browser,width):
 node,name,blob,size,canvas,(x,y,w,h),pattern,image=SOURCE[width]
 path=REPO/'figma/04-module-catalog-public/public-browse-productmodel-and-resolve-variant'/name
 data=path.read_bytes()
 assert len(data)==size and hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native catalog facet reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 assert sum(r.get('width')==str(w) and r.get('height')==str(h) and r.get('transform')==f'translate({x} {y})' and r.get('fill')=='#F2E5CE' for r in rects)==1
 check=(x+w-36,y+(h-24)//2)
 assert sum(r.get('x')==str(check[0]) and r.get('y')==str(check[1]) and r.get('width')=='24' and r.get('height')=='24' and r.get('fill')==f'url(#{pattern})' for r in rects)==1
 pat=next(r for r in root.iter() if r.get('id')==pattern)
 assert any(r.tag.rsplit('}',1)[-1]=='use' and r.get('{http://www.w3.org/1999/xlink}href')=='#'+image for r in pat)
 glyph=next(r for r in root.iter() if r.get('id')==image)
 assert glyph.get('width')==glyph.get('height')=='24' and glyph.get('{http://www.w3.org/1999/xlink}href').startswith('data:image/png;base64,')
 assert base64.b64decode(glyph.get('{http://www.w3.org/1999/xlink}href').split(',',1)[1],validate=True)==check_asset_bytes()
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri(),timeout=60000);svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 crop={'x':x,'y':y,'width':w,'height':h};out=Path(f'catalog-facet-{width}-source.png')
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==[w,h]
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_label':'Ghế băng','source_illustrative_option_count':6,'source_check_body':[w-36,(h-24)//2,24,24],'source_check_sha256':CHECK_SHA256}
def capture_facet(p,summary,radio,source,initial,width,height):
 assert p.viewport_size=={'width':width,'height':height} and p.evaluate('devicePixelRatio')==1 and p.url==W+'/#/catalog'
 expect(summary).to_be_focused();expect(summary.locator('..')).to_have_attribute('open','');expect(radio).to_be_checked();expect(radio).not_to_be_focused()
 row=radio.locator('..');check=row.locator('.option-check')
 assert not radio.evaluate('(e)=>e.matches(":focus-visible")') and props(row)['outline']=='none'
 expect(row.locator('.option-label')).to_have_text('Ghế băng')
 # Only a generic label and optional numeric count can be visible in the bounded row.
 text=' '.join(row.inner_text().split());match=re.fullmatch(r'Ghế băng(?: ([0-9]+))?',text);assert match
 actual_count=int(match.group(1)) if match.group(1) is not None else None
 # A future truthful displayed selected-category count must agree with the
 # existing observed initial query total; never infer other facet counts from it.
 if actual_count is not None:assert actual_count==initial['total']
 # Exactly one public static check glyph from both pinned original source images;
 # do not allow arbitrary photos, links, additional fields or embedded content.
 assert row.locator('a,textarea,select,video,audio,iframe,object,embed,canvas,svg,source').count()==0
 assert row.locator('input').count()==1 and radio.get_attribute('type')=='radio'
 glyph=check.locator(':scope > img.grip-icon');assert row.locator('img').count()==glyph.count()==1
 expect(check).to_have_attribute('aria-hidden','true');expect(glyph).to_be_visible()
 assert glyph.get_attribute('alt')=='' and glyph.get_attribute('draggable')=='false'
 assert glyph.get_attribute('width')==glyph.get_attribute('height')=='24'
 pinned=check_asset_bytes();inline='data:image/png;base64,'+base64.b64encode(pinned).decode('ascii')
 current=glyph.evaluate('(e)=>e.currentSrc')
 assert current in (W.rstrip('/')+CHECK_DEV_PATH,inline)
 assert glyph.evaluate('(e)=>e.complete&&e.naturalWidth===24&&e.naturalHeight===24')
 p.evaluate('document.fonts.ready');row.scroll_into_view_if_needed();expect(summary).to_be_focused();expect(radio).not_to_be_focused()
 a,b=selected(radio,*source['source_png']['dimensions'])
 assert all(abs(actual-expected)<0.1 for actual,expected in zip([b['x']-a['x'],b['y']-a['y'],b['width'],b['height']],source['source_check_body']))
 icon=props(glyph);assert all(abs(icon[k]-b[k])<0.1 for k in ('x','y','width','height'))
 # Locator screenshots enclose fractional document rectangles. Derive the
 # native integer viewport clip explicitly, keeping every actual row pixel
 # and only its subpixel boundary surface; never rescale to source dimensions.
 assert all(props(row)[k]==a[k] for k in ('x','y','width','height'))
 left,top=math.floor(a['x']),math.floor(a['y'])
 right,bottom=math.ceil(a['x']+a['width']),math.ceil(a['y']+a['height'])
 clip={'x':left,'y':top,'width':right-left,'height':bottom-top}
 padding={'left':a['x']-left,'top':a['y']-top,'right':right-a['x']-a['width'],'bottom':bottom-a['y']-a['height']}
 assert 0<=left<right<=width and 0<=top<bottom<=height,{'viewport':[width,height],'pixel_clip':clip}
 assert all(0<=v<1 for v in padding.values()),padding
 scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 out=Path(f'catalog-facet-{width}-actual.png')
 p.screenshot(path=str(out),clip=clip,animations='disabled');rendered=png_evidence(out)
 assert rendered['dimensions']==[clip['width'],clip['height']],{'viewport':[width,height],'row_css':a,'pixel_clip':clip,'actual_dimensions':rendered['dimensions']}
 assert all(props(row)[k]==a[k] for k in ('x','y','width','height')) and p.evaluate('()=>({x:scrollX,y:scrollY})')==scroll
 expect(summary).to_be_focused();expect(radio).to_be_checked();expect(radio).not_to_be_focused()
 assert not radio.evaluate('(e)=>e.matches(":focus-visible")') and props(row)['outline']=='none'
 return {'node':source['node'],'source_evidence':source,'actual_png':rendered,'route_template':'/catalog','fixture':'synthetic public catalog seed, default Ghế băng category, three actual public products','state':'expanded category group, selected Ghế băng row neutral; focus on category summary outside capture','viewport':[width,height],'dpr':1,'actual_row':a,'actual_pixel_clip':clip,'actual_enclosing_edge_padding_css_px':padding,'actual_viewport_scroll':scroll,'actual_check':b,'actual_check_asset_git':CHECK_GIT,'actual_check_asset_sha256':CHECK_SHA256,'actual_check_asset_native_dimensions':[24,24],'actual_label':'Ghế băng','actual_displayed_option_count':actual_count,'actual_query_total':initial['total'],'initial_response_fields':sorted(initial),'scope':'full native selected radio row only, including the source illustrative count 6; actual query total is separate from option count; actual raster exact integer enclosure of full CSS row with <1px neutral surface on each edge, no resampling; no complete facet-count projection or whole-frame/pixel claim','revision':os.environ.get('GITHUB_SHA','local')}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 sources={width:source_capture(b,width) for width in (1440,390)}
 for width,height in ((390,2220),(1440,2360)):
  p=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1);p.set_default_timeout(15000);write=[];errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:write.append(r.url) if r.method not in ('GET','HEAD','OPTIONS') and any(seg in urlsplit(r.url).path for seg in ('/cart','/orders','/engagement/lists')) else None)
  def initial_query(r):
   return r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/catalog/products' and parse_qs(urlsplit(r.url).query)=={'page':['1'],'limit':['12'],'sort':['relevant'],'category':['Ghế băng']}
  with p.expect_response(initial_query) as initial_response:
   p.goto(W+'/#/catalog')
  response=initial_response.value;assert response.ok;initial=response.json()
  assert initial['total']==3;result(p,initial);expect(p.locator('.toolbar p')).to_have_text('3 sản phẩm')
  assert current_cart(p)==[]
  if width==390:
   trigger=p.get_by_role('button',name='Lọc sản phẩm',exact=True);trigger.focus();p.keyboard.press('Enter');scope=p.get_by_role('dialog',name='Lọc sản phẩm',exact=True);expect(scope.get_by_role('button',name='Đóng bộ lọc')).to_be_focused()
  else:scope=p.get_by_role('complementary',name='Bộ lọc máy tính')
  summary=open_group(scope,'Danh mục')
  bench=scope.get_by_role('radio',name='Ghế băng',exact=True);sofa=scope.get_by_role('radio',name='Ghế sofa',exact=True);allcat=scope.get_by_role('radio',name='Tất cả',exact=True)
  a,check=selected(bench,310 if width==390 else 220,36 if width==390 else 32)
  unselected(sofa);unselected(allcat)
  assert not write and current_cart(p)==[]
  native=capture_facet(p,summary,bench,sources[width],initial,width,height)
  assert not write and current_cart(p)==[]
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
  native.update({'capture_radio_focus_visible':False,'initial_fixture_total_3':True,'keyboard_sofa_zero_and_return_bench_3':True,'material_price_clear_and_reset':True,'no_cart_order_engagement_writes':True,'mobile_escape_and_trigger_focus':width==390});native_evidence.append(native)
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
 assert len(native_evidence)==2 and {n['node'] for n in native_evidence}=={'924:112','924:243'}
 Path('catalog-facet-native-evidence.json').write_text(json.dumps(native_evidence,ensure_ascii=False,indent=2)+'\n')
 Path('result.json').write_text(json.dumps(rows,indent=2)+'\n');print('PASS exact native selected rows/chevrons, genuine API zero/instant/material/price/reset, keyboard/focus/short viewport, zero cart writes')
 b.close()
