"""Native focused Business role/remove confirmations, synthetic loopback only."""
import os, secrets, shutil, subprocess, json, hashlib, math
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
ROLE_NATIVE={
    720:('1080:21184',600,'State-Business-Membership-Change-member-role-Confirmation-Desktop-720__1080-21184.svg','3e5d75e507c57e7b7ccb6926519fc2a90392ef19',40,252,640,64),
    390:('1080:21183',720,'State-Business-Membership-Change-member-role-Confirmation-Mobile-390__1080-21183.svg','0a8f0b4bd0c7f1ca7ff7de41950e8edfb60b5d79',24,248,342,140),
}
ROLE_ADMIN='Quản trị viên (Admin)'
ROLE_MEMBER='Thành viên (Member)'
def role_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    name=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/name).write_bytes(data)
    return {'kind':kind,'filename':name,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}
def capture_role_options(browser,p,dialog,cancel):
    old=p.viewport_size;width=720 if old['width']==1440 else 390
    node,height,filename,sha,x,y,w,h=ROLE_NATIVE[width]
    assert old['width'] in (390,1440) and old['height']==900
    native={'width':width,'height':height}
    source=Path(__file__).resolve().parents[2]/'figma/02-module-account/public-account-continuity'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    aw=300 if width==720 else 342
    mx,my,mw=(360,252,320) if width==720 else (24,324,342)
    assert any(float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(aw-1) and r.get('height')=='63' and r.get('fill')=='#F1ECE4' for r in rects)
    assert any(float(r.get('x',0))==mx+.5 and float(r.get('y',0))==my+.5 and r.get('width')==str(mw-1) and r.get('height')=='63' and r.get('fill')=='#FFFDF9' for r in rects)
    assert urlsplit(p.url).fragment=='/account/membership'
    expect(cancel).to_be_focused()
    try:
        p.set_viewport_size(native)
        assert p.evaluate('devicePixelRatio')==1 and dialog.evaluate("e=>e.matches(':modal')")
        options=dialog.locator('.member-role-options')
        labels=options.locator('.member-role-choice')
        expect(labels).to_have_count(2)
        admin=labels.nth(0);member=labels.nth(1)
        for label,text,marker,selected in ((admin,ROLE_ADMIN,'Đang chọn',True),(member,ROLE_MEMBER,'Có thể chọn',False)):
            expect(label.locator('strong')).to_have_text(text)
            expect(label.locator('small')).to_have_text(marker)
            assert ' '.join(label.inner_text().split())==text+' '+marker
            assert label.locator('input').count()==1 and label.locator('strong').count()==1 and label.locator('small').count()==1
            assert label.locator('a,button,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
            radio=label.get_by_role('radio');expect(radio).to_be_enabled();expect(radio).to_have_css('opacity','0')
            if selected:expect(radio).to_be_checked()
            else:expect(radio).not_to_be_checked()
        expect(admin).to_have_class('member-role-choice selected')
        expect(member).to_have_class('member-role-choice')
        expect(admin).to_have_css('background-color','rgb(240, 235, 226)')
        expect(member).to_have_css('background-color','rgb(255, 253, 249)')
        # Genuine modal scroll, no simulated selection/focus/blur or CSS.
        # Capture only the two option boxes (not the legend/target/impact).
        options.scroll_into_view_if_needed()
        a=admin.bounding_box();b=member.bounding_box();modal=dialog.bounding_box()
        assert a and b and modal
        left=math.floor(min(a['x'],b['x']));top=math.floor(min(a['y'],b['y']))
        right=math.ceil(max(a['x']+a['width'],b['x']+b['width']));bottom=math.ceil(max(a['y']+a['height'],b['y']+b['height']))
        clip={'x':left,'y':top,'width':right-left,'height':bottom-top}
        assert 0<=left<right<=width and 0<=top<bottom<=height
        assert modal['x']<=left and modal['y']<=top and right<=modal['x']+modal['width'] and bottom<=modal['y']+modal['height']
        # Desktop role layout follows the actual source choice row; the
        # existing mobile stack must retain its original orientation and gap.
        assert a['height']>=64 and b['height']>=64
        if width==720:
            assert abs(a['y']-b['y'])<=.5 and abs(a['height']-b['height'])<=.5
            assert abs(b['x']-(a['x']+a['width'])-20)<=.5
            assert abs(a['width']-300)<=.5 and abs(b['width']-320)<=.5 and abs(clip['width']-640)<=1
            assert abs(modal['width']-688)<=.5 and modal['x']>=16
            orientation='side-by-side';gap=b['x']-(a['x']+a['width'])
        else:
            assert b['y']>=a['y']+a['height']
            assert abs(a['x']-b['x'])<=.5 and abs(b['y']-(a['y']+a['height'])-12)<=.5
            assert abs(a['width']-318)<=.5 and abs(b['width']-318)<=.5
            orientation='stacked';gap=b['y']-(a['y']+a['height'])
        assert dialog.evaluate("""(e,c)=>{
            const intersects=r=>r.left<c.x+c.width&&r.right>c.x&&r.top<c.y+c.height&&r.bottom>c.y;
            return Array.from(e.querySelectorAll('legend,.member-role-target,.member-role-impact,.member-confirm-note,.member-confirm-warning,h1,h2,button')).every(n=>!intersects(n.getBoundingClientRect()));
        }""",clip)
        assert options.evaluate("""(e)=>{
            const labels=Array.from(e.querySelectorAll('.member-role-choice'));
            return labels.every(n=>{const r=n.getBoundingClientRect();
                return [[r.x+5,r.y+5],[r.x+r.width/2,r.y+r.height/2],[r.right-5,r.bottom-5]].every(([x,y])=>{
                    const hit=document.elementFromPoint(x,y);return !!hit&&(hit===n||n.contains(hit));
                });
            });
        }""")
        # Actual semantic text must fit inside each native card, including
        # any natural wrapping. The bounded gap cannot expose another node.
        assert options.evaluate("""e=>{
            const cards=[...e.querySelectorAll('.member-role-choice')];
            return cards.length===2&&cards.every(n=>{
                const r=n.getBoundingClientRect();
                return n.scrollWidth<=n.clientWidth+1&&[...n.querySelectorAll('strong,small')].every(t=>{
                    const range=document.createRange();range.selectNodeContents(t);
                    const boxes=[...range.getClientRects()];
                    return boxes.length>0&&boxes.every(q=>q.left>=r.left-0.5&&q.right<=r.right+0.5&&q.top>=r.top-0.5&&q.bottom<=r.bottom+0.5);
                });
            });
        }""")
        assert options.evaluate("""(e,orientation)=>{
            const [a,b]=[...e.querySelectorAll('.member-role-choice')].map(n=>n.getBoundingClientRect());
            const point=orientation==='side-by-side'?[(a.right+b.left)/2,(a.top+a.bottom)/2]:
                [(a.left+a.right)/2,(a.bottom+b.top)/2];
            const hit=document.elementFromPoint(...point);
            return !!hit&&e.contains(hit)&&!hit.closest('.member-role-choice');
        }""",orientation)
        scroll=dialog.evaluate('(e)=>e.scrollTop');page_scroll=p.evaluate('window.scrollY')
        focus={'cancel_focused':cancel.evaluate('(e)=>e===document.activeElement'),
               'admin_focus_within':admin.evaluate("(e)=>e.matches(':focus-within')")}
        assert focus['cancel_focused']
        ctx=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=ctx.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
        finally:ctx.close()
        assert ' '.join(admin.inner_text().split())==ROLE_ADMIN+' Đang chọn' and ' '.join(member.inner_text().split())==ROLE_MEMBER+' Có thể chọn'
        assert admin.bounding_box()==a and member.bounding_box()==b and dialog.evaluate('(e)=>e.scrollTop')==scroll and p.evaluate('window.scrollY')==page_scroll
        actual_png=p.screenshot(clip=clip,animations='disabled')
        assert dialog.evaluate('(e)=>e.scrollTop')==scroll and p.evaluate('window.scrollY')==page_scroll
        captures=[role_png(node,'source-role-options',source_png),role_png(node,'actual-role-options',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,'route':'/#/account/membership',
                  'fixture':'synthetic owner changing an existing ordinary member role','state':'Admin selected, Member unselected before confirmation',
                  'commit':os.environ.get('GITHUB_SHA'),'source_crop':{'x':x,'y':y,'width':w,'height':h},'actual_crop':clip,
                  'metrics':{'admin':a,'member':b,'orientation':orientation,'gap':gap,'dialog_scroll_y':scroll,'page_scroll_y':page_scroll,'focus':focus,
                             'selected_background':admin.evaluate('(e)=>getComputedStyle(e).backgroundColor'),'native_radio_opacity':'0'},
                  'screenshots':captures,'copy':{'selected':ROLE_ADMIN+' · Đang chọn','unselected':ROLE_MEMBER+' · Có thể chọn'},
                  'scope':'generic role option labels only; desktop same-row relative layout and mobile original stack, selected shade/type and modal placement residual, no member target/legend/consequence/neighbor/whole frame'}
        (Path.cwd()/(node.replace(':','-')+'-role-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('MEMBER_ROLE_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
        # Real native keyboard travel at each capture viewport, with no
        # write or artificial selection. Restore the original default state.
        confirm=dialog.get_by_role('button',name='Xác nhận đổi vai trò',exact=True)
        admin_radio=admin.get_by_role('radio');member_radio=member.get_by_role('radio')
        expect(cancel).to_be_focused()
        p.keyboard.press('Shift+Tab');expect(admin_radio).to_be_focused()
        expect(admin).to_have_css('outline-style','solid')
        p.keyboard.press('ArrowRight');expect(member_radio).to_be_focused();expect(member_radio).to_be_checked()
        expect(admin_radio).not_to_be_checked();expect(confirm).to_be_disabled()
        expect(member).to_have_css('outline-style','solid')
        p.keyboard.press('ArrowLeft');expect(admin_radio).to_be_focused();expect(admin_radio).to_be_checked()
        expect(member_radio).not_to_be_checked();expect(confirm).to_be_enabled()
        p.keyboard.press('Tab');expect(cancel).to_be_focused()
        print(f'PASS role native {width}: actual {orientation} visible complete labels, keyboard selection and confirmation guard restored without write',flush=True)
    finally:p.set_viewport_size(old)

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
        p=br.new_page(viewport={'width':width,'height':900},device_scale_factor=1);p.set_default_timeout(12000);errors=[];mutations=[]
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
        roles_before=members()
        assert roles_before[mid]=='member' and roles_before[own_id]=='owner' and roles_before[retained_id]=='member'
        role_writes=[]
        def observe_role(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                role_writes.append((request.method,path))
        p.on('request',observe_role)
        role_opener.click()
        role_dialog=p.get_by_role('dialog',name='Đổi vai trò thành viên',exact=True)
        expect(role_dialog).to_be_visible();assert role_dialog.evaluate("e=>e.matches(':modal')")
        expect(role_dialog).to_contain_text(name);expect(role_dialog).to_contain_text('Vai trò hiện tại: Thành viên')
        expect(role_dialog).to_contain_text('Chủ sở hữu không đổi vai trò trực tiếp')
        confirm=role_dialog.get_by_role('button',name='Xác nhận đổi vai trò',exact=True);cancel=role_dialog.get_by_role('button',name='Hủy',exact=True)
        expect(cancel).to_be_focused();expect(confirm).to_have_css('background-color','rgb(36, 33, 29)')
        expect(role_dialog.get_by_role('radio',name='Quản trị viên (Admin)',exact=False)).to_be_checked()
        capture_role_options(br,p,role_dialog,cancel)
        assert p.viewport_size=={'width':width,'height':900}
        expect(cancel).to_be_focused()
        assert not role_writes and not mutations and members()==roles_before
        role_dialog.get_by_role('radio',name='Thành viên (Member)',exact=False).check();expect(confirm).to_be_disabled()
        role_dialog.get_by_role('radio',name='Quản trị viên (Admin)',exact=False).check();expect(confirm).to_be_enabled()
        expect(role_dialog).to_contain_text(name+' thành Quản trị viên.')
        p.keyboard.press('Escape');expect(role_dialog).to_have_count(0);expect(role_opener).to_be_focused()
        assert not mutations and members()[mid]=='member'
        role_opener.click()
        role_path='/api/v1/'+bp+'/members/'+mid
        with p.expect_response(lambda r:urlsplit(r.url).path==role_path and r.request.method=='PATCH') as changed_role:
            confirm.click()
        assert changed_role.value.status==204 and changed_role.value.request.post_data_json=={'role':'admin'}
        expect(role_dialog).to_have_count(0)
        expect(row.get_by_text('Quản trị viên',exact=True)).to_be_visible();expect(role_opener).to_be_focused()
        assert members()[mid]=='admin' and sum(r=='owner' for r in members().values())==1
        assert members()=={**roles_before,mid:'admin'} and member.get('orders').json()==history
        assert role_writes==[('PATCH',role_path)] and len(mutations)==1
        p.remove_listener('request',observe_role)
        print(f'PASS membership role {width}: actual Admin/Member selection safe native, cancel no write, exact owner role PATCH204 and unchanged other memberships/personal history',flush=True)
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
