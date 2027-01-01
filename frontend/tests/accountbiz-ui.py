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
        def open_saved_detail():
            manage=btn('Xem danh sách');expect(manage).to_have_attribute('aria-expanded','false')
            route=p.url;manage.click()
            expect(btn('Đóng quản lý')).to_have_attribute('aria-expanded','true');expect(p).to_have_url(route)
        def saved_moc_add():
            goto('/saved');expect(p.get_by_role('heading',name='Đã lưu',level=1,exact=True)).to_be_visible()
            if live:
                # The live hub shows a collapsed list preview; open the actual
                # owner list detail before attempting the exact saved purchase.
                open_saved_detail()
                expect(p).to_have_url(url+'/#/saved')
                before=p.request.get(url+'/api/v1/engagement/lists');assert before.ok
                before=before.json()
                default=next(x for x in before if x['id']=='default')
                assert sum(x['product_id']=='moc' and x['variant_id']=='natural' for x in default['selections'])==1
                r=p.request.get(url+'/api/v1/catalog/products/moc');assert r.ok
                detail=r.json();assert detail['model']['id']=='moc'
                variant=next(x for x in detail['variants'] if x['id']=='natural')
            card=p.locator('article').filter(has=p.get_by_role('heading',name='Ghế băng Mộc',exact=True))
            card=card.filter(has=p.get_by_text('Biến thể: Gỗ tự nhiên' if live else 'Sage · 2 chỗ · 2 chiếc',exact=True))
            expect(card).to_have_count(1)
            add=card.get_by_role('button',name='Thêm vào giỏ hàng',exact=True)
            expect(add).to_be_enabled();add.click()
            expect(text('Đã thêm lựa chọn vào giỏ hàng.')).to_be_visible()
            lines=p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart")
            if live:
                assert len(lines)==1 and lines[0]['id']=='moc' and lines[0]['variantId']=='natural' and lines[0]['quantity']==1 and lines[0]['price']==variant['price_vnd'],lines
                assert lines[0].get('pack')==variant.get('pack') or (not lines[0].get('pack') and not variant.get('pack')),lines
                assert lines[0].get('packDetails')==variant.get('pack_details'),lines
                after=p.request.get(url+'/api/v1/engagement/lists');assert after.ok and after.json()==before
            else:
                assert len(lines)==1 and lines[0]['id']=='moc' and lines[0]['variantId']=='moc-0-2-2' and lines[0]['quantity']==1 and lines[0]['price']==3190000 and lines[0]['pack']=='2 chiếc',lines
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
        saved_moc_add()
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
            saved_moc_add()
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

        name='Studio picks '+str(width)
        goto('/saved');p.get_by_role('button',name='Tạo danh sách',exact=False).click()
        if live:
            create=p.get_by_role('dialog',name='Tạo danh sách mới',exact=True)
            create.get_by_label('Tên danh sách').fill(name)
            with p.expect_response(lambda r:r.request.method=='POST' and r.url==url+'/api/v1/engagement/lists') as created:
                create.get_by_role('button',name='Tạo danh sách',exact=True).click()
            response=created.value;assert response.status==201
            selection=response.json();list_id=selection['id']
            assert selection['name']==name and not selection['is_default'] and list_id and list_id!='default'
            expect(p).to_have_url(url+'/#/saved?list='+list_id)
            rail=p.get_by_role('navigation',name='Danh sách').locator('a[href="#/saved?list='+list_id+'"]')
            expect(rail).to_have_attribute('aria-current','page');expect(rail).to_contain_text(name)
            expect(p.get_by_text('Đang tải danh sách…')).to_have_count(0)
            # The desktop list header and named empty region intentionally
            # use the same list name. Assert the actual private empty state
            # in its accessible region, rather than global heading uniqueness.
            empty=p.get_by_role('region',name=name,exact=True)
            expect(empty.get_by_role('heading',name=name,level=2,exact=True)).to_be_visible()
            expect(empty.get_by_text('Chưa có sản phẩm trong danh sách này',exact=True)).to_be_visible()
            expect(empty.get_by_text('Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.',exact=True)).to_be_visible()
            expect(p.locator('.hub-cards article')).to_have_count(0)
            r=p.request.get(url+'/api/v1/engagement/lists');assert r.ok
            saved=next(x for x in r.json() if x['id']==list_id)
            assert saved['name']==name and not saved['is_default'] and saved['selections']==[] and saved['share_ref'] is None
            open_saved_detail()
        else:
            p.get_by_label('Tên danh sách').fill(name);btn('Lưu').click();expect(heading(name)).to_be_visible()
        btn('Chia sẻ').click()
        if live:
            btn('Bật chia sẻ chỉ đọc').click();expect(text('Đã bật chia sẻ. Mở cài đặt chia sẻ để lấy liên kết.')).to_be_visible();btn('Chia sẻ').click()
            share=p.get_by_role('link',name='Mở liên kết chỉ đọc').get_attribute('href')
        else:
            btn('Bật xem thử').click();share=p.get_by_role('link',name='Mở bản chỉ đọc').get_attribute('href')
        owned=p.url;p.goto(url+'/'+share);expect(heading('Danh sách được chia sẻ')).to_be_visible()
        if live:
            # The live shared list header adds a visible mobile context prefix;
            # keep the actual list identity, scoped to the rendered list heading.
            shared_title=('Sản phẩm trong ' if width==390 else '')+'Studio picks '+str(width)
            expect(p.locator('.list-head').get_by_role('heading',name=shared_title,level=2,exact=True)).to_be_visible()
        else:expect(heading('Studio picks '+str(width))).to_be_visible()
        expect(btn('Xóa danh sách')).to_have_count(0);fits()
        p.goto(owned)
        if live:open_saved_detail()
        btn('Chia sẻ').click();btn('Thu hồi liên kết').click();expect(text('Đã thu hồi liên kết.')).to_be_visible()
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
            # Native cart is now the order-check stage; verify its actual route
            # and the exact accepted second quote, not an obsolete cart title.
            expect(p).to_have_url(url+'/#/cart')
            expect(p.get_by_role('heading',name='Kiểm tra đơn hàng',level=1,exact=True)).to_be_visible()
            expect(p.locator('.purchase-context-card').get_by_text('Từ báo giá: '+second['id'],exact=True)).to_be_visible()
            row=p.locator('.cartline').filter(has=p.get_by_text('Ghế băng Mộc',exact=True))
            expect(row).to_have_count(1);expect(row.locator('output')).to_have_text('2')
            current=p.request.get(url+'/api/v1/business/requests/'+reqid+'/handoff/current');assert current.ok
            current=current.json();assert len(current['lines'])==1
            line=current['lines'][0];assert (line['product_id'],line['variant_id'],line['quantity'])==('moc','natural',2)
            cart=p.evaluate("()=>JSON.parse(localStorage.getItem('grip.commerce.v1')).cart")
            assert len(cart)==1 and (cart[0]['id'],cart[0]['variantId'],cart[0]['quantity'],cart[0]['price'])==('moc','natural',2,line['current_unit_price_vnd']),cart
            assert cart[0].get('packDetails')==line.get('pack_details'),cart
            history=p.request.get(url+'/api/v1/business/requests/'+reqid);assert history.ok
            history=history.json();quotes={q['id']:q for q in history['quotations']}
            assert history['handoff']['order_id'] is None and history['handoff']['quotation_id']==second['id']
            for original in (first,second):
                assert quotes[original['id']]['lines']==original['lines'] and quotes[original['id']]['total_vnd']==original['total_vnd']
            expect(p.get_by_role('button',name='Lưu để mua sau Ghế băng Mộc',exact=True)).to_have_count(0)
            staff.dispose()
            stamp('U7 B2B versioned proposal, customer revision, quote acceptance and explicit cart handoff')

        goto('/engagement/reviews?product=moc');expect(heading('Đánh giá sản phẩm')).to_be_visible();expect(btn('Viết đánh giá')).to_have_count(0);fits()
        stamp('U4 review eligibility and responsive layouts')
        assert not errors,errors
        context.close()
    browser.close()
