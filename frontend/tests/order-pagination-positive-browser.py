"""Positive bounded history and owner isolation over real disposable loopback API.
Synthetic COD fixtures are created once; browser navigation and retry are read-only.
"""
import os, re, shutil, uuid, json, hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from datetime import datetime
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect
from qa5_pack_fixture import req, seed

web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
PAGE_PATH='/api/v1/orders/page'
A_AUTH={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
B_AUTH={'email':os.environ['QA_OTHER_EMAIL'],'password':os.environ['QA_OTHER_PASSWORD']}
assert A_AUTH['email']!=B_AUTH['email']
LABEL={'pending':'Chờ xác nhận','confirmed':'Đã xác nhận'}

def ids(orders):
    return [o['id'] for o in orders]

def history_key(order):
    return (datetime.fromisoformat(order['created_at'].replace('Z','+00:00')),uuid.UUID(order['id']).int)

def page_query(cursor=None,limit='10'):
    return {'limit':[limit]} if cursor is None else {'limit':[limit],'cursor':[cursor]}

def is_page(request,cursor=None,limit='10'):
    u=urlsplit(request.url)
    return request.method=='GET' and u.path==PAGE_PATH and parse_qs(u.query)==page_query(cursor,limit)

def response_for(cursor=None,limit='10'):
    return lambda response:is_page(response.request,cursor,limit)

def assert_page(response,expected,next_cursor):
    assert response.ok,response.status
    result=response.json()
    assert result['orders']==expected and result['next_cursor']==next_cursor
    return result

def history_page(context,cursor=None,limit='10'):
    params={'limit':limit}
    if cursor is not None:params['cursor']=cursor
    response=context.get('/api/v1/orders/page',params=params)
    assert response.ok,response.status
    return response.json()

def read_orders(context):
    return req(context,'GET','/orders')

def login_page(page,auth,expected,cursor):
    page.goto(web+'/#/account')
    page.get_by_label('Email',exact=True).fill(auth['email'])
    page.get_by_label('Mật khẩu',exact=True).fill(auth['password'])
    with page.expect_response(response_for(limit='2')) as response:
        page.get_by_role('button',name='Đăng nhập',exact=True).click()
    assert_page(response.value,expected,cursor)
    recent=page.locator('.recent-orders')
    rows=recent.locator('.line-item')
    expect(rows).to_have_count(len(expected))
    for i,order in enumerate(expected):
        row=rows.nth(i)
        expect(row.locator('strong')).to_have_text(order['code'])
        text=page.evaluate("o=>new Date(o.created_at).toLocaleDateString('vi-VN')+' · '+new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0}).format(o.total_vnd)+'₫'",order)
        expect(row.locator('small')).to_have_text(text+' · '+LABEL[order['status']])
        expect(row.get_by_role('link',name='Xem chi tiết',exact=True)).to_have_attribute('href','#/orders/'+order['id'])
    return recent

def minimal_recent_projection(page,expected):
    recent=page.locator('.recent-orders')
    rows=recent.locator('.line-item');expect(rows).to_have_count(len(expected))
    for i,order in enumerate(expected):
        row=rows.nth(i)
        formatted=page.evaluate("o=>new Date(o.created_at).toLocaleDateString('vi-VN')+' · '+new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0}).format(o.total_vnd)+'₫'",order)
        summary=formatted+' · '+LABEL[order['status']]
        expect(row.locator('strong')).to_have_text(order['code'])
        expect(row.locator('small')).to_have_text(summary)
        detail=row.get_by_role('link',name='Xem chi tiết',exact=True)
        expect(detail).to_have_attribute('href','#/orders/'+order['id'])
        assert ' '.join(row.inner_text().split())==' '.join((order['code']+' '+summary+' Xem chi tiết').split())
        assert row.locator('strong').count()==1 and row.locator('small').count()==1 and row.locator('a').count()==1
        assert row.locator('button,input,textarea,select,img,svg,iframe,canvas,dl,table,[role=alert]').count()==0
        assert row.locator('a[href^="#/orders/"]').count()==1
    assert recent.locator('.line-item a').count()==len(expected)
    return recent

def recent_projection_keyboard(page,expected,cursor,reads,writes,errors):
    # Preserve the original canonical list and pagination lane. This is a
    # separate genuine Account revisit and direct owned detail/Back check.
    before=list(reads);extra_writes=[]
    def observe_recent(request):
        path=urlsplit(request.url).path
        if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
            extra_writes.append((request.method,path))
    page.on('request',observe_recent)
    try:
        with page.expect_response(response_for(limit='2')) as recent_response:
            page.goto(web+'/#/account')
        assert recent_response.value.status==200
        assert_page(recent_response.value,expected,cursor)
        panel=minimal_recent_projection(page,expected)
        selected=expected[0]
        route=web+'/#/orders/'+selected['id']
        detail_path='/api/v1/orders/'+selected['id']
        detail=panel.locator('.line-item').first.get_by_role('link',name='Xem chi tiết',exact=True)
        detail.focus();expect(detail).to_be_focused()
        with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==detail_path) as actual_detail:
            page.keyboard.press('Enter')
        assert actual_detail.value.status==200 and actual_detail.value.json()==selected
        expect(page).to_have_url(route)
        expect(page.get_by_role('heading',name=selected['code'],level=1,exact=True)).to_be_visible()
        expect(page.locator('.order-status-hero .parent-status')).to_have_text(LABEL[selected['status']])
        total=page.evaluate("o=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(o.total_vnd)",selected)
        expect(page.locator('.order-commercial-summary .summary-total dd')).to_have_text(total)
        with page.expect_response(response_for(limit='2')) as returned:
            page.go_back()
        assert returned.value.status==200
        assert_page(returned.value,expected,cursor)
        expect(page).to_have_url(web+'/#/account')
        minimal_recent_projection(page,expected)
        assert reads==before+[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query(limit='2'))]
        assert not extra_writes and not writes and not errors
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'PASS ACC-ORD-002 {page.viewport_size["width"]}: actual newest two minimal Account rows, exact keyboard owned detail, browser Back canonical limit2 same projection, no write',flush=True)
    finally:page.remove_listener('request',observe_recent)

def rows_match(page,expected,foreign):
    rows=page.locator('.order-list>li')
    expect(rows).to_have_count(len(expected))
    for i,order in enumerate(expected):
        row=rows.nth(i)
        expect(row.locator('div').first.locator('strong')).to_have_text(order['code'])
        date=page.evaluate("o=>new Intl.DateTimeFormat('vi-VN',{dateStyle:'medium'}).format(new Date(o.created_at))",order)
        expect(row.locator('div').first.locator('small')).to_have_text('Đơn hàng · '+date)
        expect(row.locator('div').first.locator('p')).to_have_text(' · '.join(l['name'] for l in order['items']))
        # The row's fulfillment state is independent of its parent-order state.
        expect(row.locator('div').nth(1).get_by_text(LABEL[order['status']],exact=True)).to_be_visible()
        price=page.evaluate("o=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(o.total_vnd)",order)
        expect(row.locator('div').filter(has=page.get_by_text('Tổng cộng',exact=True)).locator('strong')).to_have_text(price)
        expect(row.get_by_role('link',name='Xem đơn →',exact=True)).to_have_attribute('href','#/orders/'+order['id'])
    # Check all rendered navigation targets, including any hidden or duplicated row.
    actual=rows.locator('a[href^="#/orders/"]').evaluate_all("es=>es.map(e=>e.getAttribute('href'))")
    assert actual==['#/orders/'+i for i in ids(expected)] and len(set(actual))==len(actual)
    for order in foreign:
        expect(page.locator('.gr-commerce')).not_to_contain_text(order['code'])
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')

def assert_no_prior_owner_projection(page,orders):
    main=page.locator('#grip-main')
    expect(main).to_be_visible()
    assert main.evaluate("""(host,prior)=>{
      const text=host.innerText,links=new Set(prior.map(o=>'#/orders/'+o.id));
      return !prior.some(o=>text.includes(o.code))&&![...host.querySelectorAll('a[href]')].some(a=>links.has(a.getAttribute('href')));
    }""",[{'code':o['code'],'id':o['id']} for o in orders]),'Former owner code or detail navigation remained visible'

LOGOUT_NATIVE={
    720:('838:1453','Screen-Login-&-Security-Default-Desktop-720__838-1453.svg','649a609ba121fcd2fa87efd7dd23daaa0b3cc173',40,300,640,72,'Bạn đang đăng nhập trên thiết bị này.'),
    390:('840:2195','Screen-Login-&-Security-Default-Mobile-390__840-2195.svg','b4d16fe34eacd3c565022ada48fe1e5f8dfa418f',24,306,342,76,'Thiết bị này'),
}
LOGOUT_HELPER='Kết thúc phiên trên thiết bị này.'
def logout_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/filename).write_bytes(data)
    return {'kind':kind,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}

def capture_logout_panel(browser,page,panel):
    old=page.viewport_size
    assert old['width'] in (390,1440) and old['height']==900
    width=720 if old['width']==1440 else 390
    node,filename,sha,x,y,w,h,source_help=LOGOUT_NATIVE[width]
    native={'width':width,'height':620}
    scroll_before=page.evaluate('()=>({x:scrollX,y:scrollY})')
    assert urlsplit(page.url).fragment=='/account/security'
    try:
        page.set_viewport_size(native)
        assert page.viewport_size==native and page.evaluate('devicePixelRatio')==1
        expect(panel).to_have_count(1);expect(panel).to_be_visible()
        expect(panel.get_by_role('heading',name='Đăng xuất',level=3,exact=True)).to_be_visible()
        expect(panel.locator('p')).to_have_text(LOGOUT_HELPER)
        action=panel.get_by_role('button',name='Đăng xuất',exact=True)
        expect(action).to_have_count(1);expect(action).to_be_enabled()
        safe='Đăng xuất '+LOGOUT_HELPER+' Đăng xuất'
        assert ' '.join(panel.inner_text().split())==safe
        assert panel.evaluate("""e=>e.children.length===2 && e.children[0].tagName==='DIV' &&
          e.children[0].children.length===2 && e.children[0].children[0].tagName==='H3' &&
          e.children[0].children[1].tagName==='P' && e.children[1].tagName==='BUTTON' &&
          !e.querySelector('input,textarea,select,a,img,svg,iframe,canvas,[contenteditable]')""")
        panel.scroll_into_view_if_needed()
        box=panel.bounding_box();button_box=action.bounding_box()
        assert box and button_box and box['width']>0 and box['height']>0
        assert 0<=box['x'] and 0<=box['y'] and box['x']+box['width']<=width and box['y']+box['height']<=620
        assert box['x']<=button_box['x'] and box['y']<=button_box['y']
        assert button_box['x']+button_box['width']<=box['x']+box['width'] and button_box['y']+button_box['height']<=box['y']+box['height']
        assert panel.evaluate("""e=>{const r=e.getBoundingClientRect();return [...e.parentElement.children].every(n=>{
            if(n===e)return true;const b=n.getBoundingClientRect();return !(b.width>0&&b.height>0&&b.left<r.right&&b.right>r.left&&b.top<r.bottom&&b.bottom>r.top);});}""")
        # Strict rounded interior hit, not transparent clipped corners. All
        # semantic text ranges lie within this generic panel and its leaves.
        assert panel.evaluate("""e=>{
          const r=e.getBoundingClientRect(),s=getComputedStyle(e),inset=Math.max(5,parseFloat(s.borderTopLeftRadius)+1);
          const at=[[r.x+inset,r.y+inset],[r.x+r.width/2,r.y+r.height/2],[r.right-inset,r.bottom-inset]];
          return inset*2<Math.min(r.width,r.height)&&at.every(([x,y])=>e.contains(document.elementFromPoint(x,y)))&&
            [...e.querySelectorAll('h3,p,button')].every(n=>{const b=n.getBoundingClientRect(),t=document.createRange();t.selectNodeContents(n);
              const rects=[...t.getClientRects()];return rects.length>0&&rects.every(q=>q.left>=b.left-0.5&&q.right<=b.right+0.5&&q.top>=b.top-0.5&&q.bottom<=b.bottom+0.5&&q.left>=r.left&&q.right<=r.right&&q.top>=r.top&&q.bottom<=r.bottom);});
        }""")
        assert action.evaluate("""e=>{const r=e.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e}""")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        scroll=page.evaluate('window.scrollY')
        source=Path(__file__).resolve().parents[2]/'figma/02-module-account/public-account-continuity'/filename
        raw=source.read_bytes()
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha
        svg=ET.fromstring(raw)
        assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,620)
        assert any(r.attrib.get('x')==str(x) and r.attrib.get('y')==str(y) and r.attrib.get('width')==str(w) and
                   r.attrib.get('height')==str(h) and r.attrib.get('rx')=='8' and r.attrib.get('fill')=='#F7F3ED'
                   for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect')
        context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=context.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':620}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
        finally:context.close()
        assert panel.bounding_box()==box and action.bounding_box()==button_box and page.evaluate('window.scrollY')==scroll
        assert ' '.join(panel.inner_text().split())==safe
        actual_png=panel.screenshot(animations='disabled')
        assert panel.bounding_box()==box and page.evaluate('window.scrollY')==scroll
        captures=[logout_png(node,'source-logout-panel',source_png),logout_png(node,'actual-logout-panel',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,'route':'/#/account/security',
                  'fixture':'existing signed-in synthetic owner immediately before genuine sign-out',
                  'state':'current authenticated session, generic logout available',
                  'commit':os.environ.get('GITHUB_SHA'),'source_crop':{'x':x,'y':y,'width':w,'height':h},
                  'actual_crop':box,'actual_scroll_y':scroll,
                  'metrics':{'button':button_box,'panel_background':panel.evaluate('e=>getComputedStyle(e).backgroundColor'),
                             'button_background':action.evaluate('e=>getComputedStyle(e).backgroundColor'),
                             'button_border':action.evaluate('e=>getComputedStyle(e).borderTopWidth'),
                             'focus_visible':action.evaluate("e=>e.matches(':focus-visible')")},
                  'screenshots':captures,'copy':{'source_title':'Phiên hiện tại','source_helper':source_help,
                             'actual_title':'Đăng xuất','actual_helper':LOGOUT_HELPER,'action':'Đăng xuất'},
                  'scope':'generic current authenticated logout panel only, source title/helper/text link versus actual secondary bordered button explicit residual; no password/credential/identity/neighbor/whole-frame parity'}
        (Path.cwd()/(node.replace(':','-')+'-logout-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('ACCOUNT_LOGOUT_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
    finally:
        page.set_viewport_size(old)
        page.evaluate('s=>window.scrollTo(s.x,s.y)',scroll_before)

def switch_same_browser(browser,page,prior,foreign,oldest,reads,writes,errors):
    # Same browser context throughout. Allow normal authentication operations
    # but never order, review or other business mutations during the switch.
    context=page.context
    start=len(reads);session_writes=[]
    def observe_session(request):
        path=urlsplit(request.url).path
        if path.startswith('/api/v1/') and request.method not in ('GET','HEAD','OPTIONS'):
            session_writes.append((request.method,path))
    def auth_response(path,method):
        return lambda response:urlsplit(response.url).path==path and response.request.method==method
    page.on('request',observe_session)
    page.goto(web+'/#/account/security')
    expect(page.get_by_role('heading',name='Đăng nhập & bảo mật',level=1,exact=True)).to_be_visible()
    signout=page.locator('.panel').filter(has=page.get_by_role('heading',name='Đăng xuất',level=3,exact=True))
    original_viewport=page.viewport_size
    capture_logout_panel(browser,page,signout)
    assert page.viewport_size==original_viewport and not session_writes and not writes and not errors
    with page.expect_response(auth_response('/api/v1/auth/session','DELETE')) as logout:
        signout.get_by_role('button',name='Đăng xuất',exact=True).click()
    assert logout.value.status==204
    expect(page).to_have_url(web+'/#/account/sign-in')
    expect(page.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
    assert_no_prior_owner_projection(page,prior)
    # Observe actual rendered stale owner projections throughout the guest/B
    # transitions, without recording any order, credential or cookie values.
    page.evaluate("""prior=>{
      const main=document.querySelector('#grip-main');
      const codes=prior.map(o=>o.code),links=new Set(prior.map(o=>'#/orders/'+o.id));
      let stale=false;
      const check=()=>{
        const text=main.innerText;
        if(codes.some(code=>text.includes(code))||[...main.querySelectorAll('a[href]')].some(a=>links.has(a.getAttribute('href'))))stale=true;
      };
      const observer=new MutationObserver(check);
      observer.observe(main,{childList:true,subtree:true,characterData:true,attributes:true});
      check();
      window.__qaPriorOwnerProjection={finish:()=>{check();observer.disconnect();return stale}};
    }""",[{'code':o['code'],'id':o['id']} for o in prior])
    with page.expect_response(response_for()) as guest:
        page.goto(web+'/#/orders')
    assert guest.value.status==200
    assert_page(guest.value,[],None)
    expect(page.get_by_role('heading',name='Đơn hàng của tôi',level=1,exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Bạn chưa có đơn hàng',exact=True)).to_be_visible()
    expect(page.locator('.order-list>li')).to_have_count(0)
    expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
    assert_no_prior_owner_projection(page,prior)
    # The former owner's exact route cannot reopen private detail after logout.
    denied_path='/api/v1/orders/'+oldest['id']
    with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==denied_path) as denied:
        page.goto(web+'/#/orders/'+oldest['id'])
    assert denied.value.status==404
    expect(page.get_by_role('heading',name='Chưa tải được đơn hàng',level=1,exact=True)).to_be_visible()
    expect(page.locator('.order-commercial-summary')).to_have_count(0)
    assert_no_prior_owner_projection(page,prior)
    # Actual B login into the same context, not another clean browser. The
    # exact owner-bound Account overview and canonical list must both be B1.
    with page.expect_response(auth_response('/api/v1/auth/login','POST')) as switched:
        recent_list=login_page(page,B_AUTH,foreign,None)
    assert switched.value.status==200 and switched.value.json()['email'].casefold()==B_AUTH['email'].casefold()
    assert page.context is context
    assert_no_prior_owner_projection(page,prior)
    with page.expect_response(response_for()) as current:
        recent_list.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
    assert current.value.status==200
    assert_page(current.value,foreign,None)
    rows_match(page,foreign,prior)
    expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
    assert_no_prior_owner_projection(page,prior)
    assert page.evaluate("""()=>{const guard=window.__qaPriorOwnerProjection;if(!guard)return false;const stale=guard.finish();delete window.__qaPriorOwnerProjection;return !stale}"""),'Prior owner projection appeared after logout or observer lost'
    assert reads[start:]==[(PAGE_PATH,page_query()),(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query())]
    assert session_writes==[('DELETE','/api/v1/auth/session'),('POST','/api/v1/auth/login')]
    assert not writes and not errors
    page.remove_listener('request',observe_session)
    print(f'PASS ORD-PUB-ACC-001 {page.viewport_size["width"]}: same browser A sign-out, guest empty and old detail denied, B own recent/list only, no former-owner projection or business mutation',flush=True)


def observe(page):
    reads=[];writes=[];errors=[]
    def request(r):
        u=urlsplit(r.url)
        if r.method=='GET' and u.path in ('/api/v1/orders',PAGE_PATH):
            reads.append((u.path,parse_qs(u.query)))
        if r.method not in ('GET','HEAD','OPTIONS') and u.path.startswith('/api/v1/') and (
                '/orders' in u.path or '/reviews' in u.path or '/returns' in u.path):
            writes.append((r.method,u.path))
    page.on('request',request)
    page.on('pageerror',lambda e:errors.append(str(e)))
    return reads,writes,errors

with sync_playwright() as pw:
    # Separate real sessions; fixture requests are not counted as browser reads.
    staff=pw.request.new_context(base_url=web)
    owner=pw.request.new_context(base_url=web)
    other=pw.request.new_context(base_url=web)
    assert staff.post('/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    assert owner.post('/api/v1/auth/login',data=A_AUTH).ok
    assert other.post('/api/v1/auth/login',data=B_AUTH).ok
    assert read_orders(owner)==[] and read_orders(other)==[], 'Fresh synthetic owner histories required'
    pid,slug,name,vid,sku,pack_id=seed(staff)
    product='/admin/products/'+pid
    revision=req(staff,'GET',product+'/dimensions')['revision']
    req(staff,'PUT',product+'/typed-variants/'+vid,{
        'revision':revision,'price_vnd':120000,'stock':20,'active':True,'default_variant_id':vid})
    def place(context):
        items=[{'product_id':pid,'variant_id':vid,'quantity':1}]
        options=req(context,'GET','/checkout/options?zone=HCM')['options']
        service=next(o for o in options if o['id']=='hcm-delivery')
        assert service['method']=='delivery' and service['slots']
        quote_response=context.post('/api/v1/checkout/quote',data={
            'items':items,'zone':'HCM','option_id':service['id'],'slot':service['slots'][0]})
        assert quote_response.ok,quote_response.status
        quote=quote_response.json()
        assert quote['id'] and quote['snapshot']['total_vnd']==120000+service['fee_vnd']
        response=context.post('/api/v1/orders',headers={'Idempotency-Key':str(uuid.uuid4())},data={
            'items':items,'quote_id':quote['id'],'customer_name':'Synthetic History Buyer',
            'phone':'0900004321','delivery_address':'Synthetic local fixture only; do not ship',
            'payment_method':'cod'})
        assert response.status==201,response.status
        order=response.json()
        assert order['status']=='pending' and order['total_vnd']==quote['snapshot']['total_vnd']
        assert order['payment_method']=='cod' and len(order['items'])==1
        line=order['items'][0]
        assert (line['product_id'],line['variant_id'],line['quantity'],line['sku'],line['name'],line['unit_price_vnd'])==(pid,vid,1,sku,name,120000)
        assert line['pack_details']['reference_id']==pack_id and line['pack_details']['quantity']==4
        assert order['checkout_snapshot']['total_vnd']==quote['snapshot']['total_vnd']
        return order

    # Interleave the foreign order below A's initial page boundary. This makes
    # the foreign-cursor check non-vacuous, without decoding the opaque cursor.
    created=[place(owner)]
    foreign_created=[place(other)]
    created.extend(place(owner) for _ in range(11))
    assert len(set(ids(created)+ids(foreign_created)))==13
    # Exercise historical localization on an older order without touching inventory.
    oldest=min(created,key=history_key)
    assert staff.patch('/api/v1/admin/orders/'+oldest['id'],data={'status':'confirmed'}).ok
    expected=read_orders(owner);foreign=read_orders(other)
    assert ids(expected)==ids(sorted(created,key=history_key,reverse=True)) and ids(foreign)==ids(foreign_created)
    assert len(expected)==12 and len(foreign)==1 and expected[-1]['id']==oldest['id'] and expected[-1]['status']=='confirmed'
    assert all(o['status']=='pending' for o in expected[:-1]+foreign)
    assert history_key(foreign[0])<history_key(expected[9]),'Foreign order must lie below the initial boundary'
    recent=history_page(owner,limit='2')
    assert recent['orders']==expected[:2] and isinstance(recent['next_cursor'],str) and recent['next_cursor']
    first=history_page(owner)
    assert first['orders']==expected[:10] and isinstance(first['next_cursor'],str) and first['next_cursor']
    cursor=first['next_cursor']
    assert history_page(owner,cursor)=={'orders':expected[10:],'next_cursor':None}
    assert history_page(other)=={'orders':foreign,'next_cursor':None}
    assert history_page(other,cursor)=={'orders':foreign,'next_cursor':None}
    assert owner.get('/api/v1/orders/'+foreign[0]['id']).status==404
    assert other.get('/api/v1/orders/'+expected[-1]['id']).status==404

    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        page=browser.new_page(viewport={'width':width,'height':900},locale='vi-VN')
        page.set_default_timeout(15000)
        reads,writes,errors=observe(page)
        recent_list=login_page(page,A_AUTH,expected[:2],recent['next_cursor'])
        assert reads==[(PAGE_PATH,page_query(limit='2'))],reads
        with page.expect_response(response_for()) as response:
            recent_list.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert_page(response.value,expected[:10],cursor)
        expect(page.get_by_role('heading',name='Đơn hàng của tôi',level=1,exact=True)).to_be_visible()
        rows_match(page,expected[:10],foreign)
        assert reads==[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query())],reads

        # Fail exactly one real continuation request; preserve the ten displayed
        # rows and authoritative opaque cursor. Retry follows the actual backend.
        failed=[]
        pattern=re.compile(r'/api/v1/orders/page(?:\?.*)?$')
        def one_failure(route):
            if not failed and is_page(route.request,cursor):
                failed.append(parse_qs(urlsplit(route.request.url).query))
                route.fulfill(status=503,json={'error':'QA continuation temporarily unavailable'})
            else:
                route.continue_()
        page.route(pattern,one_failure)
        with page.expect_response(response_for(cursor)) as rejected:
            page.get_by_role('button',name='Xem thêm đơn hàng',exact=True).click()
        assert rejected.value.status==503 and failed==[page_query(cursor)]
        warning=page.locator('.gr-commerce>p.error[role="alert"]')
        expect(warning).to_be_visible()
        retry=page.get_by_role('button',name='Thử tải thêm đơn hàng',exact=True)
        expect(retry).to_be_enabled()
        rows_match(page,expected[:10],foreign)
        page.unroute(pattern,one_failure)
        with page.expect_response(response_for(cursor)) as continued:
            retry.click()
        assert_page(continued.value,expected[10:],None)
        rows_match(page,expected,foreign)
        expect(warning).to_have_count(0)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        expect(page.get_by_role('button',name='Thử tải thêm đơn hàng',exact=True)).to_have_count(0)
        wanted=[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query()),(PAGE_PATH,page_query(cursor)),(PAGE_PATH,page_query(cursor))]
        assert reads==wanted,reads

        page.locator('.order-list>li').last.get_by_role('link',name='Xem đơn →',exact=True).click()
        expect(page).to_have_url(web+'/#/orders/'+oldest['id'])
        expect(page.get_by_role('heading',name=oldest['code'],level=1,exact=True)).to_be_visible()
        expect(page.locator('.order-status-hero').get_by_text('Đã xác nhận',exact=True)).to_be_visible()
        total=page.evaluate("o=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND',maximumFractionDigits:0}).format(o.total_vnd)",expected[-1])
        expect(page.locator('.order-commercial-summary .summary-total dd')).to_have_text(total)
        with page.expect_response(response_for()) as back:
            page.get_by_role('link',name='← Đơn hàng của tôi',exact=True).click()
        assert_page(back.value,expected[:10],cursor)
        rows_match(page,expected[:10],foreign)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_be_enabled()
        assert reads==wanted+[(PAGE_PATH,page_query())],reads
        assert not writes and not errors,(writes,errors)
        recent_projection_keyboard(page,expected[:2],recent['next_cursor'],reads,writes,errors)
        switch_same_browser(browser,page,expected,foreign,oldest,reads,writes,errors)
        page.close()

        # A different browser context/account must see only its own order;
        # opening A's exact older order directly must still be forbidden.
        page=browser.new_page(viewport={'width':width,'height':900},locale='vi-VN')
        page.set_default_timeout(15000)
        reads,writes,errors=observe(page)
        recent_list=login_page(page,B_AUTH,foreign,None)
        with page.expect_response(response_for()) as response:
            recent_list.get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert_page(response.value,foreign,None)
        rows_match(page,foreign,expected)
        expect(page.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        denied_path='/api/v1/orders/'+oldest['id']
        with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path==denied_path) as denied:
            page.goto(web+'/#/orders/'+oldest['id'])
        assert denied.value.status==404
        expect(page.get_by_role('heading',name='Chưa tải được đơn hàng',level=1,exact=True)).to_be_visible()
        expect(page.locator('.order-commercial-summary')).to_have_count(0)
        expect(page.locator('.gr-commerce')).not_to_contain_text(oldest['code'])
        assert reads==[(PAGE_PATH,page_query(limit='2')),(PAGE_PATH,page_query())],reads
        assert not writes and not errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(writes,errors)
        page.close()
        print(f'PASS positive history {width}: actual own 2/10/2 ordered rows, same opaque cursor retry after 503, bounded back, foreign account own1/no continuation, direct cross-owner denial, no browser order/review writes',flush=True)

    assert read_orders(owner)==expected and read_orders(other)==foreign
    browser.close();staff.dispose();owner.dispose();other.dispose()
