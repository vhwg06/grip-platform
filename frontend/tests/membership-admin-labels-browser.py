"""MEM-04 staff label regression on isolated loopback synthetic fixture."""
import os, re, secrets, shutil, subprocess
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

base=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (base,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')

with sync_playwright() as pw:
    def client():
        return pw.request.new_context(base_url=api+'/')
    def call(c,method,path,body=None,status=200):
        response=c.fetch(path,method=method,**({'data':body} if body is not None else {}))
        assert response.status==status,(method,path,response.status,status)
        return response.json() if response.status!=204 else None
    owner=client()
    call(owner,'POST','auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
    bp='membership/businesses'
    active=call(owner,'POST',bp,{'name':'MEM QA Active business'},201)
    inactive=call(owner,'POST',bp,{'name':'MEM QA Inactive business'},201)
    call(owner,'POST',bp+'/'+inactive['id']+'/deactivate',{'accept':True},204)
    for role, name in [('admin','Synthetic Business Admin'),('member','Synthetic Business Member')]:
        email='membership-'+role+'-'+secrets.token_hex(4)+'@example.test'
        password=secrets.token_urlsafe(24)
        subprocess.run([os.environ['GRIP_PROVISION_BIN'],email,name],input=password.encode(),stdout=subprocess.DEVNULL,check=True)
        recipient=client()
        call(recipient,'POST','auth/login',{'email':email,'password':password})
        invite=call(owner,'POST',bp+'/'+active['id']+'/invitations',{'email':email,'role':role},201)
        call(recipient,'POST','membership/invitations/'+invite['id'],{'accept':True},204)
        # A Business Admin is not an internal staff identity.
        call(recipient,'GET','admin/'+bp,status=401)
        recipient.dispose()
    staff=client()
    call(staff,'POST','admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
    dto=call(staff,'GET','admin/'+bp+'/'+active['id'])
    assert dto['business']['status']=='active'
    assert sorted(m['role'] for m in dto['members'])==['admin','member','owner']
    assert call(staff,'GET','admin/'+bp+'/'+inactive['id'])['business']['status']=='inactive'
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        p=br.new_page(viewport={'width':width,'height':900})
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(base+'/#/admin/membership')
        p.get_by_role('button',name='Dùng mã thiết lập quản trị',exact=True).click()
        p.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN'])
        p.get_by_role('button',name='Đăng nhập',exact=True).click()
        active_row=p.locator('article.queue-row').filter(has_text=active['name'])
        inactive_row=p.locator('article.queue-row').filter(has_text=inactive['name'])
        expect(active_row.get_by_text('Hoạt động',exact=True)).to_be_visible()
        expect(inactive_row.get_by_text('Ngừng hoạt động',exact=True)).to_be_visible()
        expect(active_row.get_by_text('3 thành viên',exact=True)).to_be_visible()
        p.get_by_label('Tìm doanh nghiệp').fill('MEM QA Active')
        expect(inactive_row).to_have_count(0)
        active_row.get_by_role('link',name='Chi tiết',exact=True).click()
        expect(p.get_by_role('heading',name=active['name'],exact=True)).to_be_visible()
        page=p.locator('.admin-page')
        expect(page.get_by_text('Hoạt động',exact=True)).to_be_visible()
        for member in dto['members']:
            label={'owner':'Chủ sở hữu','admin':'Quản trị viên','member':'Thành viên'}[member['role']]
            expect(page.get_by_text(member['display_name']+' · '+label,exact=True)).to_be_visible()
        expect(page).not_to_contain_text(re.compile(r'\\s·\\s(owner|admin|member)(\\s|$)',re.I))
        expect(page.get_by_role('button')).to_have_count(0)
        p.goto(base+'/#/admin/membership/'+inactive['id'])
        expect(p.get_by_role('heading',name=inactive['name'],exact=True)).to_be_visible()
        expect(page.get_by_text('Ngừng hoạt động',exact=True)).to_be_visible()
        assert not errors,errors
        p.close()
        print(f'PASS MEM-04 {width}: status list/detail, exact localized owner/admin/member, search, readonly staff projection; raw API enums unchanged and no internal staff access for member roles',flush=True)
    br.close();staff.dispose();owner.dispose()
