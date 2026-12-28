"""Native focused address deletion confirmation, loopback synthetic profile only."""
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
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert user.post('auth/login',data=auth).ok
    orders_before=user.get('orders').json()
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width,height in ((390,600),(720,560),(1440,900)):
        keep=user.post('me/addresses',data={'label':'Giữ '+str(width),'contact':'Synthetic only','address':'Local fixture A','primary':False}).json()
        target=user.post('me/addresses',data={'label':'Văn phòng '+str(width),'contact':'Synthetic only','address':'Local fixture B','primary':True}).json()
        p=br.new_page(viewport={'width':width,'height':height});p.set_default_timeout(12000);errors=[];deletes=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:deletes.append(r.url) if r.method=='DELETE' and '/me/addresses/' in r.url else None)
        p.goto(web+'/#/account/delivery')
        p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
        h=p.get_by_role('heading',name='Thông tin giao hàng',exact=True);expect(h).to_be_visible()
        row=p.locator('.account-page .panel').filter(has=p.get_by_role('heading',name=target['label'],exact=True))
        opener=row.get_by_role('button',name='Xóa',exact=True)
        opener.click()
        dialog=p.get_by_role('dialog',name='Xóa thông tin giao hàng?')
        expect(dialog).to_be_visible();assert dialog.evaluate('e=>e.matches(\':modal\')')
        expect(dialog).to_contain_text(target['label']);expect(dialog).to_contain_text('Đơn hàng đã tạo sẽ không thay đổi.')
        cancel=dialog.get_by_role('button',name='Hủy',exact=True);delete=dialog.get_by_role('button',name='Xóa thông tin',exact=True)
        expect(cancel).to_be_focused();expect(delete).to_have_css('background-color','rgb(166, 61, 50)')
        box=dialog.bounding_box();cb=cancel.bounding_box();rb=delete.bounding_box()
        def near(actual,expected):assert abs(actual-expected)<=1,(actual,expected)
        near(box['width'],342 if width==390 else 624)
        near(box['height'],400 if width==390 else 472)
        near(box['x'],(width-box['width'])/2);near(box['y'],(height-box['height'])/2)
        assert dialog.evaluate("e=>getComputedStyle(e,'::backdrop').backgroundColor")=='rgb(36, 33, 29)'
        if width==390:
            near(rb['x']-box['x'],24);near(rb['y']-box['y'],346);near(rb['width'],294);near(rb['height'],48)
            near(cb['x'],rb['x']);near(cb['y']+cb['height']+8,rb['y'])
        else:
            near(cb['x']-box['x'],272);near(rb['x']-box['x'],432)
            near(cb['y']-box['y'],334);near(rb['y'],cb['y']);near(cb['width'],140);near(rb['width'],144)
            near(rb['height'],44);near(cb['height'],44)
        p.keyboard.press('Tab');expect(delete).to_be_focused()
        p.keyboard.press('Shift+Tab');expect(cancel).to_be_focused()
        p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(opener).to_be_focused()
        assert not deletes and any(x['id']==target['id'] for x in user.get('me/addresses').json())
        opener.click();cancel.click();expect(dialog).to_have_count(0);expect(opener).to_be_focused();assert not deletes
        opener.click();delete.click();expect(dialog).to_have_count(0);expect(row).to_have_count(0)
        expect(h).to_be_focused()
        after=user.get('me/addresses').json()
        assert all(a['id']!=target['id'] for a in after) and any(a['id']==keep['id'] for a in after) and not any(a['primary'] for a in after)
        assert deletes==[web+'/api/v1/me/addresses/'+target['id']] and user.get('orders').json()==orders_before
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
        p.close()
        print(f'PASS address {width}×{height}: source-native card/actions/scrim geometry, exact target, native modal, red action, future/historical impact, focus trap and Escape/cancel restore, one delete only, no new default or history change',flush=True)
    br.close();user.dispose()
