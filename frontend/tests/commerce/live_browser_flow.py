"""Local real-API browser test. Run under the ephemeral PG/Redis harness only."""
import os, re
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_URL'].rstrip('/')
assert base.startswith(('http://127.0.0.1:','http://localhost:'))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    for width in [1440,390]:
        page=browser.new_page(viewport={'width':width,'height':900})
        errors=[];case_writes=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:case_writes.append(r.url) if r.method=='POST' and (r.url.endswith('/support') or r.url.endswith('/returns')) else None)
        page.goto(base+'/#/cart')
        page.evaluate("""async()=>{const cfg=await import('/src/lib/api-config.ts');if(!cfg.isLive)throw Error('Live mode required');const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:'natural',name:'Ghế băng Mộc',price:3190000,variant:'Natural',quantity:2})}""")
        page.get_by_role('button',name='Tiếp tục',exact=True).click()
        page.get_by_label('Họ tên',exact=True).fill('QA Synthetic')
        page.get_by_label('Số điện thoại',exact=True).fill('0900001234')
        page.get_by_label('Khu vực nhận hàng').select_option('HCM')
        page.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
        page.get_by_label('Lịch khả dụng').select_option(index=1)
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA địa chỉ tổng hợp')
        with page.expect_response(lambda r:r.url.endswith('/api/v1/checkout/quote') and r.request.method=='POST') as quoted:
            page.get_by_role('button',name='Tiếp tục thanh toán').click()
        assert quoted.value.ok and quoted.value.json()['snapshot']['total_vnd']==6460000
        assert quoted.value.request.post_data_json['items']==[{'product_id':'moc','variant_id':'natural','quantity':2}]
        page.get_by_role('checkbox',name='Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.',exact=True).check()
        page.get_by_role('button',name='Xem lại đơn hàng').click()
        with page.expect_response(lambda r:r.url.endswith('/api/v1/orders') and r.request.method=='POST') as placed:
            page.get_by_role('button',name='Đặt hàng').click()
        order=placed.value.json();assert placed.value.ok and order['total_vnd']==6460000
        assert order['items'][0]['quantity']==2 and order['items'][0]['variant_id']=='natural'
        expect(page.get_by_role('heading',name='Đặt hàng thành công',level=1,exact=True)).to_be_visible(timeout=15000)
        order_link=page.get_by_role('link',name='Xem chi tiết đơn hàng',exact=True)
        expect(order_link).to_have_attribute('href','#/orders/'+order['id'])
        order_link.click()
        expect(page.get_by_role('heading',name='Nhóm giao nhận')).to_be_visible()
        page.get_by_role('button',name='Đổi lịch giao nhận').click()
        page.get_by_role('region',name='Đổi lịch giao nhận').get_by_role('radio').first.check()
        page.get_by_role('button',name='Xác nhận đổi lịch').click()
        expect(page.get_by_text('Lịch giao nhận đã được cập nhật.')).to_be_visible()
        with page.expect_download() as d:
            page.get_by_role('button',name='Tải xác nhận đơn hàng (.json)').click()
        assert d.value.suggested_filename.endswith('.json')
        code=page.get_by_role('heading',level=1).inner_text()
        oid=page.url.split('/')[-1]
        page.get_by_role('link',name='Hỗ trợ sau mua').click()
        missing=page.get_by_role('link',name='Thiếu sản phẩm trong đơn hàng',exact=True)
        expect(missing).to_have_attribute('href','#/aftersales/new/'+oid+'/missing')
        missing.click()
        expect(page).to_have_url(base+'/#/aftersales/new/'+oid+'/missing')
        expect(page.get_by_role('heading',name='Các đợt giao của đơn hàng',exact=True)).to_be_visible()
        expect(page.get_by_text('Sản phẩm này vẫn thuộc nhóm đang giao nhận.',exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Gửi yêu cầu hỗ trợ',exact=True)).to_have_count(0)
        assert not case_writes
        # Real pending parent is also a confirmed unavailable return. The
        # state-specific presentation must not expose any submission control.
        def blocked_return(order_id,purchased,reason):
            expect(page).to_have_url(base+'/#/aftersales/new/'+order_id+'/return')
            expect(page.get_by_role('heading',name='Không đủ điều kiện trả',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text('Sản phẩm hiện không thể tạo yêu cầu trả hàng.',exact=True)).to_be_visible()
            item=page.locator('.item-card');warning=page.locator('.return-ineligible-note')
            expect(item.get_by_text('Số lượng đã mua',exact=True).locator('xpath=following-sibling::dd')).to_have_text(str(purchased))
            expect(item.get_by_text('Có thể trả',exact=True).locator('xpath=following-sibling::dd')).to_have_text('0')
            expect(item).to_have_css('background-color','rgb(241, 236, 228)')
            expect(warning.get_by_role('heading',name='Chưa đủ điều kiện trả hàng',exact=True)).to_be_visible()
            expect(warning.get_by_text(reason,exact=True)).to_be_visible()
            expect(warning).to_have_css('background-color','rgb(251, 244, 233)')
            expect(page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True)).to_have_count(0)
            expect(page.get_by_role('spinbutton',name='Số lượng trả',exact=True)).to_have_count(0)
            expect(page.get_by_role('textbox',name='Lý do trả hàng')).to_have_count(0)
            back=page.locator('.return-ineligible-actions').get_by_role('link',name='Về đơn hàng',exact=True)
            expect(back).to_have_attribute('href','#/orders/'+order_id)
            assert warning.get_by_role('link',name='Về đơn hàng',exact=True).count()==0
            a=back.bounding_box();w=warning.bounding_box()
            assert a and w and abs(a['x']-w['x'])<.5 and a['y']>w['y']+w['height'] and a['height']==48
            assert abs(a['width']-(w['width'] if width==390 else 124))<.5,(a,w)
            back.focus();expect(back).to_be_focused()
        page.goto(base+'/#/aftersales/new/'+oid+'/return')
        blocked_return(oid,2,'Theo trạng thái hiện tại, đơn này chưa hỗ trợ trả hàng.')
        assert not case_writes
        page.goto(base+'/#/orders/track')
        page.get_by_label('Mã đơn hàng').fill(code);page.get_by_label('Số điện thoại đặt hàng').fill('0900001234')
        page.get_by_role('button',name='Tra cứu').click()
        expect(page.get_by_role('heading',name=code)).to_be_visible()
        page.goto(base+'/#/orders/'+oid+'/cancel')
        page.get_by_role('button',name='Xác nhận hủy đơn').wait_for()
        # Real cancellation succeeds; emulate only the subsequent GET outage.
        detail_url='**/api/v1/orders/'+oid
        def unavailable(route):
            if route.request.method=='GET':
                route.fulfill(status=503,content_type='application/json',body='{"error":"QA refresh unavailable"}')
            else:route.continue_()
        page.route(detail_url,unavailable)
        with page.expect_response(lambda r:r.url.endswith('/orders/'+oid+'/cancel') and r.request.method=='POST') as cancelled:
            page.get_by_role('button',name='Xác nhận hủy đơn').click()
        assert cancelled.value.ok and cancelled.value.json()['status']=='cancelled'
        expect(page.get_by_role('heading',name='Yêu cầu hủy đã thành công')).to_be_visible()
        page.unroute(detail_url,unavailable)
        page.get_by_role('button',name='Thử lại').click()
        expect(page.get_by_text('Đã hủy',exact=True).first).to_be_visible()
        # Second local synthetic purchase follows verified delivery and user-facing aftersales.
        fixture=page.evaluate("""async()=>{
          const r=await fetch('/api/v1/checkout/options?zone=HCM').then(r=>r.json());
          const o=r.options.find(x=>x.id==='hcm-delivery');const items=[{product_id:'moc',variant_id:'natural',quantity:2}];
          const q=await fetch('/api/v1/checkout/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,zone:'HCM',option_id:o.id,slot:o.slots[0]})}).then(r=>r.json());
          const place=await fetch('/api/v1/orders',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({items,quote_id:q.id,customer_name:'QA Synthetic',phone:'0900001234',delivery_address:'QA test address',payment_method:'cod'})});
          if(!place.ok)throw Error(await place.text());return place.json();
        }""")
        staff=p.request.new_context(base_url=base)
        assert staff.post('/api/v1/admin/session',data={"token":os.environ['ADMIN_TOKEN']}).status==204
        for state in ['confirmed','shipping','delivered']:
            response=staff.patch('/api/v1/admin/orders/'+fixture['id'],data={'status':state});assert response.ok,response.status
        staff.dispose()
        fixture_id=fixture['id'];line_id=fixture['items'][0]['line_id']
        assert fixture['items'][0]['quantity']==2 and fixture['items'][0]['variant_id']=='natural'
        page.goto(base+'/#/aftersales/new/'+fixture_id)
        damaged=page.get_by_role('link',name='Sản phẩm bị hư hỏng',exact=True)
        expect(damaged).to_have_attribute('href','#/aftersales/new/'+fixture_id+'/damaged')
        damaged.click()
        expect(page.get_by_role('heading',name='Sản phẩm bị hư hỏng',exact=True,level=1)).to_be_visible()
        expect(page.get_by_role('spinbutton',name='Số lượng bị ảnh hưởng',exact=True)).to_have_value('1')
        page.get_by_role('textbox',name='Mô tả vấn đề').fill('QA damaged item')
        with page.expect_response(lambda r:r.url.endswith('/orders/'+fixture_id+'/support') and r.request.method=='POST') as support:
            page.get_by_role('button',name='Gửi yêu cầu hỗ trợ',exact=True).click()
        assert support.value.ok
        assert support.value.request.post_data_json=={'line_id':line_id,'quantity':1,'intent':'damaged','description':'QA damaged item'}
        case=support.value.json()
        expect(page).to_have_url(base+'/#/aftersales/'+case['id'])
        expect(page.get_by_role('heading',name='Hồ sơ hỗ trợ sau mua',level=1,exact=True)).to_be_visible()
        expect(page.get_by_text('QA damaged item',exact=True)).to_be_visible()
        expect(page.get_by_role('link',name='Về đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+fixture_id)
        def start_return():
            page.goto(base+'/#/aftersales/new/'+fixture_id)
            link=page.get_by_role('link',name='Bắt đầu trả hàng',exact=True)
            expect(link).to_have_attribute('href','#/aftersales/new/'+fixture_id+'/return');link.click()
            expect(page).to_have_url(base+'/#/aftersales/new/'+fixture_id+'/return')
        return_ids=[]
        for remaining in [2,1]:
            start_return()
            expect(page.get_by_role('heading',name='Trả hàng',level=1,exact=True)).to_be_visible()
            quantity=page.get_by_role('spinbutton',name='Số lượng trả',exact=True)
            expect(quantity).to_have_attribute('max',str(remaining));expect(quantity).to_have_value('1')
            expect(page.get_by_text('Có thể trả',exact=True).locator('xpath=following-sibling::dd')).to_have_text(str(remaining))
            page.get_by_role('textbox',name='Lý do trả hàng').fill('QA partial return')
            with page.expect_response(lambda r:r.url.endswith('/orders/'+fixture_id+'/returns') and r.request.method=='POST') as returned:
                page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True).click()
            assert returned.value.ok
            assert returned.value.request.post_data_json=={'line_id':line_id,'quantity':1,'reason':'QA partial return'}
            ret=returned.value.json();return_ids.append(ret['id'])
            expect(page).to_have_url(base+'/#/aftersales/'+ret['id'])
            expect(page.get_by_role('heading',name='Yêu cầu trả hàng',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text('QA partial return',exact=True)).to_be_visible()
            expect(page.get_by_role('link',name='Về đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+fixture_id)
        assert len(set(return_ids))==2
        start_return()
        expect(page.get_by_role('heading',name='Chưa đủ điều kiện trả hàng',exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True)).to_have_count(0)
        blocked_return(fixture_id,2,'Không còn số lượng đủ điều kiện trả cho sản phẩm này.')
        assert len(case_writes)==3
        # Following the only available order action must be read-only and
        # retain the exact canonical historical order and prior return IDs.
        saved_order=page.request.get(base+'/api/v1/orders/'+fixture_id);assert saved_order.ok
        saved_returns=page.request.get(base+'/api/v1/returns');assert saved_returns.ok
        page.locator('.return-ineligible-actions').get_by_role('link',name='Về đơn hàng',exact=True).click()
        expect(page).to_have_url(base+'/#/orders/'+fixture_id)
        expect(page.get_by_role('heading',name=fixture['code'],level=1,exact=True)).to_be_visible()
        assert page.request.get(base+'/api/v1/orders/'+fixture_id).json()==saved_order.json()
        assert page.request.get(base+'/api/v1/returns').json()==saved_returns.json()
        assert len(case_writes)==3
        assert page.evaluate("!JSON.stringify(localStorage).includes('0900001234')")
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors,errors
        print(f'PASS {width}px live checkout, split-ready view, reschedule, receipt, missing-item gate, guest lookup, cancel, support and partial returns',flush=True)
        page.close()
    browser.close()
