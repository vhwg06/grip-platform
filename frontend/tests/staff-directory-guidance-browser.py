"""Read-only actual staff directory synthetic fixture; never save or change account status."""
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
def measure(p,node,selectors):
    result=p.evaluate("""selectors=>Object.fromEntries(Object.entries(selectors).map(([k,v])=>[k,Array.from(document.querySelectorAll(v)).map(e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return [r.x,r.y,r.width,r.height].map(Math.round).concat([s.backgroundColor,s.borderTopWidth])})]))""",selectors)
    print('MEASURE',node,json.dumps(result,ensure_ascii=False),flush=True)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if evidence:p.screenshot(path=str(Path(evidence)/(node+'.png')),full_page=True)
    return result
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(15000)
    errors=[];writes=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:writes.append((r.method,urlsplit(r.url).path)) if r.method not in ('GET','HEAD','OPTIONS') else None)
    p.goto(web+'/#/admin/customers')
    p.get_by_role('button',name='Dùng mã thiết lập quản trị',exact=True).click()
    p.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN'])
    p.get_by_role('button',name='Đăng nhập',exact=True).click()
    expect(p.get_by_role('heading',name='Khách hàng',exact=True)).to_be_visible()
    def btn(name):return p.get_by_role('button',name=name,exact=True)
    def search(q):
        field=p.get_by_role('searchbox',name='Tìm khách hàng')
        field.fill(q);field.press('Enter')
    own=os.environ['GRIP_TEST_EMAIL']
    expect(p.get_by_text(own,exact=True)).to_be_visible()
    writes.clear()
    for w,h in ((720,580),(390,760),(320,760),(1440,900)):
        p.set_viewport_size({'width':w,'height':h})
        search('__local_fixture_no_match__')
        expect(p.get_by_role('heading',name='Không tìm thấy khách hàng phù hợp.',exact=True)).to_be_visible()
        expect(p.get_by_text('Kiểm tra lại tên, email hoặc số điện thoại.',exact=True)).to_be_visible()
        expect(p.locator('.queue-row')).to_have_count(0)
        result=measure(p,f'no-match-{w}',{'filter':'.filter-bar','empty':'.customer-no-results','heading':'.customer-no-results h2','action':'.customer-reset'})
        assert result['empty'][0][3]>=220 and result['empty'][0][5]=='1px',result
        reset=btn('Xóa tìm kiếm')
        reset.focus();expect(reset).to_be_focused();p.keyboard.press('Enter')
        expect(p.get_by_role('searchbox',name='Tìm khách hàng')).to_be_focused()
        expect(p.get_by_role('searchbox',name='Tìm khách hàng')).to_have_value('')
        expect(p.get_by_text(own,exact=True)).to_be_visible()
        expect(p.get_by_role('heading',name='Không tìm thấy khách hàng phù hợp.',exact=True)).to_have_count(0)
        search(own)
        row=p.locator('.queue-row').filter(has_text=own)
        expect(row).to_have_count(1)
        link=row.get_by_role('link',name='Xem hồ sơ',exact=True)
        href=link.get_attribute('href')
        rid=href.rsplit('/',1)[-1]
        link.click()
        expect(p.get_by_role('heading',name='Thông tin tài khoản',exact=True)).to_be_visible()
        response=p.request.get(api+'/admin/accounts/'+rid);assert response.ok
        before=response.json();assert before['email']==own
        btn('Chỉnh sửa').click()
        expect(p.get_by_label('Tên hiển thị')).to_have_value(before['display_name'])
        expect(p.get_by_label('Điện thoại')).to_have_value(before['phone'] or '')
        expect(p.get_by_text('Thông tin này được dùng cho các lần mua sau.',exact=True)).to_be_visible()
        expect(p.get_by_text('Đơn hàng đã tạo sẽ không thay đổi.',exact=True)).to_be_visible()
        expect(p.locator('.admin-page form input[type=email]')).to_have_count(0)
        expect(p.get_by_text(own,exact=False)).to_be_visible()
        result=measure(p,f'edit-{w}',{'panel':'.admin-page .panel','fields':'.form-grid .field','actions':'.actions','notice':'.customer-edit-consequence'})
        assert result['notice'][0][1]>result['actions'][0][1]+result['actions'][0][3]
        p.get_by_label('Tên hiển thị').fill('Unsubmitted synthetic edit')
        btn('Hủy').click()
        expect(p.locator('.customer-edit-consequence')).to_have_count(0)
        assert p.request.get(api+'/admin/accounts/'+rid).json()==before
        btn('Chỉnh sửa').click()
        expect(p.get_by_label('Tên hiển thị')).to_have_value(before['display_name'])
        btn('Hủy').click()
        print(f'PASS {w}px exact no-match guidance, keyboard reset, canonical profile and unsubmitted edit consequences/cancel',flush=True)
        p.goto(web+'/#/admin/customers')
        expect(p.get_by_text(own,exact=True)).to_be_visible()
    assert not writes and not errors,(writes,errors)
    br.close()
