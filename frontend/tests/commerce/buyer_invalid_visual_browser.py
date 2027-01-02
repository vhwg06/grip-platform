"""Ordinary synthetic invalid Buyer/Delivery and correction; never requests a checkout quote or order."""
import os,json,hashlib
from xml.etree import ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(base).hostname in ("127.0.0.1","localhost")
out=Path(os.environ["BUYER_EVIDENCE"]);out.mkdir(parents=True,exist_ok=True)
def button(page,label):return page.get_by_role("button",name=label,exact=True)
def assert_field(page,name,message):
    field=page.locator("#buyer-"+name)
    expect(field).to_have_attribute("aria-invalid","true")
    desc=field.get_attribute("aria-describedby")
    assert desc
    expect(page.locator("#"+desc)).to_contain_text(message)
    assert page.locator("#"+desc).evaluate("(e)=>getComputedStyle(e).color")=="rgb(166, 61, 50)"
    assert field.evaluate("(e)=>getComputedStyle(e).outlineStyle")!="none"
    return field

PHONE_ERROR="Số điện thoại chưa hợp lệ."
PHONE_NATIVE={
    1440:("878:7784","State-Checkout-Buyer-&-Delivery-Invalid-Desktop-1440__878-7784.svg","f159d0c9d29efddc0679eb4f3d3ceaf5c6ba36cd",1180,64,610,820,38),
    390:("878:7832","State-Checkout-Buyer-&-Delivery-Invalid-Mobile-390__878-7832.svg","a79c3a68f5d85880279b6c04accfa70cfe4daeef",1260,24,786,342,41),
}
def phone_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (out/filename).write_bytes(data)
    return {"kind":kind,"filename":filename,"sha256":hashlib.sha256(data).hexdigest(),
            "dimensions":[int.from_bytes(data[16:20],"big"),int.from_bytes(data[20:24],"big")]}

def capture_phone_error(browser,page,phone,width):
    node,name,sha,height,x,y,w,h=PHONE_NATIVE[width]
    native={"width":width,"height":height}
    assert page.viewport_size==native and page.evaluate("devicePixelRatio")==1
    assert urlsplit(page.url).fragment=="/checkout"
    expect(phone).to_be_focused()
    expect(phone).to_have_attribute("aria-invalid","true")
    expect(phone).to_have_attribute("aria-describedby","buyer-phone-error")
    helper=page.locator("small#buyer-phone-error")
    expect(helper).to_have_count(1);expect(helper).to_be_visible();expect(helper).to_have_text(PHONE_ERROR)
    expect(helper).to_have_css("color","rgb(166, 61, 50)")
    assert helper.evaluate("""e=>e.childElementCount===0 && e.textContent.trim()==="Số điện thoại chưa hợp lệ." &&
        e.previousElementSibling?.id==='buyer-phone' && !e.closest('[aria-hidden=true]')""")
    helper.scroll_into_view_if_needed()
    expect(phone).to_be_focused()
    box=helper.bounding_box();field=phone.bounding_box()
    assert box and field
    assert field["y"]+field["height"]<=box["y"] and box["height"]>0 and box["width"]>0
    assert box["x"]>=0 and box["y"]>=0 and box["x"]+box["width"]<=width and box["y"]+box["height"]<=height
    assert helper.evaluate("""e=>{
      const r=e.getBoundingClientRect();
      return [[r.x+1,r.y+1],[r.x+r.width/2,r.y+r.height/2],[r.right-1,r.bottom-1]].every(([x,y])=>document.elementFromPoint(x,y)===e);
    }""")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    scroll=page.evaluate("window.scrollY")
    source=Path(__file__).resolve().parents[3]/"figma/05-module-checkout/checkout-purchase-journey"/name
    raw=source.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib["width"]),int(svg.attrib["height"]))==(width,height)
    # Render only the original pinned source helper crop; the actual typed
    # field above and the adjacent address/region are deliberately excluded.
    context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
    try:
        sp=context.new_page();sp.goto(source.as_uri())
        assert sp.locator("svg").bounding_box()=={"x":0,"y":0,"width":width,"height":height}
        source_png=sp.screenshot(clip={"x":x,"y":y,"width":w,"height":h},animations="disabled")
    finally:context.close()
    assert helper.bounding_box()==box and page.evaluate("window.scrollY")==scroll
    expect(phone).to_be_focused();expect(helper).to_have_text(PHONE_ERROR)
    actual_png=helper.screenshot(animations="disabled")
    assert page.evaluate("window.scrollY")==scroll and helper.bounding_box()==box
    expect(phone).to_be_focused()
    captures=[phone_png(node,"source-phone-error",source_png),phone_png(node,"actual-phone-error",actual_png)]
    data={"node":node,"source_blob":sha,"viewport":native,"dpr":1,"route":"/#/checkout",
          "fixture":"isolated synthetic invalid buyer contact, actual missing receiving region","state":"existing invalid phone after genuine Checkout submit, active focus on associated field",
          "commit":os.environ.get("GITHUB_SHA"),"source_crop":{"x":x,"y":y,"width":w,"height":h},
          "actual_crop":box,"actual_scroll_y":scroll,"metrics":{"helper_color":helper.evaluate("e=>getComputedStyle(e).color"),
          "helper_font":helper.evaluate("e=>getComputedStyle(e).fontSize"),"field_focused":phone.evaluate("e=>e===document.activeElement"),
          "aria_invalid":True,"associated_helper":True},"screenshots":captures,
          "copy":{"source_helper":PHONE_ERROR,"actual_helper":PHONE_ERROR},
          "scope":"generic phone error helper only; typed contact/input/neighbor/whole frame excluded; source separate illustrative address error differs from actual receiving-region validation, not compared"}
    (out/(node.replace(':','-')+"-buyer-phone-native.json")).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BUYER_PHONE_NATIVE "+json.dumps(data,separators=(",",":")),flush=True)

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],args=["--no-sandbox"])
    for width,height in ((1440,1180),(390,1260)):
        page=browser.new_page(viewport={"width":width,"height":height},locale="vi-VN",device_scale_factor=1)
        page.set_default_timeout(15000)
        forbidden=[];errors=[]
        def observe(r):
            path=urlsplit(r.url).path
            if r.method not in ("GET","HEAD","OPTIONS") and path.startswith("/api/v1/") and path not in ("/api/v1/cart/eligibility","/api/v1/promotions/quote","/api/v1/promotions/catalog-prices","/api/v1/catalog/products/moc/resolve"):
                forbidden.append((r.method,path))
        page.on("request",observe);page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(base+"/#/products/moc")
        button(page,"Thêm vào giỏ").click()
        expect(page.locator("header a.cart")).to_have_attribute("aria-label","Giỏ hàng, 1 sản phẩm")
        page.locator("header a.cart").click()
        button(page,"Tiếp tục").click()
        name=page.get_by_label("Họ tên",exact=True);email=page.get_by_label("Email (không bắt buộc)",exact=True);phone=page.get_by_label("Số điện thoại",exact=True);address=page.get_by_label("Địa chỉ giao hàng",exact=True)
        name.fill("Synthetic QA Buyer");email.fill("buyer@example.test");phone.fill("090 123");address.fill("12 Test Street")
        button(page,"Tiếp tục thanh toán").click()
        assert_field(page,"phone","Số điện thoại chưa hợp lệ.")
        assert_field(page,"zone","Vui lòng chọn khu vực nhận hàng.")
        expect(phone).to_be_focused();expect(phone).to_have_value("090 123");expect(address).to_have_value("12 Test Street")
        expect(address).not_to_have_attribute("aria-invalid","true") # no invented short address rule
        expect(page.get_by_text("Sửa các trường báo lỗi để tiếp tục.",exact=True).filter(visible=True).first).to_be_visible()
        expect(button(page,"Cập nhật thông tin")).to_be_enabled()
        assert page.url.endswith("#/checkout")
        assert not forbidden and not errors,"invalid submit attempted unexpected API mutation or raised page error"
        capture_phone_error(browser,page,phone,width)
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(out/f"invalid-{width}.png"),full_page=True)
        # Genuine form recovery and first-error order; still never submit a complete form.
        phone.fill("+84 90 123 4567");expect(phone).not_to_have_attribute("aria-invalid","true")
        expect(page.locator("#buyer-phone-error")).to_have_count(0)
        assert phone.get_attribute("aria-describedby") is None
        address.fill("   ")
        assert_field(page,"address","Vui lòng nhập địa chỉ giao hàng.")
        button(page,"Cập nhật thông tin").click();expect(address).to_be_focused()
        address.fill("12 Test Street, Synthetic district, Hanoi")
        expect(address).not_to_have_attribute("aria-invalid","true")
        button(page,"Cập nhật thông tin").click();expect(page.locator("#buyer-zone")).to_be_focused()
        page.locator("#buyer-zone").select_option("HN")
        choice=assert_field(page,"service","Vui lòng chọn hình thức nhận hàng.")
        # No service or slot chosen yet; submit must not quote.
        button(page,"Cập nhật thông tin").click();expect(choice).to_be_focused()
        options=choice.locator("option:not([disabled])").evaluate_all("(xs)=>xs.filter(e=>e.value).map(e=>({value:e.value,text:e.textContent}))")
        assert options
        choice.select_option(next(o["value"] for o in options if "giao" in o["text"].lower()))
        slot=assert_field(page,"slot","Vui lòng chọn lịch khả dụng.")
        button(page,"Cập nhật thông tin").click();expect(slot).to_be_focused()
        dates=slot.locator("option").evaluate_all("(xs)=>xs.map(e=>e.value).filter(Boolean)")
        assert dates
        slot.select_option(dates[0])
        expect(button(page,"Tiếp tục thanh toán")).to_be_enabled()
        expect(page.locator(".buyer-form [aria-invalid=true]")).to_have_count(0)
        expect(phone).to_have_value("+84 90 123 4567")
        expect(address).to_have_value("12 Test Street, Synthetic district, Hanoi")
        expect(email).to_have_value("buyer@example.test")
        assert page.url.endswith("#/checkout")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.evaluate("window.scrollTo(0,0)");page.screenshot(path=str(out/f"recovered-{width}.png"),full_page=True)
        assert not forbidden and not errors,(forbidden,errors)
        print(f"PASS {width} invalid normalized phone + missing region, blank-only address, field association/focus, service and slot validation, valid field recovery; no quote or order",flush=True)
        page.close()
    browser.close()
