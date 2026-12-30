"""Account recent-order status projection: actual signed-in checkout in disposable loopback only."""
import os, sys, re, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
assert '--place-fake-cod' in sys.argv,'Explicit isolated fake COD opt-in required'

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':900},locale='vi-VN');p.set_default_timeout(15000)
    errors=[];placed_requests=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:placed_requests.append(r.url) if r.method=='POST' and r.url.endswith('/api/v1/orders') else None)
    def go(path):p.goto(web+'/#'+path)
    def btn(name):return p.get_by_role('button',name=name,exact=True)
    def orders():
        r=p.request.get(api+'/orders');assert r.ok
        return r.json()
    go('/account')
    p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);btn('Đăng nhập').click()
    expect(p.get_by_role('heading',name='Tài khoản của tôi',exact=True)).to_be_visible()
    expect(p.get_by_text('Bạn chưa có đơn hàng.',exact=True)).to_be_visible()
    assert orders()==[], 'Fresh local fixture required'
    def place(slug):
        go('/products/'+slug);btn('Thêm vào giỏ').click()
        cart=p.locator('header a.cart')
        expect(cart).to_have_attribute('aria-label',re.compile(r'Giỏ hàng, 1 sản phẩm'))
        cart.click();expect(p.get_by_role('heading',name='Kiểm tra đơn hàng',exact=True)).to_be_visible()
        btn('Tiếp tục').click()
        p.get_by_label('Họ tên',exact=True).fill('Synthetic Account Buyer')
        p.get_by_label('Email (không bắt buộc)',exact=True).fill('fixture@example.invalid')
        p.get_by_label('Số điện thoại',exact=True).fill('0900000001')
        p.get_by_label('Khu vực nhận hàng').select_option('HCM')
        p.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
        p.get_by_label('Lịch khả dụng').select_option(index=1)
        p.get_by_label('Địa chỉ giao hàng',exact=True).fill('Synthetic local fixture only; do not ship')
        with p.expect_response(lambda r:r.url.endswith('/api/v1/checkout/quote') and r.request.method=='POST') as quote:
            btn('Tiếp tục thanh toán').click()
        assert quote.value.ok
        expect(p.get_by_role('radio',name='Thanh toán khi nhận hàng',exact=False)).to_be_checked()
        p.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.',exact=True).check()
        btn('Xem lại đơn hàng').click()
        expect(p.get_by_role('heading',name='Kiểm tra và đặt hàng',exact=True)).to_be_visible()
        with p.expect_response(lambda r:r.url.endswith('/api/v1/orders') and r.request.method=='POST') as created:
            btn('Đặt hàng').click()
        assert created.value.ok and created.value.request.post_data_json['payment_method']=='cod'
        d=created.value.json();assert d['status']=='pending'
        expect(p.get_by_role('link',name='Xem chi tiết đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+d['id'])
        return d
    first=place('moc')
    second=place('noma')
    # Ordinary authorized staff fixture transition only (no shipment/payment/provider).
    staff=pw.request.new_context(base_url=api+'/')
    assert staff.post('admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    assert staff.patch('admin/orders/'+first['id'],data={'status':'confirmed'}).ok
    actual={o['id']:o for o in orders()}
    assert len(actual)==2 and len(placed_requests)==2 and actual[first['id']]['status']=='confirmed' and actual[second['id']]['status']=='pending'
    for width in (390,1440):
        p.set_viewport_size({'width':width,'height':900});go('/account')
        recent=p.locator('.recent-orders');expect(recent.locator('.line-item')).to_have_count(2)
        for order in (actual[first['id']],actual[second['id']]):
            label={'confirmed':'Đã xác nhận','pending':'Chờ xác nhận'}[order['status']]
            row=recent.locator('.line-item').filter(has=p.get_by_text(order['code'],exact=True))
            expected=p.evaluate("o=>new Date(o.created_at).toLocaleDateString('vi-VN')+' · '+new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0}).format(o.total_vnd)+'₫'",order)
            expect(row.locator('small')).to_have_text(expected+' · '+label)
            expect(row).not_to_contain_text(re.compile(r'\\b(pending|confirmed)\\b'))
            link=row.get_by_role('link',name='Xem chi tiết',exact=True);expect(link).to_have_attribute('href','#/orders/'+order['id'])
            link.click()
            expect(p.get_by_role('heading',name=order['code'],exact=True)).to_be_visible()
            canonical=p.locator('.panel').filter(has=p.get_by_role('heading',name='Trạng thái đơn hàng',exact=True))
            expect(canonical.get_by_text(label,exact=True)).to_be_visible()
            assert p.url.endswith('#/orders/'+order['id'])
            go('/account');expect(recent.locator('.line-item')).to_have_count(2)
        recent.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        expect(p.get_by_role('heading',name='Đơn hàng của tôi',exact=True)).to_be_visible()
        expect(p.locator('.order-list').get_by_text('Chờ xác nhận',exact=True)).to_be_visible()
        expect(p.locator('.order-list').get_by_text('Đã xác nhận',exact=True)).to_be_visible()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'PASS Account continuity {width}: actual own pending/confirmed orders localized, exact reference/date/total/canonical detail and full list links, no repeat placement',flush=True)
    assert len(orders())==2 and len(placed_requests)==2 and not errors,errors
    staff.dispose();p.close();browser.close()
