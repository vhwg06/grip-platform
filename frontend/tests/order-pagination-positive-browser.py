"""Positive bounded history and owner isolation over real disposable loopback API.
Synthetic COD fixtures are created once; browser navigation and retry are read-only.
"""
import os, re, shutil, uuid
from datetime import datetime
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import req, seed

web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
PAGE_PATH='/api/v1/orders/page'
A_AUTH={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
B_AUTH={'email':os.environ['QA_OTHER_EMAIL'],'password':os.environ['QA_OTHER_PASSWORD']}
assert A_AUTH['email']!=B_AUTH['email']
LABEL={'pending':'Chờ xác nhận','confirmed':'Đã xác nhận'}

def ids(orders):
    return [o['id'] for o in orders]

def history_key(order):
    return (datetime.fromisoformat(order['created_at'].replace('Z','+00:00')),uuid.UUID(order['id']).int)

def page_query(cursor=None,limit='10'):
    return {'limit':[limit]} if cursor is None else {'limit':[limit],'cursor':[cursor]}

def is_page(request,cursor=None,limit='10'):
    u=urlsplit(request.url)
    return request.method=='GET' and u.path==PAGE_PATH and parse_qs(u.query)==page_query(cursor,limit)

def response_for(cursor=None,limit='10'):
    return lambda response:is_page(response.request,cursor,limit)

def assert_page(response,expected,next_cursor):
    assert response.ok,response.status
    result=response.json()
    assert result['orders']==expected and result['next_cursor']==next_cursor
    return result

def history_page(context,cursor=None,limit='10'):
    params={'limit':limit}
    if cursor is not None:params['cursor']=cursor
    response=context.get('/api/v1/orders/page',params=params)
    assert response.ok,response.status
    return response.json()

def read_orders(context):
    return req(context,'GET','/orders')

def login_page(page,auth,expected,cursor):
    page.goto(web+'/#/account')
    page.get_by_label('Email',exact=True).fill(auth['email'])
    page.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
    with page.expect_response(response_for(limit='2')) as response:
        page.get_by_role('button',name='Đăng nhập',exact=True).click()
    assert_page(response.value,expected,cursor)
    recent=page.locator('.recent-orders')
    rows=recent.locator('.line-item')
    expect(rows).to_have_count(len(expected))
    for i,order in enumerate(expected):
        row=rows.nth(i)
        expect(row.locator('strong')).to_have_text(order['code'])
        text=page.evaluate("o=>new Date(o.created_at).toLocaleDateString('vi-VN')+' · '+new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0}).format(o.total_vnd)+'₫'",order)
        expect(row.locator('small')).to_have_text(text+' · '+LABEL[order['status']])
        expect(row.get_by_role('link',name='Xem chi tiết',exact=True)).to_have_attribute('href','#/orders/'+order['id'])
    return recent

def rows_match(page,expected,foreign):
    rows=page.locator('.order-list>li')
    expect(rows).to_have_count(len(expected))
    for i,order in enumerate(expected):
        row=rows.nth(i)
        expect(row.locator('div').first.locator('strong')).to_have_text(order['code'])
        date=page.evaluate("o=>new Intl.DateTimeFormat('vi-VN',{dateStyle:'medium'}).format(new Date(o.created_at))",order)
        expect(row.locator('div').first.locator('small')).to_have_text('Đơn hàng · '+date)
        expect(row.locator('div').first.locator('p')).to_have_text(' · '.join(l['name'] for l in order['items']))
        # The row's fulfillment state is independent of its parent-order state.
        expect(row.locator('div').nth(1).get_by_text(LABEL[order['status']],exact=True)).to_be_visible()
        price=page.evaluate("o=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(o.total_vnd)",order)
        expect(row.locator('div').filter(has=page.get_by_text('Tổng cộng',exact=True)).locator('strong')).to_have_text(price)
        expect(row.get_by_role('link',name='Xem đơn →',exact=True)).to_have_attribute('href','#/orders/'+order['id'])
    # Check all rendered navigation targets, including any hidden or duplicated row.
    actual=rows.locator('a[href^="#/orders/"]').evaluate_all("es=>es.map(e=>e.getAttribute('href'))")
    assert actual==['#/orders/'+i for i in ids(expected)] and len(set(actual))==len(actual)
    for order in foreign:
        expect(page.locator('.gr-commerce')).not_to_contain_text(order['code'])
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')

def observe(page):
    reads=[];writes=[];errors=[]
    def request(r):
        u=urlsplit(r.url)
        if r.method=='GET' and u.path in ('/api/v1/orders',PAGE_PATH):
            reads.append((u.path,parse_qs(u.query)))
        if r.method not in ('GET','HEAD','OPTIONS') and u.path.startswith('/api/v1/') and (
                '/orders' in u.path or '/reviews' in u.path or '/returns' in u.path):
            writes.append((r.method,u.path))
    page.on('request',request)
    page.on('pageerror',lambda e:errors.append(str(e)))
    return reads,writes,errors

with sync_playwright() as pw:
    # Separate real sessions; fixture requests are not counted as browser reads.
    staff=pw.request.new_context(base_url=web)
    owner=pw.request.new_context(base_url=web)
    other=pw.request.new_context(base_url=web)
    assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    assert owner.post('/api/v1/auth/login',data=A_AUTH).ok
    assert other.post('/api/v1/auth/login',data=B_AUTH).ok
    assert read_orders(owner)==[] and read_orders(other)==[], 'Fresh synthetic owner histories required'
    pid,slug,name,vid,sku,pack_id=seed(staff)
    product='/admin/products/'+pid
    revision=req(staff,'GET',product+'/dimensions')['revision']
    req(staff,'PUT',product+'/typed-variants/'+vid,{
        'revision':revision,'price_vnd':120000,'stock':20,'active':True,'default_variant_id':vid})
    def place(context):
        items=[{'product_id':pid,'variant_id':vid,'quantity':1}]
        options=req(context,'GET','/checkout/options?zone=HCM')['options']
        service=next(o for o in options if o['id']=='hcm-delivery')
        assert service['method']=='delivery' and service['slots']
        quote_response=context.post('/api/v1/checkout/quote',data={
            'items':items,'zone':'HCM','option_id':service['id'],'slot':service['slots'][0]})
        assert quote_response.ok,quote_response.status
        quote=quote_response.json()
        assert quote['id'] and quote['snapshot']['total_vnd']==120000+service['fee_vnd']
        response=context.post('/api/v1/orders',headers={'Idempotency-Key':str(uuid.uuid4())},data={
            'items':items,'quote_id':quote['id'],'customer_name':'Synthetic History Buyer',
            'phone':'0900004321','delivery_address':'Synthetic local fixture only; do not ship',
            'payment_method':'cod'})
        assert response.status==201,response.status
        order=response.json()
        assert order['status']=='pending' and order['total_vnd']==quote['snapshot']['total_vnd']
        assert order['payment_method']=='cod' and len(order['items'])==1
        line=order['items'][0]
        assert (line['product_id'],line['variant_id'],line['quantity'],line['sku'],line['name'],line['unit_price_vnd'])==(pid,vid,1,sku,name,120000)
        assert line['pack_details']['reference_id']==pack_id and line['pack_details']['quantity']==4
        assert order['checkout_snapshot']['total_vnd']==quote['snapshot']['total_vnd']
        return order

    # Interleave the foreign order below A's initial page boundary. This makes
    # the foreign-cursor check non-vacuous, without decoding the opaque cursor.
    created=[place(owner)]
    foreign_created=[place(other)]
    created.extend(place(owner) for _ in range(11))
    assert len(set(ids(created)+ids(foreign_created)))==13
    # Exercise historical localization on an older order without touching inventory.
    oldest=min(created,key=history_key)
    assert staff.patch('/api/v1/admin/orders/'+oldest['id'],data={'status':'confirmed'}).ok
    expected=read_orders(owner);foreign=read_orders(other)
    assert ids(expected)==ids(sorted(created,key=history_key,reverse=True)) and ids(foreign)==ids(foreign_created)
    assert len(expected)==12 and len(foreign)==1 and expected[-1]['id']==oldest['id'] and expected[-1]['status']=='confirmed'
    assert all(o['status']=='pending' for o in expected[:-1]+foreign)
    assert history_key(foreign[0])<history_key(expected[9]),'Foreign order must lie below the initial boundary'
    recent=history_page(owner,limit='2')
    assert recent['orders']==expected[:2] and isinstance(recent['next_cursor'],str) and recent['next_cursor']
    first=history_page(owner)
    assert first['orders']==expected[:10] and isinstance(first['next_cursor'],str) and first['next_cursor']
    cursor=first['next_cursor']
    assert history_page(owner,cursor)=={'orders':expected[10:],'next_cursor':None}
    assert history_page(other)=={'orders':foreign,'next_cursor':None}
    assert history_page(other,cursor)=={'orders':foreign,'next_cursor':None}
    assert owner.get('/api/v1/orders/'+foreign[0]['id']).status==404
    assert other.get('/api/v1/orders/'+expected[-1]['id']).status==404

    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        page=browser.new_page(viewport={'width':width,'height':900},locale='vi-VN')
        page.set_default_timeout(15000)
        reads,writes,errors=observe(page)
        recent_list=login_page(page,A_AUTH,expected[:2],recent['next_cursor'])
        assert reads==[(PAGE_PATH,page_query(limit='2'))],reads
        with page.expect_response(response_for()) as response:
            recent_list.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert_page(response.value,expected[:10],cursor)
        expect(page.get_by_role('heading',name='Đơn hàng của tôi',level=1,exact=True)).to_be_visible()
        rows_match(page,expected[:10],foreign)
        assert reads==[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query())],reads

        # Fail exactly one real continuation request; preserve the ten displayed
        # rows and authoritative opaque cursor. Retry follows the actual backend.
        failed=[]
        pattern=re.compile(r'/api/v1/orders/page(?:\?.*)?$')
        def one_failure(route):
            if not failed and is_page(route.request,cursor):
                failed.append(parse_qs(urlsplit(route.request.url).query))
                route.fulfill(status=503,json={'error':'QA continuation temporarily unavailable'})
            else:
                route.continue_()
        page.route(pattern,one_failure)
        with page.expect_response(response_for(cursor)) as rejected:
            page.get_by_role('button',name='Xem thêm đơn hàng',exact=True).click()
        assert rejected.value.status==503 and failed==[page_query(cursor)]
        warning=page.locator('.gr-commerce>p.error[role="alert"]')
        expect(warning).to_be_visible()
        retry=page.get_by_role('button',name='Thử tải thêm đơn hàng',exact=True)
        expect(retry).to_be_enabled()
        rows_match(page,expected[:10],foreign)
        page.unroute(pattern,one_failure)
        with page.expect_response(response_for(cursor)) as continued:
            retry.click()
        assert_page(continued.value,expected[10:],None)
        rows_match(page,expected,foreign)
        expect(warning).to_have_count(0)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        expect(page.get_by_role('button',name='Thử tải thêm đơn hàng',exact=True)).to_have_count(0)
        wanted=[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query()),(PAGE_PATH,page_query(cursor)),(PAGE_PATH,page_query(cursor))]
        assert reads==wanted,reads

        page.locator('.order-list>li').last.get_by_role('link',name='Xem đơn →',exact=True).click()
        expect(page).to_have_url(web+'/#/orders/'+oldest['id'])
        expect(page.get_by_role('heading',name=oldest['code'],level=1,exact=True)).to_be_visible()
        expect(page.locator('.order-status-hero').get_by_text('Đã xác nhận',exact=True)).to_be_visible()
        total=page.evaluate("o=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(o.total_vnd)",expected[-1])
        expect(page.locator('.order-commercial-summary .summary-total dd')).to_have_text(total)
        with page.expect_response(response_for()) as back:
            page.get_by_role('link',name='← Đơn hàng của tôi',exact=True).click()
        assert_page(back.value,expected[:10],cursor)
        rows_match(page,expected[:10],foreign)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_be_enabled()
        assert reads==wanted+[(PAGE_PATH,page_query())],reads
        assert not writes and not errors,(writes,errors)
        page.close()

        # A different browser context/account must see only its own order;
        # opening A's exact older order directly must still be forbidden.
        page=browser.new_page(viewport={'width':width,'height':900},locale='vi-VN')
        page.set_default_timeout(15000)
        reads,writes,errors=observe(page)
        recent_list=login_page(page,B_AUTH,foreign,None)
        with page.expect_response(response_for()) as response:
            recent_list.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert_page(response.value,foreign,None)
        rows_match(page,foreign,expected)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        denied_path='/api/v1/orders/'+oldest['id']
        with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==denied_path) as denied:
            page.goto(web+'/#/orders/'+oldest['id'])
        assert denied.value.status==404
        expect(page.get_by_role('heading',name='Chưa tải được đơn hàng',level=1,exact=True)).to_be_visible()
        expect(page.locator('.order-commercial-summary')).to_have_count(0)
        expect(page.locator('.gr-commerce')).not_to_contain_text(oldest['code'])
        assert reads==[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query())],reads
        assert not writes and not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(writes,errors)
        page.close()
        print(f'PASS positive history {width}: actual own 2/10/2 ordered rows, same opaque cursor retry after 503, bounded back, foreign account own1/no continuation, direct cross-owner denial, no browser order/review writes',flush=True)

    assert read_orders(owner)==expected and read_orders(other)==foreign
    browser.close();staff.dispose();owner.dispose();other.dispose()
