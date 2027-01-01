"""Release6 regressions G06 and G23. Run only against a fresh local fixture stack."""
import os, shutil, uuid
from datetime import datetime
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

web=os.environ.get('GRIP_TEST_WEB','http://127.0.0.1:5197').rstrip('/')
api=os.environ['GRIP_TEST_API'].rstrip('/')
assert all(urlsplit(x).hostname in ('127.0.0.1','localhost') for x in (web,api))
assert urlsplit(os.environ['DATABASE_URL']).path.endswith('_test')
with sync_playwright() as pw:
    customer=pw.request.new_context(base_url=api+'/')
    admin_api=pw.request.new_context(base_url=api+'/')
    def call(ctx,path,method='GET',data=None,want=200,headers=None):
        args={'method':method}
        if data is not None: args['data']=data
        if headers: args['headers']=headers
        r=ctx.fetch(path,**args)
        assert r.status==want,(method,path,r.status,want)
        return r.json() if r.status!=204 else None
    credentials={'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']}
    token=os.environ['ADMIN_TOKEN']
    call(customer,'auth/login','POST',credentials)
    call(admin_api,'admin/session','POST',{'token':token},204)
    # Real purchase evidence, then two authentic moderation events.
    product_lines=[{'product_id':p,'variant_id':'natural','quantity':1} for p in ('moc','noma')]
    opt=next(x for x in call(customer,'checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
    q=call(customer,'checkout/quote','POST',{'items':product_lines,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
    order=call(customer,'orders','POST',{'items':product_lines,'quote_id':q['id'],'customer_name':'Synthetic QA buyer','phone':'0900000000','delivery_address':'Test studio','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
    for state in ('confirmed','shipping','delivered'):
        call(admin_api,'admin/orders/'+order['id'],'PATCH',{'status':state})
    audits=[]
    for pid,action,reason,label,state,filter_label in [
        ('moc','approve',None,'Phê duyệt','published','Đã đăng'),
        ('noma','reject','off_topic','Từ chối','rejected','Đã từ chối')]:
        title='QA3 review '+pid
        review=call(customer,'engagement/products/'+pid+'/reviews','POST',
                    {'rating':1,'title':title,'body':'Synthetic QA review fixture.'},201)
        path='admin/engagement/reviews/'+review['id']
        call(admin_api,path+'/moderate','POST',{'action':action,'reason':reason})
        ev=call(admin_api,path+'/history')[0]
        assert ev['action']==action and ev['reason']==reason and ev['new_state']==state
        assert ev['actor_id'] and ev['acted_at']
        audits.append((title,label,filter_label,ev))
    browser=pw.chromium.launch(executable_path=os.environ.get('GRIP_CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for width in (390,1440):
        call(customer,'engagement/lists/default/items/moc?variant_id=dark','DELETE',want=204)
        ctx=browser.new_context(viewport={'width':width,'height':900});p=ctx.new_page();p.set_default_timeout(15000)
        errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        puts=[]
        p.on('request',lambda req: puts.append(req.url) if req.method=='PUT' and '/engagement/lists/default/items/moc?' in req.url else None)
        p.goto(web+'/#/products/moc')
        p.get_by_label('Gỗ tối',exact=True).check()
        expect(p.get_by_text('Mã sản phẩm: MOC-DARK',exact=True)).to_be_visible()
        p.get_by_label('Số lượng',exact=True).fill('2')
        p.get_by_role('button',name='Lưu sản phẩm',exact=True).click()
        # Signed-out Save first opens the contextual PDP dialog. The actual
        # user confirmation must precede navigation; no write before sign-in.
        prompt=p.get_by_role('dialog',name='Đăng nhập để lưu',exact=True)
        expect(prompt).to_be_visible();expect(prompt.get_by_role('heading',name='Đăng nhập để lưu',exact=True)).to_be_visible()
        expect(p).to_have_url(web+'/#/products/moc');assert not puts
        prompt.get_by_role('button',name='Đăng nhập để lưu',exact=True).click()
        expect(p).to_have_url(web+'/#/account/sign-in?returnTo=%2Fproducts%2Fmoc')
        expect(p.get_by_role('heading',name='Đăng nhập',level=1,exact=True)).to_be_visible()
        p.get_by_label('Email',exact=True).fill(credentials['email'])
        p.get_by_label('Mật khẩu',exact=True).fill(credentials['password'])
        p.get_by_role('button',name='Đăng nhập',exact=True).click()
        expect(p).to_have_url(web+'/#/products/moc')
        expect(p.get_by_text('Mã sản phẩm: MOC-DARK',exact=True)).to_be_visible()
        expect(p.get_by_label('Gỗ tối',exact=True)).to_be_checked()
        expect(p.get_by_label('Số lượng',exact=True)).to_have_value('2')
        receipt=p.get_by_role('dialog',name='Quay lại sản phẩm',exact=True)
        expect(receipt).to_be_visible()
        expect(receipt.get_by_role('button',name='Đã lưu',exact=True)).to_be_visible()
        receipt.get_by_role('button',name='Đã lưu',exact=True).click()
        expect(receipt).to_have_count(0)
        expect(p.get_by_role('button',name='Đã lưu',exact=True)).to_have_attribute('aria-pressed','true')
        records=call(customer,'engagement/lists')
        default=next(x for x in records if x['id']=='default')
        assert sum(x['product_id']=='moc' and x['variant_id']=='dark' for x in default['selections'])==1
        assert len(puts)==1 and 'variant_id=dark' in puts[0]
        p.get_by_label('Gỗ tự nhiên',exact=True).check()
        expect(p.get_by_text('Mã sản phẩm: MOC-NATURAL',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Lưu sản phẩm',exact=True)).to_be_visible()
        p.goto(web+'/#/account/saved');expect(p.get_by_text('Biến thể: Gỗ tối',exact=True)).to_be_visible()
        p.goto(web+'/#/products/moc');expect(p.get_by_text('Mã sản phẩm: MOC-NATURAL',exact=True)).to_be_visible()
        expect(p.get_by_role('button',name='Lưu sản phẩm',exact=True)).to_be_visible()
        assert len(puts)==1
        assert not errors,errors
        print('PASS G06 exact authenticated return and once-only save',width,flush=True)
        ctx.close()
        staff_ctx=browser.new_context(viewport={'width':width,'height':900});staff=staff_ctx.new_page();staff.set_default_timeout(15000)
        staff.on('pageerror',lambda e:errors.append(str(e)))
        staff.goto(web+'/#/admin/reviews')
        staff.get_by_role('button',name='Dùng mã thiết lập quản trị').click()
        staff.get_by_label('Mã truy cập quản trị').fill(token)
        staff.get_by_role('button',name='Đăng nhập',exact=True).click()
        for title,label,filter_label,ev in audits:
            staff.get_by_role('button',name=filter_label,exact=True).click()
            staff.locator('.queue-row').filter(has_text=title).get_by_role('button',name='Xem đánh giá').click()
            row=staff.locator('.moderation-event')
            expect(row).to_have_count(1)
            expect(row.get_by_text(label,exact=True)).to_be_visible()
            expect(row.get_by_text('Mã người kiểm duyệt: '+ev['actor_id'],exact=True)).to_be_visible()
            stamp=row.locator('time')
            expect(stamp).to_be_visible()
            assert datetime.fromisoformat(stamp.get_attribute('datetime'))==datetime.fromisoformat(ev['acted_at'])
            if ev['reason']=='off_topic': expect(row.get_by_text('Không liên quan',exact=False)).to_be_visible()
            words=row.inner_text().split()
            assert all(key not in words for key in ('approve','reject','off_topic','pending','published','rejected'))
            staff.get_by_role('button',name='Về danh sách',exact=True).click()
        assert not errors,errors
        print('PASS G23 localized moderator audit actor/time/reason',width,flush=True)
        staff_ctx.close()
    browser.close();customer.dispose();admin_api.dispose()
