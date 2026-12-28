"""Native focused Business role/remove confirmations, synthetic loopback only."""
import os, secrets, shutil, subprocess
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
with sync_playwright() as pw:
    owner=pw.request.new_context(base_url=api+'/')
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    owner_login=owner.post('auth/login',data=auth);assert owner_login.ok
    own_id=owner_login.json()['id']
    b=owner.post('membership/businesses',data={'name':'Synthetic Confirmation Studio'});assert b.status==201
    bp='membership/businesses/'+b.json()['id']
    def provision(name):
        email='member-'+secrets.token_hex(6)+'@example.test';password=secrets.token_urlsafe(24)
        subprocess.run([os.environ['GRIP_PROVISION_BIN'],email,name],input=password.encode(),stdout=subprocess.DEVNULL,check=True)
        c=pw.request.new_context(base_url=api+'/');r=c.post('auth/login',data={'email':email,'password':password});assert r.ok
        inv=owner.post(bp+'/invitations',data={'email':email,'role':'member'});assert inv.status==201
        assert c.post('membership/invitations/'+inv.json()['id'],data={'accept':True}).status==204
        return c,r.json()['id'],email,password
    retained,retained_id,retained_email,retained_password=provision('Synthetic ordinary member')
    def members():return {m['account_id']:m['role'] for m in owner.get(bp).json()['members']}
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        name='Synthetic target '+str(width)
        member,mid,_,_=provision(name);history=member.get('orders').json()
        p=br.new_page(viewport={'width':width,'height':900});p.set_default_timeout(12000);errors=[];mutations=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:mutations.append((r.method,r.url)) if r.method in ('PATCH','DELETE') and '/membership/businesses/' in r.url and '/members/' in r.url else None)
        p.goto(web+'/#/account/membership')
        p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
        h=p.get_by_role('heading',name='Doanh nghiệp của tôi',exact=True);expect(h).to_be_visible()
        row=p.locator('.account-page .line-item').filter(has=p.get_by_text(name,exact=True))
        ownerrow=p.locator('.account-page .line-item').filter(has_text='Chủ sở hữu')
        expect(ownerrow.get_by_role('button',name='Xóa',exact=True)).to_have_count(0)
        expect(ownerrow.get_by_role('button',name='Đổi vai trò',exact=True)).to_have_count(0)
        role_opener=row.get_by_role('button',name='Đổi vai trò',exact=True)
        role_opener.click()
        role_dialog=p.get_by_role('dialog',name='Đổi vai trò thành viên',exact=True)
        expect(role_dialog).to_be_visible();assert role_dialog.evaluate("e=>e.matches(':modal')")
        expect(role_dialog).to_contain_text(name);expect(role_dialog).to_contain_text('Vai trò hiện tại: Thành viên')
        expect(role_dialog).to_contain_text('Chủ sở hữu không đổi vai trò trực tiếp')
        confirm=role_dialog.get_by_role('button',name='Xác nhận đổi vai trò',exact=True);cancel=role_dialog.get_by_role('button',name='Hủy',exact=True)
        expect(cancel).to_be_focused();expect(confirm).to_have_css('background-color','rgb(36, 33, 29)')
        expect(role_dialog.get_by_role('radio',name='Quản trị viên (Admin)',exact=False)).to_be_checked()
        role_dialog.get_by_role('radio',name='Thành viên (Member)',exact=False).check();expect(confirm).to_be_disabled()
        role_dialog.get_by_role('radio',name='Quản trị viên (Admin)',exact=False).check();expect(confirm).to_be_enabled()
        expect(role_dialog).to_contain_text(name+' thành Quản trị viên.')
        p.keyboard.press('Escape');expect(role_dialog).to_have_count(0);expect(role_opener).to_be_focused()
        assert not mutations and members()[mid]=='member'
        role_opener.click();confirm.click();expect(role_dialog).to_have_count(0)
        expect(row.get_by_text('Quản trị viên',exact=True)).to_be_visible();expect(role_opener).to_be_focused()
        assert members()[mid]=='admin' and sum(r=='owner' for r in members().values())==1
        # Actual canonical Owner protection remains enforced; no destructive action succeeds.
        assert owner.patch(bp+'/members/'+own_id,data={'role':'member'}).status==409
        assert owner.delete(bp+'/members/'+own_id).status==409
        assert member.delete(bp+'/members/'+own_id).status==409
        assert members()[own_id]=='owner'
        remove_opener=row.get_by_role('button',name='Xóa',exact=True);remove_opener.click()
        removal=p.get_by_role('dialog',name='Xóa thành viên?',exact=True)
        expect(removal).to_be_visible();expect(removal).to_contain_text(name+' sẽ không còn quyền truy cập doanh nghiệp.')
        expect(removal).to_contain_text('Tài khoản cá nhân và lịch sử đơn hàng không bị xóa.')
        expect(removal).to_contain_text('Chủ sở hữu không thể bị xóa')
        cancel_remove=removal.get_by_role('button',name='Hủy',exact=True);remove=removal.get_by_role('button',name='Xóa thành viên',exact=True)
        expect(cancel_remove).to_be_focused();expect(remove).to_have_css('background-color','rgb(245, 230, 224)')
        p.keyboard.press('Tab');expect(remove).to_be_focused()
        p.keyboard.press('Escape');expect(removal).to_have_count(0);expect(remove_opener).to_be_focused()
        assert members()[mid]=='admin' and len(mutations)==1
        remove_opener.click();cancel_remove.click();expect(remove_opener).to_be_focused();assert len(mutations)==1
        remove_opener.click();remove.click();expect(removal).to_have_count(0);expect(row).to_have_count(0);expect(h).to_be_focused()
        assert mid not in members() and members()[own_id]=='owner' and members()[retained_id]=='member'
        assert member.get(bp).status==404 and member.get('me/profile').status==200 and member.get('orders').json()==history
        assert [m for m,_ in mutations]==['PATCH','DELETE']
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
        p.close();member.dispose()
        # Ordinary membership cannot mutate others; UI has no role/remove controls.
        p=br.new_page(viewport={'width':width,'height':900})
        p.goto(web+'/#/account/membership');p.get_by_label('Email',exact=True).fill(retained_email);p.get_by_label('Mật khẩu',exact=True).fill(retained_password);p.get_by_role('button',name='Đăng nhập',exact=True).click()
        expect(p.get_by_role('heading',name='Synthetic Confirmation Studio',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Đổi vai trò',exact=True)).to_have_count(0);expect(p.get_by_role('button',name='Xóa',exact=True)).to_have_count(0)
        p.close()
        print(f'PASS membership {width}: native focused role radio + explicit consequences, Escape/cancel and restoration, one role PATCH + explicit REMOVE, canonical sole Owner guard, ordinary member UI readonly; personal account/history maintained',flush=True)
    br.close();retained.dispose();owner.dispose()
