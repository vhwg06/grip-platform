"""Developer representative Business Solutions UI/behavior regression; local synthetic only."""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    staff=pw.request.new_context(base_url=api+'/')
    user=pw.request.new_context(base_url=api+'/')
    def post(c,path,body,status=200):
        r=c.post(path,data=body);assert r.status==status,(path,r.status,status);return None if status==204 else r.json()
    post(staff,'admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
    post(user,'auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
    org=post(user,'membership/businesses',{'name':'Synthetic Visual Studio'},201)
    def request_detail(rid):
        r=user.get('business/requests/'+rid); assert r.ok; return r.json()
    def issue(rid):
        path='admin/business/requests/'+rid
        post(staff,path+'/consultation',{'channel':'async','notes':'operator only','outcome':'Synthetic plan shared'})
        d=post(staff,path+'/proposal',{'summary':'Synthetic proposal','items':[{'product_id':'moc','variant_id':'natural','quantity':2}],'notes':'internal fixture'})
        d=post(staff,path+'/quotation',{'proposal_id':d['proposals'][-1]['id']})
        return d['quotations'][-1]
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        p=br.new_page(viewport={'width':width,'height':900});p.set_default_timeout(12000);errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        def h(name):return p.get_by_role('heading',name=name,exact=True)
        def button(name):return p.get_by_role('button',name=name,exact=True)
        def fits():assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.goto(web+'/#/account/sign-in?returnTo=%2Fbusiness%2Fnew')
        p.get_by_label('Email').fill(os.environ['GRIP_TEST_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);button('Đăng nhập').click()
        expect(h('Bắt đầu yêu cầu')).to_be_visible();expect(h('Một quy trình chung')).to_be_visible()
        p.get_by_role('link',name='Chọn Lên phương án').click()
        expect(h('Lên phương án')).to_be_visible();expect(h('Thông tin ban đầu')).to_be_visible()
        form=p.locator('.business-form').bounding_box();context=p.locator('.business-info').bounding_box()
        assert (context['x']>form['x']+form['width'] if width==1440 else context['y']>form['y']+form['height'])
        fits()
        p.goto(web+'/#/business/new?type=order&source=product&slug=moc&product=moc&variant=natural&qty=2')
        expect(h('Nhận tư vấn cho sản phẩm')).to_be_visible()
        expect(p.get_by_role('link',name='Quay lại sản phẩm')).to_have_attribute('href','#/products/moc')
        expect(p.locator('.business-context').get_by_text('Ghế băng Mộc',exact=True)).to_be_visible()
        expect(p.get_by_label('Số lượng / quy mô')).to_have_value('2')
        p.get_by_label('Nhu cầu chính').fill('Visual request '+str(width));p.get_by_label('Yêu cầu chi tiết').fill('Synthetic seat need')
        button('Gửi yêu cầu').click();expect(h('Đã tiếp nhận yêu cầu')).to_be_visible()
        card=p.locator('.business-sent').bounding_box();assert abs(card['x']+card['width']/2-width/2)<2
        p.get_by_role('link',name='Xem chi tiết',exact=True).click();expect(h('Nội dung yêu cầu')).to_be_visible()
        rid=p.url.rsplit('/',1)[-1];d=request_detail(rid);assert d['request']['request_type']=='order_assistance' and d['request']['business_id']==org['id'] and d['handoff'] is None
        timeline=p.locator('.business-progress ol')
        expect(timeline.locator('li')).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_contain_text('Đã tiếp nhận')
        q=issue(rid);p.reload();expect(h('Tiến trình yêu cầu')).to_be_visible()
        expect(timeline.get_by_text('Đã phát hành báo giá',exact=True)).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_have_text('Đã phát hành báo giá')
        expect(p.get_by_text('Synthetic proposal',exact=True)).to_be_visible()
        button('Yêu cầu điều chỉnh').click()
        expect(h('Yêu cầu điều chỉnh')).to_be_visible();expect(p.get_by_label('Nội dung cần điều chỉnh')).to_be_focused()
        p.get_by_label('Nội dung cần điều chỉnh').fill('Need next revision')
        button('Gửi yêu cầu điều chỉnh').click()
        expect(h('Yêu cầu điều chỉnh đã gửi')).to_be_visible()
        expect(timeline.get_by_text('Đã phát hành báo giá',exact=True)).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_have_text('Đã yêu cầu điều chỉnh')
        d=request_detail(rid)
        assert d['request']['status']=='revision_requested' and d['quotations'][-1]['id']==q['id'] and d['quotations'][-1]['status']=='superseded' and d['handoff'] is None
        # New independent request verifies actual declined state, no fake capability.
        r=post(user,'business/requests',{'business_id':org['id'],'request_type':'planning_help','summary':'Decline visual '+str(width),'requirements':'Sample'},201)
        quote=issue(r['id']);p.goto(web+'/#/business/request/'+r['id'])
        button('Từ chối báo giá').click();button('Xác nhận').click()
        expect(h('Báo giá đã từ chối')).to_be_visible()
        expect(timeline.get_by_text('Đã phát hành báo giá',exact=True)).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_have_text('Đã từ chối')
        expect(p.get_by_role('link',name='Xem tất cả yêu cầu')).to_be_visible()
        expect(button('Tiếp tục mua từ báo giá')).to_have_count(0)
        expect(button('Yêu cầu điều chỉnh')).to_have_count(0)
        d=request_detail(r['id']);assert d['request']['status']=='declined' and d['quotations'][-1]['id']==quote['id'] and d['handoff'] is None
        fits();assert not errors,errors;p.close()
        print(f'PASS B2B {width}: default + planning layout, real product origin, contextual form, centered submitted, revision form/focus, decline and timeline backed by API; no handoff or order',flush=True)
    br.close();staff.dispose();user.dispose()
