"""Real native source coupon visual baseline/candidate, only isolated synthetic cart."""
import os,sys,json,hashlib,math
from xml.etree import ElementTree as ET
from pathlib import Path
from datetime import datetime,timedelta
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
url=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
candidate="--candidate" in sys.argv
screens=Path.cwd()
# Applied coupon source strips are same state, not the same sample amount.
# Keep actual live server pricing; never substitute the reference discount.
APPLIED_NATIVE={
 1440:('1031:445',1080,'State-Checkout-Manage-Shopping-Bag-Coupon-applied-Desktop-1440__1031-445.svg','fcc2044fe87e0d16188adabd3a34113b5e7bbbf3',64,704,820,64),
 390:('1031:516',980,'State-Checkout-Manage-Shopping-Bag-Coupon-applied-Mobile-390__1031-516.svg','a20b253aa29747ae03574627a868fe8018f06a42',24,688,342,80),
}
def quote_response(code,moc_qty):
 def matches(response):
  if urlsplit(response.url).path!='/api/v1/promotions/quote' or response.request.method!='POST':return False
  body=response.request.post_data_json
  return body.get('coupon_code')==code and sorted((i['product_id'],i['quantity']) for i in body['items'])==[('moc',moc_qty),('noma',2)]
 return matches

def check_cart_quote(response,code,moc_qty,gross,discount,total,error=None):
 assert response.status==200,'cart promotion quote HTTP '+str(response.status)
 body=response.request.post_data_json
 assert body['coupon_code']==code
 assert sorted((i['product_id'],i['quantity']) for i in body['items'])==[('moc',moc_qty),('noma',2)]
 # The backend must price the exact chosen variants/quantities, not a
 # stale Cart snapshot or product-only aggregate.
 identity=lambda rows:sorted((i['product_id'],i['variant_id'],i['quantity']) for i in rows)
 assert len(body['items'])==2 and all(i.get('variant_id') for i in body['items'])
 q=response.json()
 assert len(q['lines'])==2 and identity(q['lines'])==identity(body['items'])
 assert sum(i['base_unit_vnd']*i['quantity'] for i in q['lines'])==gross
 assert sum(i['coupon_vnd'] for i in q['lines'])==discount and all(i['automatic_vnd']==0 for i in q['lines'])
 assert (q['regular_merchandise_vnd'],q['automatic_discount_vnd'],q['coupon_discount_vnd'],q['total_vnd'])==(gross,0,discount,total)
 assert q['shipping_pending'] is True and q['shipping_vnd']==0 and q['shipping_discount_vnd']==0
 assert q['coupon_error']==error
 if code=='GRIP10':
  assert q['coupon']['code']=='GRIP10' and q['coupon']['effect']=='percent' and q['coupon']['value']==5
 else:assert q['coupon'] is None
 return q

def safe_coupon_png(node,kind,data):
 assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
 name=node.replace(':','-')+'-'+kind+'.png'
 (screens/name).write_bytes(data)
 return {'kind':kind,'filename':name,'sha256':hashlib.sha256(data).hexdigest(),
         'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

def capture_coupon_native(browser,p,strip,q):
 viewport=p.viewport_size;w=viewport['width']
 node,h,filename,sha,x,y,strip_w,strip_h=APPLIED_NATIVE[w]
 assert viewport=={'width':w,'height':h} and p.evaluate('devicePixelRatio')==1
 assert urlsplit(p.url).fragment=='/cart'
 src=Path(__file__).resolve().parents[3]/'figma/05-module-checkout/checkout-purchase-journey'/filename
 data=src.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==(w,h)
 rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 same=lambda r:float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(strip_w-1) and r.get('height')==str(strip_h-1) and r.get('rx')=='7.5'
 assert any(same(r) and r.get('fill')=='#E5EFE8' for r in rects)
 assert any(same(r) and r.get('stroke')=='#C8DCCF' for r in rects)
 assert q['coupon']['code']=='GRIP10' and q['coupon_discount_vnd']==407500 and q['total_vnd']==7742500
 expect(strip).to_be_visible()
 label=strip.get_by_text('Mã khuyến mãi',exact=True)
 status=strip.get_by_role('status')
 remove=strip.get_by_role('button',name='Xóa mã',exact=True)
 expect(label).to_be_visible()
 expect(status).to_contain_text('GRIP10')
 expect(status).to_contain_text('Giảm 407.500')
 expect(remove).to_be_visible();expect(remove).to_be_enabled()
 assert strip.locator('input,textarea,select,a').count()==0 and strip.locator('button').count()==1
 expect(strip).to_have_css('background-color','rgb(229, 239, 232)')
 expect(strip).to_have_css('border-top-color','rgb(200, 220, 207)')
 expect(strip).to_have_css('border-radius','8px')
 expect(status).to_have_css('color','rgb(47, 107, 80)')
 expect(remove).to_have_css('color','rgb(128, 95, 36)')
 box=strip.bounding_box()
 parts={'label':label.bounding_box(),'status':status.bounding_box(),'remove':remove.bounding_box()}
 assert box and all(parts.values())
 assert abs(box['width']-strip_w)<1 and abs(box['height']-strip_h)<1
 assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=w+.5 and box['y']+box['height']<=h+.5
 assert p.evaluate('window.scrollY')==0 and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 for part in parts.values():
  assert part['x']>=box['x'] and part['y']>=box['y'] and part['x']+part['width']<=box['x']+box['width']+.5 and part['y']+part['height']<=box['y']+box['height']+.5
 assert parts['status']['x']+parts['status']['width']<=parts['remove']['x']+.5
 focus={'focused':remove.evaluate('(e)=>e===document.activeElement'),'focus_visible':remove.evaluate("(e)=>e.matches(':focus-visible')")}
 source_context=browser.new_context(viewport=viewport,device_scale_factor=1,offline=True)
 try:
  source_page=source_context.new_page();source_page.goto(src.as_uri())
  assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':w,'height':h}
  source_png=source_page.screenshot(clip={'x':x,'y':y,'width':strip_w,'height':strip_h},animations='disabled')
 finally:source_context.close()
 actual_png=strip.screenshot(animations='disabled')
 assert p.evaluate('window.scrollY')==0
 screenshots=[safe_coupon_png(node,'source-applied-coupon',source_png),safe_coupon_png(node,'actual-applied-coupon',actual_png)]
 evidence={'node':node,'source_blob':sha,'viewport':viewport,'dpr':1,'state':'coupon-applied',
           'route':'/#/cart','fixture':'isolated synthetic Moc x1 / Noma x2, real staff-activated GRIP10 5 percent',
           'commit':os.environ.get('GITHUB_SHA'),'screenshots':screenshots,
           'source_crop':{'x':x,'y':y,'width':strip_w,'height':strip_h},'actual_crop':box,'actual_parts':parts,'remove_focus':focus,
           'source_illustrative_discount_vnd':320500,'actual_quote':{'coupon_code':'GRIP10','percent':5,'gross_vnd':q['regular_merchandise_vnd'],'discount_vnd':q['coupon_discount_vnd'],'total_vnd':q['total_vnd']},
           'scope':'relative applied-state strip, code/status and Remove only; illustrative saving and currency copy differ from correct current server quote; no whole-frame parity claim'}
 (screens/(node.replace(':','-')+'-coupon-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('COUPON_NATIVE_OBJECTIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

INVALID_NATIVE={
 1440:('1031:571',1080,'State-Checkout-Manage-Shopping-Bag-Coupon-invalid-Desktop-1440__1031-571.svg','5483db15b096218603ff7f0576781ed0df212f1a',64,704,820,60,120),
 390:('1031:642',980,'State-Checkout-Manage-Shopping-Bag-Coupon-invalid-Mobile-390__1031-642.svg','9eb9dd28aa7b904c9ebd47791dabffb31a91ac14',24,688,342,76,140),
}
INVALID_TITLE='Mã khuyến mãi'
INVALID_STATUS='Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.'
def capture_invalid_coupon_native(browser,p,q):
 viewport=p.viewport_size;w=viewport['width']
 node,h,filename,sha,x,y,source_w,source_h,panel_h=INVALID_NATIVE[w]
 assert viewport=={'width':w,'height':h} and p.evaluate('devicePixelRatio')==1
 assert urlsplit(p.url).fragment=='/cart'
 src=Path(__file__).resolve().parents[3]/'figma/05-module-checkout/checkout-purchase-journey'/filename
 data=src.read_bytes()
 assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
 svg=ET.fromstring(data)
 assert (int(svg.attrib['width']),int(svg.attrib['height']))==(w,h)
 rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 same=lambda r:float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(source_w-1) and r.get('height')==str(panel_h-1) and r.get('rx')=='7.5'
 assert any(same(r) and r.get('fill')=='#F4E2DE' for r in rects)
 assert any(same(r) and r.get('stroke')=='#E9B5AA' for r in rects)
 assert q['coupon_error']=='INVALID_CODE' and q['coupon'] is None and q['coupon_discount_vnd']==0
 assert q['regular_merchandise_vnd']==q['total_vnd']==8150000 and q['automatic_discount_vnd']==0
 panel=p.locator('details.coupon.coupon-error')
 expect(panel).to_have_count(1);expect(panel).to_be_visible();expect(panel).to_have_attribute('open','')
 title=panel.locator('summary');status=panel.get_by_role('status');form=panel.locator('form.inline-form')
 expect(title).to_have_text(INVALID_TITLE);expect(status).to_have_text(INVALID_STATUS)
 expect(title).to_be_visible();expect(status).to_be_visible();expect(form).to_be_visible()
 assert panel.locator(':scope > summary').count()==1 and panel.locator(':scope > p[role=status]').count()==1 and panel.locator(':scope > form').count()==1
 assert panel.evaluate("(e)=>e.children.length===3")
 assert title.locator('a,button,input,textarea,select,img,svg,iframe,canvas').count()==0
 assert status.locator('a,button,input,textarea,select,img,svg,iframe,canvas').count()==0
 expect(panel).to_have_css('background-color','rgb(244, 226, 222)')
 expect(panel).to_have_css('border-top-color','rgb(233, 181, 170)')
 expect(panel).to_have_css('border-radius','8px')
 assert p.evaluate('window.scrollY')==0 and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 box=panel.bounding_box();title_box=title.bounding_box();status_box=status.bounding_box();form_box=form.bounding_box()
 assert box and title_box and status_box and form_box
 # Bound the screenshot strictly above the actual inline form. The form's
 # synthetic typed code, input/Apply control and neighboring totals cannot
 # enter this crop. Use native viewport and truthful actual status.
 left=math.floor(box['x']);top=math.floor(box['y'])
 right=math.ceil(box['x']+box['width']);bottom=math.floor(form_box['y'])
 clip={'x':left,'y':top,'width':right-left,'height':bottom-top}
 assert 0<=left<right<=w and 0<=top<bottom<=h and bottom<=form_box['y']
 assert abs(box['x']-x)<=1 and abs(box['width']-source_w)<=1
 for part in (title_box,status_box):
  assert left<=part['x'] and top<=part['y'] and part['x']+part['width']<=right and part['y']+part['height']<=bottom
 assert form.evaluate("""(e,c)=>{
  return Array.from(e.querySelectorAll('input,button,textarea,select')).every(n=>n.getBoundingClientRect().top>=c.y+c.height);
 }""",clip)
 assert panel.evaluate("""(e)=>{
  return Array.from(e.querySelectorAll(':scope > summary,:scope > p[role=status]')).every(n=>{
   const r=n.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
   return !!hit&&(hit===n||n.contains(hit));
  });
 }""")
 source_context=browser.new_context(viewport=viewport,device_scale_factor=1,offline=True)
 try:
  sp=source_context.new_page();sp.goto(src.as_uri())
  assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':w,'height':h}
  source_png=sp.screenshot(clip={'x':x,'y':y,'width':source_w,'height':source_h},animations='disabled')
 finally:source_context.close()
 expect(title).to_have_text(INVALID_TITLE);expect(status).to_have_text(INVALID_STATUS)
 assert panel.bounding_box()==box and form.bounding_box()==form_box and p.evaluate('window.scrollY')==0
 actual_png=p.screenshot(clip=clip,animations='disabled')
 screenshots=[safe_coupon_png(node,'source-invalid-coupon',source_png),safe_coupon_png(node,'actual-invalid-coupon',actual_png)]
 evidence={'node':node,'source_blob':sha,'viewport':viewport,'dpr':1,'state':'invalid coupon, no discount',
           'route':'/#/cart','fixture':'isolated synthetic cart, live invalid coupon quote','commit':os.environ.get('GITHUB_SHA'),
           'screenshots':screenshots,'source_crop':{'x':x,'y':y,'width':source_w,'height':source_h},'actual_crop':clip,
           'metrics':{'title':title_box,'status':status_box,'form_top':form_box['y'],'background':panel.evaluate('(e)=>getComputedStyle(e).backgroundColor'),
                      'border':panel.evaluate('(e)=>getComputedStyle(e).borderTopColor')},
           'copy':{'title':INVALID_TITLE,'status':INVALID_STATUS},
           'authority':{'coupon_error':q['coupon_error'],'discount_vnd':0,'total_unchanged':True},
           'scope':'invalid coupon heading/validation status above form only; no typed code, input, Apply, other totals or full frame'}
 (screens/(node.replace(':','-')+'-invalid-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('INVALID_COUPON_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,route):p.goto(url+"/#/"+route)
def capture(p,w,stage):
 p.evaluate("window.scrollTo(0,0)")
 g=p.evaluate("""()=>{const m=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return{x:r.x,y:r.y,w:r.width,h:r.height,bg:c.backgroundColor,border:c.borderTopColor,text:e.innerText}};return{width:innerWidth,height:innerHeight,panel:m('.coupon-resolved')||m('.coupon.coupon-error'),status:m('.coupon-resolved [role=status]')||m('#coupon-validation'),remove:m('.coupon-resolved button'),summary:m('.summary'),cta:m('.cart-continue'),rows:[...document.querySelectorAll('.summary .rows>div')].map(e=>({label:e.querySelector('dt')?.innerText,amount:e.querySelector('dd')?.innerText,y:e.getBoundingClientRect().y,h:e.getBoundingClientRect().height})),scrollWidth:document.documentElement.scrollWidth}}""")
 p.screenshot(path=screens/f"{stage}-{w}-viewport.png")
 p.screenshot(path=screens/f"{stage}-{w}-full.png",full_page=True)
 (screens/f"{stage}-{w}.json").write_text(json.dumps(g,ensure_ascii=False,indent=2))
 assert g["scrollWidth"]==w,g
 return g
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
 staff=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
 go(staff,"admin/promotions")
 staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"]);staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"]);button(staff,"Đăng nhập").click()
 expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
 staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
 staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA native coupon only")
 staff.get_by_role("textbox",name="Mã khuyến mãi",exact=True).fill("GRIP10")
 staff.get_by_role("spinbutton",name="Giá trị giảm (%)",exact=True).fill("5")
 now=datetime.now()
 staff.get_by_role("textbox",name="Bắt đầu",exact=True).fill((now-timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
 staff.get_by_role("textbox",name="Kết thúc",exact=True).fill((now+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
 button(staff,"Lưu").click()
 expect(button(staff,"Kích hoạt")).to_be_visible(timeout=15000)
 button(staff,"Kích hoạt").click()
 if button(staff,"Xác nhận").count():button(staff,"Xác nhận").click()
 expect(button(staff,"Tắt khuyến mãi")).to_be_visible()
 staff.close()
 for w in (1440,390):
  p=b.new_page(viewport={"width":w,"height":1080 if w==1440 else 980},locale="vi-VN",device_scale_factor=1)
  p.set_default_timeout(15000);errors=[];forbidden=[]
  p.on("pageerror",lambda e:errors.append(str(e)))
  p.on("request",lambda r:forbidden.append(r.url) if r.method=="POST" and any(r.url.endswith(x) for x in ("/api/v1/orders","/api/v1/checkout/quote","/api/v1/checkout/payment-attempts","/api/v1/reviews")) else None)
  for slug,qty in (("moc",1),("noma",2)):
   go(p,"products/"+slug)
   for _ in range(qty-1):button(p,"Tăng số lượng").click()
   button(p,"Thêm vào giỏ").click()
   expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
  p.locator("header a.cart").click()
  expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",level=1)).to_be_visible()
  p.get_by_text("Thêm mã",exact=True).click()
  coupon=p.get_by_role("textbox",name="Mã khuyến mãi")
  with p.expect_response(quote_response("WRONG-QA",1)) as invalid_quote:
   coupon.fill("WRONG-QA");button(p,"Áp dụng").click()
  invalid_pricing=check_cart_quote(invalid_quote.value,"WRONG-QA",1,8150000,0,8150000,"INVALID_CODE")
  expect(p.get_by_role("status").filter(has_text="Mã không hợp lệ")).to_have_text("Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.")
  expect(coupon).to_have_value("WRONG-QA");expect(button(p,"Tiếp tục")).to_be_disabled()
  expect(p.get_by_role("complementary").locator(".total dd" if w==1440 else ".compact-total")).to_contain_text("8.150.000")
  expect(p.locator(".coupon-resolved")).to_have_count(0)
  invalid=capture(p,w,"invalid")
  if candidate:
   capture_invalid_coupon_native(b,p,invalid_pricing)
   assert p.viewport_size=={"width":w,"height":1080 if w==1440 else 980}
  with p.expect_response(quote_response("GRIP10",1)) as applied_quote:
   coupon.fill("GRIP10");button(p,"Áp dụng").click()
  applied_pricing=check_cart_quote(applied_quote.value,"GRIP10",1,8150000,407500,7742500)
  variants=lambda q:{i['product_id']:i['variant_id'] for i in q['lines']}
  assert variants(invalid_pricing)==variants(applied_pricing)
  strip=p.locator(".coupon-resolved")
  expect(strip.get_by_role("status")).to_contain_text("407.500")
  expect(button(p,"Tiếp tục")).to_be_enabled()
  total=p.get_by_role("complementary").locator(".total dd" if w==1440 else ".compact-total")
  expect(total).to_contain_text("7.742.500")
  applied=capture(p,w,"applied")
  if candidate:capture_coupon_native(b,p,strip,applied_pricing)
  if w==390:
   button(p,"Xem chi tiết").click();expect(button(p,"Thu gọn")).to_be_visible()
   expanded=capture(p,w,"applied-expanded")
   button(p,"Thu gọn").click()
  else:expanded=applied
  if candidate:
   assert invalid["panel"]["bg"]=="rgb(244, 226, 222)" and invalid["panel"]["border"]=="rgb(233, 181, 170)",invalid
   assert applied["status"]["h"]<20,applied
   assert applied["panel"]["h"]<= (80 if w==390 else 64)+1,applied
   assert applied["panel"]["bg"]=="rgb(229, 239, 232)" and applied["panel"]["border"]=="rgb(200, 220, 207)",applied
   assert any(row["label"]=="Mã khuyến mãi" and "GRIP10" in row["amount"] and "407.500" in row["amount"] for row in expanded["rows"]),expanded
   assert not any("Ưu đãi sản phẩm" in (row["label"] or "") for row in expanded["rows"]),expanded
  with p.expect_response(quote_response("GRIP10",2)) as changed_quote:
   p.locator(".cartline").filter(has_text="Ghế băng Mộc").get_by_role("button",name="Tăng số lượng").click()
  changed_pricing=check_cart_quote(changed_quote.value,"GRIP10",2,11340000,567000,10773000)
  assert variants(changed_pricing)==variants(applied_pricing) and changed_pricing['coupon']==applied_pricing['coupon']
  expect(strip.get_by_role("status")).to_contain_text("567.000");expect(total).to_contain_text("10.773.000")
  with p.expect_response(quote_response(None,2)) as removed_quote:
   button(p,"Xóa mã").focus();p.keyboard.press("Enter");expect(strip).to_have_count(0);expect(coupon).to_be_focused();expect(total).to_contain_text("11.340.000")
  removed_pricing=check_cart_quote(removed_quote.value,None,2,11340000,0,11340000)
  assert variants(removed_pricing)==variants(applied_pricing)
  expect(coupon).to_have_value('')
  expect(button(p,"Tiếp tục")).to_be_enabled()
  print(f"PASS PRO-I02 native actual {w}: invalid zero discount, validated live coupon, same-variant reprice and keyboard removal; exact current quote allocations",flush=True)
  assert not errors and not forbidden,(errors,forbidden)
  print(f"PASS baseline={not candidate} native coupon {w}: invalid {invalid['panel']['w']}x{invalid['panel']['h']}, applied {applied['panel']['w']}x{applied['panel']['h']}, truthful totals and removal",flush=True)
  p.close()
 if candidate:
  # Normal isolated staff UI authoring of one genuine automatic promotion,
  # then normal cart quote yields BOTH independently authoritative components.
  staff=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
  go(staff,"admin/promotions")
  staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"]);staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"]);button(staff,"Đăng nhập").click()
  expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
  staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
  button(staff,"Giảm giá tự động").click()
  staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA actual automatic 10 percent")
  staff.get_by_role("spinbutton",name="Giá trị giảm (%)",exact=True).fill("10")
  staff.locator("label").filter(has_text="Áp dụng cho").locator("select").select_option("all")
  now=datetime.now()
  staff.get_by_role("textbox",name="Bắt đầu",exact=True).fill((now-timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
  staff.get_by_role("textbox",name="Kết thúc",exact=True).fill((now+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
  button(staff,"Lưu").click();expect(button(staff,"Kích hoạt")).to_be_visible(timeout=15000)
  button(staff,"Kích hoạt").click()
  if button(staff,"Xác nhận").count():button(staff,"Xác nhận").click()
  expect(button(staff,"Tắt khuyến mãi")).to_be_visible();staff.close()
  for w in (1440,390):
   p=b.new_page(viewport={"width":w,"height":1080 if w==1440 else 980},locale="vi-VN")
   p.set_default_timeout(15000);errors=[];forbidden=[]
   p.on("pageerror",lambda e:errors.append(str(e)))
   p.on("request",lambda r:forbidden.append(r.url) if r.method=="POST" and any(r.url.endswith(x) for x in ("/api/v1/orders","/api/v1/checkout/quote","/api/v1/checkout/payment-attempts","/api/v1/reviews")) else None)
   for slug,qty in (("moc",1),("noma",2)):
    go(p,"products/"+slug)
    for _ in range(qty-1):button(p,"Tăng số lượng").click()
    button(p,"Thêm vào giỏ").click()
    expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
   p.locator("header a.cart").click()
   expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",level=1)).to_be_visible()
   p.get_by_text("Thêm mã",exact=True).click();p.get_by_role("textbox",name="Mã khuyến mãi").fill("GRIP10")
   with p.expect_response(lambda r:r.url.endswith("/api/v1/promotions/quote") and r.request.method=="POST" and r.request.post_data_json.get("coupon_code")=="GRIP10") as got:button(p,"Áp dụng").click()
   assert got.value.ok
   q=got.value.json()
   assert (q["regular_merchandise_vnd"],q["automatic_discount_vnd"],q["coupon_discount_vnd"],q["total_vnd"])==(8150000,815000,366750,6968250),q
   strip=p.locator(".coupon-resolved");expect(strip.get_by_role("status")).to_contain_text("366.750")
   expect(p.get_by_role("complementary").locator(".total dd" if w==1440 else ".compact-total")).to_contain_text("6.968.250")
   if w==390:button(p,"Xem chi tiết").click()
   actual=capture(p,w,"combined")
   assert any(row["label"]=="Ưu đãi sản phẩm" and "815.000" in row["amount"] for row in actual["rows"]),actual
   assert any(row["label"]=="Mã khuyến mãi" and "GRIP10" in row["amount"] and "366.750" in row["amount"] for row in actual["rows"]),actual
   assert not errors and not forbidden,(errors,forbidden)
   print(f"PASS native combined actual {w}: gross8150000, auto815000, coupon366750, total6968250, separate genuine rows",flush=True)
   p.close()
 b.close()
