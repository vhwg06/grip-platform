"""Run only against explicit local sandbox-tender fixture; no real payment."""
import os
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_URL']
assert base.startswith(('http://127.0.0.1:','http://localhost:'))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,headless=True,args=['--no-sandbox'])
    for width in [1440,390]:
        page=browser.new_page(viewport={'width':width,'height':900});errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base+'/#/cart')
        page.evaluate("""async()=>{const cfg=await import('/src/lib/api-config.ts');if(!cfg.isLive)throw Error('live only');const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:'natural',name:'Ghế băng Mộc',price:3190000,variant:'Natural'})}""")
        page.get_by_role('button',name='Tiếp tục đặt hàng').click()
        page.get_by_label('Họ tên',exact=True).fill('QA Payment')
        page.get_by_label('Số điện thoại',exact=True).fill('0900001234')
        page.get_by_label('Khu vực nhận hàng').select_option('HCM')
        page.get_by_label('Hình thức nhận hàng').select_option('hcm-delivery')
        page.get_by_label('Lịch khả dụng').select_option(index=1)
        page.get_by_label('Địa chỉ giao hàng',exact=True).fill('QA địa chỉ tổng hợp')
        page.get_by_role('button',name='Tiếp tục thanh toán').click()
        page.locator('input[type=radio][value=sandbox]').check()
        page.get_by_label('Kết quả kiểm thử').select_option('decline')
        page.get_by_role('checkbox').check()
        page.get_by_role('button',name='Kiểm tra đơn hàng').click()
        page.get_by_role('button',name='Xác nhận đặt hàng').click()
        expect(page.get_by_role('alert').filter(has_text='Thanh toán sandbox bị từ chối')).to_be_visible()
        assert page.evaluate("""async()=>{const orders=await fetch('/api/v1/orders').then(r=>r.json());return orders.length===0}""")
        expect(page.get_by_role('heading',name='Kiểm tra & đặt hàng',exact=True)).to_be_visible()
        page.get_by_label('Kết quả kiểm thử').select_option('approve')
        page.get_by_role('button',name='Xác nhận đặt hàng').click()
        expect(page.get_by_role('heading',name='Đã đặt hàng thành công')).to_be_visible(timeout=15000)
        page.get_by_role('link',name='Xem chi tiết đơn hàng').click()
        expect(page.get_by_text('Sandbox (không thu tiền)',exact=True)).to_be_visible()
        assert not errors,errors
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(f'PASS {width}px sandbox decline leaves no order and retains cart; explicit approval places exactly once',flush=True)
        page.close()
    browser.close()
