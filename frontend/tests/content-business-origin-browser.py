"""Developer test: local synthetic guide publication only; no production, no request/order."""
import os, uuid
from urllib.parse import urlsplit, parse_qs, quote
from playwright.sync_api import sync_playwright, expect

base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname == '127.0.0.1'
slug='guide-origin-'+uuid.uuid4().hex[:9]
title='Synthetic guide origin '+slug
cta='Cần GRIP hỗ trợ lên phương án?'
expected='#/business/new?source=guide&slug='+quote(slug,safe='')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
    staff=browser.new_context()
    assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
    doc={'slug':slug,'title':title,'summary':'Synthetic local guide only','kind':'guide','tags':[],'blocks':[{'kind':'paragraph','value':'Synthetic guide paragraph'},{'kind':'business','value':cta}],'seo_title':'','seo_description':''}
    r=staff.request.post(base+'/api/v1/admin/content',data=doc)
    assert r.status==200,('create draft',r.status)
    created=r.json(); pid=created['id']
    preview=staff.new_page()
    preview.goto(base+'/#/admin/content/'+pid+'/preview')
    link=preview.get_by_role('link',name=cta+' →',exact=True)
    expect(link).to_have_attribute('href','#/business')
    anon=browser.new_context()
    assert anon.request.get(base+'/api/v1/content/'+slug).status==404
    r=staff.request.post(base+'/api/v1/admin/content/'+pid+'/publish',data={'revision':created['revision']})
    assert r.status==200,('publish isolated guide',r.status)
    assert anon.request.get(base+'/api/v1/content/'+slug).status==200
    for width in (390,1440):
        guest=browser.new_context(viewport={'width':width,'height':900})
        page=guest.new_page(); errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(base+'/#/content/'+slug)
        expect(page.get_by_role('heading',name=title,exact=True)).to_be_visible()
        source=page.get_by_role('link',name=cta+' →',exact=True)
        expect(source).to_have_attribute('href',expected)
        source.click()
        expect(page.get_by_role('heading',name='Đăng nhập',exact=True)).to_be_visible()
        page.get_by_label('Email',exact=True).fill(os.environ['GRIP_TEST_EMAIL'])
        page.get_by_label('Mật khẩu',exact=True).fill(os.environ['GRIP_TEST_PASSWORD'])
        page.get_by_role('button',name='Đăng nhập',exact=True).click()
        expect(page.get_by_role('heading',name='Nhận tư vấn theo nhu cầu',exact=True)).to_be_visible()
        assert urlsplit(page.url).fragment==expected[1:]
        back=page.get_by_role('link',name='Quay lại hướng dẫn',exact=True)
        expect(back).to_have_attribute('href','#/content/'+slug)
        back.click()
        expect(page.get_by_role('heading',name=title,exact=True)).to_be_visible()
        assert not errors,errors
        guest.close()
        print(f'PASS {width} published guide CTA → real sign-in → canonical guide context and back',flush=True)
    browser.close()
