"""Playwright acceptance at real SPA routes; mock and live modes (disposable localhost only)."""
import os, shutil, sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

url=os.environ.get('GRIP_TEST_WEB','http://127.0.0.1:5197').rstrip('/')
assert urlsplit(url).hostname in ('localhost','127.0.0.1')
live='--live' in sys.argv
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        context=browser.new_context(viewport={'width':width,'height':900})
        p=context.new_page(); p.set_default_timeout(8000)
        errors=[];p.on('pageerror',lambda exc: errors.append(str(exc)))
        def goto(route): p.goto(url+'/#'+route)
        def text(s): return p.get_by_text(s,exact=True)
        def btn(s): return p.get_by_role('button',name=s,exact=True)
        def heading(s): return p.get_by_role('heading',name=s,exact=True)
        def fits(): assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        def stamp(s): print('PASS',('live' if live else 'mock'),width,s,flush=True)
        # Drive the concrete product selection through the real storefront, then
        # verify save-for-later preserves the cart on auth/HTTP failure.
        goto('/products/moc');expect(btn('Thêm vào giỏ')).to_be_enabled();btn('Thêm vào giỏ').click()
        expect(p.get_by_text('Đã thêm vào giỏ hàng.',exact=False)).to_be_visible()
        goto('/cart');p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True).click()
        expect(heading('Đăng nhập')).to_be_visible()
        if live:
            p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
            p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
            btn('Đăng nhập').click()
        else: btn('Dùng tài khoản demo').click()
        expect(heading('Giỏ hàng đang trống')).to_be_visible();expect(p.get_by_role('status').filter(has_text='Đã lưu lựa chọn để mua sau.')).to_be_visible()
        goto('/saved');expect(btn('Thêm vào giỏ hàng').first).to_be_enabled();btn('Thêm vào giỏ hàng').first.click()
        expect(text('Đã thêm lựa chọn vào giỏ hàng.')).to_be_visible()
        goto('/cart');expect(p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True)).to_be_visible()
        if live:
            p.route('**/api/v1/engagement/lists/default/items/*',lambda r:r.fulfill(status=503,body='Unavailable'))
            p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True).click()
            expect(p.get_by_role('status').filter(has_text='Chưa lưu được lựa chọn. Giỏ hàng vẫn được giữ nguyên.')).to_be_visible()
            expect(p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True)).to_be_visible()
            p.unroute('**/api/v1/engagement/lists/default/items/*')
        goto('/cart'); p.get_by_role('button',name='Xóa Ghế băng Mộc',exact=True).click()
        goto('/account/security');btn('Đăng xuất').first.click();expect(p).to_have_url(url+'/#/account/sign-in');expect(heading('Đăng nhập')).to_be_visible()
        stamp('U5 cart save contextual return, direct re-add, failure safety')
        goto('/account/delivery');expect(p).to_have_url(url+'/#/account/delivery');expect(heading('Đăng nhập')).to_be_visible();p.reload();expect(heading('Đăng nhập')).to_be_visible()
        if live:
            p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
            p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
            btn('Đăng nhập').click()
        else: btn('Dùng tài khoản demo').click()
        expect(heading('Thông tin giao hàng')).to_be_visible();fits()
        btn('Thêm địa chỉ').click();p.get_by_label('Tên địa chỉ').fill('Studio '+str(width))
        p.get_by_label('Người nhận và liên hệ').fill('Synthetic recipient')
        p.locator('textarea').fill('123 Synthetic Sample Street');p.get_by_label('Đặt làm mặc định').check()
        btn('Lưu địa chỉ').click();expect(heading('Studio '+str(width))).to_be_visible()
        stamp('U1 contextual login and reusable delivery address')
        if live:
            btn('Thêm địa chỉ').click();p.get_by_label('Tên địa chỉ').fill('Alternate '+str(width))
            p.get_by_label('Người nhận và liên hệ').fill('Alternate recipient')
            p.locator('textarea').fill('789 Alternate Street');btn('Lưu địa chỉ').click()
            expect(heading('Alternate '+str(width))).to_be_visible()
            goto('/saved');expect(btn('Thêm vào giỏ hàng').first).to_be_enabled();btn('Thêm vào giỏ hàng').first.click()
            expect(text('Đã thêm lựa chọn vào giỏ hàng.')).to_be_visible()
            goto('/checkout')
            address_field=p.get_by_label('Địa chỉ giao hàng',exact=True)
            expect(address_field).to_have_value('123 Synthetic Sample Street')
            select=p.locator('label.field').filter(has_text='Chọn địa chỉ đã lưu').locator('select')
            select.select_option(label='Alternate '+str(width)+' · 789 Alternate Street')
            expect(address_field).to_have_value('123 Synthetic Sample Street')
            btn('Dùng địa chỉ này').click();expect(address_field).to_have_value('789 Alternate Street')
            address_field.fill('Draft-only address edit')
            goto('/account/delivery');expect(p.locator('.panel').filter(has=p.get_by_role('heading',name='Alternate '+str(width),exact=True)).get_by_text('789 Alternate Street',exact=True)).to_be_visible()
            goto('/checkout');expect(address_field).to_have_value('Draft-only address edit')
            goto('/cart');p.get_by_role('button',name='Xóa Ghế băng Mộc',exact=True).click()
            stamp('U6 default address prefill, explicit copied alternate, draft isolation')

        goto('/saved');p.get_by_role('button',name='Tạo danh sách',exact=False).click();p.get_by_label('Tên danh sách').fill('Studio picks '+str(width));(p.get_by_role('dialog',name='Tạo danh sách mới').get_by_role('button',name='Tạo danh sách',exact=True) if live else btn('Lưu')).click()
        expect(heading('Studio picks '+str(width))).to_be_visible();btn('Chia sẻ').click()
        if live:
            btn('Bật chia sẻ chỉ đọc').click();expect(text('Đã bật chia sẻ. Mở cài đặt chia sẻ để lấy liên kết.')).to_be_visible();btn('Chia sẻ').click()
            share=p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href')
        else:
            btn('Bật xem thử').click();share=p.get_by_role('link',name='Mở bản chỉ đọc').get_attribute('href')
        owned=p.url;p.goto(url+'/'+share);expect(heading('Danh sách được chia sẻ')).to_be_visible()
        expect(heading('Studio picks '+str(width))).to_be_visible();expect(btn('Xóa danh sách')).to_have_count(0);fits()
        p.goto(owned);btn('Chia sẻ').click();btn('Thu hồi liên kết').click();expect(text('Đã thu hồi liên kết.')).to_be_visible()
        p.goto(url+'/'+share);expect(p.get_by_text('không còn hiệu lực' if not live else 'Không tìm thấy danh sách được chia sẻ.',exact=False)).to_be_visible()
        stamp('U2 private named list, read-only share and revocation')
        goto('/account/membership');expect(heading('Doanh nghiệp của tôi')).to_be_visible()
        if live:
            if width==390:
                btn('Tạo hồ sơ doanh nghiệp').click();p.get_by_label('Tên doanh nghiệp mới',exact=True).fill('UI synthetic studio');btn('Tạo doanh nghiệp').click()
            expect(heading('UI synthetic studio')).to_be_visible()
        fits();goto('/business/new?type=planning')
        if live:
            p.get_by_label('Nhu cầu chính').fill('Synthetic studio '+str(width));p.get_by_label('Yêu cầu chi tiết').fill('Sample office seating')
        else:
            p.get_by_label('Nhu cầu của bạn').fill('Sample office seating '+str(width))
        btn('Gửi yêu cầu').click();expect(heading('Đã tiếp nhận yêu cầu')).to_be_visible()
        p.get_by_role('link',name='Xem chi tiết',exact=True).click();expect(heading('Nội dung yêu cầu')).to_be_visible();fits()
        stamp('U3 business intake and scoped request detail')
        if live:
            ap= os.environ['GRIP_TEST_API']
            assert urlsplit(ap).hostname in ('localhost','127.0.0.1')
            staff=pw.request.new_context(base_url=ap+'/',timeout=15000)
            r=staff.post('admin/session',data={'token':os.environ['ADMIN_TOKEN']})
            assert r.status==204
            reqid=p.url.rsplit('/',1)[-1];path='admin/business/requests/'+reqid
            def staff_post(suffix,data):
                response=staff.post(path+suffix,data=data)
                assert response.ok,(suffix,response.status)
                return response.json()
            staff_post('/consultation',{'channel':'async','notes':'internal-only fixture','outcome':'Office seating plan'})
            proposal=staff_post('/proposal',{'summary':'Office proposal v1','items':[{'product_id':'moc','variant_id':'natural','quantity':1}],'notes':'not customer-visible'})
            first=staff_post('/quotation',{'proposal_id':proposal['proposals'][-1]['id']})['quotations'][-1]
            p.reload();expect(text('Office proposal v1')).to_be_visible()
            btn('Yêu cầu điều chỉnh').click();p.get_by_label('Nội dung cần điều chỉnh').fill('Two seats instead of one')
            btn('Gửi yêu cầu điều chỉnh').click();expect(text('Two seats instead of one')).to_be_visible()
            proposal=staff_post('/proposal',{'summary':'Office proposal v2','items':[{'product_id':'moc','variant_id':'natural','quantity':2}],'notes':'second revision'})
            second=staff_post('/quotation',{'proposal_id':proposal['proposals'][-1]['id']})['quotations'][-1]
            assert second['id']!=first['id']
            p.reload();expect(text('Office proposal v2')).to_be_visible()
            btn('Chấp nhận báo giá').click();btn('Xác nhận').click()
            expect(btn('Tiếp tục mua từ báo giá')).to_be_visible()
            btn('Tiếp tục mua từ báo giá').click()
            expect(heading('Giỏ hàng của bạn')).to_be_visible()
            expect(p.get_by_text('Từ báo giá:',exact=False).first).to_be_visible()
            expect(p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True)).to_have_count(0)
            staff.dispose()
            stamp('U7 B2B versioned proposal, customer revision, quote acceptance and explicit cart handoff')

        goto('/engagement/reviews?product=moc');expect(heading('Đánh giá sản phẩm')).to_be_visible();expect(btn('Viết đánh giá')).to_have_count(0);fits()
        stamp('U4 review eligibility and responsive layouts')
        assert not errors,errors
        context.close()
    browser.close()
