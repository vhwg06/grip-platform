"""Read-only real empty own history + Account projection; never creates an Order or Review."""
import os, shutil
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        p=browser.new_page(viewport={'width':width,'height':900});p.set_default_timeout(15000)
        reads=[];mutations=[];errors=[]
        def observe(req):
            u=urlsplit(req.url)
            if req.method=='GET' and u.path in ('/api/v1/orders','/api/v1/orders/page'):reads.append((u.path,parse_qs(u.query)))
            if req.method not in ('GET','HEAD','OPTIONS') and ('/orders' in u.path or '/reviews' in u.path):mutations.append((req.method,u.path))
        p.on('request',observe);p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(web+'/#/account')
        p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
        p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=2' in r.url and r.request.method=='GET') as recent:
            p.get_by_role('button',name='Đăng nhập',exact=True).click()
        assert recent.value.ok and recent.value.json()=={'orders':[],'next_cursor':None}
        expect(p.locator('.recent-orders').get_by_text('Bạn chưa có đơn hàng.',exact=True)).to_be_visible()
        assert reads==[('/api/v1/orders/page',{'limit':['2']})],reads
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=10' in r.url and r.request.method=='GET') as listing:
            p.locator('.recent-orders').get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert listing.value.ok and listing.value.json()=={'orders':[],'next_cursor':None}
        expect(p.get_by_role('heading',name='Bạn chưa có đơn hàng',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        assert reads==[('/api/v1/orders/page',{'limit':['2']}),('/api/v1/orders/page',{'limit':['10']})],reads
        p.get_by_role('link',name='Tra cứu đơn hàng',exact=True).click()
        expect(p.get_by_role('heading',name='Theo dõi đơn hàng',exact=True)).to_be_visible();count=len(reads)
        expect(p.get_by_label('Mã đơn hàng')).to_be_visible();assert len(reads)==count
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=10' in r.url and r.request.method=='GET') as back:
            p.get_by_role('link',name='← Đơn hàng của tôi',exact=True).click()
        assert back.value.ok;expect(p.get_by_role('heading',name='Bạn chưa có đơn hàng',exact=True)).to_be_visible()
        count=len(reads);p.goto(web+'/#/account/delivery')
        expect(p.get_by_role('heading',name='Thông tin giao hàng',exact=True)).to_be_visible()
        expect(p.get_by_text('Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
        assert len(reads)==count
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=2' in r.url and r.request.method=='GET') as returned:
            p.goto(web+'/#/account')
        assert returned.value.ok
        expect(p.locator('.recent-orders').get_by_text('Bạn chưa có đơn hàng.',exact=True)).to_be_visible()
        assert all(path=='/api/v1/orders/page' for path,_ in reads),reads
        assert [q['limit'][0] for _,q in reads]==['2','10','10','2'],reads
        assert not mutations and not errors and p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(mutations,errors)
        print(f'PASS readonly orders {width}: actual account limit2, canonical list limit10, no full GET, empty/no-more, tracking independent, back/overview reload bounded, nonoverview no history reads, no order/review writes',flush=True)
        p.close()
    browser.close()
