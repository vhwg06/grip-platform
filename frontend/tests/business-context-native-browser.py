"""Actual own-context chooser, two active ordinary disposable businesses only.
No membership-role changes, invitations/deactivation, order, quote or outbound actions.
"""
import os,json,shutil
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
    br.close();requester.dispose()
