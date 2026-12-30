"""Native Account address-confirmation and desktop sign-in geometry.
Ordinary local synthetic address fixture; no order or externally directed actions.
"""
import os, json, shutil
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
evidence=os.environ.get('GRIP_DEV_EVIDENCE')
if evidence:Path(evidence).mkdir(parents=True,exist_ok=True)
def measure(p,name,selectors):
    result=p.evaluate("""selectors=>Object.fromEntries(Object.entries(selectors).map(([k,v])=>{
        let e=document.querySelector(v),r=e.getBoundingClientRect(),s=getComputedStyle(e);return[k,{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),bg:s.backgroundColor,font:s.fontSize,line:s.lineHeight}]
    }))""",selectors)
    print('MEASURE',name,json.dumps(result,ensure_ascii=False),flush=True)
    if evidence:p.screenshot(path=str(Path(evidence)/(name+'.png')),full_page=False)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    return result
with sync_playwright() as pw:
    requester=pw.request.new_context(base_url=api+'/')
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert requester.post('auth/login',data=auth).ok
    seed=requester.post('me/addresses',data={'label':'Văn phòng','contact':'Synthetic only','address':'Local fixture only','primary':True})
    assert seed.status==201,seed.status
    address=seed.json()
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':760});p.set_default_timeout(15000)
    errors=[];writes=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:writes.append((r.method,r.url)) if r.method not in ('GET','HEAD','OPTIONS') else None)
    p.goto(web+'/#/account/sign-in?returnTo=%2Faccount%2Fdelivery')
    expect(p.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
    sel={'context':'.auth-context','card':'.auth-card','title':'.auth-card h1','email':'.auth-email input','password':'.auth-pass input','submit':'.auth-submit button','back':'.auth-back'}
    login=measure(p,'838-1442-desktop',sel)
    assert [login['card'][k] for k in ('x','y','w','h')]==[760,120,520,520]
    assert [login['context'][k] for k in ('x','y','w','h')]==[120,152,480,360]
    p.set_viewport_size({'width':390,'height':760})
    # Mobile default auth is not an available exact direct golden; responsive continuity only.
    measure(p,'auth-mobile-responsive',{k:v for k,v in sel.items() if k!='context'})
    p.get_by_label('Email',exact=True).fill(auth['email'])
    p.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
    p.get_by_role('button',name='Đăng nhập',exact=True).click()
    h=p.get_by_role('heading',name='Thông tin giao hàng',exact=True)
    expect(h).to_be_visible()
    row=p.locator('.account-page .panel').filter(has=p.get_by_role('heading',name=address['label'],exact=True))
    opener=row.get_by_role('button',name='Xóa',exact=True)
    expect(opener).to_be_visible()
    writes.clear()
    for w,ht,node in ((390,600,'840-2147'),(720,560,'838-1450'),(1440,900,'address-desktop-responsive')):
        p.set_viewport_size({'width':w,'height':ht})
        opener.click()
        d=p.get_by_role('dialog',name='Xóa thông tin giao hàng?')
        expect(d).to_be_visible()
        assert d.evaluate('e=>e.matches(":modal")')
        cancel=d.get_by_role('button',name='Hủy',exact=True)
        expect(cancel).to_be_focused()
        expect(d).to_contain_text('Văn phòng');expect(d).to_contain_text('Đơn hàng đã tạo sẽ không thay đổi.')
        s={'dialog':'dialog.account-confirm','title':'dialog h2','description':'dialog .confirm-body p:first-of-type','history':'dialog .confirm-body p:nth-of-type(2)','cancel':'dialog .confirm-cancel','delete':'dialog .confirm-action'}
        result=measure(p,node,s)
        expected='Văn phòng sẽ không còn dùng cho lần mua sau.' if w==390 else 'Thông tin Văn phòng sẽ bị xóa khỏi các lần mua sau.'
        # The visible description also serves as the native dialog's aria-describedby target.
        description=d.locator('.confirm-body p:first-of-type')
        assert description.inner_text()==expected,(node,description.inner_text())
        history=d.locator('.confirm-body p:nth-of-type(2)')
        expect(history).to_have_text('Đơn hàng đã tạo sẽ không thay đổi.')
        assert d.get_attribute('aria-describedby').split()==[description.get_attribute('id'),history.get_attribute('id')]
        expect(d).to_have_accessible_description(expected+' Đơn hàng đã tạo sẽ không thay đổi.')
        if w==390:
            assert result['description']['h']==19,(node,result)
            assert abs(result['history']['y']-214)<=2,(node,result)
        assert result['history']['y']>result['description']['y'] and result['cancel']['y']>result['history']['y']+result['history']['h']
        assert result['dialog']['w']==(342 if w==390 else 624)
        assert result['dialog']['h']==(400 if w==390 else 472)
        p.keyboard.press('Escape');expect(d).to_have_count(0);expect(opener).to_be_focused()
    # Long real label on a narrower display must reflow, not truncate or overlap.
    long_label='Văn phòng tiếp nhận thiết bị khu vực nội thành phía Tây'
    long_seed=requester.post('me/addresses',data={'label':long_label,'contact':'Synthetic only','address':'Local fixture only','primary':False})
    assert long_seed.status==201,long_seed.status
    p.reload()
    p.set_viewport_size({'width':320,'height':600})
    long_row=p.locator('.account-page .panel').filter(has=p.get_by_role('heading',name=long_label,exact=True))
    long_opener=long_row.get_by_role('button',name='Xóa',exact=True)
    long_opener.click()
    d=p.get_by_role('dialog',name='Xóa thông tin giao hàng?')
    expect(d).to_be_visible()
    description=d.locator('.confirm-body p:first-of-type')
    assert description.inner_text()==long_label+' sẽ không còn dùng cho lần mua sau.'
    history=d.locator('.confirm-body p:nth-of-type(2)')
    expect(history).to_have_text('Đơn hàng đã tạo sẽ không thay đổi.')
    assert d.get_attribute('aria-describedby').split()==[description.get_attribute('id'),history.get_attribute('id')]
    expect(d).to_have_accessible_description(long_label+' sẽ không còn dùng cho lần mua sau. Đơn hàng đã tạo sẽ không thay đổi.')
    assert description.evaluate('e=>e.scrollWidth<=e.clientWidth && e.getBoundingClientRect().height>19')
    assert d.evaluate("""e=>{let a=e.querySelector('.confirm-body').getBoundingClientRect(),b=e.querySelector('.confirm-actions').getBoundingClientRect();return a.bottom<b.top&&e.scrollWidth<=e.clientWidth}""")
    expect(d.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
    d.get_by_role('button',name='Hủy',exact=True).click();expect(d).to_have_count(0);expect(long_opener).to_be_focused()
    assert any(a['id']==long_seed.json()['id'] for a in requester.get('me/addresses').json())
    print('PASS long actual label 320px reflows, complete description, no overflow, cancel restores trigger',flush=True)
    assert not writes,writes
    assert not errors,errors
    assert any(a['id']==address['id'] for a in requester.get('me/addresses').json())
    print('PASS native address confirmation, no deletion; auth actual desktop/mobile continuity',flush=True)
    br.close();requester.dispose()
