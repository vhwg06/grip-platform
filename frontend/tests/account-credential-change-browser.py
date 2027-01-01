"""ACC-SEC-001/002: real customer password and session rotation, disposable loopback only.

Each viewport provisions its own synthetic account. Passwords/cookies are never
logged, persisted, screenshot while populated, or passed on the command line.
"""
import os
import secrets
import shutil
import subprocess
import traceback
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).scheme=='http' and urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
assert all(urlsplit(u).username is None and urlsplit(u).password is None for u in (web,api))
ep='/api/v1/me/password'
route=web+'/#/account/security'
screens=os.environ.get('GRIP_SCREENSHOTS')
stage='init';width=0
def password_input(page,label):
    return page.get_by_label(label,exact=True)
def profile(context,expected):
    response=context.get(web+'/api/v1/me')
    assert response.ok,response.status
    body=response.json()
    assert set(body)=={'id','email','display_name'} and body==expected,'Unexpected customer profile or credential field'
def read_cookie(context):
    value=[c for c in context.cookies(web+'/api/v1/me') if c['name']=='grip_sid']
    assert len(value)==1 and value[0]['httpOnly'],'Missing protected customer cookie'
    return value[0]['value']
def login(context,email,password):
    return context.post(web+'/api/v1/auth/login',data={'email':email,'password':password})
def no_disclosure(page,values):
    # Inspect only booleans; never output plaintext, form contents or storage.
    assert not page.evaluate("""secrets=>{
      const other=[document.body.innerText,document.documentElement.innerHTML,
        JSON.stringify(localStorage),JSON.stringify(sessionStorage),
        ...Array.from(document.querySelectorAll('input:not([type=password]),textarea')).map(e=>e.value)];
      return other.some(s=>secrets.some(v=>v&&s.includes(v)));
    }""",values),'Credential revealed outside password fields'
def clear_fields(page):
    page.wait_for_function("""()=>{const fields=Array.from(document.querySelectorAll('input[type=password]'));
      return fields.length===2&&fields.every(e=>e.value==='');}""")
def exact_request(response,old,new):
    assert response.request.post_data_json=={'current_password':old,'new_password':new},'Unexpected credential request shape'
def safe_capture(page,name,values):
    if not screens:return
    no_disclosure(page,values)
    assert page.evaluate("()=>Array.from(document.querySelectorAll('input[type=password]')).every(e=>e.value==='')"),'Unsafe screenshot state'
    page.screenshot(path=str(Path(screens)/name),full_page=True)

try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        for width,height,byte_count in [(390,620,12),(720,620,128),(1440,900,12)]:
            stage='provision'
            email='credential-'+secrets.token_hex(8)+'@example.test'
            old=secrets.token_urlsafe(30)
            wrong=secrets.token_urlsafe(28)
            # Every alphabet character is exactly two UTF-8 bytes. Use real
            # minimum/maximum boundaries without Unicode normalization/trim.
            new=''.join(secrets.choice('éàöüñøåè') for _ in range(byte_count//2))
            assert len(new.encode('utf-8'))==byte_count and old!=wrong and old!=new
            values=[old,wrong,new]
            subprocess.run([os.environ['GRIP_PROVISION_BIN'],email,'Synthetic credential owner'],input=old.encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
            sibling=pw.request.new_context(base_url=web)
            signed=login(sibling,email,old);assert signed.ok,signed.status
            canonical=signed.json();assert set(canonical)=={'id','email','display_name'} and canonical['email']==email
            profile(sibling,canonical)
            # Direct API boundaries are real, not intercepted browser writes.
            stage='api-negative'
            guest=pw.request.new_context(base_url=web)
            assert guest.post(ep,data={'current_password':old,'new_password':new}).status==401
            guest.dispose()
            for c,n in ((old,'é'*5),(old,'é'*65),(old,old),('é'*65,new)):
                assert sibling.post(ep,data={'current_password':c,'new_password':n}).status==422
            profile(sibling,canonical)

            stage='ui-login-default'
            context=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,locale='vi-VN')
            page=context.new_page();page.set_default_timeout(15000)
            requests=[];errors=[]
            def observe(r):
                path=urlsplit(r.url).path
                if path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS'):
                    requests.append((r.method,path))
            page.on('request',observe)
            page.on('pageerror',lambda e:errors.append(True))
            page.goto(route)
            expect(page.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
            page.get_by_label('Email',exact=True).fill(email)
            page.get_by_label('Mật khẩu',exact=True).fill(old)
            page.get_by_role('button',name='Đăng nhập',exact=True).click()
            expect(page).to_have_url(route)
            expect(page.get_by_role('heading',name='Đăng nhập & bảo mật',level=1,exact=True)).to_be_visible()
            profile(page.request,canonical)
            before_cookie=read_cookie(context)
            opener=page.get_by_role('button',name='Đổi mật khẩu',exact=True)
            expect(opener).to_have_attribute('aria-expanded','false')
            expect(page.get_by_text('••••••••',exact=True)).to_be_visible()
            expect(page.locator('input[type=password]')).to_have_count(0)
            safe_capture(page,f'credential-default-{width}.png',values)
            assert requests==[('POST','/api/v1/auth/login')],requests
            opener.click();expect(opener).to_have_attribute('aria-expanded','true')
            current=password_input(page,'Mật khẩu hiện tại')
            next_password=password_input(page,'Mật khẩu mới (12–128 byte)')
            save=page.get_by_role('button',name='Lưu mật khẩu mới',exact=True)
            expect(current).to_have_attribute('type','password')
            expect(current).to_have_attribute('autocomplete','current-password')
            expect(next_password).to_have_attribute('type','password')
            expect(next_password).to_have_attribute('autocomplete','new-password')
            clear_fields(page)

            stage='invalid-ui-no-write'
            def invalid(c,n,field,message):
                current.fill(c);next_password.fill(n)
                save.click()
                expect(field).to_have_attribute('aria-invalid','true')
                expect(field).to_be_focused()
                error_id=field.get_attribute('aria-describedby')
                assert error_id
                expect(page.locator('[id="'+error_id+'"]')).to_have_text(message)
                assert requests==[('POST','/api/v1/auth/login')],requests
                no_disclosure(page,values+[c,n])
            invalid('',new,current,'Vui lòng nhập mật khẩu hiện tại.')
            invalid(old,'é'*5,next_password,'Mật khẩu mới cần từ 12 đến 128 byte.')
            invalid(old,'é'*65,next_password,'Mật khẩu mới cần từ 12 đến 128 byte.')
            invalid(old,old,next_password,'Mật khẩu mới phải khác mật khẩu hiện tại.')
            invalid('é'*65,new,current,'Mật khẩu hiện tại không được vượt 128 byte.')
            profile(page.request,canonical);profile(sibling,canonical)
            assert read_cookie(context)==before_cookie,'Invalid UI unexpectedly rotated session'

            stage='draft-clear-on-close-route'
            current.fill(old);next_password.fill(new)
            opener.click();expect(opener).to_have_attribute('aria-expanded','false')
            expect(page.locator('input[type=password]')).to_have_count(0)
            opener.click();clear_fields(page)
            current.fill(old);next_password.fill(new)
            page.goto(web+'/#/account/personal')
            expect(page.get_by_role('heading',name='Thông tin cá nhân',level=1,exact=True)).to_be_visible()
            expect(page.locator('input[type=password]')).to_have_count(0)
            page.goto(route);expect(opener).to_have_attribute('aria-expanded','false')
            opener.click();clear_fields(page)
            assert requests==[('POST','/api/v1/auth/login')],requests
            no_disclosure(page,values)

            stage='wrong-current-real-401'
            current.fill(wrong);next_password.fill(new)
            with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==ep) as rejected, page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/me') as verified:
                save.click()
            assert rejected.value.status==401
            exact_request(rejected.value,wrong,new)
            assert verified.value.status==200 and verified.value.json()==canonical,'No verified same-owner session after credential rejection'
            # A rejected current credential does not revoke a verified active
            # session. The message must identify the actual retry, not pretend
            # that the signed-in customer needs to log in again.
            alert=page.locator('.account-page [role="alert"]').filter(has_text='Mật khẩu hiện tại chưa đúng. Vui lòng thử lại.')
            expect(alert).to_be_visible()
            expect(opener).to_have_attribute('aria-expanded','true')
            expect(page.get_by_text('Đã đổi mật khẩu và cập nhật phiên đăng nhập.',exact=True)).to_have_count(0)
            clear_fields(page);no_disclosure(page,values)
            profile(page.request,canonical);profile(sibling,canonical)
            assert read_cookie(context)==before_cookie,'Wrong current password unexpectedly rotated current session'
            assert requests==[('POST','/api/v1/auth/login'),('POST',ep)],requests
            safe_capture(page,f'credential-rejected-cleared-{width}.png',values)
            print(f'PASS credential {width}: wrong current actual401, no success, both current and sibling stay authorized; invalid/UI/shape/guest rejected',flush=True)

            stage='prepare-independent-stale-browser'
            stale_context=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,locale='vi-VN')
            stale=stale_context.new_page();stale.set_default_timeout(15000)
            stale_writes=[]
            stale.on('request',lambda r:stale_writes.append((r.method,urlsplit(r.url).path)) if urlsplit(r.url).path.startswith('/api/v1/') and r.method not in ('GET','HEAD','OPTIONS') else None)
            stale.on('pageerror',lambda e:errors.append(True))
            stale.goto(route)
            stale.get_by_label('Email',exact=True).fill(email)
            stale.get_by_label('Mật khẩu',exact=True).fill(old)
            stale.get_by_role('button',name='Đăng nhập',exact=True).click()
            expect(stale.get_by_role('heading',name='Đăng nhập & bảo mật',level=1,exact=True)).to_be_visible()
            profile(stale.request,canonical)
            stale.get_by_role('button',name='Đổi mật khẩu',exact=True).click()
            clear_fields(stale)

            stage='real-change-and-sessions'
            current.fill(old);next_password.fill(new)
            with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==ep) as updated:
                save.click()
            assert updated.value.status==204
            exact_request(updated.value,old,new)
            expect(opener).to_have_attribute('aria-expanded','false')
            expect(page.get_by_text('Đã đổi mật khẩu và cập nhật phiên đăng nhập.',exact=True)).to_be_visible()
            expect(page.locator('input[type=password]')).to_have_count(0)
            profile(page.request,canonical)
            assert read_cookie(context)!=before_cookie,'Successful password change did not rotate current customer cookie'
            assert sibling.get('/api/v1/me').status==401,'Sibling old session remained authorized'
            stage='expired-browser-real-401'
            # The second browser still displays the original logged-in
            # editor, but its session was actually revoked by auth_version.
            # No interceptor, forced logout or simulated API is used.
            password_input(stale,'Mật khẩu hiện tại').fill(old)
            password_input(stale,'Mật khẩu mới (12–128 byte)').fill(wrong)
            with stale.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==ep) as expired, stale.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/me') as expired_check:
                stale.get_by_role('button',name='Lưu mật khẩu mới',exact=True).click()
            assert expired.value.status==401 and expired_check.value.status==401
            exact_request(expired.value,old,wrong)
            expect(stale.locator('.account-page [role="alert"]').filter(has_text='Vui lòng đăng nhập để tiếp tục.')).to_be_visible()
            expect(stale.get_by_text('Mật khẩu hiện tại chưa đúng. Vui lòng thử lại.',exact=True)).to_have_count(0)
            expect(stale.get_by_text('Đã đổi mật khẩu và cập nhật phiên đăng nhập.',exact=True)).to_have_count(0)
            clear_fields(stale)
            assert stale.request.get(web+'/api/v1/me').status==401
            assert stale_writes==[('POST','/api/v1/auth/login'),('POST',ep)],stale_writes
            no_disclosure(stale,values)
            safe_capture(stale,f'credential-expired-cleared-{width}.png',values)
            stale_context.close()
            opener.click();clear_fields(page);opener.click()
            no_disclosure(page,values)
            assert requests==[('POST','/api/v1/auth/login'),('POST',ep),('POST',ep)],requests
            stage='old-login-denied-new-login-real'
            fresh=pw.request.new_context(base_url=web)
            assert login(fresh,email,old).status==401,'Old password still accepted'
            assert login(fresh,email,new).ok,'New password not accepted'
            profile(fresh,canonical)
            # The original current user remains authenticated without another
            # browser login or repeat mutation; no credential visible in DOM.
            profile(page.request,canonical)
            page.reload()
            expect(page.get_by_role('heading',name='Đăng nhập & bảo mật',level=1,exact=True)).to_be_visible()
            expect(page.get_by_text('••••••••',exact=True)).to_be_visible()
            expect(page.locator('input[type=password]')).to_have_count(0)
            no_disclosure(page,values)
            assert requests==[('POST','/api/v1/auth/login'),('POST',ep),('POST',ep)],requests
            assert not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'Browser errors or overflow'
            print(f'PASS credential {width}: actual UTF8 {byte_count}-byte new password204, current rotated session valid, old sibling401, old login denied/new accepted, no plaintext disclosure or duplicate write',flush=True)
            fresh.dispose();sibling.dispose();context.close()
        browser.close()
except Exception as error:
    # Playwright may include filled values in raw exception messages. Do not
    # print them or chain the original exception; only safe diagnostic location.
    frames=traceback.extract_tb(error.__traceback__)
    location='; '.join(f'{Path(frame.filename).name}:{frame.lineno}:{frame.name}' for frame in frames[-5:])
    raise RuntimeError(f'Credential scenario failed width={width} stage={stage} type={type(error).__name__} location={location}') from None
