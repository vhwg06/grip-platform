"""Actual own-context chooser and isolated inactive-business guard.
Original two-active lane preserved; additional synthetic deactivation and
quote-only authority checks, never an order, invitation or outbound action.
"""
import os,json,shutil,hashlib
from xml.etree import ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
evidence=os.environ.get('GRIP_DEV_EVIDENCE')
if evidence:Path(evidence).mkdir(parents=True,exist_ok=True)
def measure(p,node):
    result=p.evaluate("""()=>Object.fromEntries(Object.entries({panel:'.membership-context-chooser',heading:'.membership-context-chooser h1',legend:'.context-options legend',choices:'.context-choice',note:'.context-note',continue:'.context-continue'}).map(([k,s])=>[k,Array.from(document.querySelectorAll(s)).map(e=>{let r=e.getBoundingClientRect(),c=getComputedStyle(e);return [r.x,r.y,r.width,r.height].map(Math.round).concat([c.backgroundColor,c.borderTopWidth])})]))""")
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('MEASURE',node,json.dumps(result,ensure_ascii=False),flush=True)
    if evidence:p.screenshot(path=str(Path(evidence)/(node+'.png')),full_page=True)
    return result
# Native source crop is the inactive card only, with an illustrative
# business name. Actual capture uses the exact synthetic fixture label and
# no account identifier, radio value, contact or neighboring page content.
INACTIVE_NATIVE={
    720:('1079:20978',620,'State-Business-Membership-Multiple-businesses-Context-chooser-Desktop-720__1079-20978.svg','9bcd8d9c5ea93145e4280e7d704d45f17cf7f0df',40,340,640,64),
    390:('1109:1004',560,'State-Business-Membership-Multiple-businesses-Context-chooser-Mobile-390__1109-1004.svg','012619aabc9868405ba47bd1eeb7c2d86c255f90',24,312,342,64),
}
INACTIVE_LABEL='Hộ kinh doanh thử nghiệm'
INACTIVE_COPY='Không hoạt động · Không thể chọn cho mua hàng'
def safe_context_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/filename).write_bytes(data)
    return {'kind':kind,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

def click_inactive_card(page,card,radio):
    # Locator.click requires an enabled label. Deliver a real pointer at the
    # visible disabled card, with geometry/hit-test guards, not a forced click
    # or DOM-dispatched event.
    expect(card).to_be_visible()
    expect(radio).to_be_disabled();expect(radio).not_to_be_checked()
    box=card.bounding_box();assert box
    viewport=page.viewport_size
    assert box['width']>0 and box['height']>0
    assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=viewport['width'] and box['y']+box['height']<=viewport['height']
    point={'x':box['x']+box['width']/2,'y':box['y']+box['height']/2}
    assert card.evaluate("""(e,p)=>{
        const hit=document.elementFromPoint(p.x,p.y);
        return !!hit&&(hit===e||e.contains(hit))&&hit.tagName!=='INPUT';
    }""",point)
    assert card.bounding_box()==box
    page.mouse.click(point['x'],point['y'])
    expect(radio).to_be_disabled();expect(radio).not_to_be_checked()

def capture_inactive_card(browser,page,card,radio):
    width=page.viewport_size['width'];node,height,filename,sha,x,y,w,h=INACTIVE_NATIVE[width]
    assert page.viewport_size=={'width':width,'height':height} and page.evaluate('devicePixelRatio')==1
    assert urlsplit(page.url).fragment=='/account/membership'
    source=Path(__file__).resolve().parents[2]/'figma/02-module-account'/filename
    data=source.read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
    svg=ET.fromstring(data)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,height)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    same=lambda r:float(r.get('x',0))==x+.5 and float(r.get('y',0))==y+.5 and r.get('width')==str(w-1) and r.get('height')==str(h-1) and r.get('rx')=='7.5'
    assert any(same(r) and r.get('fill')=='#F7F3ED' for r in rects)
    assert any(same(r) and r.get('stroke')=='#D9D0C5' for r in rects)
    expect(card).to_be_visible()
    expect(card.locator('strong')).to_have_text(INACTIVE_LABEL)
    expect(card.locator('small')).to_have_text(INACTIVE_COPY)
    assert ' '.join(card.inner_text().split())==INACTIVE_LABEL+' '+INACTIVE_COPY
    expect(radio).to_be_disabled();expect(radio).not_to_be_checked()
    expect(radio).to_have_css('opacity','0')
    assert card.locator('input').count()==1 and card.locator('strong').count()==1 and card.locator('small').count()==1
    assert card.locator('a,button,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
    expect(card).to_have_css('cursor','not-allowed')
    expect(card).to_have_css('border-top-color','rgb(217, 208, 197)')
    expect(card).to_have_css('border-radius','8px')
    box=card.bounding_box();assert box
    assert abs(box['x']-x)<=1 and abs(box['width']-w)<=1 and box['height']>=64
    assert box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width+.5 and box['y']+box['height']<=height+.5
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    scroll=page.evaluate('window.scrollY')
    source_context=browser.new_context(viewport=page.viewport_size,device_scale_factor=1,offline=True)
    try:
        source_page=source_context.new_page();source_page.goto(source.as_uri())
        assert source_page.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':height}
        source_png=source_page.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
    finally:
        source_context.close()
    assert ' '.join(card.inner_text().split())==INACTIVE_LABEL+' '+INACTIVE_COPY
    expect(radio).to_be_disabled();expect(radio).not_to_be_checked()
    actual_png=card.screenshot(animations='disabled')
    assert page.evaluate('window.scrollY')==scroll
    screenshots=[safe_context_png(node,'source-inactive-context',source_png),safe_context_png(node,'actual-inactive-context',actual_png)]
    evidence={'node':node,'source_blob':sha,'viewport':page.viewport_size,'dpr':1,'state':'owned-business-inactive-disabled',
              'route':'/#/account/membership','fixture':'three owned synthetic businesses; one explicitly inactive',
              'commit':os.environ.get('GITHUB_SHA'),'screenshots':screenshots,
              'source_crop':{'x':x,'y':y,'width':w,'height':h},'actual_crop':box,'actual_scroll_y':scroll,
              'metrics':{'source_background':'#F7F3ED','actual_background':card.evaluate('(e)=>getComputedStyle(e).backgroundColor'),
                         'source_control':'no radio drawn','actual_control':'native disabled radio, CSS opacity 0','actual_checked':False},
              'copy':{'source_label':'Hộ kinh doanh An Nhiên','actual_synthetic_label':INACTIVE_LABEL,'same_disabled_warning':INACTIVE_COPY},
              'scope':'relative inactive-card component only; illustrative label, header offset, token shade and radio presentation differences recorded; no surrounding account frame or whole-frame claim'}
    (Path.cwd()/(node.replace(':','-')+'-inactive-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('INACTIVE_CONTEXT_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)

with sync_playwright() as pw:
    requester=pw.request.new_context(base_url=api+'/')
    auth={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    assert requester.post('auth/login',data=auth).ok
    names=['Studio thử nghiệm','Văn phòng thử nghiệm']
    actual=[]
    for name in names:
        r=requester.post('membership/businesses',data={'name':name});assert r.status==201,r.status
        actual.append(r.json())
    assert len(actual)==2 and all(b['status']=='active' and b['role']=='owner' for b in actual)
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width,height in ((720,620),(390,560),(320,620),(1440,900)):
        p=br.new_page(viewport={'width':width,'height':height});p.set_default_timeout(15000);errors=[];writes=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:writes.append((r.method,urlsplit(r.url).path)) if r.method not in ('GET','HEAD','OPTIONS') else None)
        p.goto(web+'/#/account/membership');p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
        p.get_by_role('button',name='Đăng nhập',exact=True).click()
        chooser=p.locator('.membership-context-chooser')
        expect(chooser).to_be_visible();writes.clear()
        expect(chooser.get_by_role('radio')).to_have_count(2)
        go=chooser.get_by_role('button',name='Tiếp tục',exact=True)
        expect(go).to_be_disabled()
        radios=chooser.get_by_role('radio')
        for i in range(2):
            expect(radios.nth(i)).to_be_enabled()
        first=chooser.get_by_role('radio',name=names[0],exact=False)
        second=chooser.get_by_role('radio',name=names[1],exact=False)
        # Native radio keyboard selection and marker, then explicit Continue.
        first.focus();p.keyboard.press('Space');expect(first).to_be_checked();expect(go).to_be_enabled()
        expect(chooser.locator('.chosen .selected-text')).to_have_text('Đang chọn')
        p.keyboard.press('ArrowDown');expect(second).to_be_checked()
        expect(chooser.locator('.chosen strong')).to_have_text(names[1])
        expect(chooser.get_by_text('Chỉ áp dụng cho ngữ cảnh đang xem, không phải bộ chuyển đổi toàn cục.',exact=True)).to_be_visible()
        result=measure(p,str(width))
        panel=result['panel'][0];choices=result['choices'];cta=result['continue'][0]
        # The real fixture has two active owner businesses, not the original's third inactive
        # entry/Member role. Compare shared frame, insets and action geometry, not absolute y.
        assert len(choices)==2 and choices[1][1]>=choices[0][1]+choices[0][3]+16
        if width>=640:
            assert panel[2:4]==[720,620] and choices[0][0]-panel[0]==40
            assert choices[0][2]==640 and cta[0]==choices[0][0] and cta[2:4]==[140,48],result
        else:
            assert panel[2]==width and panel[3]>=560 and choices[0][0]-panel[0]==24
            assert choices[0][2]==width-48 and cta[0]==choices[0][0] and cta[2:4]==[width-48,48],result
        assert cta[1]>=result['note'][0][1]+result['note'][0][3]+20,result

        go.focus();p.keyboard.press('Enter')
        expect(p.get_by_role('heading',name=names[1],exact=True)).to_be_visible()
        expect(p.locator('.pill').get_by_text('Chủ sở hữu',exact=True)).to_be_visible()
        p.get_by_role('button',name='Chọn doanh nghiệp',exact=True).click()
        expect(chooser.locator('.chosen strong')).to_have_text(names[1])
        chooser.get_by_text(names[0],exact=True).click();go.click()
        expect(p.get_by_role('heading',name=names[0],exact=True)).to_be_visible()
        expect(p.locator('.pill').get_by_text('Chủ sở hữu',exact=True)).to_be_visible()
        assert not writes and not errors,(writes,errors)
        p.close()
        print(f'PASS {width}px two active own businesses, keyboard select, context-only Continue and exact switching, no post-login writes',flush=True)
    assert requester.get('membership/businesses').json()==actual

    # Separate additive lane: keep the original two-active chooser regression
    # above intact. Establish one explicitly inactive synthetic owned business.
    orders_before=requester.get('orders');assert orders_before.status==200
    orders_before=orders_before.json()
    created=requester.post('membership/businesses',data={'name':INACTIVE_LABEL})
    assert created.status==201
    inactive=created.json()
    assert inactive['name']==INACTIVE_LABEL and inactive['status']=='active' and inactive['role']=='owner'
    assert requester.post('membership/businesses/'+inactive['id']+'/deactivate',data={'accept':True}).status==204
    inactive={**inactive,'status':'inactive'}
    businesses_after_setup=actual+[inactive]
    assert requester.get('membership/businesses').json()==businesses_after_setup
    # Same otherwise valid quote payload: an active context is accepted,
    # the inactive context is denied at the real backend, never a purchase.
    viewer=requester.get('me');assert viewer.status==200
    me=viewer.json()
    options=requester.get('checkout/options',params={'zone':'HCM'});assert options.status==200
    service=next(o for o in options.json()['options'] if o['id']=='hcm-delivery')
    assert service['method']=='delivery' and service['slots']
    quote_body={'items':[{'product_id':'moc','variant_id':'natural','quantity':1}],
                'zone':'HCM','option_id':service['id'],'slot':service['slots'][0],'business_id':actual[0]['id']}
    active_quote=requester.post('checkout/quote',data=quote_body)
    assert active_quote.status==200
    accepted=active_quote.json()
    assert accepted['id'] and accepted['snapshot']['business']=={'business_id':actual[0]['id'],'business_name':actual[0]['name'],'account_id':me['id'],'role':'owner'}
    assert accepted['snapshot']['total_vnd']>0
    blocked_quote=requester.post('checkout/quote',data={**quote_body,'business_id':inactive['id']})
    assert blocked_quote.status==403 and blocked_quote.json()=={'error':'Vai trò hiện tại không cho phép thao tác này.'}
    assert requester.get('orders').json()==orders_before and requester.get('membership/businesses').json()==businesses_after_setup
    print('PASS MEM-I07 real quote control: active business accepted, identical inactive business denied; no Order placement',flush=True)
    for width,height in ((720,620),(390,560)):
        p=br.new_page(viewport={'width':width,'height':height},device_scale_factor=1);p.set_default_timeout(15000)
        errors=[];writes=[];detail_reads=[]
        def observe(request):
            path=urlsplit(request.url).path
            if request.method not in ('GET','HEAD','OPTIONS') and path.startswith('/api/v1/'):
                writes.append((request.method,path))
            if request.method=='GET' and path.startswith('/api/v1/membership/businesses/'):
                detail_reads.append(path)
        p.on('request',observe);p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(web+'/#/account/membership')
        p.get_by_label('Email',exact=True).fill(auth['email']);p.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
        p.get_by_role('button',name='Đăng nhập',exact=True).click()
        chooser=p.locator('.membership-context-chooser');expect(chooser).to_be_visible()
        # Authentication is the only pre-chooser browser write.
        assert writes==[('POST','/api/v1/auth/login')]
        writes.clear()
        radios=chooser.get_by_role('radio');expect(radios).to_have_count(3)
        go=chooser.get_by_role('button',name='Tiếp tục',exact=True);expect(go).to_be_disabled()
        first=chooser.get_by_role('radio',name=names[0],exact=False);expect(first).to_be_enabled()
        second=chooser.get_by_role('radio',name=names[1],exact=False);expect(second).to_be_enabled()
        card=chooser.locator('.context-choice.inactive').filter(has=p.get_by_text(INACTIVE_LABEL,exact=True))
        expect(card).to_have_count(1)
        radio=card.get_by_role('radio')
        expect(radio).to_be_disabled();expect(radio).not_to_be_checked()
        # Actual pointer click on the disabled label cannot select a context.
        click_inactive_card(p,card,radio);expect(radio).not_to_be_checked();expect(go).to_be_disabled()
        assert chooser.locator('.chosen').count()==0
        first.focus();p.keyboard.press('Space');expect(first).to_be_checked()
        p.keyboard.press('ArrowDown');expect(second).to_be_checked()
        p.keyboard.press('ArrowDown');expect(first).to_be_checked()
        expect(radio).not_to_be_checked();expect(go).to_be_enabled()
        # A disabled click must not replace the already-valid active choice.
        click_inactive_card(p,card,radio);expect(first).to_be_checked();expect(radio).not_to_be_checked()
        expect(chooser.locator('.chosen strong')).to_have_text(names[0])
        inactive_detail='/api/v1/membership/businesses/'+inactive['id']
        active_detail='/api/v1/membership/businesses/'+actual[0]['id']
        assert inactive_detail not in detail_reads and not writes and not errors
        capture_inactive_card(br,p,card,radio)
        with p.expect_response(lambda r:urlsplit(r.url).path==active_detail and r.request.method=='GET') as selected:
            go.focus();p.keyboard.press('Enter')
        assert selected.value.status==200 and selected.value.json()['business']['id']==actual[0]['id']
        expect(p.get_by_role('heading',name=names[0],exact=True)).to_be_visible()
        expect(p.locator('.pill').get_by_text('Chủ sở hữu',exact=True)).to_be_visible()
        assert inactive_detail not in detail_reads and not writes and not errors
        p.close()
        print(f'PASS MEM-I07 {width}×{height}: real inactive choice disabled, pointer/keyboard cannot select it, active Continue exact; no post-login writes',flush=True)
    assert requester.get('membership/businesses').json()==businesses_after_setup
    assert requester.get('orders').json()==orders_before
    br.close();requester.dispose()
