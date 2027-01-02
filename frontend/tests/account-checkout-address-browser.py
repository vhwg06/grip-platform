"""ACC-CHK-005/006 actual signed-in checkout, manual versus reusable address.

Fresh synthetic principals, unique published Pack, loopback disposable DB only.
No address mutations from checkout; explicit Account fixture save only between
two real COD purchases. Both order snapshots remain authoritative.
"""
import os
import re
import secrets
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import seed, expect_checkout_pack_receipt

web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).scheme=='http' and urlsplit(u).hostname in ('127.0.0.1','localhost') and not urlsplit(u).username and not urlsplit(u).password for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
screen_dir=os.environ.get('GRIP_SCREENSHOTS')

def save_capture(page,name):
    if screen_dir:
        page.screenshot(path=Path(screen_dir)/name)

with sync_playwright() as pw:
    staff=pw.request.new_context(base_url=web)
    assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    product_id,slug,name,variant,sku,pack_id=seed(staff)
    for width,height in ((390,1260),(1440,1180)):
        email='checkout-address-'+secrets.token_hex(8)+'@example.test'
        password=secrets.token_urlsafe(30)
        subprocess.run([os.environ['GRIP_PROVISION_BIN'],email,'Synthetic Checkout Owner'],input=password.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        owner=pw.request.new_context(base_url=web)
        signed=owner.post('/api/v1/auth/login',data={'email':email,'password':password})
        assert signed.status==200
        principal=signed.json()
        page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1,locale='vi-VN')
        page.set_default_timeout(15000)
        writes=[];errors=[]
        page.on('pageerror',lambda e:errors.append(True))
        def observe(r):
            path=urlsplit(r.url).path
            if path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):
                writes.append((r.method,path))
        page.on('request',observe)
        def go(path):page.goto(web+'/#'+path)
        def btn(name):return page.get_by_role('button',name=name,exact=True)
        def get(ctx,path):
            res=ctx.get(web+'/api/v1'+path)
            assert res.status==200,(path,res.status)
            return res.json()
        def owner_state(addresses,orders):
            assert get(page.request,'/me')==principal
            assert get(owner,'/me/addresses')==get(page.request,'/me/addresses')==addresses
            actual=get(owner,'/orders')
            assert {x['id'] for x in actual}==set(orders)
            for oid,stored in orders.items():
                assert get(owner,'/orders/'+oid)==get(page.request,'/orders/'+oid)==stored
            assert not any('/me/addresses' in path for _,path in writes),'Checkout must not write reusable addresses'
        def check_no_implicit_save():
            # Conditional save-from-checkout capability is absent. The existing
            # choice control may read/copy a reusable address, not persist it.
            save=re.compile(r'(?:lưu|thêm|cập nhật).*(?:địa chỉ|thông tin giao hàng|lần mua sau|lần sau)',re.I)
            for role in ('checkbox','button','link','switch'):
                assert not page.get_by_role(role,name=save).count(),'Checkout must not imply address-save capability'
            body=page.locator('.gr-commerce')
            if body.count():
                assert not re.search(r'(?:sẽ|tự động) lưu.{0,60}(?:địa chỉ|giao hàng|lần sau)',body.inner_text(),re.I)
        go('/account/delivery')
        expect(page.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
        page.get_by_label('Email',exact=True).fill(email)
        page.get_by_label('Mật khẩu',exact=True).fill(password)
        btn('Đăng nhập').click()
        expect(page.get_by_role('heading',name='Thông tin giao hàng',level=1,exact=True)).to_be_visible()
        expect(page.get_by_role('heading',name='Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
        expect(btn('Thêm địa chỉ')).to_be_enabled()
        owner_state([], {})
        native_width=390 if width==390 else 720
        page.set_viewport_size({'width':native_width,'height':620})
        assert page.evaluate('devicePixelRatio')==1
        save_capture(page,f'account-delivery-empty-{native_width}.png')
        page.set_viewport_size({'width':width,'height':height})
        orders={}
        for scenario in ('empty','reusable'):
            if scenario=='empty':
                addresses=[]
            else:
                # This is the sole intentional Account write, outside the
                # browser checkout. Store its complete authoritative projection.
                created_address=owner.post('/api/v1/me/addresses',data={'label':'Văn phòng','contact':'Synthetic Saved Recipient','address':'QA saved address; do not ship','primary':True})
                assert created_address.status in (200,201)
                entry=created_address.json()
                addresses=get(owner,'/me/addresses')
                assert len(addresses)==1 and addresses[0]==entry and entry['primary'] is True
                go('/account/delivery');page.reload()
                expect(page.get_by_role('heading',name='Văn phòng',exact=True)).to_be_visible()
            owner_state(addresses,orders)
            before_quote=writes.count(('POST','/api/v1/checkout/quote'))
            before_order=writes.count(('POST','/api/v1/orders'))
            go('/products/'+slug)
            expect(page.get_by_role('heading',name=name,level=1,exact=True)).to_be_visible()
            expect(page.locator('#purchase-quantity')).to_have_value('1')
            btn('Thêm vào giỏ').click()
            expect(page.locator('header a.cart')).to_have_attribute('aria-label','Giỏ hàng, 1 sản phẩm')
            page.locator('header a.cart').click()
            expect(page.get_by_role('heading',name='Kiểm tra đơn hàng',level=1,exact=True)).to_be_visible()
            with page.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/me/addresses' and r.request.method=='GET') as loaded:
                btn('Tiếp tục').click()
            assert loaded.value.status==200 and loaded.value.json()==addresses
            addr=page.get_by_label('Địa chỉ giao hàng',exact=True)
            recipient=page.get_by_label('Người nhận (nếu khác người mua)',exact=True)
            chooser=page.locator('label.field').filter(has_text='Chọn địa chỉ đã lưu').get_by_role('combobox')
            expect(page.get_by_role('heading',name='Thông tin người mua' if width==390 else 'Thông tin người mua và giao hàng',level=1,exact=True)).to_be_visible()
            expect(page.get_by_role('link',name='Đăng nhập để dùng thông tin giao hàng đã lưu',exact=True)).to_have_count(0)
            if scenario=='empty':
                expect(chooser).to_have_count(0)
                expect(addr).to_have_value('')
                expect(recipient).to_have_value('')
                save_capture(page,f'buyer-empty-{width}.png')
            else:
                expect(chooser).to_be_visible()
                expect(chooser).to_have_value(entry['id'])
                expect(addr).to_have_value(entry['address'])
                expect(recipient).to_have_value(entry['contact'])
            check_no_implicit_save()
            buyer='Synthetic Manual Buyer '+scenario
            delivered='QA manual '+scenario+' delivery; do not ship'
            receiving='Synthetic Manual Recipient '+scenario
            phone='0900004321'
            page.get_by_label('Họ tên',exact=True).fill(buyer)
            page.get_by_label('Email (không bắt buộc)',exact=True).fill(email)
            page.get_by_label('Số điện thoại',exact=True).fill(phone)
            page.get_by_label('Khu vực nhận hàng').select_option('HCM')
            service=page.get_by_label('Hình thức nhận hàng')
            service.select_option('hcm-delivery')
            slot=page.get_by_label('Lịch khả dụng')
            slot.select_option(index=1)
            chosen_slot=slot.input_value()
            assert chosen_slot
            recipient.fill(receiving)
            if scenario=='empty':
                # Manual fields are still validated: a truly blank delivery
                # address cannot obtain a quote or place an order.
                btn('Tiếp tục thanh toán').click()
                expect(addr).to_be_focused()
                expect(addr).to_have_attribute('aria-invalid','true')
                error_id=addr.get_attribute('aria-describedby')
                assert error_id
                expect(page.locator('#'+error_id)).to_be_visible()
                expect(page).to_have_url(web+'/#/checkout')
                assert writes.count(('POST','/api/v1/checkout/quote'))==before_quote
                assert writes.count(('POST','/api/v1/orders'))==before_order
                save_capture(page,f'buyer-empty-invalid-{width}.png')
            addr.fill(delivered)
            owner_state(addresses,orders)
            submit=btn('Cập nhật thông tin') if btn('Cập nhật thông tin').count() else btn('Tiếp tục thanh toán')
            with page.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/checkout/quote' and r.request.method=='POST') as quoted:
                submit.click()
            assert quoted.value.status==200
            quote=quoted.value.json()
            payload=quoted.value.request.post_data_json
            expected_items=[{'product_id':product_id,'variant_id':variant,'quantity':1}]
            assert payload['items']==expected_items and payload['zone']=='HCM' and payload['option_id']=='hcm-delivery' and payload['slot']==chosen_slot
            snapshot=quote['snapshot'];lines=snapshot['lines']
            assert len(lines)==1 and (lines[0]['variant_id'],lines[0]['sku'],lines[0]['quantity'],lines[0]['unit_price_vnd'],lines[0]['pack'])==(variant,sku,1,120000,'Bộ 4 QA')
            assert snapshot['commercial']['regular_merchandise_vnd']==120000 and snapshot['total_vnd']==200000
            assert snapshot['fulfillment']['method']=='delivery' and snapshot['fulfillment']['slot']==chosen_slot
            assert snapshot['fulfillment']['id']=='hcm-delivery' and snapshot['fulfillment']['zone']=='HCM' and snapshot['fulfillment']['fee_vnd']==80000
            expect(page).to_have_url(web+'/#/checkout/payment')
            expect(page.get_by_role('radio',name='Thanh toán khi nhận hàng',exact=False)).to_be_checked()
            consent=page.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.',exact=True)
            expect(consent).not_to_be_checked()
            expect(btn('Xem lại đơn hàng')).to_be_disabled()
            consent.check()
            btn('Xem lại đơn hàng').click()
            expect(page).to_have_url(web+'/#/checkout/review')
            expect(page.get_by_role('heading',name='Kiểm tra và đặt hàng',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text(delivered,exact=True)).to_be_visible()
            expect(page.get_by_text('Người nhận: '+receiving,exact=True)).to_be_visible()
            expect(page.get_by_text(buyer,exact=True)).to_be_visible()
            check_no_implicit_save()
            owner_state(addresses,orders)
            assert writes.count(('POST','/api/v1/orders'))==before_order
            with page.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/orders' and r.request.method=='POST') as created:
                btn('Đặt hàng').click()
            assert created.value.status==201
            placed=created.value.json()
            body=created.value.request.post_data_json
            assert body['quote_id']==quote['id'] and body['items']==expected_items and body['payment_method']=='cod'
            assert body['customer_name']==buyer and body['phone']==phone and body['delivery_address']==delivered and body['note']=='Người nhận: '+receiving
            assert placed['status']=='pending' and placed['total_vnd']==snapshot['total_vnd'] and placed['customer_name']==buyer and placed['delivery_address']==delivered and placed['phone']==phone and placed['payment_method']=='cod'
            line=placed['items'][0]
            assert len(placed['items'])==1 and (line['variant_id'],line['sku'],line['quantity'],line['unit_price_vnd'],line['pack'])==(variant,sku,1,120000,'Bộ 4 QA')
            assert line['pack_details']['reference_id']==pack_id and line['pack_details']['quantity']==4
            oid=placed['id']
            assert oid not in orders
            orders[oid]=get(owner,'/orders/'+oid)
            assert orders[oid]==placed
            assert placed['checkout_snapshot']['fulfillment']==snapshot['fulfillment'] and placed['checkout_snapshot']['total_vnd']==snapshot['total_vnd']
            groups=get(owner,'/orders/'+oid+'/fulfillment')['groups']
            assert len(groups)==1 and groups[0]['method']=='delivery' and groups[0]['service_id']=='hcm-delivery' and groups[0]['slot']==chosen_slot
            assert groups[0]['allocations']==[{'line_id':line['line_id'],'quantity':1}]
            assert writes.count(('POST','/api/v1/checkout/quote'))==before_quote+1
            assert writes.count(('POST','/api/v1/orders'))==before_order+1
            link=expect_checkout_pack_receipt(page,'Bộ 4 QA',1,4,oid,False)
            expect(page.locator('.personal-success-panel')).to_contain_text(placed['code'])
            check_no_implicit_save()
            owner_state(addresses,orders)
            link.click()
            expect(page).to_have_url(web+'/#/orders/'+oid)
            expect(page.get_by_role('heading',name=placed['code'],level=1,exact=True)).to_be_visible()
            delivery=page.locator('.panel').filter(has=page.get_by_role('heading',name='Thông tin giao hàng',exact=True))
            expect(delivery.get_by_text(delivered,exact=True)).to_be_visible()
            expect(delivery.get_by_text(buyer,exact=True)).to_be_visible()
            expect(delivery).to_contain_text('Người nhận: '+receiving)
            expect(delivery.get_by_text(phone,exact=True)).to_be_visible()
            owner_state(addresses,orders)
            # Fresh native route/history and reusable Account reread after the
            # actual placement: old order + address record remain immutable.
            go('/account')
            recent=page.locator('.recent-orders')
            row=recent.locator('.line-item').filter(has=page.get_by_text(placed['code'],exact=True))
            expect(row.get_by_role('link',name='Xem chi tiết',exact=True)).to_have_attribute('href','#/orders/'+oid)
            go('/account/delivery')
            if scenario=='empty':
                expect(page.get_by_role('heading',name='Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
            else:
                expect(page.get_by_role('heading',name='Văn phòng',exact=True)).to_be_visible()
                expect(page.get_by_text(entry['address'],exact=True)).to_be_visible()
                expect(page.get_by_text(delivered,exact=True)).to_have_count(0)
            page.reload()
            expect(page.get_by_role('heading',name='Thông tin giao hàng',level=1,exact=True)).to_be_visible()
            owner_state(addresses,orders)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
            print(f'PASS ACC-CHK-005/006 {width} {scenario}: actual signed-in manual checkout, exact 200 quote + 201 COD, captured delivery and Pack/receipt/detail/history, no implicit save or address rewrite',flush=True)
        assert len(orders)==2 and writes.count(('POST','/api/v1/orders'))==2 and not any('/me/addresses' in path for _,path in writes)
        # ACC-ORD-004: after the complete original no-implicit-save lane,
        # update only the existing owner's reusable Account records through
        # actual UI controls. Old purchases and all their snapshots stay exact.
        baseline_writes=list(writes)
        def same_owned_read(path):
            try:
                actual=get(owner,path)
                assert get(page.request,path)==actual
                return actual
            except Exception:raise AssertionError('historical fixture owner read failed') from None
        def historical_views():
            full=same_owned_read('/orders')
            assert len(full)==len(orders)==2 and {o['id'] for o in full}==set(orders)
            assert same_owned_read('/orders/page?limit=10')=={'orders':full,'next_cursor':None}
            detail={}
            for historical_id,stored in orders.items():
                prefix='/orders/'+historical_id
                item=same_owned_read(prefix)
                assert item==stored and item in full
                receipt=same_owned_read(prefix+'/receipt')
                assert receipt['items']==stored['items'] and receipt['snapshot']==stored['checkout_snapshot']
                assert receipt['reference']==stored['code'] and receipt['total_vnd']==stored['total_vnd']
                detail[historical_id]={'detail':item,'fulfillment':same_owned_read(prefix+'/fulfillment'),'receipt':receipt}
            return {'full':full,'detail':detail}
        historical=historical_views()
        prior_profile=same_owned_read('/me/profile')
        assert prior_profile['id']==principal['id'] and prior_profile['email']==principal['email']
        assert same_owned_read('/me/addresses')==[entry]
        new_name='Synthetic profile changed '+str(width)
        new_phone='0900009876'
        new_address='Synthetic saved address changed '+str(width)+'; do not ship'
        assert new_name!=prior_profile['display_name'] and new_phone!=prior_profile['phone'] and new_address!=entry['address']
        go('/account/personal')
        expect(page.get_by_role('heading',name='Thông tin cá nhân',level=1,exact=True)).to_be_visible()
        expect(page.locator('.personal-rows dd')).to_have_text([prior_profile['display_name'],prior_profile['email'],prior_profile['phone'] or 'Chưa có'])
        expect(page.get_by_text('Các thay đổi chỉ áp dụng cho những lần mua sau. Đơn hàng đã tạo không thay đổi.',exact=True)).to_be_visible()
        btn('Chỉnh sửa thông tin').click()
        expect(page.get_by_label('Họ tên',exact=True)).to_have_value(prior_profile['display_name'])
        expect(page.get_by_label('Số điện thoại',exact=True)).to_have_value(prior_profile['phone'])
        expect(page.get_by_label('Email',exact=True)).to_have_count(0)
        page.get_by_label('Họ tên',exact=True).fill(new_name)
        page.get_by_label('Số điện thoại',exact=True).fill(new_phone)
        with page.expect_response(lambda r:r.request.method=='PATCH' and urlsplit(r.url).path=='/api/v1/me/profile') as profile_edit:
            btn('Lưu thay đổi').click()
        expected_profile={**prior_profile,'display_name':new_name,'phone':new_phone}
        assert profile_edit.value.status==200 and profile_edit.value.request.post_data_json=={'display_name':new_name,'phone':new_phone}
        assert profile_edit.value.json()==expected_profile
        expect(page.get_by_text('Đã lưu thay đổi.',exact=True)).to_be_visible()
        expect(page.locator('.personal-rows dd')).to_have_text([new_name,prior_profile['email'],new_phone])
        assert same_owned_read('/me/profile')==expected_profile
        assert same_owned_read('/me')=={**principal,'display_name':new_name}
        assert same_owned_read('/me/addresses')==[entry]
        assert historical_views()==historical
        assert writes==baseline_writes+[('PATCH','/api/v1/me/profile')]

        go('/account/delivery')
        row=page.locator('.panel').filter(has=page.get_by_role('heading',name=entry['label'],exact=True))
        expect(row).to_have_count(1);expect(row.get_by_text(entry['address'],exact=True)).to_be_visible()
        row.get_by_role('button',name='Chỉnh sửa',exact=True).click()
        expect(page.get_by_role('heading',name='Chỉnh sửa địa chỉ',exact=True)).to_be_visible()
        expect(page.get_by_label('Tên địa chỉ',exact=True)).to_have_value(entry['label'])
        expect(page.get_by_label('Người nhận và liên hệ',exact=True)).to_have_value(entry['contact'])
        address_field=page.get_by_label('Địa chỉ',exact=True)
        expect(address_field).to_have_value(entry['address'])
        expect(page.get_by_role('checkbox',name='Đặt làm mặc định')).to_be_checked()
        address_field.fill(new_address)
        address_path='/api/v1/me/addresses/'+entry['id']
        with page.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==address_path) as address_edit:
            btn('Lưu địa chỉ').click()
        expected_address={**entry,'address':new_address}
        expected_fields={k:expected_address[k] for k in ('label','contact','address','primary')}
        assert address_edit.value.status==200 and address_edit.value.request.post_data_json==expected_fields
        assert address_edit.value.json()==expected_address
        expect(page.get_by_role('status').filter(has_text='Đã lưu địa chỉ.')).to_be_visible()
        expect(row.get_by_text(new_address,exact=True)).to_be_visible()
        expect(row.get_by_text(entry['address'],exact=True)).to_have_count(0)
        assert same_owned_read('/me/addresses')==[expected_address]
        assert same_owned_read('/me/profile')==expected_profile
        assert historical_views()==historical
        assert writes==baseline_writes+[('PATCH','/api/v1/me/profile'),('PUT',address_path)]

        # Fresh canonical browser detail for each historical Order, not a
        # locally retained previous page. Neither current Account edit leaks
        # into the historic Order's displayed buyer/delivery information.
        for historical_id,stored in orders.items():
            detail_path='/api/v1/orders/'+historical_id
            with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==detail_path) as reread_detail:
                go('/orders/'+historical_id)
            assert reread_detail.value.status==200 and reread_detail.value.json()==stored
            expect(page.get_by_role('heading',name=stored['code'],level=1,exact=True)).to_be_visible()
            historic_delivery=page.locator('.panel').filter(has=page.get_by_role('heading',name='Thông tin giao hàng',exact=True))
            expect(historic_delivery.get_by_text(stored['delivery_address'],exact=True)).to_be_visible()
            expect(historic_delivery.get_by_text(stored['customer_name'],exact=True)).to_be_visible()
            expect(historic_delivery.get_by_text(stored['phone'],exact=True)).to_be_visible()
            expect(historic_delivery).to_contain_text(stored['note'])
            for current_value in (new_name,new_phone,new_address):
                expect(historic_delivery).not_to_contain_text(current_value)
            expect(page.get_by_role('button',name='Tải xác nhận đơn hàng (.json)',exact=True)).to_be_enabled()
        assert historical_views()==historical
        assert writes==baseline_writes+[('PATCH','/api/v1/me/profile'),('PUT',address_path)]
        assert not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'PASS ACC-ORD-004 {width}: actual profile and same saved delivery address updates, exact historical two Order detail/full/page/fulfillment/receipt and displayed old buyer/destination unchanged; only intended Account writes',flush=True)
        owner.dispose();page.close()
    browser.close();staff.dispose()
