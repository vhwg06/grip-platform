"""Read-only synthetic account: empty delivery and personal read-first states."""
import os,json,shutil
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
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':1000});p.set_default_timeout(15000)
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
        add.click()
        expect(p.get_by_role('heading',name='Thêm địa chỉ',exact=True)).to_be_visible()
        for field in ('Tên địa chỉ','Người nhận và liên hệ','Địa chỉ'):
            expect(p.get_by_label(field,exact=True)).to_be_visible()
            expect(p.get_by_label(field,exact=True)).to_have_attribute('required','')
        expect(p.get_by_role('checkbox',name='Đặt làm mặc định')).to_be_checked()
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
