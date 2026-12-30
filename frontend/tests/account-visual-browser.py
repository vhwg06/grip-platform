"""Local developer regression for Account visual interactions, synthetic fixtures only."""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    user=pw.request.new_context(base_url=api+'/')
    def post(path,body,status):
        r=user.post(path,data=body);assert r.status==status,(path,r.status);return r.json() if status!=204 else None
    post('auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']},200)
    orgs=[post('membership/businesses',{'name':name},201) for name in ('Studio một','Studio hai','Studio ngừng hoạt động')]
    post('membership/businesses/'+orgs[2]['id']+'/deactivate',{'accept':True},204)
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        p=br.new_page(viewport={'width':width,'height':900});p.set_default_timeout(10000);errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(web+'/#/account/sign-in?returnTo=%2Faccount%2Fmembership')
        expect(p.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
        login=p.get_by_role('button',name='Đăng nhập',exact=True)
        expect(login).to_have_css('background-color','rgb(36, 33, 29)')
        p.get_by_label('Email').fill(os.environ['GRIP_TEST_EMAIL']);p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);login.click()
        expect(p.get_by_role('heading',name='Chọn doanh nghiệp',exact=True)).to_be_visible()
        chooser=p.locator('.membership-context-chooser')
        assert chooser.bounding_box()['width']<=min(width,720)+1
        expect(chooser.get_by_role('radio').nth(2)).to_be_disabled()
        go=chooser.get_by_role('button',name='Tiếp tục');expect(go).to_be_disabled()
        chooser.get_by_text('Studio hai',exact=True).click();expect(go).to_be_enabled()
        assert p.locator('.membership-context-chooser .chosen strong').inner_text()=='Studio hai'
        go.click();expect(p.get_by_role('heading',name='Studio hai',exact=True)).to_be_visible()
        expect(p.locator('.pill').get_by_text('Chủ sở hữu',exact=True)).to_be_visible()
        if width==390:
            expect(p.locator('#account-navigation')).not_to_be_visible()
            p.get_by_role('button',name='Các mục tài khoản',exact=False).click()
            expect(p.locator('#account-navigation')).to_be_visible()
            p.get_by_role('button',name='Các mục tài khoản',exact=False).click()
        p.get_by_role('button',name='Chọn doanh nghiệp',exact=True).click()
        expect(p.locator('.membership-context-chooser .chosen strong')).to_have_text('Studio hai')
        p.locator('.membership-context-chooser').get_by_text('Studio một',exact=True).click();go.click()
        expect(p.get_by_role('heading',name='Studio một',exact=True)).to_be_visible()
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors;p.close()
        print(f'PASS Account {width}: real auth contextual return, dark CTA, compact chooser, disabled inactive, explicit switch + current choice, preserved owner control and responsive navigation',flush=True)
    br.close();user.dispose()
