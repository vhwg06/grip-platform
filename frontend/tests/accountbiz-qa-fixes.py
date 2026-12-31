"""Regression for QA-BUS-01 / QA-MEM-01 on a disposable local live stack."""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

web=os.environ.get('GRIP_TEST_WEB','http://127.0.0.1:5197').rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (web,api))
assert urlsplit(os.environ['DATABASE_URL']).path.endswith('_test')
with sync_playwright() as pw:
    fixture=pw.request.new_context(base_url=api+'/')
    staff_api=pw.request.new_context(base_url=api+'/')
    def call(ctx,path,method='GET',data=None,want=200):
        res=ctx.fetch(path,method=method,**({'data':data} if data is not None else {}))
        assert res.status==want,(method,path,res.status,want)
        return res.json() if res.status!=204 else None
    user={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    call(fixture,'auth/login','POST',user)
    call(staff_api,'admin/session','POST',{'token':os.environ['ADMIN_TOKEN']},204)
    business=call(fixture,'membership/businesses','POST',{'name':'QA regression studio'},201)
    bid=business['id']
    browser=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        customer=browser.new_context(viewport={'width':width,'height':900})
        p=customer.new_page();p.set_default_timeout(12000)
        errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        def btn(name):return p.get_by_role('button',name=name,exact=True)
        p.goto(web+'/#/account/sign-in?returnTo=%2Faccount%2Fmembership')
        p.get_by_label('Email',exact=True).fill(user['email'])
        p.get_by_label('Mật khẩu',exact=True).fill(user['password'])
        btn('Đăng nhập').click()
        expect(p.get_by_role('heading',name='Doanh nghiệp của tôi')).to_be_visible()
        expect(p.get_by_role('heading',name='QA regression studio')).to_be_visible()
        email='qa-invitation-'+str(width)+'@example.test'
        msg=p.get_by_role('status').filter(has_text='Đã tạo lời mời trong ứng dụng.')
        p.get_by_label('Email người nhận').fill(email)
        with p.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/invitations')) as response:
            btn('Mời thành viên').click()
        assert response.value.status==201
        expect(msg).to_be_visible()
        p.get_by_label('Email người nhận').fill(email.upper())
        with p.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/invitations')) as response:
            btn('Mời thành viên').click()
        assert response.value.status==409
        expect(p.get_by_role('alert').filter(has_text='Email này đã có lời mời đang chờ.')).to_be_visible()
        expect(msg).to_have_count(0)
        expect(p.get_by_label('Email người nhận')).to_have_value(email.upper())
        actual=call(fixture,'membership/businesses/'+bid)
        assert sum(i['email'].lower()==email and i['status']=='pending' for i in actual['invitations'])==1
        print('PASS QA-MEM-01',width,'duplicate rejected, one pending, one clear error',flush=True)
        request=call(fixture,'business/requests','POST',{'business_id':bid,'request_type':'planning_help','summary':'QA consultation '+str(width),'requirements':'Synthetic workspace'},201)
        rid=request['id']
        call(staff_api,'admin/business/requests/'+rid+'/consultation','POST',{'channel':'async','notes':'Private fixture notes','outcome':'Sample consultation result'})
        p.goto(web+'/#/business/request/'+rid)
        expect(p.get_by_text('Đang tư vấn',exact=True)).to_be_visible()
        expect(p.get_by_text('Tin nhắn',exact=False).filter(has_text='·').first).to_be_visible()
        assert 'async' not in p.locator('body').inner_text().split()
        assert 'consulting' not in p.locator('body').inner_text().split()
        assert 'Private fixture notes' not in p.locator('body').inner_text()
        staff_ctx=browser.new_context(viewport={'width':width,'height':900})
        staff=staff_ctx.new_page();staff.set_default_timeout(12000)
        staff.on('pageerror',lambda e:errors.append(str(e)))
        staff.goto(web+'/#/admin/business/'+rid)
        staff.get_by_role('button',name='Dùng mã thiết lập quản trị').click()
        staff.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN'])
        staff.get_by_role('button',name='Đăng nhập',exact=True).click()
        staff.get_by_role('button',name='Xem yêu cầu và lịch sử',exact=True).click()
        expect(staff.get_by_text('Đang tư vấn',exact=True)).to_be_visible()
        expect(staff.get_by_text('Tin nhắn · Private fixture notes · Sample consultation result',exact=True)).to_be_visible()
        assert 'async' not in staff.locator('body').inner_text().split()
        assert 'consulting' not in staff.locator('body').inner_text().split()
        assert not errors,errors
        print('PASS QA-BUS statuses and consultation labels',width,'customer and staff, no raw codes',flush=True)
        customer.close();staff_ctx.close()
    browser.close(); fixture.dispose();staff_api.dispose()
