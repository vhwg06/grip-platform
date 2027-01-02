"""Read-only synthetic account: empty delivery and personal read-first states."""
import os,json,shutil,hashlib
from xml.etree import ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
evidence=os.environ.get('GRIP_DEV_EVIDENCE')
if evidence:Path(evidence).mkdir(parents=True,exist_ok=True)
def measure(p,name,selectors):
    result=p.evaluate("""selectors=>Object.fromEntries(Object.entries(selectors).map(([k,s])=>[k,Array.from(document.querySelectorAll(s)).map(e=>{let r=e.getBoundingClientRect(),c=getComputedStyle(e);return [r.x,r.y,r.width,r.height].map(Math.round).concat([c.backgroundColor,c.borderTopWidth])})]))""",selectors)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('MEASURE',name,json.dumps(result,ensure_ascii=False),flush=True)
    if evidence:p.screenshot(path=str(Path(evidence)/(name+'.png')),full_page=True)
    return result

EMPTY_DELIVERY_NATIVE={
    720:("838:1447","State-Saved-Delivery-Information-Empty-Desktop-720__838-1447.svg","ce2da481099d5e03208e97207b538d583a709c6b",48,156,624,300),
    390:("845:2541","State-Saved-Delivery-Information-Empty-Mobile-390__845-2541.svg","d1fe92d85058b17da45c46e950bb3206584695b6",24,190,342,306),
}
EMPTY_TITLE="Bạn chưa lưu thông tin giao hàng."
EMPTY_HELPER="Thêm thông tin để lần sau không phải nhập lại."
def empty_delivery_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/filename).write_bytes(data)
    return {"kind":kind,"filename":filename,"sha256":hashlib.sha256(data).hexdigest(),
            "dimensions":[int.from_bytes(data[16:20],"big"),int.from_bytes(data[20:24],"big")]}

def capture_empty_delivery(browser,page,width,add):
    node,name,sha,x,y,w,h=EMPTY_DELIVERY_NATIVE[width]
    native={"width":width,"height":620}
    assert page.viewport_size==native and page.evaluate("devicePixelRatio")==1
    assert urlsplit(page.url).fragment=="/account/delivery"
    group=page.locator(".delivery-empty-group")
    expect(group).to_have_count(1);expect(group).to_be_visible()
    copy=group.locator(".delivery-empty-copy")
    expect(copy).to_have_count(1)
    expect(copy.get_by_role("heading",name=EMPTY_TITLE,exact=True)).to_be_visible()
    expect(copy.locator("p")).to_have_text(EMPTY_HELPER)
    expect(group.get_by_role("button",name="Thêm địa chỉ",exact=True)).to_be_enabled()
    assert " ".join(group.inner_text().split())==EMPTY_TITLE+" "+EMPTY_HELPER+" Thêm địa chỉ"
    assert group.evaluate("""e=>e.children.length===2 && e.children[0].classList.contains('delivery-empty-copy') &&
      e.children[0].children.length===2 && e.children[0].children[0].tagName==='H2' &&
      e.children[0].children[1].tagName==='P' && e.children[1].tagName==='BUTTON' &&
      !e.querySelector('input,select,textarea,a,img,svg,iframe,canvas,[contenteditable]')""")
    group.scroll_into_view_if_needed()
    box=group.bounding_box();copy_box=copy.bounding_box();button_box=add.bounding_box()
    assert box and copy_box and button_box
    assert abs(box["width"]-w)<=1 and abs(box["height"]-h)<=1
    assert box["x"]>=0 and box["y"]>=0 and box["x"]+box["width"]<=width and box["y"]+box["height"]<=620
    for child in (copy_box,button_box):
        assert child["x"]>=box["x"] and child["y"]>=box["y"]
        assert child["x"]+child["width"]<=box["x"]+box["width"] and child["y"]+child["height"]<=box["y"]+box["height"]
    note=page.locator(".delivery-empty .account-future-note").bounding_box()
    assert note and note["y"]>=box["y"]+box["height"]
    if width==720:
        assert button_box["height"]==44 and button_box["width"]==220 and button_box["y"]+button_box["height"]<box["y"]+box["height"]
    else:
        assert copy_box["height"]==230 and button_box["width"]==342 and button_box["height"]==48
        assert button_box["y"]-(copy_box["y"]+copy_box["height"])==28
    assert group.evaluate("""e=>{
        const r=e.getBoundingClientRect();
        return [[r.x+12,r.y+12],[r.x+r.width/2,r.y+r.height/2],[r.right-12,r.bottom-12]]
          .every(([x,y])=>{const hit=document.elementFromPoint(x,y);return !!hit&&(hit===e||e.contains(hit))});
    }""")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    scroll=page.evaluate("window.scrollY")
    source=Path(__file__).resolve().parents[2]/"figma/02-module-account/public-account-continuity"/name
    raw=source.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib["width"]),int(svg.attrib["height"]))==(width,620)
    context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
    try:
        sp=context.new_page();sp.goto(source.as_uri())
        assert sp.locator("svg").bounding_box()=={"x":0,"y":0,"width":width,"height":620}
        source_png=sp.screenshot(clip={"x":x,"y":y,"width":w,"height":h},animations="disabled")
    finally:context.close()
    assert group.bounding_box()==box and copy.bounding_box()==copy_box and add.bounding_box()==button_box
    assert page.evaluate("window.scrollY")==scroll
    assert " ".join(group.inner_text().split())==EMPTY_TITLE+" "+EMPTY_HELPER+" Thêm địa chỉ"
    actual_png=group.screenshot(animations="disabled")
    assert group.bounding_box()==box and page.evaluate("window.scrollY")==scroll
    captures=[empty_delivery_png(node,"source-empty-delivery",source_png),empty_delivery_png(node,"actual-empty-delivery",actual_png)]
    data={"node":node,"source_blob":sha,"viewport":native,"dpr":1,"route":"/#/account/delivery",
          "fixture":"existing authenticated synthetic owner with no saved delivery addresses",
          "state":"fresh actual empty delivery projection, before genuine Add then Cancel",
          "commit":os.environ.get("GITHUB_SHA"),"source_crop":{"x":x,"y":y,"width":w,"height":h},
          "actual_crop":box,"actual_scroll_y":scroll,"metrics":{"copy":copy_box,"add":button_box,
          "panel_background":(group if width==720 else copy).evaluate("e=>getComputedStyle(e).backgroundColor"),
          "button_background":add.evaluate("e=>getComputedStyle(e).backgroundColor"),
          "add_focused":add.evaluate("e=>e===document.activeElement"),"focus_visible":add.evaluate("e=>e.matches(':focus-visible')")},
          "screenshots":captures,"copy":{"title":EMPTY_TITLE,"helper":EMPTY_HELPER,"source_cta":"Thêm thông tin","actual_cta":"Thêm địa chỉ"},
          "scope":"generic empty-delivery panel and Add CTA only, desktop internal/mobile external button; synonymous CTA copy and surrounding placement residual, exclude owner identity/sidebar/footer/note/form/whole frame"}
    (Path.cwd()/(node.replace(':','-')+"-delivery-native.json")).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("EMPTY_DELIVERY_NATIVE "+json.dumps(data,separators=(",",":")),flush=True)

ADD_SAVE_NATIVE={
    720:("838:1448","Screen-Saved-Delivery-Information-Add-Desktop-720__838-1448.svg","57e782f9a944a5c1e704c31901754155f7d6b6af",40,500,220,48),
    390:("840:2111","Screen-Saved-Delivery-Information-Add-Mobile-390__840-2111.svg","c92a4fe5c23ab6f4d96d36803349abc6d89cfb2a",24,540,342,48),
}
def capture_add_save(browser,page,width):
    node,name,sha,x,y,w,h=ADD_SAVE_NATIVE[width]
    native={"width":width,"height":780}
    old=page.viewport_size
    old_scroll=page.evaluate("()=>({x:scrollX,y:scrollY})")
    assert old=={"width":width,"height":620}
    assert urlsplit(page.url).fragment=="/account/delivery"
    source=Path(__file__).resolve().parents[2]/"figma/02-module-account/public-account-continuity"/name
    raw=source.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib["width"]),int(svg.attrib["height"]))==(width,780)
    assert any(r.attrib.get("x")==str(x) and r.attrib.get("y")==str(y) and
               r.attrib.get("width")==str(w) and r.attrib.get("height")==str(h) and
               r.attrib.get("rx")=="8" and r.attrib.get("fill")=="#24211D"
               for r in svg.iter() if r.tag.rsplit("}",1)[-1]=="rect")
    try:
        page.set_viewport_size(native)
        assert page.viewport_size==native and page.evaluate("devicePixelRatio")==1
        form=page.locator(".account-page form").filter(has=page.get_by_role("heading",name="Thêm địa chỉ",exact=True))
        expect(form).to_have_count(1)
        save=form.get_by_role("button",name="Lưu địa chỉ",exact=True)
        expect(save).to_have_count(1);expect(save).to_be_visible();expect(save).to_be_enabled()
        for field_name in ("Tên địa chỉ","Người nhận và liên hệ","Địa chỉ"):
            field=form.get_by_label(field_name,exact=True)
            expect(field).to_have_value("");expect(field).to_have_attribute("required","")
        expect(form.get_by_role("checkbox",name="Đặt làm mặc định")).to_be_checked()
        # Exact single generic button text: no form values, labels, contact,
        # default checkbox, Cancel or footer pixels are included in the crop.
        assert save.evaluate("""e=>e.tagName==='BUTTON'&&e.type==='submit'&&
            e.childElementCount===0&&e.textContent.trim()==='Lưu địa chỉ'""")
        save.scroll_into_view_if_needed()
        box=save.bounding_box();assert box
        assert box["x"]>=0 and box["y"]>=0 and box["x"]+box["width"]<=width and box["y"]+box["height"]<=780
        assert box["width"]>0 and box["height"]>=44
        assert save.evaluate("""e=>{
            const r=e.getBoundingClientRect(),s=getComputedStyle(e);
            const inset=Math.max(5,parseFloat(s.borderTopLeftRadius)+1);
            const inside=[[r.x+inset,r.y+inset],[r.x+r.width/2,r.y+r.height/2],[r.right-inset,r.bottom-inset]];
            return inset*2<Math.min(r.width,r.height)&&inside.every(([x,y])=>document.elementFromPoint(x,y)===e);
        }""")
        assert save.evaluate("""e=>{const bounds=e.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(e);
            const boxes=[...range.getClientRects()];return boxes.length>0&&boxes.every(r=>r.left>=bounds.left&&r.right<=bounds.right&&r.top>=bounds.top&&r.bottom<=bounds.bottom)}""")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        scroll=page.evaluate("window.scrollY")
        context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=context.new_page();sp.goto(source.as_uri())
            assert sp.locator("svg").bounding_box()=={"x":0,"y":0,"width":width,"height":780}
            source_png=sp.screenshot(clip={"x":x,"y":y,"width":w,"height":h},animations="disabled")
        finally:context.close()
        assert save.bounding_box()==box and page.evaluate("window.scrollY")==scroll
        expect(save).to_have_text("Lưu địa chỉ")
        actual_png=save.screenshot(animations="disabled")
        assert save.bounding_box()==box and page.evaluate("window.scrollY")==scroll
        captures=[empty_delivery_png(node,"source-save-address",source_png),empty_delivery_png(node,"actual-save-address",actual_png)]
        data={"node":node,"source_blob":sha,"viewport":native,"dpr":1,"route":"/#/account/delivery",
              "fixture":"existing authenticated synthetic owner with no saved delivery addresses",
              "state":"fresh actual blank Add form, enabled Save before native required validation",
              "commit":os.environ.get("GITHUB_SHA"),"source_crop":{"x":x,"y":y,"width":w,"height":h},
              "actual_crop":box,"actual_scroll_y":scroll,"metrics":{"button_background":save.evaluate("e=>getComputedStyle(e).backgroundColor"),
              "button_color":save.evaluate("e=>getComputedStyle(e).color"),"radius":save.evaluate("e=>getComputedStyle(e).borderRadius"),
              "focus_visible":save.evaluate("e=>e.matches(':focus-visible')"),"enabled":True},
              "screenshots":captures,"copy":{"source_cta":"Lưu thông tin","actual_cta":"Lưu địa chỉ"},
              "scope":"generic Save CTA only in same blank Add state; source form fields differ and source lacks actual default checkbox/Cancel; no form/checkbox/identity/neighbor/whole-frame parity"}
        (Path.cwd()/(node.replace(':','-')+"-address-add-native.json")).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("ADD_SAVE_NATIVE "+json.dumps(data,separators=(",",":")),flush=True)
        # Real blank submit must use native required validation, not a write.
        first=form.get_by_label("Tên địa chỉ",exact=True)
        assert first.evaluate("e=>e.validity.valueMissing")
        save.click()
        expect(first).to_be_focused()
        expect(first).to_have_value("")
        assert first.evaluate("e=>e.validity.valueMissing")
        expect(form).to_be_visible()
        default=form.get_by_role("checkbox",name="Đặt làm mặc định")
        default.click();expect(default).not_to_be_checked()
        default.click();expect(default).to_be_checked()
        expect(form.get_by_role("button",name="Hủy",exact=True)).to_be_enabled()
    finally:
        page.set_viewport_size(old)
        page.evaluate("s=>window.scrollTo(s.x,s.y)",old_scroll)

with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1);p.set_default_timeout(15000)
    errors=[];writes=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:writes.append((r.method,r.url)) if r.method not in ('GET','HEAD','OPTIONS') else None)
    p.goto(web+'/#/account/delivery')
    p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
    p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
    p.get_by_role('button',name='Đăng nhập',exact=True).click()
    expect(p.get_by_role('heading',name='Thông tin giao hàng',exact=True)).to_be_visible()
    def get(path):
        r=p.request.get(api+path);assert r.ok,r.status;return r.json()
    # Browser's authenticated request context uses normal read APIs; no synthetic address/profile writes.
    assert get('/me/addresses')==[]
    before=get('/me/profile')
    writes.clear()
    for w,h in ((1440,1000),(720,620),(390,620),(320,620)):
        p.set_viewport_size({'width':w,'height':h})
        p.goto(web+'/#/account/delivery')
        expect(p.get_by_role('heading',name='Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
        expect(p.get_by_text('Thêm thông tin để lần sau không phải nhập lại.',exact=True)).to_be_visible()
        expect(p.get_by_text('Thông tin này có thể dùng cho các lần mua sau.',exact=True)).to_be_visible()
        add=p.get_by_role('button',name='Thêm địa chỉ',exact=True)
        expect(add).to_have_count(1)
        expect(add).to_have_css('background-color','rgb(36, 33, 29)')
        result=measure(p,f'delivery-{w}',{'heading':'.account-grid article h1','group':'.delivery-empty-group','copy':'.delivery-empty-copy','buttons':'.delivery-empty-add','note':'.delivery-empty .account-future-note'})
        g,c,b,n=(result[key][0] for key in ('group','copy','buttons','note'))
        assert n[1]>=b[1]+b[3],result
        if w>=640:
            assert g[2]==624 and g[3]>=300 and b[2]==220 and b[3]==44 and b[1]+b[3]<g[1]+g[3],result
        else:
            assert c[3]>=230 and b[2]==c[2] and b[3]==48 and b[1]>=c[1]+c[3]+24,result
        if w in EMPTY_DELIVERY_NATIVE:
            assert get('/me/addresses')==[] and not writes and not errors
            capture_empty_delivery(br,p,w,add)
            expect(add).to_be_enabled()
        add.click()
        expect(p.get_by_role('heading',name='Thêm địa chỉ',exact=True)).to_be_visible()
        for field in ('Tên địa chỉ','Người nhận và liên hệ','Địa chỉ'):
            expect(p.get_by_label(field,exact=True)).to_be_visible()
            expect(p.get_by_label(field,exact=True)).to_have_attribute('required','')
        expect(p.get_by_role('checkbox',name='Đặt làm mặc định')).to_be_checked()
        if w in ADD_SAVE_NATIVE:
            assert get('/me/addresses')==[] and not writes and not errors
            capture_add_save(br,p,w)
            assert p.viewport_size=={'width':w,'height':h}
            assert get('/me/addresses')==[] and not writes and not errors
            expect(p.get_by_role('checkbox',name='Đặt làm mặc định')).to_be_checked()
            print(f'PASS {w}px native Add blank Save focus, no write, default checkbox toggle and restore',flush=True)
        footer=p.locator('.delivery-add-future-note')
        expect(footer).to_have_count(1)
        expect(p.get_by_role('button',name='Lưu địa chỉ',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Hủy',exact=True)).to_be_visible()
        if w<640:
            expect(footer).to_be_visible()
            expect(footer).to_have_text('Thông tin này có thể dùng cho các lần mua sau.')
            assert footer.evaluate("""e=>{let r=e.getBoundingClientRect(),f=e.previousElementSibling.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(e);return r.top>=f.bottom&&e.scrollWidth<=e.clientWidth&&Array.from(range.getClientRects()).every(t=>t.left>=r.left-1&&t.right<=r.right+1)}""")
            print(f'PASS {w}px mobile add-only footer follows unsubmitted form and wraps within viewport',flush=True)
        else:
            expect(footer).to_be_hidden()
            expect(p.get_by_text('Thông tin này có thể dùng cho các lần mua sau.',exact=True)).to_be_hidden()
            print(f'PASS {w}px desktop add form no visible duplicate footer',flush=True)
        if evidence:p.screenshot(path=str(Path(evidence)/(f'delivery-add-{w}.png')),full_page=True)
        p.get_by_label('Tên địa chỉ',exact=True).fill('Unsubmitted')
        p.get_by_role('button',name='Hủy',exact=True).click()
        expect(p.get_by_role('heading',name='Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
        expect(p.locator('.delivery-add-future-note')).to_have_count(0)
        expect(p.get_by_text('Thông tin này có thể dùng cho các lần mua sau.',exact=True)).to_have_count(1)
        assert get('/me/addresses')==[]
        p.goto(web+'/#/account/personal')
        expect(p.get_by_role('heading',name='Thông tin cá nhân',exact=True)).to_be_visible()
        expect(p.get_by_text('Xem và chỉnh sửa thông tin của tài khoản.',exact=True)).to_be_visible()
        expect(p.locator('.personal-rows dt')).to_have_text(['Họ tên','Email','Số điện thoại'])
        expect(p.locator('.personal-rows dd')).to_have_text([before['display_name'],before['email'],before['phone'] or 'Chưa có'])
        expect(p.locator('.personal-read-first input')).to_have_count(0)
        expect(p.get_by_text('Các thay đổi chỉ áp dụng cho những lần mua sau. Đơn hàng đã tạo không thay đổi.',exact=True)).to_be_visible()
        edit=p.get_by_role('button',name='Chỉnh sửa thông tin',exact=True)
        expect(edit).to_have_count(1)
        result=measure(p,f'personal-{w}',{'article':'.account-grid>article','heading':'.account-grid article h1','rows':'.personal-row','buttons':'.personal-edit','note':'.personal-read-first .account-future-note'})
        rows=result['rows']; assert len(rows)==3 and all(r[3]>=64 for r in rows),result
        assert all(rows[i+1][1]>=rows[i][1]+rows[i][3]+15 for i in range(2)),result
        assert result['buttons'][0][2]<rows[0][2] and result['buttons'][0][3]>=44,result
        edit.click()
        expect(p.get_by_label('Họ tên',exact=True)).to_have_value(before['display_name'])
        expect(p.get_by_label('Số điện thoại',exact=True)).to_have_value(before['phone'])
        expect(p.get_by_label('Email',exact=True)).to_have_count(0)
        p.get_by_label('Họ tên',exact=True).fill('Unsubmitted')
        p.get_by_role('button',name='Hủy',exact=True).click()
        expect(p.locator('.personal-rows dd')).to_have_text([before['display_name'],before['email'],before['phone'] or 'Chưa có'])
        assert get('/me/profile')==before
        print(f'PASS {w}px confirmed empty guidance + intact unsubmitted form, read-first actual profile + cancel, no persistence',flush=True)
    assert not writes,writes
    assert not errors,errors
    assert get('/me/addresses')==[] and get('/me/profile')==before
    br.close()
