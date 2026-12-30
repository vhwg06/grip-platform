"""Actual conditional PDP producer → authentication → verified prestart → typed form, local synthetic only."""
import os, shutil
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import seed
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    staff=pw.request.new_context(base_url=web)
    assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    pid,slug,name,variant,sku,_=seed(staff)
    user=pw.request.new_context(base_url=api+'/')
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert user.post('auth/login',data=auth).ok
    org=user.post('membership/businesses',data={'name':'Synthetic Context Studio'}).json()
    before=user.get('business/requests?business_id='+org['id']).json()
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        for product_slug,product_id,product_name,expect_variant,expect_pack in [('moc','moc','Ghế băng Mộc',None,False),(slug,pid,name,variant,True)]:
            p=br.new_page(viewport={'width':width,'height':900});p.set_default_timeout(12000);errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto(web+'/#/products/'+product_slug)
            expect(p.get_by_role('heading',name=product_name,exact=True)).to_be_visible()
            # Existing conditional eligibility is preserved: no CTA at one unit.
            link=p.get_by_role('link',name='Cần mua số lượng?',exact=True)
            expect(link).to_have_count(0)
            plus=p.get_by_role('button',name='Tăng số lượng',exact=True)
            expect(plus).to_be_enabled();plus.click()
            expect(link).to_be_visible()
            target=link.get_attribute('href')
            query=parse_qs(urlsplit(target[1:]).query)
            assert query['source']==['product'] and query['type']==['order'] and query['product']==[product_id] and query['slug']==[product_slug] and query['qty']==['2']
            if expect_variant:assert query['variant']==[expect_variant]
            link.click()
            expect(p.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
            p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
            p.get_by_role('button',name='Đăng nhập',exact=True).click()
            expect(p.get_by_role('heading',name='Nhận tư vấn cho sản phẩm',exact=True)).to_be_visible()
            assert urlsplit(p.url).fragment==target[1:]
            entry=p.locator('.business-entry')
            expect(entry.get_by_text(product_name,exact=True)).to_be_visible()
            expect(entry.get_by_role('heading',name='Chưa tạo yêu cầu',exact=True)).to_be_visible()
            expect(p.get_by_label('Nhu cầu chính')).to_have_count(0)
            expect(p.get_by_role('link',name='Quay lại sản phẩm')).to_have_attribute('href','#/products/'+product_slug)
            if expect_pack:
                expect(entry).to_contain_text('2 bộ × Bộ 4 QA')
                expect(entry).to_contain_text(sku)
            start=entry.get_by_role('link',name='Bắt đầu yêu cầu',exact=True);start.click()
            expect(p.get_by_role('heading',name='Hỗ trợ đặt hàng',exact=True)).to_be_visible()
            expect(p.get_by_label('Số lượng / quy mô')).to_have_value('2')
            expect(p.get_by_label('Sản phẩm quan tâm')).to_have_value(product_id+' · '+query['variant'][0])
            after=parse_qs(urlsplit(urlsplit(p.url).fragment).query)
            assert {k:v for k,v in after.items() if k!='step'}==query and after['step']==['intake']
            expect(p.get_by_role('link',name='Quay lại nguồn')).to_have_attribute('href',target)
            p.get_by_role('link',name='Quay lại nguồn').click()
            expect(entry).to_be_visible();entry.get_by_role('link',name='Bắt đầu yêu cầu',exact=True).click()
            expect(p.get_by_label('Số lượng / quy mô')).to_have_value('2')
            assert user.get('business/requests?business_id='+org['id']).json()==before
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
            p.close();print(f'PASS product origin {width} '+('typed Pack' if expect_pack else 'Mộc')+': actual conditional PDP CTA, exact auth return, verified source/variant/qty, explicit start and back, no request created',flush=True)
    br.close();staff.dispose();user.dispose()
