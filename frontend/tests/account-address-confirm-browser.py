"""Native focused address deletion confirmation, loopback synthetic profile only."""
import os, shutil, hashlib, json
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
# Native open delete modal only. The actual fixture uses the explicitly
# created synthetic label, never a contact, street, account or order value.
DELETE_NATIVE={
    720:('838:1450',560,'State-Saved-Delivery-Information-Delete-confirmation-Desktop-720__838-1450.svg','fc9bac75e253395c8f1611e4de80b05c87a29de5',48,44,624,472),
    390:('840:2147',600,'State-Saved-Delivery-Information-Delete-confirmation-Mobile-390__840-2147.svg','9abec299892cfd45d63358971995745a6fd7c61b',24,100,342,400),
}
def safe_delete_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    file=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/file).write_bytes(data)
    return {'kind':kind,'filename':file,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

def capture_delete_modal(browser,page,dialog,cancel,delete,label):
    width=page.viewport_size['width'];node,height,filename,sha,x,y,w,h=DELETE_NATIVE[width]
    assert page.viewport_size=={'width':width,'height':height} and page.evaluate('devicePixelRatio')==1
    assert urlsplit(page.url).fragment=='/account/delivery'
    source=Path(__file__).resolve().parents[2]/'figma/02-module-account/public-account-continuity'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    def rect(rx,ry,rw,rh,radius,attribute,color):
        return any(float(r.get('x',0))==rx and float(r.get('y',0))==ry and r.get('width')==str(rw) and r.get('height')==str(rh) and r.get('rx')==radius and r.get(attribute)==color for r in rects)
    assert rect(x+.5,y+.5,w-1,h-1,'7.5','fill','#FFFDF9') and rect(x+.5,y+.5,w-1,h-1,'7.5','stroke','#D9D0C5')
    if width==720:
        assert rect(320.5,378.5,139,43,'7.5','fill','#FFFDF9') and rect(320.5,378.5,139,43,'7.5','stroke','#D9D0C5')
        assert rect(480,378,144,44,'8','fill','#A63D32')
        source_gap=20
    else:
        assert rect(48,394,294,48,'8','fill','#FFFDF9') and rect(48,446,294,48,'8','fill','#A63D32')
        source_gap=4
    # Whitelist every visible string and the entire modal structure before
    # generating an actual raster. Do not retain underlying account chrome.
    assert label=='Văn phòng '+str(width)
    description=('Thông tin '+label+' sẽ bị xóa khỏi các lần mua sau.') if width==720 else (label+' sẽ không còn dùng cho lần mua sau.')
    source_description='Thông tin Văn phòng sẽ bị xóa khỏi các lần mua sau.' if width==720 else 'Văn phòng sẽ không còn dùng cho lần mua sau.'
    allowed=['Xóa thông tin giao hàng?',description,'Đơn hàng đã tạo sẽ không thay đổi.','Hủy','Xóa thông tin']
    assert ' '.join(dialog.inner_text().split())==' '.join(allowed)
    assert dialog.locator(':scope > *').count()==2 and dialog.locator('.confirm-body > *').count()==3
    assert dialog.locator('.confirm-actions > *').count()==2 and dialog.locator('button').count()==2
    assert dialog.locator('input,textarea,select,a,img,svg,iframe,canvas,[role=alert]').count()==0
    expect(dialog).to_have_css('background-color','rgb(255, 253, 249)')
    expect(dialog).to_have_css('border-top-color','rgb(217, 208, 197)')
    expect(dialog).to_have_css('border-radius','8px')
    expect(cancel).to_have_css('background-color','rgb(255, 253, 249)')
    expect(delete).to_have_css('background-color','rgb(166, 61, 50)')
    expect(delete).to_have_css('color','rgb(255, 255, 255)')
    expect(cancel).to_be_focused();expect(delete).to_be_enabled()
    box=dialog.bounding_box();cb=cancel.bounding_box();rb=delete.bounding_box()
    assert box and cb and rb
    assert abs(box['x']-x)<=1 and abs(box['y']-y)<=1 and abs(box['width']-w)<=1 and abs(box['height']-h)<=1
    assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width and box['y']+box['height']<=height
    assert all(b['x']>=box['x'] and b['y']>=box['y'] and b['x']+b['width']<=box['x']+box['width'] and b['y']+b['height']<=box['y']+box['height'] for b in (cb,rb))
    actual_gap=(rb['x']-cb['x']-cb['width']) if width==720 else (rb['y']-cb['y']-cb['height'])
    focus={'cancel_focused':cancel.evaluate('(e)=>e===document.activeElement'),'cancel_focus_visible':cancel.evaluate("(e)=>e.matches(':focus-visible')")}
    crop={'x':x,'y':y,'width':w,'height':h}
    source_context=browser.new_context(viewport=page.viewport_size,device_scale_factor=1,offline=True)
    try:
        source_page=source_context.new_page();source_page.goto(source.as_uri())
        assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
        source_png=source_page.screenshot(clip=crop,animations='disabled')
    finally:
        source_context.close()
    # Recheck content and real focus after source rendering. Do not blur or
    # alter the UI to force the illustrative reference to match.
    assert ' '.join(dialog.inner_text().split())==' '.join(allowed)
    expect(cancel).to_be_focused()
    actual_png=dialog.screenshot(animations='disabled')
    screenshots=[safe_delete_png(node,'source-delete-modal',source_png),safe_delete_png(node,'actual-delete-modal',actual_png)]
    evidence={'node':node,'source_blob':sha,'viewport':page.viewport_size,'dpr':1,'state':'open-saved-delivery-delete-confirmation',
              'route':'/#/account/delivery','fixture':'synthetic signed-in saved-delivery deletion; visible synthetic label only',
              'commit':os.environ.get('GITHUB_SHA'),'screenshots':screenshots,'source_crop':crop,'actual_crop':box,
              'metrics':{'cancel':cb,'delete':rb,'source_action_gap':source_gap,'actual_action_gap':actual_gap,'focus':focus},
              'copy':{'source_description':source_description,'actual_description':description,'common_consequence':'Đơn hàng đã tạo sẽ không thay đổi.'},
              'scope':'relative native modal component only; source label is illustrative and actual label is synthetic; mobile action gap/focus state recorded; no underlying account frame capture or whole-frame claim'}
    (Path.cwd()/(node.replace(':','-')+'-delete-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('DELETE_NATIVE_OBJECTIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

with sync_playwright() as pw:
    user=pw.request.new_context(base_url=api+'/')
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert user.post('auth/login',data=auth).ok
    orders_before=user.get('orders').json()
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width,height in ((390,600),(720,560),(1440,900)):
        keep=user.post('me/addresses',data={'label':'Giữ '+str(width),'contact':'Synthetic only','address':'Local fixture A','primary':False}).json()
        target=user.post('me/addresses',data={'label':'Văn phòng '+str(width),'contact':'Synthetic only','address':'Local fixture B','primary':True}).json()
        p=br.new_page(viewport={'width':width,'height':height},device_scale_factor=1);p.set_default_timeout(12000);errors=[];deletes=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:deletes.append(r.url) if r.method=='DELETE' and '/me/addresses/' in r.url else None)
        p.goto(web+'/#/account/delivery')
        p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
        h=p.get_by_role('heading',name='Thông tin giao hàng',exact=True);expect(h).to_be_visible()
        addresses_before=user.get('me/addresses').json()
        assert any(x['id']==target['id'] for x in addresses_before) and any(x['id']==keep['id'] for x in addresses_before)
        mutations=[]
        def observe_mutation(request):
            path=urlsplit(request.url).path
            if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
                mutations.append((request.method,path))
        p.on('request',observe_mutation)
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
        if width in DELETE_NATIVE:
            assert not deletes and not mutations
            capture_delete_modal(br,p,dialog,cancel,delete,target['label'])
        p.keyboard.press('Tab');expect(delete).to_be_focused()
        p.keyboard.press('Shift+Tab');expect(cancel).to_be_focused()
        p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(opener).to_be_focused()
        assert not deletes and any(x['id']==target['id'] for x in user.get('me/addresses').json())
        assert not mutations and user.get('me/addresses').json()==addresses_before
        opener.click();cancel.click();expect(dialog).to_have_count(0);expect(opener).to_be_focused();assert not deletes
        assert not mutations and user.get('me/addresses').json()==addresses_before
        opener.click()
        delete_path='/api/v1/me/addresses/'+target['id']
        with p.expect_response(lambda r:urlsplit(r.url).path==delete_path and r.request.method=='DELETE') as removed:
            delete.click()
        assert removed.value.status==204
        expect(dialog).to_have_count(0);expect(row).to_have_count(0)
        expect(h).to_be_focused()
        after=user.get('me/addresses').json()
        assert all(a['id']!=target['id'] for a in after) and any(a['id']==keep['id'] for a in after) and not any(a['primary'] for a in after)
        assert deletes==[web+'/api/v1/me/addresses/'+target['id']] and user.get('orders').json()==orders_before
        assert mutations==[('DELETE',delete_path)]
        assert {a['id']:a for a in after}=={a['id']:a for a in addresses_before if a['id']!=target['id']}
        p.remove_listener('request',observe_mutation)
        print(f'PASS ACC-DEL-004 {width}×{height}: actual exact-target DELETE204 only after confirmation; all other addresses and order history unchanged',flush=True)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
        p.close()
        print(f'PASS address {width}×{height}: source-native card/actions/scrim geometry, exact target, native modal, red action, future/historical impact, focus trap and Escape/cancel restore, one delete only, no new default or history change',flush=True)
    br.close();user.dispose()
