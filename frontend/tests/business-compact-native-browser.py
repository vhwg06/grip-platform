"""Actual quote-only customer/staff visual stages at source-native viewport sizes.
Optional local screenshot/geometry artifacts are synthetic. No order, payment or outreach.
"""
import os, json, shutil, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
web=os.environ['GRIP_TEST_WEB'].rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
db=urlsplit(os.environ['DATABASE_URL'])
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (web,api))
assert db.hostname in ('127.0.0.1','localhost') and db.path.endswith('_test')
evidence=os.environ.get('GRIP_DEV_EVIDENCE')
if evidence: Path(evidence).mkdir(parents=True,exist_ok=True)
measurements={}
def measure(p,node,width,height,selectors):
    p.set_viewport_size({'width':width,'height':height});p.evaluate('window.scrollTo(0,0)')
    p.wait_for_timeout(200)
    result=p.evaluate("""selectors=>Object.fromEntries(Object.entries(selectors).map(([key,selector])=>[key,Array.from(document.querySelectorAll(selector)).map(e=>{
      const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),bg:s.backgroundColor,border:s.borderTopColor,fs:s.fontSize}
    })]))""",selectors)
    result['viewport']=[width,height];result['scroll']=p.evaluate('()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]')
    measurements[node]=result
    assert result['scroll'][0]<=width,(node,result['scroll'])
    # Direct native geometry assertions for public purpose/intake/submitted.
    def near(a,b,t=3):assert abs(a-b)<=t,(node,a,b,t)
    if node=='1105-423':
        c=result['context'][0];near(c['x'],64);near(c['y'],236);near(c['w'],832);near(c['h'],104)
        assert len(result['choices'])==2
        for i,choice in enumerate(result['choices']):
            near(choice['x'],64+i*432);near(choice['y'],380);near(choice['w'],400);near(choice['h'],184)
        for i,cta in enumerate(result['choice_ctas']):near(cta['x'],88+i*432);near(cta['y'],498);near(cta['w'],160);near(cta['h'],44)
        info=result['info'][0];near(info['x'],928);near(info['y'],236);near(info['h'],328)
    if node=='1105-431':
        c=result['context'][0];near(c['x'],24);near(c['y'],236);near(c['h'],104,8)
        for i,choice in enumerate(result['choices']):near(choice['y'],372+i*176,6);near(choice['h'],150)
        for i,cta in enumerate(result['choice_ctas']):near(cta['x'],40);near(cta['y'],468+i*176,8);near(cta['w'],100);near(cta['h'],40)
        info=result['info'][0];near(info['y'],740,6);near(info['h'],140)
    if node in ('1105-475','1105-542'):
        form=result['form'][0];near(form['x'],64);near(form['y'],236);near(form['w'],832);near(form['h'],700)
        assert len(result['fields'])==6 # actual preferred-contact field is retained in addition to reference fields
        near(result['fields'][0]['y'],334);near(result['fields'][0]['w'],784)
        assert result['fields'][3]['y']==result['fields'][4]['y'] and result['fields'][3]['x']<result['fields'][4]['x']
        near(result['cta'][0]['h'],44);assert result['cta'][0]['y']<=790
        near(result['info'][0]['x'],928);near(result['info'][0]['y'],236)
    if node in ('1105-510','1105-577'):
        assert len(result['fields'])==6
        first=result['fields'][0];near(first['x'],44);near(first['y'],330);near(first['w'],302);near(first['h'],72)
        assert result['cta'][0]['y']>result['fields'][-1]['y']+result['fields'][-1]['h']
        near(result['cta'][0]['w'],302);near(result['cta'][0]['h'],44)
        assert result['info'][0]['y']>=result['form'][0]['y']+result['form'][0]['h']
    if node=='1105-609':
        card=result['card'][0];near(card['x'],320);near(card['y'],180);near(card['w'],800);near(card['h'],380)
        near(result['cta'][0]['x'],344);near(result['cta'][0]['w'],220);near(result['cta'][0]['h'],44)
    if node=='1105-625':
        card=result['card'][0];near(card['x'],24);near(card['y'],170);near(card['w'],342);near(card['h'],480)
        near(result['cta'][0]['x'],48);near(result['cta'][0]['w'],294);near(result['cta'][0]['h'],44)
    if node=='1106-712':
        c=result['context'][0];near(c['x'],64);near(c['y'],220);near(c['w'],1312);near(c['h'],96)
        for i,panel in enumerate(result['panels']):
            near(panel['x'],64 if i==0 else 664);near(panel['y'],352);near(panel['w'],560 if i==0 else 712);near(panel['h'],690)
        near(result['search'][0]['h'],48);near(result['search'][0]['y'],456)
        near(result['options'][0]['h'],308)
        assert result['footer_cta'][0]['y']+result['footer_cta'][0]['h']<=height
    if node=='1106-720':
        # Legitimate UUID/request expansion, explicit variant/quantity/add,
        # summary and notes differ from static source; no forced clipping.
        assert result['context'][0]['h']<=130
        assert result['panels'][0]['y']<=390
        assert result['panels'][1]['y']>=result['panels'][0]['y']+result['panels'][0]['h']
        for panel in result['panels']:near(panel['x'],24);near(panel['w'],342)
        near(result['search'][0]['h'],44);near(result['options'][0]['h'],270)
        assert result['footer_cta'][0]['y']+result['footer_cta'][0]['h']<=height
        assert result['scroll'][1]<=1800 # baseline 2307 with real controls retained
    if node in ('1106-795','1106-815'):
        panel=result['panels'][0];near(panel['x'],64 if width==1440 else 24);near(panel['y'],236)
        near(panel['w'],832 if width==1440 else 342);near(panel['h'],430 if width==1440 else 500)
        c1,c2=result['ctas'];assert c1['y']+c1['h']<c2['y']
        near(c1['w'],190 if width==1440 else 294);near(c2['w'],200 if width==1440 else 294);near(c1['h'],44);near(c2['h'],44)
        assert c2['y']+c2['h']<=panel['y']+panel['h']
    if node=='1166-881':
        left,right=result['panels'];near(left['x'],64);near(right['x'],928);near(left['w'],832);near(right['w'],448)
        for panel in (left,right):near(panel['y'],236);near(panel['h'],430)
        cta=result['ctas'][0];near(cta['x'],88);near(cta['y'],542);near(cta['w'],200);near(cta['h'],44)
    if node=='1167-1248':
        left,right=result['panels'];near(left['x'],24);near(right['x'],24);near(left['w'],342);near(right['w'],342)
        near(left['y'],236);near(left['h'],500);near(right['y'],772);near(right['h'],430)
        cta=result['ctas'][0];near(cta['x'],48);near(cta['y'],562);near(cta['w'],294);near(cta['h'],44)
    if evidence:p.screenshot(path=str(Path(evidence)/(node+'.png')),full_page=True)
    print('MEASURE',node,json.dumps(result,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    broker=pw.request.new_context(base_url=api+'/')
    assert broker.post('auth/login',data={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}).ok
    org=broker.post('membership/businesses',data={'name':'Synthetic Workspace'});assert org.status==201
    biz=org.json()['id']
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    user=browser.new_page(viewport={'width':1440,'height':900});user.set_default_timeout(15000)
    errs=[];mutations=[]
    def watch(p):
        p.on('pageerror',lambda e:errs.append(str(e)))
        p.on('request',lambda r:mutations.append(r.url) if r.method=='POST' and (r.url.endswith('/api/v1/orders') or '/reviews' in r.url) else None)
    watch(user)
    def go(p,route):p.goto(web+'/#'+route)
    def h(p,name):return p.get_by_role('heading',name=name,exact=True)
    def btn(p,name):return p.get_by_role('button',name=name,exact=True)
    def public_fill():
        user.get_by_label('Nhu cầu chính').fill('Setup văn phòng 12 người')
        user.get_by_label('Yêu cầu chi tiết').fill('Có thể bổ sung sau khi GRIP liên hệ.')
        # Current type-specific input label differs.
        user.get_by_label('Không gian / mục đích sử dụng' if 'type=planning' in user.url else 'Sản phẩm quan tâm').fill('Văn phòng nhỏ')
        user.get_by_label('Số lượng / quy mô').fill('12 người')
        user.get_by_label('Ngân sách dự kiến').fill('Chưa cung cấp')
        user.get_by_label('Liên hệ ưu tiên').fill('Trao đổi trong ứng dụng')
    go(user,'/account/sign-in?returnTo=%2Fbusiness%2Fnew')
    user.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL']);user.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);btn(user,'Đăng nhập').click()
    expect(h(user,'Bắt đầu yêu cầu')).to_be_visible()
    public_select={'heading':'.business-heading','context':'.business-intake .business-context','choices':'.business-options .panel','choice_ctas':'.business-options .cta','info':'.business-intake .business-info'}
    measure(user,'1105-423',1440,980,public_select);measure(user,'1105-431',390,1120,public_select)
    user.get_by_role('link',name='Chọn Hỗ trợ đặt hàng').click();expect(h(user,'Hỗ trợ đặt hàng')).to_be_visible();public_fill()
    public_form={'heading':'.business-heading','form':'.business-form','fields':'.business-form .field,.business-form .intake-textarea','cta':'.business-form .intake-submit','info':'.business-info'}
    measure(user,'1105-542',1440,1080,public_form);measure(user,'1105-577',390,1300,public_form)
    user.get_by_role('link',name='Quay lại lựa chọn').click();user.get_by_role('link',name='Chọn Lên phương án').click();expect(h(user,'Lên phương án')).to_be_visible();public_fill()
    measure(user,'1105-475',1440,1080,public_form);measure(user,'1105-510',390,1300,public_form)
    btn(user,'Gửi yêu cầu').click();expect(h(user,'Đã tiếp nhận yêu cầu')).to_be_visible()
    rid=user.url.rsplit('/',1)[-1];path='business/requests/'+rid
    def own():
        r=broker.get(path);assert r.ok;return r.json()
    assert own()['request']['business_id']==biz and own()['handoff'] is None
    measure(user,'1105-609',1440,720,{'card':'.business-sent','cta':'.business-sent .cta'});measure(user,'1105-625',390,760,{'card':'.business-sent','cta':'.business-sent .cta'})
    staff=browser.new_page(viewport={'width':1440,'height':1320});staff.set_default_timeout(15000);watch(staff)
    go(staff,'/admin/business/'+rid);btn(staff,'Dùng mã thiết lập quản trị').click();staff.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN']);btn(staff,'Đăng nhập').click()
    expect(h(staff,'Phương án v1: Bản nháp')).to_be_visible()
    details=staff.locator('.request-context-details')
    expect(details).not_to_have_attribute('open','')
    details.locator('summary').click()
    expect(details).to_contain_text('Có thể bổ sung sau khi GRIP liên hệ.')
    expect(details).to_contain_text('Trao đổi trong ứng dụng')
    expect(details).to_contain_text('Chưa cung cấp')
    details.locator('summary').click()
    expect(details).not_to_have_attribute('open','')

    staff.get_by_label('Tóm tắt đề xuất').fill('Phương án văn phòng')
    staff.get_by_label('Ghi chú phương án').fill('Ưu tiên giao theo cùng một đợt.')
    select=staff.get_by_label('Phiên bản đang bán');select.select_option('moc/natural')
    staff.get_by_label('Số lượng',exact=True).fill('2');btn(staff,'Thêm vào đề xuất').click()
    options=select.locator('option').evaluate_all('es=>es.map(e=>e.value)')
    different=next(x for x in options if not x.startswith('moc/'))
    select.select_option(different);btn(staff,'Thêm vào đề xuất').click()
    expect(staff.locator('.proposal-line')).to_have_count(2)
    admin_builder={'heading':'.detail-title','context':'.biz-detail .context','panels':'.builder>.work-panel','search':'.catalog-picker input[type=search]','options':'.catalog-options','choice':'.catalog-choice','lines':'.proposal-line','footer':'.proposal-footer','footer_cta':'.proposal-footer button'}
    measure(staff,'1106-712',1440,1320,admin_builder);measure(staff,'1106-720',390,1540,admin_builder)
    btn(staff,'Lưu đề xuất nháp').click();expect(h(staff,'Phương án v1: Đã lưu')).to_be_visible();assert own()['proposals']==[]
    admin_confirm={'heading':'.detail-title','panels':'.confirmation-panel','actions':'.stage-actions','ctas':'.stage-actions button'}
    measure(staff,'1106-795',1440,900,admin_confirm);measure(staff,'1106-815',390,1000,admin_confirm)
    btn(staff,'Sửa bản nháp').click();expect(h(staff,'Phương án v1: Bản nháp')).to_be_visible();expect(staff.locator('.proposal-line')).to_have_count(2)
    btn(staff,'Quay lại bản đã lưu').click()
    btn(staff,'Chia sẻ đề xuất').click();btn(staff,'Xác nhận').click();expect(h(staff,'Báo giá: Bản nháp')).to_be_visible();assert own()['proposals'][0]['status']=='shared'
    btn(staff,'Lưu báo giá nháp').click();expect(h(staff,'Báo giá: Đã lưu')).to_be_visible();assert own()['quotations']==[]
    btn(staff,'Phát hành báo giá').click();btn(staff,'Xác nhận').click();expect(h(staff,'Báo giá: Đã phát hành')).to_be_visible()
    assert own()['quotations'][0]['status']=='issued' and own()['handoff'] is None
    measure(staff,'1166-881',1440,900,{'heading':'.detail-title','panels':'.quote-grid>.work-panel','actions':'.stage-actions','ctas':'.stage-actions button'})
    measure(staff,'1167-1248',390,1260,{'heading':'.detail-title','panels':'.quote-grid>.work-panel','actions':'.stage-actions','ctas':'.stage-actions button'})
    if evidence:(Path(evidence)/'geometry.json').write_text(json.dumps(measurements,ensure_ascii=False,indent=2))
    assert broker.get('orders/page?limit=10').json()=={'orders':[],'next_cursor':None}
    assert not mutations and not errs,(mutations,errs)
    user.close();staff.close();browser.close();broker.dispose()
    print('PASS actual native visual stage route, private draft/edit/share/issue, no order/review/acceptance',flush=True)
