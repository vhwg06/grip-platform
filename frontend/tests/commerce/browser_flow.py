"""Optional browser integration smoke; run against the local Vite dev server in mock mode.
GRIP_URL=http://127.0.0.1:5173 CHROMIUM=/usr/bin/chromium python tests/commerce/browser_flow.py
Install Playwright for Python separately. No remote order, charge or real contact details.
"""
import os, re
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
        expect(page.get_by_role('button',name='Tiếp tục',exact=True)).to_be_visible()
        coupon=page.locator('details.coupon')
        coupon.locator('summary').filter(has_text='Thêm mã').click()
        coupon.get_by_role('textbox',name='Mã khuyến mãi',exact=True).fill('GRIP10')
        coupon.get_by_role('button',name='Áp dụng',exact=True).click()
        applied=page.locator('.coupon-resolved').get_by_role('status')
        expect(applied).to_be_visible()
        # The visually hidden mobile prefix is a separate text node. Assert the
        # applied state, exact code and actual 10% discount, not whitespace at that boundary.
        code_label='GRIP10 đã áp dụng' if width==1440 else r'Mã đã áp dụng:\s*GRIP10'
        expect(applied).to_have_text(re.compile(r'^'+code_label+r' · Giảm 319\.000\s*₫$'))
        if os.getenv('SCREENSHOT_DIR'):
            os.makedirs(os.environ['SCREENSHOT_DIR'],exist_ok=True)
            page.screenshot(path=os.path.join(os.environ['SCREENSHOT_DIR'],f'cart-{width}.png'),full_page=True)
        page.get_by_role('button',name='Tiếp tục',exact=True).click()
        page.get_by_label('Họ tên',exact=True).fill('Khách Mẫu')
        page.get_by_label('Số điện thoại',exact=True).fill('0900000000')
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('Địa chỉ kiểm thử')
        page.get_by_role('button',name='Tiếp tục thanh toán').click()
        page.get_by_role('checkbox').check()
        page.get_by_role('button',name='Xem lại đơn hàng').click()
        page.get_by_role('button',name='Đặt hàng').click()
        expect(page.get_by_role('heading',name='Đã đặt hàng thành công')).to_be_visible()
        page.get_by_role('link',name='Xem chi tiết đơn hàng').click()
        page.get_by_role('link',name='Hủy đơn hàng',exact=True).click()
        page.get_by_role('button',name='Xác nhận hủy đơn').click()
        expect(page.get_by_text('Đã hủy',exact=True)).to_be_visible()
        assert page.evaluate("JSON.stringify(localStorage).includes('0900000000')") is False
        # Simulate a separately delivered demo purchase to exercise line-specific returns.
        ref=page.evaluate("""async()=>{const {addDeliveredExample}=await import('/src/features/commerce/cart.ts');return addDeliveredExample();}""")
        page.goto(base+'/#/aftersales/new/'+ref)
        start_return=page.get_by_role('link',name='Bắt đầu trả hàng',exact=True)
        expect(start_return).to_have_attribute('href','#/aftersales/new/'+ref+'/return')
        start_return.click()
        expect(page.get_by_role('heading',name='Trả hàng',level=1,exact=True)).to_be_visible()
        expect(page.get_by_role('spinbutton',name='Số lượng trả',exact=True)).to_have_value('1')
        reason='Không phù hợp với chỗ đặt'
        page.get_by_role('textbox',name='Lý do trả hàng').fill(reason)
        page.get_by_role('button',name='Gửi yêu cầu trả hàng',exact=True).click()
        expect(page.get_by_role('heading',name='Yêu cầu trả hàng',level=1,exact=True)).to_be_visible()
        expect(page.get_by_text(reason,exact=True)).to_be_visible()
        expect(page.get_by_text('Ghế băng Mộc',exact=False).filter(has_text='Số lượng: 1')).to_be_visible()
        expect(page.get_by_role('link',name='Về đơn hàng',exact=True)).to_have_attribute('href','#/orders/'+ref)
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        assert not javascript_errors,javascript_errors
        print(f'{width}px PASS: cart > promo > buyer > COD > confirmation > cancellation; delivered order > return')
        page.close()
    browser.close()
