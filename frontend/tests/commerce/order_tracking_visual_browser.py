"""Actual local tracking initial/failure UI. One obvious synthetic missing reference, never places an order."""
import hashlib, json, os, pathlib, sys
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

base = os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(base).hostname in ("localhost", "127.0.0.1")
candidate = "--candidate" in sys.argv
out = pathlib.Path(os.environ["TRACK_EVIDENCE"])
out.mkdir(parents=True, exist_ok=True)
metrics = {}

# Safe-failure component crops only: never retain the synthetic reference or
# contact input values. The existing full viewport snapshots remain local.
TRACK_NATIVE={
    720:('967:5029',760,'Screen-Track-Order-Safe-failure-Desktop-720__967-5029.svg','e0b7e0ccedf8ad71fda5e5e1476b20e7dd278fe9',64,420,592,78,150),
    390:('967:5030',760,'Screen-Track-Order-Safe-failure-Mobile-390__967-5030.svg','7a4da736532c40085f3cc8a86c33261e1dbc64a8',24,408,342,100,172),
}
def safe_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (out/filename).write_bytes(data)
    return {'kind':kind,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

# The default form reference has illustrative data; actual inputs remain
# truly blank. Compare invariant chrome and CTA only, not value-state parity.
LOOKUP_NATIVE={
    720:('967:5027',760,'Screen-Track-Order-Lookup-Desktop-720__967-5027.svg','03306487a346c1fa0c55a101aa2cdefd635487be',64,204,592,272,236,340,428),
    390:('967:5028',760,'Screen-Track-Order-Lookup-Mobile-390__967-5028.svg','9be4e6940924644e3c1c0a072b6cc787638c3300',24,196,342,268,228,328,416),
}
def capture_native_lookup(browser,page,order,contact,action,boxes):
    viewport=page.viewport_size
    width=viewport['width'];node,height,filename,sha,x,y,w,crop_h,order_y,contact_y,cta_y=LOOKUP_NATIVE[width]
    assert viewport=={'width':width,'height':height} and page.evaluate('devicePixelRatio')==1
    assert urlsplit(page.url).fragment=='/orders/track'
    source=pathlib.Path(__file__).resolve().parents[3]/'figma/06-module-order/public-order-access-find-and-re-enter'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    for field_y in (order_y,contact_y):
        same=lambda r:float(r.get('x',0))==x+.5 and float(r.get('y',0))==field_y+.5 and r.get('width')==str(w-1) and r.get('height')=='51' and r.get('rx')=='7.5'
        assert any(same(r) and r.get('fill')=='#FFFDF9' for r in rects)
        assert any(same(r) and r.get('stroke')=='#D9D0C5' for r in rects)
    assert any(r.get('x')==str(x) and r.get('y')==str(cta_y) and r.get('width')=='194' and r.get('height')=='48' and r.get('rx')=='8' and r.get('fill')=='#805F24' for r in rects)
    form=page.locator('.tracking-form')
    expect(form).to_be_visible()
    expect(form.locator('label')).to_have_text(['Mã đơn hàng','Số điện thoại đặt hàng'])
    assert form.locator('input').count()==2 and form.locator('button').count()==1
    # Only empty required controls can enter the actual raster. The phone
    # contract is explicit; never populate the reference's example email.
    for field,kind,autocomplete in ((order,'text','off'),(contact,'tel','tel')):
        expect(field).to_be_visible()
        expect(field).to_have_value('')
        assert field.get_attribute('placeholder') in (None,'')
        assert field.evaluate('(e)=>e.required && e.validity.valueMissing && e.value==="" && !e.matches(":focus")')
        expect(field).to_have_attribute('type',kind)
        expect(field).to_have_attribute('autocomplete',autocomplete)
        expect(field).to_have_css('background-color','rgb(255, 253, 249)')
        expect(field).to_have_css('border-top-color','rgb(217, 208, 197)')
        expect(field).to_have_css('border-radius','8px')
    expect(action).to_be_enabled()
    expect(action).to_have_text('Tra cứu đơn hàng')
    assert not action.evaluate('(e)=>e.matches(":focus")')
    expect(action).to_have_css('background-color','rgb(128, 95, 36)')
    expect(action).to_have_css('color','rgb(255, 253, 249)')
    expect(action).to_have_css('border-radius','8px')
    expect(action).to_have_css('justify-content','flex-start')
    expect(page.locator('.tracking-error')).to_have_count(0)
    expect(page.locator('.tracking-focus .panel')).to_have_count(0)
    labels=[label.bounding_box() for label in form.locator('label').all()]
    assert len(labels)==2 and all(labels)
    for field_box,label_box in zip((boxes['order'],boxes['contact']),labels):
        assert field_box and abs(field_box['x']-x)<1 and abs(field_box['width']-w)<1 and abs(field_box['height']-52)<1
        assert abs(label_box['x']-x)<1 and label_box['y']>=y and label_box['y']+label_box['height']<=field_box['y']
    assert boxes['order']['y']+boxes['order']['height']<boxes['contact']['y']
    button_box=boxes['action']
    assert box_inside_crop(button_box,x,y,w,crop_h)
    assert abs(button_box['x']-x)<1 and abs(button_box['y']-cta_y)<1 and abs(button_box['width']-194)<1 and abs(button_box['height']-48)<1
    assert boxes['contact']['y']+boxes['contact']['height']<button_box['y']
    assert all(box_inside_crop(b,x,y,w,crop_h) for b in [boxes['order'],boxes['contact'],*labels])
    assert page.evaluate('window.scrollY')==0 and page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    history=page.locator('.tracking-history').bounding_box()
    assert history and history['y']>=y+crop_h
    crop={'x':x,'y':y,'width':w,'height':crop_h}
    source_context=browser.new_context(viewport=viewport,device_scale_factor=1,offline=True)
    try:
        source_page=source_context.new_page();source_page.goto(source.as_uri())
        assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
        source_png=source_page.screenshot(clip=crop,animations='disabled')
    finally:
        source_context.close()
    expect(order).to_have_value('')
    expect(contact).to_have_value('')
    assert all(field.get_attribute('placeholder') in (None,'') for field in (order,contact))
    actual_png=page.screenshot(clip=crop,animations='disabled')
    screenshots=[safe_png(node,'source-lookup-form',source_png),safe_png(node,'actual-lookup-form',actual_png)]
    evidence={'node':node,'source_blob':sha,'viewport':viewport,'dpr':1,'state':'initial-default-form',
              'route':'/#/orders/track','fixture':'live guest; reference and phone truly blank; no lookup',
              'commit':os.environ.get('GITHUB_SHA'),'screenshots':screenshots,'source_crop':crop,'actual_crop':crop,
              'source_rects':{'order_y':order_y,'contact_y':contact_y,'cta_y':cta_y,'field_width':w,'field_height':52},
              'actual_metrics':{'order':boxes['order'],'contact':boxes['contact'],'action':button_box,'labels':labels,
                                'blank_fields':True,'placeholder_fields':False,'required_fields':True},
              'scope':'relative field chrome, labels and CTA only; source has illustrative reference/email and general contact label; actual empty phone-only controls; no value-state or whole-frame parity claim'}
    (out/(node.replace(':','-')+'-lookup-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('LOOKUP_NATIVE_OBJECTIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

def box_inside_crop(b,x,y,w,h):
    return bool(b and b['x']>=x-.5 and b['y']>=y-.5 and b['x']+b['width']<=x+w+.5 and b['y']+b['height']<=y+h+.5)


def capture_native_safe_failure(browser,page,panel,retry,contact,boxes):
    viewport=page.viewport_size
    width=viewport['width'];node,height,filename,sha,x,y,w,panel_h,crop_h=TRACK_NATIVE[width]
    assert viewport=={'width':width,'height':height} and page.evaluate('devicePixelRatio')==1
    assert urlsplit(page.url).fragment=='/orders/track'
    source=pathlib.Path(__file__).resolve().parents[3]/'figma/06-module-order/public-order-access-find-and-re-enter'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    def source_rect(x0,y0,width0,height0,color):
        return any(r.get('fill')==color and r.get('rx')=='8' and r.get('x')==str(x0) and r.get('y')==str(y0) and r.get('width')==str(width0) and r.get('height')==str(height0) for r in rects)
    assert source_rect(x,y,w,panel_h,'#F3E4DF')
    assert source_rect(x,y+panel_h+28,174,44,'#805F24')
    expect(panel).to_be_visible()
    expect(panel.locator('strong')).to_have_text('Không thể mở đơn hàng')
    expect(panel.locator('p')).to_have_text('Kiểm tra lại mã đơn và số điện thoại rồi thử lại.')
    expect(retry).to_be_visible()
    expect(retry).to_be_enabled()
    expect(retry).to_have_text('Thử lại')
    expect(panel).to_have_css('border-radius','8px')
    expect(retry).to_have_css('border-radius','8px')
    expect(retry).to_have_css('justify-content','flex-start')
    expect(page.locator('.tracking-focus .panel')).to_have_count(0)
    assert panel.locator('input,textarea,select,button,[role=button],a').count()==0
    assert page.locator('.tracking-retry input').count()==2
    box=boxes['panel'];action=boxes['action']
    assert box and action
    assert abs(box['x']-x)<1 and abs(box['width']-w)<1 and abs(box['height']-panel_h)<1
    assert abs(action['x']-x)<1 and abs(action['width']-174)<1 and abs(action['height']-44)<1
    assert abs(action['y']-box['y']-box['height']-28)<1
    assert page.evaluate('window.scrollY')==0 and page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    crop={'x':box['x'],'y':box['y'],'width':box['width'],'height':action['y']+action['height']-box['y']}
    assert crop['x']>=0 and crop['y']>=0 and crop['x']+crop['width']<=width and crop['y']+crop['height']<=height
    # The source rect and actual crop exclude both input fields and history.
    # Verify real reverse/forward native keyboard navigation. The source
    # shows the default golden Retry, while keyboard focus intentionally
    # inverts it; capture only the default Retry state and restore focus.
    expect(retry).to_be_focused()
    assert retry.evaluate("(e)=>e.matches(':focus-visible')")
    style_script="e=>{const s=getComputedStyle(e);return {background:s.backgroundColor,color:s.color,outlineColor:s.outlineColor,outlineWidth:s.outlineWidth,outlineStyle:s.outlineStyle}}"
    focused_style=retry.evaluate(style_script)
    assert focused_style['background']=='rgb(255, 253, 249)' and focused_style['color']=='rgb(36, 33, 29)'
    assert focused_style['outlineColor']=='rgb(128, 95, 36)' and focused_style['outlineWidth']=='2px' and focused_style['outlineStyle']=='solid'
    retry.press('Shift+Tab')
    expect(contact).to_be_focused()
    assert not retry.evaluate("(e)=>e.matches(':focus-visible')")
    expect(retry).to_have_css('background-color','rgb(128, 95, 36)')
    expect(retry).to_have_css('color','rgb(255, 253, 249)')
    default_style=retry.evaluate(style_script)
    assert panel.bounding_box()==box and retry.bounding_box()==action
    assert page.evaluate('window.scrollY')==0
    for field in page.locator('.tracking-retry input').all():
        bounds=field.bounding_box()
        assert bounds and bounds['y']+bounds['height']<=crop['y']-4
    history=page.locator('.tracking-history').bounding_box()
    assert history and history['y']>=crop['y']+crop['height']
    source_context=browser.new_context(viewport=viewport,device_scale_factor=1,offline=True)
    try:
        source_page=source_context.new_page();source_page.goto(source.as_uri())
        assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
        source_png=source_page.screenshot(clip={'x':x,'y':y,'width':w,'height':crop_h},animations='disabled')
    finally:
        source_context.close()
    expect(contact).to_be_focused()
    assert retry.evaluate(style_script)==default_style
    capture_retry_focused=retry.evaluate('(e)=>e===document.activeElement')
    assert capture_retry_focused is False
    actual_png=page.screenshot(clip=crop,animations='disabled')
    screenshots=[safe_png(node,'source-warning-action',source_png),safe_png(node,'actual-warning-action',actual_png)]
    contact.press('Tab')
    expect(retry).to_be_focused()
    assert retry.evaluate("(e)=>e.matches(':focus-visible')") and retry.evaluate(style_script)==focused_style
    evidence={'node':node,'source_blob':sha,'viewport':viewport,'dpr':1,'state':'safe-failure-404',
              'route':'/#/orders/track','fixture':'synthetic absent reference and unmatched contact; actual 404',
              'commit':os.environ.get('GITHUB_SHA'),'screenshots':screenshots,
              'source_crop':{'x':x,'y':y,'width':w,'height':crop_h},'actual_crop':crop,
              'metrics':{'panel':box,'retry':action,'panel_background':boxes['panel_color'],
                         'source_panel_background':'#F3E4DF','retry_default_style':default_style,'retry_keyboard_focus_style':focused_style},
              'interaction':'Retry focused by real keyboard submission; Shift+Tab to contact (excluded from crop) for default Retry raster then Tab back; no additional submission',
              'capture_retry_focused':capture_retry_focused,'restored_retry_focused':retry.evaluate('(e)=>e===document.activeElement'),
              'scope':'warning and Retry relative component only; input fields excluded; raster review required'}
    (out/(node.replace(':','-')+'-tracking-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('TRACKING_NATIVE_OBJECTIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ["CHROMIUM"], args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":720,"height":760},device_scale_factor=1)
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
        if candidate and state=="initial" and width in LOOKUP_NATIVE:
            assert not lookups and not unexpected
            capture_native_lookup(browser,page,order,contact,action,boxes)
        if candidate and state=="failure" and width in TRACK_NATIVE:
            capture_native_safe_failure(browser,page,panel,action,contact,boxes)
        page.screenshot(path=str(out/f"{state}-{width}.png"))
    for width in (720,390,1440):
        capture("initial",width,button)
    assert not lookups
    if candidate:
        # Native keyboard traversal and empty-required submit are additive;
        # preserve the old initial captures and one actual 404 below.
        history=page.get_by_role('link',name='← Đơn hàng của tôi',exact=True)
        for width in (720,390):
            page.set_viewport_size({"width":width,"height":760})
            expect(order).to_have_value('')
            expect(contact).to_have_value('')
            order.click()
            expect(order).to_be_focused()
            order.press('Tab')
            expect(contact).to_be_focused()
            contact.press('Tab')
            expect(button).to_be_focused()
            button.press('Enter')
            expect(order).to_be_focused()
            assert order.evaluate('(e)=>e.validity.valueMissing') and contact.evaluate('(e)=>e.validity.valueMissing')
            expect(page.locator('.tracking-error')).to_have_count(0)
            expect(page.locator('.tracking-focus .panel')).to_have_count(0)
            order.press('Tab')
            expect(contact).to_be_focused()
            contact.press('Tab')
            expect(button).to_be_focused()
            button.press('Tab')
            expect(history).to_be_focused()
            assert not lookups and not unexpected and not errors
            print(f"PASS native initial lookup {LOOKUP_NATIVE[width][0]}: required blank keyboard submit blocked without lookup; Tab order preserved",flush=True)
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
