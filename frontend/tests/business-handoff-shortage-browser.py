"""Accepted typed Pack shortage and explicit recovery; loopback synthetic API/browser only."""
import os, secrets, shutil, subprocess, re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import req,seed
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    staff=pw.request.new_context(base_url=web);user=pw.request.new_context(base_url=web)
    assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    login={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert user.post('/api/v1/auth/login',data=login).ok
    pid,slug,name,vid,sku,pack_id=seed(staff)
    pp='/admin/products/'+pid
    def stock(qty):
        revision=req(staff,'GET',pp+'/dimensions')['revision']
        req(staff,'PUT',pp+'/typed-variants/'+vid,{'revision':revision,'price_vnd':125000,'stock':qty,'active':True,'default_variant_id':vid})
    def stock_now():
        model=next(x for x in req(staff,'GET','/admin/products') if x['id']==pid)
        return next(v for v in model['variants'] if v['id']==vid)['stock']
    stock(2)
    org=req(user,'POST','/membership/businesses',{'name':'Synthetic shortage studio'})
    request=req(user,'POST','/business/requests',{'business_id':org['id'],'request_type':'order_assistance','summary':'Synthetic Pack shortage','requirements':'2 selling packs'})
    path='/business/requests/'+request['id'];route='/business/request/'+request['id'];admin='/admin'+path
    d=req(staff,'POST',admin+'/proposal',{'summary':'Historic fixed Pack','items':[{'product_id':pid,'variant_id':vid,'quantity':2}],'draft':True})['proposals'][-1]
    prop=req(staff,'POST',admin+'/proposal/'+d['id']+'/share')['proposals'][-1]
    draft=req(staff,'POST',admin+'/quotation',{'proposal_id':prop['id'],'draft':True})['quotations'][-1]
    quote=req(staff,'POST',admin+'/quotation/'+draft['id']+'/issue')['quotations'][-1]
    accepted=req(user,'POST',path+'/accept',{'quotation_id':quote['id']})
    handoff=accepted['handoff'];assert handoff['order_id'] is None and quote['total_vnd']==250000 and stock_now()==2
    original=quote['lines'];assert original[0]['quantity']==2 and original[0]['pack_details']['reference_id']==pack_id and original[0]['pack_details']['quantity']==4
    def unchanged():
        h=req(user,'GET',path)
        assert h['request']['status']=='accepted' and h['handoff']==handoff and h['quotations'][-1]['lines']==original and h['quotations'][-1]['total_vnd']==250000
        assert req(user,'GET','/orders')==[]
    # Authorization: no stock quantities or SKU details to unentitled sessions.
    stock(1)
    anon=pw.request.new_context(base_url=web)
    r=anon.get('/api/v1'+path+'/handoff/current');assert r.status==401 and 'shortages' not in r.json()
    other_email='shortage-other-'+secrets.token_hex(5)+'@example.test';other_password=secrets.token_urlsafe(24)
    subprocess.run([os.environ['GRIP_PROVISION_BIN'],other_email,'Synthetic unrelated account'],input=other_password.encode(),stdout=subprocess.DEVNULL,check=True)
    assert anon.post('/api/v1/auth/login',data={'email':other_email,'password':other_password}).ok
    r=anon.get('/api/v1'+path+'/handoff/current');assert r.status in (403,404) and 'shortages' not in r.json()
    anon.dispose()
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        stock(1)
        p=br.new_page(viewport={'width':width,'height':900});p.set_default_timeout(15000);errors=[];order_posts=[];checks=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:order_posts.append(r.url) if r.method=='POST' and r.url.endswith('/api/v1/orders') else None)
        p.on('request',lambda r:checks.append(r.url) if r.method=='GET' and r.url.endswith('/handoff/current') else None)
        def go(route):p.goto(web+'/#'+route)
        def btn(label):return p.get_by_role('button',name=label,exact=True)
        def cart():return p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')||'{\"cart\":[]}').cart")
        def check(click,available):
            with p.expect_response(lambda r:r.url.endswith('/handoff/current') and r.request.method=='GET') as got:click.click()
            assert got.value.status==409
            body=got.value.json()
            assert body['code']=='HANDOFF_INSUFFICIENT_STOCK'
            assert len(body['shortages'])==1
            s=body['shortages'][0]
            assert (s['product_id'],s['variant_id'],s['sku'],s['required_quantity'],s['available_quantity'])==(pid,vid,sku,2,available)
            assert s['pack_details']['reference_id']==pack_id
            panel=p.locator('.handoff-availability')
            expect(panel).to_be_visible();expect(panel).to_have_css('background-color','rgb(249, 240, 223)')
            expect(panel).to_contain_text('Số lượng hiện tại không đủ')
            expect(panel).to_contain_text(name);expect(panel).to_contain_text(sku)
            expect(panel).to_contain_text('Mỗi bộ gồm 4 chiếc')
            expect(panel).to_contain_text('Cần 2 bộ · Hiện có '+str(available)+' bộ')
            expect(panel).to_contain_text('Báo giá đã chấp nhận và giỏ hàng chưa thay đổi.')
            expect(panel).to_be_focused()
            expect(p.locator('.business-quote')).to_contain_text('250.000')
            expect(p.locator('.business-quote')).to_contain_text('2 bộ × Bộ 4 QA')
            expect(p.get_by_role('alert')).not_to_contain_text(re.compile('email',re.I))
            expect(p.get_by_role('link',name='Tạo yêu cầu mới nếu cần đổi số lượng')).to_have_attribute('href','#/business/new?type=order')
            expect(btn('Yêu cầu điều chỉnh')).to_have_count(0)
            assert p.url.endswith('#'+route);unchanged()
        go('/account/sign-in?returnTo='+route.replace('/','%2F'))
        p.get_by_label('Email',exact=True).fill(login['email']);p.get_by_label('Mật khẩu',exact=True).fill(login['password']);btn('Đăng nhập').click()
        expect(btn('Tiếp tục mua từ báo giá')).to_be_visible()
        check(btn('Tiếp tục mua từ báo giá'),1);assert cart()==[]
        stock(0);check(btn('Kiểm tra lại và tiếp tục mua'),0);assert cart()==[]
        # Unknown response handling intentionally simulated only for the frontend
        # parser regression, never used as evidence of live server availability.
        p.route('**/handoff/current',lambda route:route.fulfill(status=409,content_type='application/json',body='{"error":"unknown conflict","code":"UNKNOWN"}'))
        btn('Kiểm tra lại và tiếp tục mua').click()
        expect(p.locator('.handoff-availability')).to_contain_text('Chưa thể tiếp tục từ báo giá')
        expect(p.locator('.handoff-shortages')).to_have_count(0)
        expect(p.get_by_role('alert')).not_to_contain_text(re.compile('email',re.I))
        assert cart()==[];p.unroute('**/handoff/current');unchanged()
        stock(1)
        # Real unrelated personal cart, no replacement without explicit consent.
        go('/products/moc');btn('Thêm vào giỏ').click()
        expect(p.locator('header a.cart')).to_have_attribute('aria-label','Giỏ hàng, 1 sản phẩm')
        old_cart=cart();assert len(old_cart)==1 and old_cart[0]['id']=='moc'
        go(route);expect(btn('Tiếp tục mua từ báo giá')).to_be_visible()
        old_checks=len(checks)
        btn('Tiếp tục mua từ báo giá').click()
        replace=p.locator('.panel').filter(has=p.get_by_role('heading',name='Thay giỏ hàng hiện tại bằng sản phẩm trong báo giá?',exact=True))
        expect(replace).to_be_visible();replace.get_by_role('button',name='Hủy',exact=True).click();expect(replace).to_have_count(0)
        assert len(checks)==old_checks and cart()==old_cart
        btn('Tiếp tục mua từ báo giá').click();check(replace.get_by_role('button',name='Xác nhận',exact=True),1)
        expect(replace).to_have_count(0);assert cart()==old_cart
        stock(2)
        old_checks=len(checks)
        btn('Kiểm tra lại và tiếp tục mua').click();expect(replace).to_be_visible()
        assert cart()==old_cart and len(checks)==old_checks and not order_posts
        replace.get_by_role('button',name='Hủy',exact=True).click();expect(replace).to_have_count(0)
        # Cancelling replacement returns to the normal accepted view. No
        # successful revalidation or implicit replacement happened.
        expect(p.locator('.handoff-availability')).to_have_count(0)
        expect(btn('Kiểm tra lại và tiếp tục mua')).to_have_count(0)
        expect(btn('Tiếp tục mua từ báo giá')).to_be_visible()
        assert cart()==old_cart and len(checks)==old_checks and not order_posts
        unchanged()
        btn('Tiếp tục mua từ báo giá').click();expect(replace).to_be_visible()
        assert cart()==old_cart and len(checks)==old_checks and not order_posts
        with p.expect_response(lambda r:r.url.endswith('/handoff/current') and r.request.method=='GET') as got:
            replace.get_by_role('button',name='Xác nhận',exact=True).click()
        assert got.value.ok
        current=got.value.json();assert current['lines'][0]['quantity']==2 and current['quoted_total_vnd']==250000
        expect(p.locator('.cartline').filter(has_text=name).get_by_text('2 bộ × Bộ 4 QA',exact=True)).to_be_visible()
        stored=cart();assert len(stored)==1 and stored[0]['id']==pid and stored[0]['variantId']==vid and stored[0]['quantity']==2 and stored[0]['packDetails']['reference_id']==pack_id and stored[0]['packDetails']['quantity']==4
        assert not order_posts and stock_now()==2;unchanged()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
        p.close();print(f'PASS quote shortage {width}: actual 2→1→0→2 selling Packs and scoped amber data, generic unknown fallback, unchanged accepted quote/order/cart on shortage, explicit replace twice, current exact handoff qty2; no placement',flush=True)
    br.close();staff.dispose();user.dispose()
