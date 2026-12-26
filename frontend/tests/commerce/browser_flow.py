"""Optional browser integration smoke; run against the local Vite dev server in mock mode.
GRIP_URL=http://127.0.0.1:5173 CHROMIUM=/usr/bin/chromium python tests/commerce/browser_flow.py
Install Playwright for Python separately. No remote order, charge or real contact details.
"""
import os
from playwright.sync_api import sync_playwright, expect
base=os.getenv('GRIP_URL','http://127.0.0.1:5173')
if not base.startswith(('http://localhost:', 'http://127.0.0.1:')):
    raise ValueError('Local dev-server URL required')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    for width in (1440,390):
        page=browser.new_page(viewport={'width':width,'height':900})
        javascript_errors=[]
        page.on('pageerror',lambda exc:javascript_errors.append(str(exc)))
        page.goto(base+'/#/cart')
        expect(page.get_by_role('heading',name='Giỏ hàng đang trống')).to_be_visible()
        page.evaluate("""async()=>{const cfg=await import('/src/lib/api-config.ts');if(cfg.isLive)throw Error('Mock mode required');const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:'natural',name:'Ghế băng Mộc',price:3190000,variant:'Sage · chân gỗ'});}""")
        expect(page.get_by_role('button',name='Tiếp tục đặt hàng')).to_be_visible()
        page.get_by_text('Mã khuyến mãi',exact=True).first.click()
        page.get_by_placeholder('Nhập mã khuyến mãi').fill('GRIP10');page.get_by_role('button',name='Áp dụng').click()
        expect(page.get_by_role('status').filter(has_text='Đã áp dụng GRIP10')).to_be_visible()
        if os.getenv('SCREENSHOT_DIR'):
            os.makedirs(os.environ['SCREENSHOT_DIR'],exist_ok=True)
            page.screenshot(path=os.path.join(os.environ['SCREENSHOT_DIR'],f'cart-{width}.png'),full_page=True)
        page.get_by_role('button',name='Tiếp tục đặt hàng').click()
        page.get_by_label('Họ tên',exact=True).fill('Khách Mẫu')
        page.get_by_label('Số điện thoại',exact=True).fill('0900000000')
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('Địa chỉ kiểm thử')
        page.get_by_role('button',name='Tiếp tục thanh toán').click()
        page.get_by_role('checkbox').check()
        page.get_by_role('button',name='Kiểm tra đơn hàng').click()
        page.get_by_role('button',name='Xác nhận đặt hàng').click()
        expect(page.get_by_role('heading',name='Đã đặt hàng thành công')).to_be_visible()
        page.get_by_role('link',name='Xem chi tiết đơn hàng').click()
        page.get_by_role('link',name='Hủy đơn hàng',exact=True).click()
        page.get_by_role('button',name='Xác nhận hủy đơn').click()
        expect(page.get_by_text('Đã hủy',exact=True)).to_be_visible()
        assert page.evaluate("JSON.stringify(localStorage).includes('0900000000')") is False
        # Simulate a separately delivered demo purchase to exercise line-specific returns.
        ref=page.evaluate("""async()=>{const {addDeliveredExample}=await import('/src/features/commerce/cart.ts');return addDeliveredExample();}""")
        page.goto(base+'/#/aftersales/new/'+ref)
        page.get_by_label('Lý do trả sản phẩm').fill('Không phù hợp với chỗ đặt')
        page.get_by_role('button',name='Gửi yêu cầu trả hàng').click()
        expect(page.get_by_role('heading',name='Chi tiết yêu cầu sau mua')).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not javascript_errors,javascript_errors
        print(f'{width}px PASS: cart > promo > buyer > COD > confirmation > cancellation; delivered order > return')
        page.close()
    browser.close()
