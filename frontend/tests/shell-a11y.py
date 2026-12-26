"""Developer regression for shared SPA landmarks, route titles and focus (fixture mode only)."""
import os,re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

base=os.environ.get('GRIP_TEST_WEB','http://127.0.0.1:4173')
assert urlsplit(base).hostname in ('127.0.0.1','localhost')
paths=['/catalog','/products/moc','/search','/collections','/cart','/checkout','/orders','/aftersales','/account','/account/sign-in','/account/saved','/business','/admin/products','/admin/orders','/admin/content','/content','/guides','/missing-route']
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or None,args=['--no-sandbox'])
    for width in (390,1440):
        ctx=browser.new_context(viewport={'width':width,'height':900})
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base+'/#/catalog')
        for path in paths:
            page.evaluate('(path)=>{location.hash=path}',path)
            page.wait_for_function('(path)=>location.hash==="#"+path',arg=path)
            page.wait_for_timeout(150)
            expect(page.get_by_role('main')).to_have_count(1)
            expect(page.locator('main')).to_have_count(1)
            expect(page.locator('main#grip-main')).to_have_attribute('tabindex','-1')
            expect(page).to_have_title(re.compile(r'.+ · GRIP$'))
            page.wait_for_function("document.querySelector('#grip-main')?.textContent?.trim().length>5")
        # Real keyboard skip-link and actual catalog -> PDP navigation.
        page.goto(base+'/#/catalog');page.reload()
        page.keyboard.press('Tab')
        expect(page.get_by_role('link',name='Đến nội dung chính')).to_be_focused()
        page.keyboard.press('Enter')
        expect(page.get_by_role('main')).to_be_focused()
        previous=page.title()
        pdp=page.locator('a[href="#/products/moc"]').first
        expect(pdp).to_be_visible()
        pdp.click()
        expect(page.get_by_role('heading',name='Ghế băng Mộc',exact=True)).to_be_visible()
        expect(page.get_by_role('main')).to_be_focused()
        assert page.title()!=previous,(width,previous,page.title())
        assert not errors,errors
        print(f'PASS: {width}px: {len(paths)} paths, one semantic main, skip-link, product-route focus/title')
        ctx.close()
    browser.close()
