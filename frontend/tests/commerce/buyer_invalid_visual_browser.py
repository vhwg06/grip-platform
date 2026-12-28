"""Ordinary synthetic invalid Buyer/Delivery and correction; never requests a checkout quote or order."""
import os,json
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
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],args=["--no-sandbox"])
    for width,height in ((1440,1180),(390,1260)):
        page=browser.new_page(viewport={"width":width,"height":height},locale="vi-VN")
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
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(out/f"invalid-{width}.png"),full_page=True)
        # Genuine form recovery and first-error order; still never submit a complete form.
        phone.fill("+84 90 123 4567");expect(phone).not_to_have_attribute("aria-invalid","true")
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
