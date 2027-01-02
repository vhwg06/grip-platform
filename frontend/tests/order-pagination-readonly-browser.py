"""Read-only real empty own history + Account projection; never creates an Order or Review."""
import os, shutil, json, hashlib
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(u).hostname in ('127.0.0.1','localhost') for u in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
EMPTY_NATIVE={
    720:('967:5025','Screen-My-Orders-Empty-Desktop-720__967-5025.svg','2ff3fdbc32c679e3b6b430edafafc5db507a91b8',64,180,592,308,224,444,190),
    390:('967:5026','Screen-My-Orders-Empty-Mobile-390__967-5026.svg','fafe870cbac10e18b571d3a30084b0cec8e56919',24,172,342,340,264,468,208),
}
EMPTY_TITLE='Bạn chưa có đơn hàng'
EMPTY_HELP='Đơn hàng mới sẽ xuất hiện tại đây.'
EMPTY_ACTION='Khám phá sản phẩm'
def empty_png(node,kind,data):
    assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
    filename=node.replace(':','-')+'-'+kind+'.png'
    (Path.cwd()/filename).write_bytes(data)
    return {'kind':kind,'filename':filename,'sha256':hashlib.sha256(data).hexdigest(),
            'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')]}
def capture_empty_orders(browser,p):
    old=p.viewport_size;width=720 if old['width']==1440 else 390
    assert old['height']==900 and old['width'] in (390,1440)
    node,filename,sha,x,y,w,h,panel_h,cta_y,cta_w=EMPTY_NATIVE[width]
    native={'width':width,'height':760}
    source=Path(__file__).resolve().parents[2]/'figma/06-module-order/public-order-access-find-and-re-enter'/filename
    raw=source.read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha
    svg=ET.fromstring(raw)
    assert (int(svg.attrib['width']),int(svg.attrib['height']))==(width,760)
    rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=='rect']
    assert any(r.get('x')==str(x) and r.get('y')==str(y) and r.get('width')==str(w) and r.get('height')==str(panel_h) and r.get('rx')=='12' and r.get('fill')=='#F1ECE4' for r in rects)
    assert any(r.get('x')==str(x) and r.get('y')==str(cta_y) and r.get('width')==str(cta_w) and r.get('height')=='44' and r.get('fill')=='#805F24' for r in rects)
    assert urlsplit(p.url).fragment=='/orders'
    try:
        p.set_viewport_size(native)
        assert p.evaluate('devicePixelRatio')==1
        panel=p.locator('.gr-commerce .empty').filter(has=p.get_by_role('heading',name=EMPTY_TITLE,exact=True))
        expect(panel).to_have_count(1);expect(panel).to_be_visible()
        heading=panel.get_by_role('heading',name=EMPTY_TITLE,exact=True)
        help_text=panel.get_by_text(EMPTY_HELP,exact=True)
        cta=panel.get_by_role('link',name=EMPTY_ACTION,exact=True)
        expect(heading).to_be_visible();expect(help_text).to_be_visible();expect(cta).to_be_visible()
        expect(cta).to_have_attribute('href','#/catalog')
        assert ' '.join(panel.inner_text().split())==EMPTY_TITLE+' '+EMPTY_HELP+' '+EMPTY_ACTION
        assert panel.locator('h2').count()==1 and panel.locator('p').count()==1 and panel.locator('a').count()==1
        assert panel.locator('button,input,textarea,select,img,svg,iframe,canvas,[role=alert]').count()==0
        assert p.locator('.order-list').count()==0
        expect(p.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        panel.scroll_into_view_if_needed()
        box=panel.bounding_box();button_box=cta.bounding_box()
        assert box and button_box and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width and box['y']+box['height']<=760
        assert button_box['x']>=box['x'] and button_box['y']>=box['y'] and button_box['x']+button_box['width']<=box['x']+box['width'] and button_box['y']+button_box['height']<=box['y']+box['height']
        assert panel.evaluate("""(e)=>{
          const r=e.getBoundingClientRect();
          return [[r.x+5,r.y+5],[r.x+r.width/2,r.y+r.height/2],[r.right-5,r.bottom-5]].every(([x,y])=>{
            const hit=document.elementFromPoint(x,y);return !!hit&&(hit===e||e.contains(hit))
          });
        }""")
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        metrics={'panel':box,'heading':heading.bounding_box(),'help':help_text.bounding_box(),'action':button_box,
                 'panelBackground':panel.evaluate('(e)=>getComputedStyle(e).backgroundColor'),
                 'actionBackground':cta.evaluate('(e)=>getComputedStyle(e).backgroundColor'),
                 'actionFocusVisible':cta.evaluate("(e)=>e.matches(':focus-visible')")}
        scroll=p.evaluate('window.scrollY')
        source_context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
        try:
            sp=source_context.new_page();sp.goto(source.as_uri())
            assert sp.locator('svg').bounding_box()=={'x':0,'y':0,'width':width,'height':760}
            source_png=sp.screenshot(clip={'x':x,'y':y,'width':w,'height':h},animations='disabled')
        finally:source_context.close()
        assert ' '.join(panel.inner_text().split())==EMPTY_TITLE+' '+EMPTY_HELP+' '+EMPTY_ACTION
        assert panel.bounding_box()==box and p.evaluate('window.scrollY')==scroll
        actual_png=panel.screenshot(animations='disabled')
        assert p.evaluate('window.scrollY')==scroll
        screenshots=[empty_png(node,'source-empty-orders',source_png),empty_png(node,'actual-empty-orders',actual_png)]
        evidence={'node':node,'source_blob':sha,'viewport':native,'dpr':1,'route':'/#/orders',
                  'fixture':'signed-in local synthetic owner with empty canonical history','state':'empty history, no continuation',
                  'commit':os.environ.get('GITHUB_SHA'),'source_crop':{'x':x,'y':y,'width':w,'height':h},
                  'actual_crop':box,'actual_scroll_y':scroll,'metrics':metrics,'screenshots':screenshots,
                  'copy':{'actual_title':EMPTY_TITLE,'actual_helper':EMPTY_HELP,'actual_action':EMPTY_ACTION},
                  'scope':'relative empty panel and catalogue CTA only; source icon/count tile/guest helper/external CTA differ from actual internal CTA; no full-frame claim'}
        (Path.cwd()/(node.replace(':','-')+'-empty-native.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('EMPTY_ORDERS_NATIVE '+json.dumps(evidence,separators=(',',':')),flush=True)
    finally:p.set_viewport_size(old)

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        p=browser.new_page(viewport={'width':width,'height':900},device_scale_factor=1);p.set_default_timeout(15000)
        reads=[];mutations=[];errors=[]
        def observe(req):
            u=urlsplit(req.url)
            if req.method=='GET' and u.path in ('/api/v1/orders','/api/v1/orders/page'):reads.append((u.path,parse_qs(u.query)))
            if req.method not in ('GET','HEAD','OPTIONS') and ('/orders' in u.path or '/reviews' in u.path):mutations.append((req.method,u.path))
        p.on('request',observe);p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(web+'/#/account')
        p.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
        p.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=2' in r.url and r.request.method=='GET') as recent:
            p.get_by_role('button',name='Đăng nhập',exact=True).click()
        assert recent.value.ok and recent.value.json()=={'orders':[],'next_cursor':None}
        expect(p.locator('.recent-orders').get_by_text('Bạn chưa có đơn hàng.',exact=True)).to_be_visible()
        assert reads==[('/api/v1/orders/page',{'limit':['2']})],reads
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=10' in r.url and r.request.method=='GET') as listing:
            p.locator('.recent-orders').get_by_role('link',name='Xem đơn hàng của tôi',exact=True).click()
        assert listing.value.ok and listing.value.json()=={'orders':[],'next_cursor':None}
        expect(p.get_by_role('heading',name='Bạn chưa có đơn hàng',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        assert reads==[('/api/v1/orders/page',{'limit':['2']}),('/api/v1/orders/page',{'limit':['10']})],reads
        p.get_by_role('link',name='Tra cứu đơn hàng',exact=True).click()
        expect(p.get_by_role('heading',name='Theo dõi đơn hàng',exact=True)).to_be_visible();count=len(reads)
        expect(p.get_by_label('Mã đơn hàng')).to_be_visible();assert len(reads)==count
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=10' in r.url and r.request.method=='GET') as back:
            p.get_by_role('link',name='← Đơn hàng của tôi',exact=True).click()
        assert back.value.ok;expect(p.get_by_role('heading',name='Bạn chưa có đơn hàng',exact=True)).to_be_visible()
        count=len(reads);p.goto(web+'/#/account/delivery')
        expect(p.get_by_role('heading',name='Thông tin giao hàng',exact=True)).to_be_visible()
        expect(p.get_by_text('Bạn chưa lưu thông tin giao hàng.',exact=True)).to_be_visible()
        assert len(reads)==count
        with p.expect_response(lambda r:'/api/v1/orders/page?limit=2' in r.url and r.request.method=='GET') as returned:
            p.goto(web+'/#/account')
        assert returned.value.ok
        expect(p.locator('.recent-orders').get_by_text('Bạn chưa có đơn hàng.',exact=True)).to_be_visible()
        assert all(path=='/api/v1/orders/page' for path,_ in reads),reads
        assert [q['limit'][0] for _,q in reads]==['2','10','10','2'],reads
        assert not mutations and not errors and p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(mutations,errors)
        print(f'PASS readonly orders {width}: actual account limit2, canonical list limit10, no full GET, empty/no-more, tracking independent, back/overview reload bounded, nonoverview no history reads, no order/review writes',flush=True)
        # ACC-ORD-001: preserve the original sequence above, then test a
        # genuine keyboard Account entry into the canonical owned list and
        # its empty-state CTA under native source dimensions.
        original_reads=list(reads);extra_writes=[];catalog_page_reads=[]
        def observe_extra(req):
            u=urlsplit(req.url)
            if u.path=='/api/v1/catalog/products' and req.method=='GET':
                catalog_page_reads.append(parse_qs(u.query))
            if u.path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS'):
                extra_writes.append(req)
        p.on('request',observe_extra)
        entry=p.locator('.recent-orders').get_by_role('link',name='Xem đơn hàng của tôi',exact=True)
        expect(entry).to_have_attribute('href','#/orders')
        entry.focus();expect(entry).to_be_focused()
        with p.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/orders/page' and parse_qs(urlsplit(r.url).query)=={'limit':['10']} and r.request.method=='GET') as keyboard_list:
            p.keyboard.press('Enter')
        assert keyboard_list.value.status==200 and keyboard_list.value.json()=={'orders':[],'next_cursor':None}
        expect(p).to_have_url(web+'/#/orders')
        expect(p.get_by_role('heading',name=EMPTY_TITLE,exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Xem thêm đơn hàng',exact=True)).to_have_count(0)
        capture_empty_orders(browser,p)
        assert p.viewport_size=={'width':width,'height':900}
        cta=p.locator('.gr-commerce .empty').get_by_role('link',name=EMPTY_ACTION,exact=True)
        expect(cta).to_have_attribute('href','#/catalog')
        cta.focus();expect(cta).to_be_focused()
        def empty_cart():
            # Built frontend: the actual Header derives its badge/label from
            # cartCount; cart.ts persists the validated state on subscription.
            cart=p.locator('header a.cart')
            return cart.count()==1 and cart.get_attribute('aria-label')=='Giỏ hàng' and cart.locator('.badge').count()==0 and p.evaluate("""()=>{
                try{
                    const raw=localStorage.getItem('grip.commerce.v1');
                    if(raw===null)return false;
                    const state=JSON.parse(raw);
                    return Array.isArray(state.cart)&&state.cart.length===0;
                }catch{return false;}
            }""")
        assert empty_cart()
        # Before the actual catalogue action, no non-GET API calls at all.
        assert not extra_writes and not mutations and not errors and not catalog_page_reads, {
            'pre_catalog_nonget':len(extra_writes),'order_review_mutations':len(mutations),'page_errors':len(errors),'catalog_reads':len(catalog_page_reads)}
        PRICE='/api/v1/promotions/catalog-prices';ELIGIBILITY='/api/v1/cart/eligibility'
        QUERY={'page':['1'],'limit':['12'],'sort':['relevant'],'category':['Ghế băng']}
        catalog_responses=[]
        def observe_catalog_response(response):
            path=urlsplit(response.url).path
            if response.request.method=='POST' and path in (PRICE,ELIGIBILITY):
                catalog_responses.append(response)
        p.on('response',observe_catalog_response)
        # These two POST contracts are business read-only, NOT a generic
        # exception for POST: catalog-prices executes a READ ONLY SQL
        # transaction and eligibility only SELECTs availability (no reserve).
        with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==PRICE) as price_response:
            with p.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/catalog/products' and parse_qs(urlsplit(r.url).query)==QUERY) as catalog_page:
                p.keyboard.press('Enter')
        assert catalog_page.value.status==200
        catalog_data=catalog_page.value.json()
        models=catalog_data['items'];assert catalog_data['page']==1 and 0<len(models)<=12
        assert all(m['category']=='Ghế băng' and isinstance(m['variant_count'],int) and m['variant_count']>=1 and isinstance(m['id'],str) and m['id'] and isinstance(m['default_variant_id'],str) and m['default_variant_id'] for m in models)
        expected_prices=[{'product_id':m['id'],'variant_id':m['default_variant_id']} for m in models]
        direct=Counter((m['id'],m['default_variant_id']) for m in models if m['variant_count']==1)
        assert len({(m['id'],m['default_variant_id']) for m in models})==len(models)
        expect(p).to_have_url(web+'/#/catalog')
        expect(p.get_by_role('heading',name='Ghế băng',exact=True)).to_be_visible()
        expect(p.locator('.catalog-card').first).to_be_visible()
        expect(p.locator('.catalog-results .catalog-card')).to_have_count(len(models))
        # Every direct single-variant card issues exactly one real advisory.
        # Wait once (normal test timeout) for actual completed same-origin
        # fetch resources; actual pre-registered response listener still
        # checks exact count, HTTP status and body. No event race/retry/sleep.
        p.wait_for_function("""expected=>performance.getEntriesByType('resource').filter(e=>{
            const u=new URL(e.name);
            return u.origin===location.origin&&u.pathname==='/api/v1/cart/eligibility'&&e.initiatorType==='fetch'&&e.responseEnd>0;
        }).length>=expected""",arg=sum(direct.values()))
        assert reads==original_reads+[('/api/v1/orders/page',{'limit':['10']})]
        owned=p.request.get(web+'/api/v1/orders/page?limit=10')
        assert owned.status==200 and owned.json()=={'orders':[],'next_cursor':None}
        def body(req):
            try:return req.post_data_json
            except Exception:return None
        def classify(req,path):
            return req.method=='POST' and urlsplit(req.url).path==path
        def eligibility_pair(req):
            payload=body(req)
            if not isinstance(payload,dict) or set(payload)!={'product_id','variant_id','requested_qty'} or type(payload['requested_qty']) is not int or payload['requested_qty']!=1:
                return None
            product=payload['product_id'];variant=payload['variant_id']
            if not isinstance(product,str) or not product or not isinstance(variant,str) or not variant:return None
            return (product,variant)
        price_requests=[r for r in extra_writes if classify(r,PRICE)]
        eligibility_requests=[r for r in extra_writes if classify(r,ELIGIBILITY)]
        price_results=[r for r in catalog_responses if classify(r.request,PRICE)]
        eligibility_results=[r for r in catalog_responses if classify(r.request,ELIGIBILITY)]
        unknown=len(extra_writes)-len(price_requests)-len(eligibility_requests)
        exact_price_body=len(price_requests)==1 and body(price_requests[0])=={'items':expected_prices}
        exact_eligibility_body=Counter(eligibility_pair(r) for r in eligibility_requests)==direct
        exact_price_response=len(price_results)==1 and price_response.value.status==200 and price_results[0].status==200 and body(price_results[0].request)=={'items':expected_prices}
        exact_eligibility_response=Counter(eligibility_pair(r.request) for r in eligibility_results)==direct and all(r.status==200 for r in eligibility_results)
        cart_unchanged=empty_cart()
        diagnostics={'unknown_nonget':unknown,'order_review_mutations':len(mutations),'page_errors':len(errors),
                     'catalog_get_count':len(catalog_page_reads),'exact_catalog_get':catalog_page_reads==[QUERY],
                     'price_post_count':len(price_requests),'expected_price_posts':1,'price_body_exact':exact_price_body,'price_http200':exact_price_response,
                     'eligibility_post_count':len(eligibility_requests),'expected_eligibility_posts':sum(direct.values()),
                     'eligibility_body_exact':exact_eligibility_body,'eligibility_http200':exact_eligibility_response,'cart_unchanged':cart_unchanged}
        assert not unknown and not mutations and not errors and catalog_page_reads==[QUERY] and exact_price_body and exact_eligibility_body and exact_price_response and exact_eligibility_response and cart_unchanged,diagnostics
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'PASS ACC-ORD-001 {width}: genuine keyboard Account entry canonical limit10 empty/no continuation, native safe empty panel and real catalogue CTA, unchanged owner history/cart; exact read-only pricing/advisory POSTs only, no business writes',flush=True)
        p.remove_listener('response',observe_catalog_response)
        p.remove_listener('request',observe_extra)
        p.close()
    browser.close()
