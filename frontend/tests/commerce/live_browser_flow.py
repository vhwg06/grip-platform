"""Local real-API browser test. Run under the ephemeral PG/Redis harness only."""
import os, re
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_URL']
assert base.startswith(('http://127.0.0.1:','http://localhost:'))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    for width in [1440,390]:
        page=browser.new_page(viewport={'width':width,'height':900})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base+'/#/cart')
        page.evaluate("""async()=>{const cfg=await import('/src/lib/api-config.ts');if(!cfg.isLive)throw Error('Live mode required');const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:'natural',name:'Ghế băng Mộc',price:3190000,variant:'Natural',quantity:2})}""")
        page.get_by_role('button',name='Tiếp tục',exact=True).click()
        page.get_by_label('Họ tên',exact=True).fill('QA Synthetic')
        page.get_by_label('Số điện thoại',exact=True).fill('0900001234')
        page.get_by_label('Khu vực nhận hàng').select_option('HCM')
        page.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
        page.get_by_label('Lịch khả dụng').select_option(index=1)
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA địa chỉ tổng hợp')
        page.get_by_role('button',name='Tiếp tục thanh toán').click()
        page.get_by_role('checkbox').check()
        page.get_by_role('button',name='Xem lại đơn hàng').click()
        page.get_by_role('button',name='Đặt hàng').click()
        expect(page.get_by_role('heading',name='Đặt hàng thành công')).to_be_visible(timeout=15000)
        page.get_by_role('link',name='Xem chi tiết đơn hàng').click()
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
        page.get_by_label('Bạn cần hỗ trợ điều gì?').select_option('missing')
        expect(page.get_by_text('Sản phẩm vẫn có nhóm đang giao nhận:',exact=False)).to_be_visible()
        assert not page.get_by_role('button',name='Gửi yêu cầu hỗ trợ').count()
        page.goto(base+'/#/orders/track')
        page.get_by_label('Mã đơn hàng').fill(code);page.get_by_label('Số điện thoại đặt hàng').fill('0900001234')
        page.get_by_role('button',name='Tra cứu').click()
        expect(page.get_by_role('heading',name=code)).to_be_visible()
        page.goto(base+'/#/orders/'+oid+'/cancel')
        page.get_by_role('button',name='Xác nhận hủy đơn').wait_for()
        # Real cancellation succeeds; emulate only the subsequent GET outage.
        detail_url='**/api/v1/orders/'+oid
        def unavailable(route):
            route.fulfill(status=503,content_type='application/json',body='{"error":"QA refresh unavailable"}')
        page.route(detail_url,unavailable)
        page.get_by_role('button',name='Xác nhận hủy đơn').click()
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
        page.goto(base+'/#/aftersales/new/'+fixture['id'])
        page.get_by_label('Bạn cần hỗ trợ điều gì?').select_option('damaged')
        page.get_by_label('Mô tả vấn đề').fill('QA damaged item')
        page.get_by_role('button',name='Gửi yêu cầu hỗ trợ').click()
        expect(page.get_by_role('heading',name='Chi tiết yêu cầu sau mua')).to_be_visible()
        expect(page.get_by_text('QA damaged item')).to_be_visible()
        for remaining in [2,1]:
            page.goto(base+'/#/aftersales/new/'+fixture['id'])
            expect(page.get_by_text(f'Còn có thể yêu cầu: {remaining}')).to_be_visible()
            page.get_by_label('Lý do trả sản phẩm').fill('QA partial return')
            page.get_by_role('button',name='Gửi yêu cầu trả hàng').click()
            expect(page.get_by_role('heading',name='Chi tiết yêu cầu sau mua')).to_be_visible()
        page.goto(base+'/#/aftersales/new/'+fixture['id'])
        expect(page.get_by_role('heading',name='Chưa đủ điều kiện trả hàng')).to_be_visible()
        assert not page.get_by_role('button',name='Gửi yêu cầu trả hàng').count()
        assert page.evaluate("!JSON.stringify(localStorage).includes('0900001234')")
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not errors,errors
        print(f'PASS {width}px live checkout, split-ready view, reschedule, receipt, missing-item gate, guest lookup, cancel, support and partial returns',flush=True)
        page.close()
    browser.close()
