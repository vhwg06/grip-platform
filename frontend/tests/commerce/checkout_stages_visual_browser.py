"""R17 source-backed real pre-placement checkout stages only, both viewports."""
import os,json,hashlib,math
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
url=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
screens=Path.cwd()
def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,route):p.goto(url+"/#/"+route)
def snap(p,name):p.screenshot(path=screens/name,full_page=True)
def total(p,w,n,review=False):
 s=p.get_by_role("complementary",name="Tổng đơn hàng" if review else "Đơn hàng",exact=True)
 expect(s.locator(".total dd" if w==1440 or review else ".compact-total")).to_contain_text(n)
def assert_header(p,w):
 expect(p.get_by_role("link",name="Thoát",exact=True)).to_be_visible()
 assert p.locator("header.grip-header").evaluate("(e)=>e.getBoundingClientRect().height")==64
 expect(p.locator("header a.cart")).to_have_count(0)
 assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
TERMS_NATIVE={
 1440:("1113:1239",760,"State-Checkout-Payment-Business-context-selected-Terms-accepted-Desktop-1440__1113-1239.svg","78bba769cb74d21b10e21adc84af050789c6504f",{"x":64,"y":432,"width":400,"height":126}),
 390:("1113:1274",920,"State-Checkout-Payment-Business-context-selected-Terms-accepted-Mobile-390__1113-1274.svg","2f489814d31670e80d42dfbb627da591d1ebc72d",{"x":24,"y":630,"width":342,"height":126}),
}
TERMS_COPY="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị."
REVIEW_COPY="Xem lại đơn hàng"
def safe_terms_png(node,kind,data):
 assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
 name=node.replace(':','-')+'-'+kind+'.png'
 (screens/name).write_bytes(data)
 return {"kind":kind,"filename":name,"sha256":hashlib.sha256(data).hexdigest(),"dimensions":[int.from_bytes(data[16:20],"big"),int.from_bytes(data[20:24],"big")]}
def capture_accepted_terms(browser,p,width,term):
 node,height,filename,sha,source_clip=TERMS_NATIVE[width]
 old=p.viewport_size;native={"width":width,"height":height}
 assert old=={"width":width,"height":1180 if width==1440 else 900}
 assert urlsplit(p.url).fragment=="/checkout/payment"
 source=Path(__file__).resolve().parents[3]/"figma/05-module-checkout"/filename
 raw=source.read_bytes()
 assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha
 text=raw.decode()
 assert text.startswith(f'<svg width="{width}" height="{height}"')
 x,y=source_clip["x"],source_clip["y"]
 assert f'<rect x="{x+.5}" y="{y+.5}" width="19" height="19" rx="3.5" stroke="#805F24"/>' in text
 assert f'<rect x="{x}" y="{y+78}" width="{260 if width==1440 else 342}" height="48" rx="8" fill="#24211D"/>' in text
 try:
  p.set_viewport_size(native)
  assert p.evaluate("devicePixelRatio")==1
  form=p.locator(".payment-form")
  label=form.locator("label.check").filter(has=term)
  review=form.get_by_role("button",name=REVIEW_COPY,exact=True)
  expect(label).to_have_count(1);expect(label).to_be_visible();expect(term).to_be_checked();expect(review).to_be_enabled()
  expect(label).to_have_text(TERMS_COPY)
  expect(review).to_have_text(REVIEW_COPY)
  assert label.locator("input").count()==1 and label.locator("a,button,textarea,select,img,svg,iframe,canvas").count()==0
  assert review.locator("a,input,textarea,select,img,svg,iframe,canvas").count()==0
  # Preserve the genuine keyboard focus. Bring the actual controls into view
  # if needed, without programmatic blur or style manipulation.
  review.scroll_into_view_if_needed()
  metrics=form.evaluate("""(e)=>{
   const input=e.querySelector('label.check input[type=checkbox]'),label=input.closest('label'),button=e.querySelector('button[type=submit]');
   const rect=r=>({x:r.x,y:r.y,width:r.width,height:r.height}),range=document.createRange();range.selectNodeContents(label);
   const visible=Array.from(range.getClientRects()).filter(r=>r.width>0&&r.height>0).map(rect);
   const ib=rect(input.getBoundingClientRect()),lb=rect(label.getBoundingClientRect()),bb=rect(button.getBoundingClientRect());
   const style=b=>{const s=getComputedStyle(b);return {background:s.backgroundColor,border:s.borderTopColor,radius:s.borderRadius,focusVisible:b.matches(':focus-visible')}};
   const hit=(r,node)=>{const h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!h&&(h===node||node.contains(h));};
   return {input:ib,label:lb,text:visible,button:bb,checkboxStyle:style(input),buttonStyle:style(button),checked:input.checked,hitCheckbox:hit(ib,label),hitLabel:visible.every(r=>hit(r,label)),hitButton:hit(bb,button),scrollY:window.scrollY};
  }""")
  assert metrics["checked"] and metrics["hitCheckbox"] and metrics["hitLabel"] and metrics["hitButton"] and metrics["text"]
  rects=[metrics["input"],*metrics["text"],metrics["button"]]
  left=max(0,math.floor(min(r["x"] for r in rects))-3);top=max(0,math.floor(min(r["y"] for r in rects))-3)
  right=min(width,math.ceil(max(r["x"]+r["width"] for r in rects))+3);bottom=min(height,math.ceil(max(r["y"]+r["height"] for r in rects))+3)
  clip={"x":left,"y":top,"width":right-left,"height":bottom-top}
  assert 0<=left<right<=width and 0<=top<bottom<=height
  assert all(left<=r["x"] and top<=r["y"] and r["x"]+r["width"]<=right and r["y"]+r["height"]<=bottom for r in rects)
  assert metrics["button"]["y"]>=metrics["label"]["y"]+metrics["label"]["height"] and metrics["button"]["height"]>=44
  # Only the final label/submit children of payment form may intersect this
  # bounded crop. Exclude all adjacent payment/context/summary/PII panels.
  assert form.evaluate("""(e,c)=>{
   const label=e.querySelector('label.check:has(input[type=checkbox])'),button=e.querySelector('button[type=submit]');
   const intersects=r=>r.left<c.x+c.width&&r.right>c.x&&r.top<c.y+c.height&&r.bottom>c.y;
   return Array.from(e.children).every(n=>n===label||n===button||!intersects(n.getBoundingClientRect()))&&
      Array.from(document.querySelectorAll('.purchase-context-card,aside,header,footer,[role=alert],.payment-methods')).every(n=>!intersects(n.getBoundingClientRect()));
  }""",clip)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  source_context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
  try:
   sp=source_context.new_page();sp.goto(source.as_uri())
   assert sp.locator("svg").bounding_box()=={"x":0,"y":0,"width":width,"height":height}
   source_png=sp.screenshot(clip=source_clip,animations="disabled")
  finally:source_context.close()
  expect(term).to_be_checked();expect(review).to_be_enabled();expect(label).to_have_text(TERMS_COPY)
  assert p.evaluate("window.scrollY")==metrics["scrollY"] and review.bounding_box()==metrics["button"]
  actual_png=p.screenshot(clip=clip,animations="disabled")
  images=[safe_terms_png(node,"source-accepted-terms",source_png),safe_terms_png(node,"actual-accepted-terms",actual_png)]
  data={"node":node,"source_blob":sha,"viewport":native,"dpr":1,"route":"#/checkout/payment","fixture":"real isolated synthetic business-context quote","state":"terms accepted, review enabled","commit":os.environ.get("GITHUB_SHA"),"source_crop":source_clip,"actual_crop":clip,"metrics":metrics,"screenshots":images,"copy":{"source_terms":"Tôi đồng ý với điều khoản mua hàng.","actual_terms":TERMS_COPY,"review":REVIEW_COPY},"scope":"checkbox, terms label, gap and Review CTA only; same accepted state, explicit copy/wrap/focus and layout residuals"}
  (screens/(node.replace(':','-')+'-terms-native.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  print("ACCEPTED_TERMS_NATIVE "+json.dumps(data,separators=(",",":")),flush=True)
 finally:p.set_viewport_size(old)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
 for width in (1440,390):
  p=b.new_page(viewport={"width":width,"height":1180 if width==1440 else 900},locale="vi-VN",device_scale_factor=1)
  p.set_default_timeout(15000);errors=[];p.on("pageerror",lambda e:errors.append(str(e)));orders_post=[]
  p.on("request",lambda r:orders_post.append(r.url) if r.method=="POST" and r.url.endswith("/api/v1/orders") else None)
  payment_attempts=[]
  p.on("request",lambda r:payment_attempts.append(True) if r.method=="POST" and urlsplit(r.url).path=="/api/v1/checkout/payment-attempts" else None)
  go(p,"account/sign-in")
  p.get_by_label("Email",exact=True).fill(os.environ["QA_CUSTOMER_EMAIL"])
  p.get_by_label("Mật khẩu",exact=True).fill(os.environ["QA_CUSTOMER_PASSWORD"])
  button(p,"Đăng nhập").click()
  # Canonical member's normal business creation; no outbound communication/order.
  p.wait_for_url(lambda u:"sign-in" not in u)
  orders_before_response=p.request.get(url+"/api/v1/orders");assert orders_before_response.status==200
  orders_before=orders_before_response.json();assert isinstance(orders_before,list)
  org=p.evaluate("""async name=>{const r=await fetch('/api/v1/membership/businesses',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({name})});return{ok:r.ok,data:await r.json()}}""",f"QA Checkout {width}")
  assert org["ok"],org
  biz=org["data"]
  for slug,qty in (("moc",1),("noma",2)):
   go(p,"products/"+slug)
   for _ in range(qty-1):button(p,"Tăng số lượng").click()
   button(p,"Thêm vào giỏ").click()
   expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
  p.locator("header a.cart").click()
  expect(button(p,"Tiếp tục")).to_be_enabled();button(p,"Tiếp tục").click()
  expect(p.get_by_role("heading",level=1,name="Thông tin người mua và giao hàng" if width==1440 else "Thông tin người mua",exact=True)).to_be_visible()
  assert_header(p,width)
  email=f"qa-checkout-{width}@example.test"
  p.get_by_label("Họ tên",exact=True).fill("QA Checkout Buyer")
  p.get_by_label("Email (không bắt buộc)",exact=True).fill(email)
  p.get_by_label("Số điện thoại",exact=True).fill("123")
  p.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA address")
  # Native required/phone pattern is still enforced.
  button(p,"Tiếp tục thanh toán").click()
  assert p.get_by_label("Số điện thoại",exact=True).evaluate("(e)=>!e.validity.valid")
  p.get_by_label("Số điện thoại",exact=True).fill("0900004321")
  p.locator("#checkout-business").select_option(biz["id"])
  card=p.locator(".purchase-context-card")
  expect(card.get_by_text(f"QA Checkout {width}",exact=True)).to_be_visible()
  card.get_by_role("link",name="Thay đổi ngữ cảnh mua hàng",exact=True).click()
  expect(p.locator("#checkout-business")).to_be_focused()
  p.get_by_label("Khu vực nhận hàng").select_option("HCM")
  p.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
  expect(p.locator(".delivery-estimate").get_by_text("Phí dịch vụ dự kiến:",exact=False)).to_contain_text("80.000")
  total(p,width,"8.230.000")
  p.get_by_label("Lịch khả dụng").select_option(index=1)
  slot=p.get_by_label("Lịch khả dụng").input_value()
  expect(p.locator(".delivery-estimate").get_by_text("Lịch đã chọn:",exact=False)).to_contain_text(slot)
  snap(p,f"buyer-{width}.png")
  with p.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as quoted:
   button(p,"Tiếp tục thanh toán").click()
  assert quoted.value.ok,quoted.value.text()
  assert quoted.value.status==200
  business_payload=quoted.value.request.post_data_json;assert business_payload["business_id"]==biz["id"]
  q=quoted.value.json();assert q["snapshot"]["total_vnd"]==8230000 and q["snapshot"]["commercial"]["shipping_vnd"]==80000
  assert q["snapshot"]["business"]["business_name"]==f"QA Checkout {width}"
  expect(p.get_by_role("heading",level=1,name="Thanh toán",exact=True)).to_be_visible()
  assert_header(p,width);total(p,width,"8.230.000")
  term=p.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.",exact=True)
  expect(p.get_by_text("Đang tải phương thức…",exact=True)).not_to_be_visible()
  expect(term).not_to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_disabled()
  snap(p,f"payment-unchecked-{width}.png")
  term.focus();p.keyboard.press("Space");expect(term).to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_enabled()
  snap(p,f"payment-checked-{width}.png")
  capture_accepted_terms(b,p,width,term)
  button(p,"Xem lại đơn hàng").focus();p.keyboard.press("Enter")
  expect(p.get_by_role("heading",level=1,name="Kiểm tra và đặt hàng",exact=True)).to_be_visible()
  assert_header(p,width)
  progress=p.get_by_role("navigation",name="Tiến trình đặt hàng")
  mobile_note=progress.get_by_text("Xác nhận lần cuối trước khi đặt.",exact=True)
  if width==390:expect(mobile_note).to_be_visible()
  else:expect(mobile_note).to_have_count(0)
  recap=p.locator(".review-recap");expect(recap.get_by_text(email,exact=False)).to_be_visible()
  expect(recap.get_by_text(slot,exact=False)).to_be_visible()
  expect(recap.get_by_text("QA Checkout Buyer",exact=True)).to_be_visible()
  expect(term).to_be_checked();expect(button(p,"Đặt hàng")).to_be_enabled()
  total(p,width,"8.230.000",True)
  if width==390:
   assert p.get_by_role("complementary").evaluate("(s)=>s.getBoundingClientRect().top")>recap.evaluate("(s)=>s.getBoundingClientRect().top")
  term.focus();p.keyboard.press("Space");expect(button(p,"Đặt hàng")).to_be_disabled()
  term.focus();p.keyboard.press("Space");expect(button(p,"Đặt hàng")).to_be_enabled()
  snap(p,f"review-{width}.png")
  # Explicit quick change returns to real context selector, not fake selection.
  p.locator(".purchase-context-card").get_by_role("link",name="Thay đổi ngữ cảnh mua hàng",exact=True).click()
  expect(p.locator("#checkout-business")).to_have_value(biz["id"])
  p.locator("#checkout-business").select_option("")
  expect(p.locator(".purchase-context-card")).to_have_count(0)
  # Switching the context requires fresh quote and terms, not reuse of a
  # previously accepted business-context total or consent.
  expect(p.get_by_label("Lịch khả dụng")).to_have_value(slot)
  with p.expect_response(lambda r:urlsplit(r.url).path=="/api/v1/checkout/payment-methods" and r.request.method=="GET") as methods:
   with p.expect_response(lambda r:urlsplit(r.url).path=="/api/v1/checkout/quote" and r.request.method=="POST") as personal_quote:
    button(p,"Tiếp tục thanh toán").click()
  assert personal_quote.value.status==200
  assert personal_quote.value.request.post_data_json=={**business_payload,"business_id":None}
  personal=personal_quote.value.json()
  assert personal["id"]!=q["id"] and personal["quote_id"]==personal["id"]
  assert personal["snapshot"]=={**q["snapshot"],"business":None}
  assert methods.value.status==200 and any(m["id"]=="cod" for m in methods.value.json()["methods"])
  expect(p.get_by_role("heading",level=1,name="Thanh toán",exact=True)).to_be_visible()
  expect(p.get_by_text("Đang tải phương thức…",exact=True)).not_to_be_visible()
  expect(p.locator(".purchase-context-card")).to_have_count(0)
  expect(term).not_to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_disabled()
  total(p,width,"8.230.000")
  term.focus();p.keyboard.press("Space");expect(term).to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_enabled()
  button(p,"Xem lại đơn hàng").focus();p.keyboard.press("Enter")
  expect(p.get_by_role("heading",level=1,name="Kiểm tra và đặt hàng",exact=True)).to_be_visible()
  expect(p.locator(".purchase-context-card")).to_have_count(0)
  expect(p.locator(".review-recap").get_by_text(slot,exact=False)).to_be_visible()
  expect(term).to_be_checked();expect(button(p,"Đặt hàng")).to_be_enabled()
  total(p,width,"8.230.000",True)
  readback=p.request.get(url+"/api/v1/orders");assert readback.status==200 and readback.json()==orders_before
  assert not payment_attempts
  print(f"PASS checkout context reset {width}: new personal quote200 exact body/snapshot except business, actual method read, terms reset and reaccepted, same authoritative total/slot, no Order/payment attempt; quote-only record",flush=True)
  assert not orders_post and not errors, (orders_post,errors)
  print(f"PASS R17 actual buyer/payment/review {width}: email, exact business context and quick change, server fee80k estimate and quote8.23M, terms gates, no placement",flush=True)
  p.close()
 b.close()
