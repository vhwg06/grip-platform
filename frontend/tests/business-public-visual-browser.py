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
    guide=post(staff,'admin/content',{'slug':'business-visual-local-guide','kind':'guide','title':'Synthetic Guide Visual','summary':'Local guide context only','tags':[],'blocks':[{'kind':'paragraph','value':'Synthetic guidance'},{'kind':'business','value':'Tư vấn theo hướng dẫn'}]})
    post(staff,'admin/content/'+guide['id']+'/publish',{'revision':guide['revision']})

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
        if width==390:assert form['height']<800,(form,p.locator('.business-form').evaluate("e=>Array.from(e.querySelectorAll('.field,.intake-textarea,input,textarea')).map(x=>[x.className,x.getBoundingClientRect().height,getComputedStyle(x).height])"))
        fits()
        p.goto(web+'/#/content/business-visual-local-guide')
        p.get_by_role('link',name='Tư vấn theo hướng dẫn →',exact=True).click()
        expect(h('Nhận tư vấn theo nhu cầu')).to_be_visible()
        expect(p.locator('.business-entry').get_by_text('Synthetic Guide Visual',exact=True)).to_be_visible()
        expect(p.get_by_role('link',name='Quay lại hướng dẫn')).to_have_attribute('href','#/content/business-visual-local-guide')
        entry=p.locator('.business-entry').bounding_box()
        if width==390:assert entry['height']<590
        start=p.get_by_role('link',name='Bắt đầu yêu cầu',exact=True)
        expect(start).to_be_visible()
        expect(p.get_by_role('link',name='Chọn Lên phương án')).to_have_count(0)
        start.click()
        expect(h('Bắt đầu yêu cầu')).to_be_visible()
        expect(p.get_by_role('link',name='Chọn Lên phương án')).to_be_visible()
        p.get_by_role('link',name='Chọn Lên phương án').click()
        expect(h('Lên phương án')).to_be_visible()
        expect(p.locator('.business-context').get_by_text('Synthetic Guide Visual',exact=True)).to_be_visible()
        assert 'source=guide' in p.url and 'slug=business-visual-local-guide' in p.url
        p.goto(web+'/#/business/new?source=product&slug=moc&product=moc&variant=natural&qty=2')
        expect(p.locator('.business-entry').get_by_text('Ghế băng Mộc',exact=True)).to_be_visible()
        expect(p.get_by_role('link',name='Quay lại sản phẩm')).to_have_attribute('href','#/products/moc')
        p.get_by_role('link',name='Bắt đầu yêu cầu',exact=True).click()
        expect(h('Bắt đầu yêu cầu')).to_be_visible()
        expect(p.get_by_role('link',name='Chọn Hỗ trợ đặt hàng')).to_be_visible()
        p.goto(web+'/#/business/new?type=order&source=product&slug=moc&product=moc&variant=natural&qty=2')
        expect(h('Nhận tư vấn cho sản phẩm')).to_be_visible()
        expect(p.get_by_role('link',name='Quay lại sản phẩm')).to_have_attribute('href','#/products/moc')
        expect(p.locator('.business-entry').get_by_text('Ghế băng Mộc',exact=True)).to_be_visible()
        expect(h('Chưa tạo yêu cầu')).to_be_visible()
        expect(p.get_by_label('Nhu cầu chính')).to_have_count(0)
        before=user.get('business/requests?business_id='+org['id']).json()
        p.get_by_role('link',name='Bắt đầu yêu cầu',exact=True).click()
        expect(h('Hỗ trợ đặt hàng')).to_be_visible()
        expect(p.get_by_label('Số lượng / quy mô')).to_have_value('2')
        assert user.get('business/requests?business_id='+org['id']).json()==before
        p.get_by_label('Nhu cầu chính').fill('Visual request '+str(width));p.get_by_label('Yêu cầu chi tiết').fill('Synthetic seat need')
        button('Gửi yêu cầu').click();expect(h('Đã tiếp nhận yêu cầu')).to_be_visible()
        card=p.locator('.business-sent').bounding_box();assert abs(card['x']+card['width']/2-width/2)<2
        expect(p.locator('.request-reference code')).to_have_text(p.url.rsplit('/',1)[-1])
        p.get_by_role('link',name='Xem chi tiết',exact=True).click();expect(h('Nội dung yêu cầu')).to_be_visible()
        rid=p.url.rsplit('/',1)[-1];d=request_detail(rid);assert d['request']['request_type']=='order_assistance' and d['request']['business_id']==org['id'] and d['handoff'] is None
        timeline=p.locator('.business-progress ol')
        expect(timeline.locator('li')).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_contain_text('Đã tiếp nhận')
        q=issue(rid);p.reload();expect(h('Tiến trình yêu cầu')).to_be_visible()
        expect(timeline.get_by_text('Đã phát hành báo giá',exact=True)).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_have_text('Đã phát hành báo giá')
        expect(p.get_by_text('Synthetic proposal',exact=True)).to_be_visible()
        original=request_detail(rid)
        orders_response=user.get('orders');assert orders_response.status==200
        orders_before=orders_response.json();assert orders_before==[]
        assert original['request']['status']=='quotation_issued' and original['handoff'] is None
        assert len(original['proposals'])==len(original['quotations'])==1 and original['revisions']==[]
        v1=original['proposals'][0];q1=original['quotations'][0]
        assert v1['version']==1 and v1['status']=='shared' and v1['summary']=='Synthetic proposal'
        assert v1['lines'][0]['quantity']==2 and q1['id']==q['id'] and q1['status']=='issued'
        revision_path='/api/v1/business/requests/'+rid+'/revisions'
        decision_writes=[]
        def observe_decision(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                decision_writes.append((request.method,path))
        p.on('request',observe_decision)
        button('Yêu cầu điều chỉnh').click()
        expect(h('Yêu cầu điều chỉnh')).to_be_visible();expect(p.get_by_label('Nội dung cần điều chỉnh')).to_be_focused()
        expect(p.locator('.business-quote .business-revision')).to_be_visible()
        expect(button('Chấp nhận báo giá')).to_have_count(0)
        if width==390:
            edit=p.locator('.business-revision').bounding_box();progress=p.locator('.business-progress').bounding_box()
            assert edit['y']+edit['height']<progress['y']
            assert p.evaluate('document.documentElement.scrollHeight')<1800,p.evaluate("()=>({height:document.documentElement.scrollHeight,panels:Array.from(document.querySelectorAll('.public-business .panel')).map(e=>[e.className,e.getBoundingClientRect().height])})")

        # Native keyboard submits with missing/too-short text must not
        # create a request decision. Cancel closes the editor, not the request.
        revision_form=p.locator('.business-quote .business-revision')
        note=revision_form.get_by_label('Nội dung cần điều chỉnh')
        submit=revision_form.get_by_role('button',name='Gửi yêu cầu điều chỉnh',exact=True)
        expect(note).to_have_value('')
        expect(note).to_have_attribute('required','')
        expect(note).to_have_attribute('minlength','2')
        submit.focus();p.keyboard.press('Enter')
        assert note.evaluate('(e)=>e.validity.valueMissing && !e.validity.valid')
        expect(note).to_be_focused()
        assert not decision_writes and request_detail(rid)==original
        p.keyboard.type('x');expect(note).to_have_value('x')
        submit.focus();p.keyboard.press('Enter')
        assert note.evaluate('(e)=>e.validity.tooShort && !e.validity.valid')
        expect(note).to_be_focused()
        assert not decision_writes and request_detail(rid)==original
        revision_form.get_by_role('button',name='Hủy',exact=True).focus()
        p.keyboard.press('Enter')
        expect(revision_form).to_have_count(0)
        expect(button('Chấp nhận báo giá')).to_be_visible()
        assert not decision_writes and request_detail(rid)==original
        button('Yêu cầu điều chỉnh').click()
        expect(note).to_be_focused()
        assert not decision_writes and request_detail(rid)==original

        prior=p.locator('.quote-reference')
        expect(prior).not_to_have_attribute('open','')
        prior.get_by_text('Chi tiết báo giá hiện tại',exact=True).click()
        expect(prior.get_by_text('Tổng báo giá',exact=True)).to_be_visible()
        prior.get_by_text('Chi tiết báo giá hiện tại',exact=True).click()
        p.get_by_label('Nội dung cần điều chỉnh').fill('Need next revision')
        with p.expect_response(lambda response:urlsplit(response.url).path==revision_path and response.request.method=='POST') as revision_response:
            button('Gửi yêu cầu điều chỉnh').click()
        actual_revision=revision_response.value
        assert actual_revision.status==200 and actual_revision.request.post_data_json=={'note':'Need next revision'}
        expect(h('Yêu cầu điều chỉnh đã gửi')).to_be_visible()
        expect(timeline.get_by_text('Đã phát hành báo giá',exact=True)).to_have_count(1)
        expect(timeline.locator('li[aria-current=step]')).to_have_text('Đã yêu cầu điều chỉnh')
        expect(prior.get_by_text('Xem báo giá trước đó',exact=True)).to_be_visible()
        prior.get_by_text('Xem báo giá trước đó',exact=True).click()
        expect(prior.get_by_text('Tổng báo giá',exact=True)).to_be_visible()
        d=request_detail(rid)
        assert d['request']['status']=='revision_requested' and d['quotations'][-1]['id']==q['id'] and d['quotations'][-1]['status']=='superseded' and d['handoff'] is None
        assert decision_writes==[('POST',revision_path)] and actual_revision.json()==d
        assert d['proposals']==original['proposals']
        assert d['quotations']==[{**q1,'status':'superseded'}]
        assert len(d['revisions'])==1 and d['revisions'][0]['proposal_id']==v1['id']
        assert d['revisions'][0]['request_id']==rid and d['revisions'][0]['note']=='Need next revision'
        assert user.get('orders').json()==orders_before

        # Real staff creates v2 privately and explicitly shares it. The
        # customer may then see both historical v1 and new v2, never a
        # destructive replacement of the previously shared snapshot.
        staff_path='admin/business/requests/'+rid+'/proposal'
        v2_summary='Synthetic revised proposal'
        draft=post(staff,staff_path,{'summary':v2_summary,'items':[{'product_id':'moc','variant_id':'natural','quantity':3}],'notes':'internal revised fixture','draft':True})
        assert len(draft['proposals'])==2
        v2_draft=draft['proposals'][-1]
        assert v2_draft['id']!=v1['id'] and v2_draft['version']==2 and v2_draft['status']=='draft'
        assert v2_draft['summary']==v2_summary and v2_draft['lines'][0]['quantity']==3
        assert request_detail(rid)==d
        post(staff,staff_path+'/'+v2_draft['id']+'/share',{})
        shared=request_detail(rid)
        assert shared['request']['status']=='proposal_shared' and shared['handoff'] is None
        assert len(shared['proposals'])==2 and shared['proposals'][0]=={**v1,'status':'superseded'}
        v2=shared['proposals'][1]
        assert v2['id']==v2_draft['id'] and v2['version']==2 and v2['status']=='shared'
        assert v2['summary']==v2_summary and len(v2['lines'])==1 and v2['lines'][0]['quantity']==3
        assert v2['lines'][0]['product_id']==v1['lines'][0]['product_id']=='moc'
        assert v2['lines'][0]['variant_id']==v1['lines'][0]['variant_id']=='natural'
        assert shared['quotations']==d['quotations'] and shared['revisions']==d['revisions']
        assert shared['consultations']==original['consultations']
        p.reload()
        history=p.locator('.history-block').filter(has=p.get_by_role('heading',name='Phương án đã chia sẻ',exact=True))
        versions=history.locator('article')
        expect(versions).to_have_count(2)
        old_version=versions.filter(has=p.get_by_role('heading',name='Phiên bản 1',exact=True))
        new_version=versions.filter(has=p.get_by_role('heading',name='Phiên bản 2',exact=True))
        expect(old_version.get_by_text(v1['summary'],exact=True)).to_be_visible()
        expect(old_version.locator('.pill')).to_have_text('Đã thay thế')
        expect(new_version.get_by_text(v2_summary,exact=True)).to_be_visible()
        expect(new_version.locator('.pill')).to_have_text('Đã chia sẻ')
        assert request_detail(rid)==shared and user.get('orders').json()==orders_before
        assert decision_writes==[('POST',revision_path)] and not errors
        p.remove_listener('request',observe_decision)
        print(f'PASS BUS-I03 {width}: native missing/short/cancel no write, exact revision POST and old snapshot, private v2 then explicit share, real history v1/v2 retained, no Order/handoff',flush=True)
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
        assert user.get('orders').json()==orders_before
        fits();assert not errors,errors;p.close()
        print(f'PASS B2B {width}: compact intake and actual verified guide/product prestart, typed product prestart/form, centered exact-ID submitted, inline quote revision/focus, decline and unique timeline; no handoff/order',flush=True)
    br.close();staff.dispose();user.dispose()
