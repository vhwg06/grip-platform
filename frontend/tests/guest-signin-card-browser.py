"""Actual signed-out Account/Saved sign-in presentation, no submission/auth attempt."""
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
def catalog_price_read(request,page,from_back):
    # Public card pricing takes a batch of IDs by POST in a READ ONLY database
    # transaction. It belongs to the destination catalog, never to sign-in.
    if not (from_back and request.method=='POST' and request.url==web+'/api/v1/promotions/catalog-prices'
            and request.frame==page.main_frame and request.frame.url==web+'/#/catalog'):
        return False
    try:
        data=request.post_data_json
    except (ValueError,TypeError):
        return False
    return (isinstance(data,dict) and set(data)=={'items'} and isinstance(data['items'],list)
            and 0<len(data['items'])<=100 and all(isinstance(row,dict) and set(row)=={'product_id','variant_id'}
            and all(isinstance(v,str) and v for v in row.values()) for row in data['items']))

def measure(p,node,back):
    result=p.evaluate("""()=>Object.fromEntries(Object.entries({card:'.auth-card',context:'.auth-context',title:'.auth-card h1',email:'.auth-email input',password:'.auth-pass input',reveal:'.auth-reveal',submit:'.auth-submit button',help:'.auth-mobile-help'}).map(([k,v])=>{let e=document.querySelector(v),r=e.getBoundingClientRect(),s=getComputedStyle(e);return [k,[r.x,r.y,r.width,r.height].map(Math.round).concat([s.backgroundColor,s.borderTopWidth])]}))""")
    # Measure the exact visible link that is subsequently used for keyboard navigation.
    result['back']=back.evaluate("""e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return [r.x,r.y,r.width,r.height].map(Math.round).concat([s.backgroundColor,s.borderTopWidth])}""")
    print('MEASURE',node,json.dumps(result,ensure_ascii=False),flush=True)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if evidence:p.screenshot(path=str(Path(evidence)/(node+'.png')),full_page=True)
    return result
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    p=br.new_page(viewport={'width':1440,'height':760});p.set_default_timeout(15000)
    errors=[];writes=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    from_back=False;catalog_reads=[]
    def observe(r):
        if r.method in ('GET','HEAD','OPTIONS'):return
        if catalog_price_read(r,p,from_back) and not catalog_reads:
            catalog_reads.append(r)
        else:
            writes.append((r.method,urlsplit(r.url).path))
    p.on('request',observe)
    def guest(route):
        p.goto(web+'/#'+route)
        expect(p.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
    for route in ('/account/sign-in','/account/saved'):
        tag='default' if route.endswith('sign-in') else 'saved-gate'
        for w,h in ((1440,760),(390,760),(320,760)):
            p.set_viewport_size({'width':w,'height':h});guest(route)
            email=p.get_by_label('Email',exact=True);password=p.get_by_label('Mật khẩu',exact=True)
            reveal=p.get_by_role('button',name='Hiện mật khẩu',exact=True)
            submit=p.get_by_role('button',name='Đăng nhập',exact=True)
            if tag=='default' and w<640:
                back=p.get_by_role('banner').get_by_role('link',name='Quay lại',exact=True)
            else:
                back=p.locator('.auth-card').get_by_role('link',name='← Quay lại',exact=True)
            helper=p.locator('.auth-mobile-help')
            expect(email).to_have_value('');expect(password).to_have_value('')
            expect(email).to_have_attribute('required','');expect(password).to_have_attribute('required','')
            expect(back).to_be_visible();expect(back).to_have_attribute('href','#/catalog')
            result=measure(p,f'{tag}-{w}',back)
            card=result['card'];action=result['submit'];inp=result['email']
            if w==1440:
                assert card[:4]==[760,120,520,520] and result['context'][:4]==[120,152,480,360] and action[:4]==[801,492,438,48],result
                expect(helper).to_be_hidden()
            else:
                expect(helper).to_have_text('Thông tin đã lưu sẽ có sẵn sau khi đăng nhập.')
                expect(helper).to_be_visible();expect(back).to_be_visible()
                assert card[0]==24 and card[2]==w-48 and card[3]>=560 and card[5]=='1px',result
                assert inp[0]==48 and inp[2]==w-96 and result['password'][0]==48,result
                assert result['back'][1]+result['back'][3]<=card[1],result
                assert result['help'][1]>=result['password'][1]+result['password'][3] and action[1]>=result['help'][1]+result['help'][3],result
                if w==390:
                    assert card[:4]==[24,108,342,560],result
                    assert abs(action[1]-576)<=2 and action[2:4]==[294,48],result
            # Keyboard reaches controls and reveal changes only the local input type, not the session.
            email.focus();p.keyboard.press('Tab');expect(password).to_be_focused()
            p.keyboard.press('Tab');expect(reveal).to_be_focused()
            p.keyboard.press('Space');expect(password).to_have_attribute('type','text')
            p.keyboard.press('Space');expect(password).to_have_attribute('type','password')
            p.keyboard.press('Tab');expect(submit).to_be_focused()
            expect(password).to_have_value('')
            if w<640:
                catalog_reads.clear()
                back.focus();from_back=True;p.keyboard.press('Enter');expect(p).to_have_url(web+'/#/catalog')
                # Wait for a real card, not only the hash change: all catalog reads remain observed.
                expect(p.locator('main h3 a[href^="#/products/"]').first).to_be_visible()
                from_back=False
                for read in catalog_reads:
                    response=read.response()
                    assert response is not None and response.status==200,'Destination price read did not succeed'
            print(f'PASS {tag} {w}px card/helper/back, required fields, keyboard toggle and no auth submission',flush=True)
    assert not writes and not errors,(writes,errors)
    br.close()
