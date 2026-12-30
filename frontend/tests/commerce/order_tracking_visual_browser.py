"""Actual local tracking initial/failure UI. One obvious synthetic missing reference, never places an order."""
import json, os, pathlib, sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

base = os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(base).hostname in ("localhost", "127.0.0.1")
candidate = "--candidate" in sys.argv
out = pathlib.Path(os.environ["TRACK_EVIDENCE"])
out.mkdir(parents=True, exist_ok=True)
metrics = {}

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"], args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":720,"height":760})
    page.set_default_timeout(15000)
    lookups, unexpected, errors = [], [], []
    def observe(req):
        path = urlsplit(req.url).path
        if req.method == "POST" and path == "/api/v1/orders/lookup":
            lookups.append(path)
        elif req.method not in ("GET", "HEAD", "OPTIONS") and path.startswith("/api/v1/"):
            unexpected.append((req.method,path))
    page.on("request", observe)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base + "/#/orders/track")
    heading = page.get_by_role("heading", name="Theo dõi đơn hàng" if candidate else "Tra cứu đơn hàng", exact=True)
    order = page.get_by_label("Mã đơn hàng", exact=True)
    contact = page.get_by_label("Số điện thoại đặt hàng", exact=True)
    button = page.get_by_role("button",name="Tra cứu đơn hàng" if candidate else "Tra cứu",exact=True)
    expect(heading).to_be_visible()
    expect(order).to_be_visible()
    expect(contact).to_be_visible()
    expect(button).to_be_enabled()
    def capture(state,width,action):
        page.set_viewport_size({"width":width,"height":760})
        page.wait_for_timeout(100)
        boxes={"heading":heading.bounding_box(),"order":order.bounding_box(),"contact":contact.bounding_box(),"action":action.bounding_box()}
        if state=="failure":
            panel=page.get_by_role("status").filter(has_text="Không thể mở đơn hàng")
            boxes["panel"]=panel.bounding_box()
            boxes["panel_color"]=panel.evaluate("(e)=>getComputedStyle(e).backgroundColor")
            assert boxes["panel"]["y"] < boxes["action"]["y"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if candidate:
            inset=64 if width==720 else 24 if width==390 else 424
            assert abs(boxes["order"]["x"]-inset)<1, boxes
            assert abs(boxes["order"]["width"]-(592 if width>=720 else 342))<1,boxes
            assert abs(boxes["action"]["width"]-(174 if state=="failure" else 194))<1,boxes
        metrics[f"{state}-{width}"]=boxes
        page.screenshot(path=str(out/f"{state}-{width}.png"))
    for width in (720,390,1440):
        capture("initial",width,button)
    assert not lookups
    if candidate:
        page.set_viewport_size({"width":720,"height":760})
        order.fill("QA-NONEXISTENT-TRACK")
        contact.fill("0900000000")
        # Keyboard submit exactly once, then resize the same state without another request.
        contact.press("Tab")
        expect(button).to_be_focused()
        with page.expect_response(lambda r:urlsplit(r.url).path=="/api/v1/orders/lookup") as response:
            button.press("Enter")
        assert response.value.status==404
        panel=page.get_by_role("status").filter(has_text="Không thể mở đơn hàng")
        expect(panel).to_be_visible()
        expect(panel).to_contain_text("Kiểm tra lại mã đơn và số điện thoại rồi thử lại.")
        expect(order).to_have_value("QA-NONEXISTENT-TRACK")
        expect(contact).to_have_value("0900000000")
        retry=page.get_by_role("button",name="Thử lại",exact=True)
        expect(retry).to_be_enabled()
        expect(retry).to_be_focused()
        assert page.get_by_role("heading",name="QA-NONEXISTENT-TRACK",exact=True).count()==0
        assert page.locator(".tracking-focus .panel").count()==0
        for width in (720,390,1440):
            capture("failure",width,retry)
        assert len(lookups)==1
        assert page.get_by_role("link",name="← Đơn hàng của tôi",exact=True).is_visible()
        retry.press("Shift+Tab")
        expect(contact).to_be_focused()
        # No second lookup.
    assert not unexpected and not errors, (unexpected,errors)
    browser.close()
(out/"metrics.json").write_text(json.dumps(metrics,indent=2))
print(json.dumps(metrics,ensure_ascii=False))
print("PASS candidate one synthetic read-only lookup, input retention, keyboard retry and native/unseen responsive widths" if candidate else "PASS baseline initial only; no lookup request")
