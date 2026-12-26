"""Real staff draft publication and customer privacy checks; disposable loopback only."""
import os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
base=os.environ.get('GRIP_TEST_WEB','http://127.0.0.1:5197')
api=os.environ['GRIP_TEST_API'].rstrip('/')
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (base,api))
with sync_playwright() as pw:
    user=pw.request.new_context(base_url=api+'/')
    def post(path, body, status):
        r=user.post(path,data=body);assert r.status==status,(path,r.status,status)
        return r.json()
    post('auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']},200)
    org=post('membership/businesses',{'name':'Business draft acceptance'},201)
    request=post('business/requests',{'business_id':org['id'],'request_type':'planning_help','summary':'Meeting room','requirements':'Four sample seats'},201)
    rid=request['id']; path='business/requests/'+rid
    def detail():
        r=user.get(path);assert r.ok,r.status;return r.json()
    br=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(10000)
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    def btn(name):return p.get_by_role('button',name=name,exact=True)
    def t(s):return p.get_by_text(s,exact=True)
    p.goto(base+'/#/admin/business/'+rid)
    btn('Dùng mã thiết lập quản trị').click();p.get_by_label('Mã truy cập quản trị').fill(os.environ['ADMIN_TOKEN']);btn('Đăng nhập').click()
    expect(p.get_by_role('heading',name='Business draft acceptance',exact=True).first).to_be_visible()
    p.get_by_label('Tóm tắt đề xuất').fill('Private office proposal')
    p.locator('label').filter(has_text='Phiên bản đang bán').locator('select').select_option(value='moc/natural')
    btn('Thêm vào đề xuất').click();btn('Lưu đề xuất nháp').click()
    expect(t('Nháp riêng tư')).to_be_visible();assert detail()['proposals']==[]
    btn('Chia sẻ đề xuất').click();btn('Xác nhận').click()
    expect(t('Đã chia sẻ đề xuất.')).to_be_visible()
    assert detail()['proposals'][-1]['summary']=='Private office proposal'
    btn('Lưu báo giá nháp').click()
    expect(p.get_by_text('Báo giá nháp',exact=False).filter(has_text='·').first).to_be_visible();assert detail()['quotations']==[]
    btn('Phát hành báo giá').click();btn('Xác nhận').click()
    expect(t('Đã phát hành báo giá.')).to_be_visible();d=detail();assert d['quotations'][-1]['status']=='issued' and d['handoff'] is None
    assert not errors,errors
    br.close();user.dispose();print('PASS U8 staff draft invisible until explicit share; draft quote invisible until issue; no Order',flush=True)
