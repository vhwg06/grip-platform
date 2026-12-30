"""Native intake subtitle regression using the existing synthetic B2B fixture. No request submission."""
import os, json, shutil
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
with sync_playwright() as pw:
    broker=pw.request.new_context(base_url=api+'/')
    assert broker.post('auth/login',data={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}).ok
    org=broker.post('membership/businesses',data={'name':'Synthetic Workspace'});assert org.status==201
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
    go(user,'/account/sign-in?returnTo=%2Fbusiness%2Fnew')
    user.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL']);user.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD']);btn(user,'Đăng nhập').click()
    expect(h(user,'Bắt đầu yêu cầu')).to_be_visible()

    user.on('request',lambda r:mutations.append(r.url) if r.method not in ('GET','HEAD','OPTIONS') else None)
    for kind,title,subtitle,source_nodes,field in (
        ('order','Hỗ trợ đặt hàng','Cho GRIP biết bạn đang muốn hoàn thiện đơn hàng nào.',('1105:542','1105:577'),'Sản phẩm quan tâm'),
        ('planning','Lên phương án','Cho GRIP biết nhu cầu để bắt đầu tư vấn.',('1105:475','1105:510'),'Không gian / mục đích sử dụng')):
        user.get_by_role('link',name='Chọn '+title).click()
        expect(h(user,title)).to_be_visible()
        for (width,height),node in zip(((1440,1080),(390,1300)),source_nodes):
            user.set_viewport_size({'width':width,'height':height})
            expect(user.locator('.business-heading .muted')).to_have_text(subtitle)
            for label in ('Nhu cầu chính',field,'Số lượng / quy mô','Ngân sách dự kiến','Yêu cầu chi tiết','Liên hệ ưu tiên'):
                expect(user.get_by_label(label,exact=True)).to_be_visible()
            assert user.locator('.business-form :is(input,textarea)').count()==6
            expect(user.get_by_label('Nhu cầu chính')).to_have_attribute('required','')
            expect(user.get_by_label('Yêu cầu chi tiết')).to_have_attribute('required','')
            expect(btn(user,'Gửi yêu cầu')).to_be_visible()
            result=user.evaluate("""()=>Object.fromEntries(['.business-heading','.business-heading .muted','.business-form','.business-form .intake-submit','.business-info'].map(s=>{let r=document.querySelector(s).getBoundingClientRect();return [s,[r.x,r.y,r.width,r.height].map(Math.round)]}))""")
            assert user.evaluate('document.documentElement.scrollWidth')<=width
            assert abs(result['.business-form'][1]-236)<=3,(node,result)
            if width==390:
                assert result['.business-heading .muted'][3]==(40 if kind=='order' else 20),(node,result)
                assert result['.business-form'][1]>=result['.business-heading .muted'][1]+result['.business-heading .muted'][3]+20
            print('PASS',node,width,subtitle,json.dumps(result,ensure_ascii=False),flush=True)
            if evidence:user.screenshot(path=str(Path(evidence)/(node.replace(':','-')+'.png')),full_page=True)
        # Narrower than the source: preserve natural wrapping without overlap or clipping.
        user.set_viewport_size({'width':320,'height':900})
        assert user.evaluate("""()=>{let t=document.querySelector('.business-heading .muted').getBoundingClientRect(),f=document.querySelector('.business-form').getBoundingClientRect();return document.documentElement.scrollWidth<=320&&f.top>=t.bottom+20}""")
        user.get_by_role('link',name='Quay lại lựa chọn').click()
        expect(h(user,'Bắt đầu yêu cầu')).to_be_visible()
    assert not mutations,mutations
    assert not errs,errs
    browser.close()
print('PASS contextual copy, all six fields, required guards, no request submission')
