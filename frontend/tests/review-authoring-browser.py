"""Actual synthetic loopback review authoring: no direct POST review before UI."""
import os,json,uuid,pathlib,argparse,hashlib
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL']; A=os.environ['QA_API_URL']; assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--width',type=int,choices=(320,390,1440),default=390)
width=parser.parse_args().width; h=920 if width<=390 else 1000
# Native selected-three rating-row exports. Only the five controls are
# captured, not the illustrative product image, legend or form fields.
REPO=pathlib.Path(__file__).resolve().parents[2]
RATING_SOURCE={
 1440:('1002:9846','Screen-Engagement-Write-review-Default-Desktop-720__1002-9846.svg','c0991884578c09cffe7884879430560016ef9df1',(720,780)),
 390:('1002:9847','Screen-Engagement-Write-review-Default-Mobile-390__1002-9847.svg','97d23cb54564307db9c2cf8f1da9ee07afaab145',(390,920)),
}
RATING_CROP={'x':24,'y':220,'width':216,'height':40}
rating_evidence=[]
def png_evidence(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def rating_source_capture(browser,width):
 node,name,blob,canvas=RATING_SOURCE[width]
 path=REPO/'figma/08-module-engagement/public-product-reviews-read-and-write-product-ev'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected native review rating source'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 clip_id='clip1_'+node.replace(':','_')
 group=next(g for g in root.iter() if g.tag.rsplit('}',1)[-1]=='g' and g.get('clip-path')==f'url(#{clip_id})')
 clipping=next(g for g in root.iter() if g.tag.rsplit('}',1)[-1]=='clipPath' and g.get('id')==clip_id)
 clip_rect=next(iter(clipping));assert clip_rect.get('width')=='216' and clip_rect.get('height')=='40' and clip_rect.get('transform')=='translate(24 220)'
 rects=[r.attrib for r in group if r.tag.rsplit('}',1)[-1]=='rect']
 stars=[r.attrib for r in group if r.tag.rsplit('}',1)[-1]=='path']
 assert len(rects)==10 and len(stars)==5 and all(r['fill']=='#805F24' for r in stars)
 for i in range(5):
  selected=i==2;offset=1 if selected else .5;size=38 if selected else 39;radius=7 if selected else 7.5
  def matches(r):return (float(r['x']),float(r['y']),float(r['width']),float(r['height']),float(r['rx']))==(24+44*i+offset,220+offset,size,size,radius)
  assert any(matches(r) and r.get('fill')==('#F1ECE4' if selected else '#FFFDF9') for r in rects)
  assert any(matches(r) and r.get('stroke')==('#805F24' if selected else '#D9D0C5') and r.get('stroke-width','1')==('2' if selected else '1') for r in rects)
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 out=pathlib.Path(f'rating-row-{width}-source.png');page.screenshot(path=str(out),clip=RATING_CROP,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==[216,40]
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':RATING_CROP,'source_png':rendered,'source_star_path_sha256':hashlib.sha256(stars[0]['d'].encode()).hexdigest(),'selected_rating':3}
def capture_rating_row(p,form,choices,source,width,height):
 assert p.viewport_size=={'width':width,'height':height} and p.evaluate('devicePixelRatio')==1
 assert p.url==W+'/#/engagement/reviews?product=moc'
 form.locator('.review-rating-options').scroll_into_view_if_needed()
 boxes=[];styles=[]
 for i,ch in enumerate(choices):
  if i==2:expect(ch).to_be_checked()
  else:expect(ch).not_to_be_checked()
  expect(ch).not_to_be_focused();assert not ch.evaluate('(e)=>e.matches(":focus-visible")')
  assert ch.get_attribute('type')=='radio' and ch.get_attribute('name')=='rating' and ch.get_attribute('value')==str(i+1)
  label=ch.locator('..');box=label.bounding_box();assert box and box['width']==box['height']==40;boxes.append(box)
  star=label.locator('.review-rating-star');path=star.locator('svg path')
  path_hash=hashlib.sha256(path.get_attribute('d').encode()).hexdigest();assert path_hash==source['source_star_path_sha256']
  style=star.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,border:s.borderColor,radius:s.borderRadius,borderWidth:s.borderWidth,outline:s.outlineStyle,glyph:getComputedStyle(e.querySelector("path")).fill}}')
  expected={'bg':'rgb(241, 236, 228)' if i==2 else 'rgb(255, 253, 249)','border':'rgb(128, 95, 36)' if i==2 else 'rgb(217, 208, 197)','radius':'8px','borderWidth':'2px' if i==2 else '1px','outline':'none','glyph':'rgb(128, 95, 36)'}
  assert style==expected,(i,style,expected);styles.append(style)
 assert all(round(boxes[i]['x']-boxes[i-1]['x'],2)==44 for i in range(1,5))
 assert len({box['y'] for box in boxes})==1
 crop={'x':boxes[0]['x'],'y':boxes[0]['y'],'width':216,'height':40}
 assert round(boxes[-1]['x']+boxes[-1]['width']-crop['x'],2)==216
 assert 0<=crop['x'] and 0<=crop['y'] and crop['x']+crop['width']<=width and crop['y']+crop['height']<=height
 p.evaluate('document.fonts.ready');out=pathlib.Path(f'rating-row-{width}-actual.png');p.screenshot(path=str(out),clip=crop,animations='disabled');rendered=png_evidence(out)
 assert all(abs(a-b)<=1 for a,b in zip(rendered['dimensions'],[216,40])),rendered
 return {'node':source['node'],'source_evidence':source,'actual_png':rendered,'route_template':'/engagement/reviews?product=moc','fixture':'synthetic eligible delivered-purchase owner, unsubmitted review for moc/natural; same form at both widths','state':'exact third radio selected, neutral rating row','viewport':[width,height],'dpr':1,'actual_crop':crop,'actual_control_boxes':[{k:round(v-(crop['x'] if k=='x' else crop['y'] if k=='y' else 0),2) for k,v in box.items()} for box in boxes],'actual_styles':styles,'selected_rating':3,'scope':'five outlined rating controls only; source question legend wording differs and is excluded; exact CSS row 216x40; fractional clip may round one raster pixel; illustrative product/form controls outside crop, not whole-form/pixel parity','revision':os.environ.get('GITHUB_SHA','local')}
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
 rating_sources={w:rating_source_capture(b,w) for w in (1440,390)}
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
 # The real eligible, unsubmitted review remains selected-three at both
 # native viewports. Exercise the same radio group via keyboard at each.
 assert req(customer,'GET',rp+'/eligibility')=={'eligible':True,'already_submitted':False}
 assert req(public,'GET',rp+'/reviews')['count']==0 and not writes
 expect(title).to_have_value('');expect(body).to_have_value('')
 for capture_width,capture_height in ((390,920),(1440,1000)):
  p.set_viewport_size({'width':capture_width,'height':capture_height})
  expect(form).to_be_visible();expect(choices[2]).to_be_checked()
  choices[2].focus();expect(choices[2]).to_be_focused()
  p.keyboard.press('ArrowRight');expect(choices[3]).to_be_checked();expect(choices[3]).to_be_focused()
  p.keyboard.press('ArrowLeft');expect(choices[2]).to_be_checked();expect(choices[2]).to_be_focused()
  p.keyboard.press('Tab');expect(title).to_be_focused()
  native=capture_rating_row(p,form,choices,rating_sources[capture_width],capture_width,capture_height)
  expect(title).to_be_focused()
  for ch in choices:
   expect(ch).not_to_be_focused();assert not ch.evaluate('(e)=>e.matches(":focus-visible")')
  expect(title).to_have_value('');expect(body).to_have_value('')
  assert not writes and req(customer,'GET',rp+'/eligibility')=={'eligible':True,'already_submitted':False}
  assert req(public,'GET',rp+'/reviews')['count']==0
  native.update({'keyboard_arrow_right_four_left_three':True,'capture_focus_target':'title outside rating row crop','capture_radios_focus_visible':False,'no_review_POST':True,'eligible_unsubmitted_unchanged':True,'same_unsubmitted_form_both_viewports':True});rating_evidence.append(native)
 p.set_viewport_size({'width':width,'height':h});expect(form).to_be_visible();expect(choices[2]).to_be_checked();expect(title).to_have_value('');expect(body).to_have_value('');assert not writes
 pathlib.Path('rating-row-native-evidence.json').write_text(json.dumps(rating_evidence,ensure_ascii=False,indent=2)+'\n')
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
