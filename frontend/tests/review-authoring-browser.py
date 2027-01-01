"""Actual synthetic loopback review authoring: no direct POST review before UI."""
import os,json,uuid,pathlib,argparse
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL']; A=os.environ['QA_API_URL']; assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--width',type=int,choices=(320,390,1440),default=390)
width=parser.parse_args().width; h=920 if width<=390 else 1000
def creds(role):return {'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']}
def req(ctx,method,path,data=None,want=200,headers=None):
 opts={'method':method}
 if data is not None:opts['data']=data
 if headers:opts['headers']=headers
 r=ctx.fetch(A+path,**opts); assert r.status==want,(method,path,r.status,want)
 return r.json() if r.status!=204 else None
def login(p,role):
 p.locator('input[type=email]:visible').fill(creds(role)['email'])
 p.locator('input[type=password]:visible').fill(creds(role)['password'])
 p.get_by_role('button',name='Đăng nhập',exact=True).click()
def rect(l):
 r=l.bounding_box(); assert r
 return {k:round(v,2) for k,v in r.items()}
def capture(p,form,tag):
 p.evaluate('document.fonts.ready');form.scroll_into_view_if_needed()
 field=form.locator('fieldset');row=field.locator('.row'); title=form.locator('input[name=title]');body=form.locator('textarea[name=body]');submit=form.get_by_role('button',name='Gửi đánh giá',exact=True)
 fields={'form':form,'rating':row,'rating_group':field,'title':title,'body':body,'submit':submit}
 out={}
 for key,l in fields.items():
  l.screenshot(path=f'{tag}-{key}.png',animations='disabled')
  out[key]=dict(rect(l),style=l.evaluate('(e)=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,border:c.borderColor,radius:c.borderRadius,display:c.display,gap:c.gap,minHeight:c.minHeight,boxSizing:c.boxSizing}}'))
 out['choices']=[dict(rect(l),style=l.locator('.review-rating-star').evaluate('(e)=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,border:c.borderColor,radius:c.borderRadius,borderWidth:c.borderWidth}}')) for l in field.locator('label').all()]
 p.screenshot(path=f'{tag}-page.png',full_page=True,animations='disabled')
 return out
with sync_playwright() as pw:
 customer=pw.request.new_context();staff=pw.request.new_context();public=pw.request.new_context()
 req(customer,'POST','/auth/login',creds('CUSTOMER'));req(staff,'POST','/admin/session',creds('STAFF'),204)
 req(public,'GET','/admin/engagement/reviews?state=pending',want=401)
 req(customer,'GET','/admin/engagement/reviews?state=pending',want=401)
 items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
 opt=next(x for x in req(customer,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
 q=req(customer,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
 order=req(customer,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic Review Fixture','phone':'0900000000','delivery_address':'Synthetic local test fixture','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
 for state in ('confirmed','shipping','delivered'):req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})
 rp='/engagement/products/moc';assert req(customer,'GET',rp+'/eligibility')=={'eligible':True,'already_submitted':False}
 assert req(public,'GET',rp+'/reviews')['count']==0
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 ctx=b.new_context(viewport={'width':width,'height':h},device_scale_factor=1);p=ctx.new_page();p.set_default_timeout(15000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 writes=[];p.on('request',lambda r:writes.append(r.post_data_json) if r.method=='POST' and r.url.endswith(rp+'/reviews') else None)
 p.goto(W+'/#/engagement/reviews?product=moc')
 sign=p.get_by_role('link',name='Đăng nhập để kiểm tra quyền đánh giá',exact=True);expect(sign).to_be_visible()
 expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0);sign.click();login(p,'CUSTOMER');p.wait_for_url('**/#/engagement/reviews?product=moc')
 expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_be_visible()
 expect(p.get_by_role('heading',name='Ghế băng Mộc',exact=True)).to_be_visible()
 p.get_by_role('button',name='Viết đánh giá',exact=True).click()
 form=p.locator('form').filter(has=p.get_by_role('heading',name='Viết đánh giá',exact=True));expect(form).to_be_visible()
 choices=[form.get_by_role('radio',name=f'{n} sao',exact=True) for n in range(1,6)]
 for ch in choices:expect(ch).not_to_be_checked()
 assert not writes
 submit=form.get_by_role('button',name='Gửi đánh giá',exact=True);title=form.get_by_role('textbox',name='Tiêu đề (không bắt buộc)',exact=True);body=form.get_by_role('textbox',name='Nội dung đánh giá',exact=True)
 # Real client-side invalid submit focuses first missing required field; no API request.
 submit.click();expect(choices[0]).to_be_focused();expect(form.get_by_role('alert')).to_be_visible();assert not writes
 # Native keyboard radio group: focus + Space, arrow keys select correct integer, Tab to title.
 p.keyboard.press('Space');expect(choices[0]).to_be_checked();p.keyboard.press('ArrowRight');expect(choices[1]).to_be_checked();p.keyboard.press('ArrowRight');expect(choices[2]).to_be_checked();expect(choices[2]).to_be_focused()
 focus_style=choices[2].locator('..').locator('.review-rating-star').evaluate('(e)=>{const c=getComputedStyle(e);return [c.outlineStyle,c.outlineWidth,c.outlineColor]}')
 assert focus_style==['solid','2px','rgb(36, 33, 29)'],focus_style
 p.keyboard.press('Tab');expect(title).to_be_focused()
 choices[4].click();expect(choices[4]).to_be_checked();choices[2].click();expect(choices[2]).to_be_checked()
 # Body may still be marked invalid after initial test; clear naturally via actual typing and empty again.
 body.fill('x');body.fill('');title.focus();p.get_by_role('heading',name='Viết đánh giá',exact=True).click()
 expect(choices[2]).to_be_checked();assert not writes
 assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
 metrics=capture(p,form,'selected-three')
 # Source control crops 1002:9846/9847 (390 adaptable at 320): exact native dimensions and colors.
 choice_boxes=metrics['choices']
 assert len(choice_boxes)==5 and all((r['width'],r['height'])==(40,40) for r in choice_boxes),choice_boxes
 assert all(round(choice_boxes[i]['x']-choice_boxes[i-1]['x'],2)==44 for i in range(1,5)),choice_boxes
 assert len({r['y'] for r in choice_boxes})==1
 for i,r in enumerate(choice_boxes):
  expected_style={'bg':'rgb(241, 236, 228)' if i==2 else 'rgb(255, 253, 249)','border':'rgb(128, 95, 36)' if i==2 else 'rgb(217, 208, 197)','radius':'8px','borderWidth':'2px' if i==2 else '1px'}
  assert r['style']==expected_style,(i,r,expected_style)
 control_width=672 if width==1440 else width-48
 assert (metrics['title']['width'],metrics['title']['height'])==(control_width,48),metrics['title']
 assert (metrics['body']['width'],metrics['body']['height'])==(control_width,112 if width==1440 else 132),metrics['body']
 assert metrics['submit']['width']>=(176 if width==1440 else 160) and metrics['submit']['height']==44
 expect(form.get_by_role('button',name='Hủy',exact=True)).to_be_visible()
 expect(form.get_by_text('Tối đa 140 ký tự.',exact=True)).to_be_visible()
 expect(form.get_by_text('Tối đa 4.000 ký tự.',exact=False)).to_be_visible()
 # Valid 3-star but empty body: truthful error; never invent rating error in this state.
 submit.click();expect(body).to_be_focused();expect(body).to_have_attribute('aria-invalid','true');assert not writes
 title.fill('Synthetic UI review');body.fill('Ghế băng phù hợp với trải nghiệm sử dụng.')
 expected={'rating':3,'title':'Synthetic UI review','body':'Ghế băng phù hợp với trải nghiệm sử dụng.'}
 with p.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(rp+'/reviews')) as response:
  submit.click()
 assert response.value.status==201
 expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible()
 assert writes==[expected],writes
 assert req(customer,'GET',rp+'/eligibility')=={'eligible':False,'already_submitted':True}
 pending=req(staff,'GET','/admin/engagement/reviews?state=pending');row=next(x for x in pending if x['title']==expected['title'])
 assert row['rating']==3 and row['body']==expected['body'] and row['verified_purchase'] and row['state']=='pending'
 assert req(public,'GET',rp+'/reviews')['count']==0
 p.reload();expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0);assert len(writes)==1
 p.goto(W+'/#/engagement/reviews?product=noma')
 expect(p.get_by_text('Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể đánh giá.',exact=True)).to_be_visible();expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0)
 assert not errors,errors
 pathlib.Path('result.json').write_text(json.dumps({'width':width,'height':h,'dpr':1,'source':'1002:9847' if width<=390 else '1002:9846','actual':metrics,'exact_ui_post':writes,'pending_public_count':0,'duplicate_guard':True,'ineligible_guard':True},ensure_ascii=False,indent=2)+'\n')
 print(f'PASS actual review authoring {width}: genuine eligible order, keyboard radio, validation, exact one pending UI POST, duplicate/ineligible/privacy')
 b.close()
