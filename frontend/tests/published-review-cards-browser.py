"""Actual loopback public review cards, authoritative customer/staff lifecycle."""
import os,json,uuid
from pathlib import Path
from urllib.parse import urlsplit,urlencode,parse_qsl,urlunsplit
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
ROWS=[]
def cred(role):return {'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']}
def req(ctx,method,path,data=None,want=200,headers=None):
 kw={'method':method}
 if data is not None:kw['data']=data
 if headers:kw['headers']=headers
 r=ctx.fetch(A+path,**kw);assert r.status==want,(method,path,r.status,want)
 return r.json() if want!=204 else None
def eligibility(ctx,pid):return req(ctx,'GET','/engagement/products/'+pid+'/eligibility')
def public_reviews(ctx,pid='moc',query=''):return req(ctx,'GET','/engagement/products/'+pid+'/reviews'+query)
def real_delivery(owner,staff,role):
 for pid in ('moc','noma'):assert eligibility(owner,pid)=={'eligible':False,'already_submitted':False}
 items=[{'product_id':p,'variant_id':'natural','quantity':1} for p in ('moc','noma')]
 opt=next(x for x in req(owner,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
 q=req(owner,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
 order=req(owner,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic Card '+role,'phone':'0900000000','delivery_address':'Synthetic local test fixture','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
 for state in ('confirmed','shipping','delivered'):req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})
 for pid in ('moc','noma'):assert eligibility(owner,pid)=={'eligible':True,'already_submitted':False}
def sign_in(p,role,pid):
 p.goto(W+'/#/engagement/reviews?product='+pid)
 p.get_by_role('link',name='Đăng nhập để kiểm tra quyền đánh giá',exact=True).click()
 p.get_by_label('Email',exact=True).fill(cred(role)['email']);p.get_by_label('Mật khẩu',exact=True).fill(cred(role)['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
 expect(p).to_have_url(W+'/#/engagement/reviews?product='+pid)
def card_loc(p):return p.locator('main article.panel')
def capture(p,tag,rows):
 cards=card_loc(p);expect(cards).to_have_count(len(rows))
 p.evaluate('document.fonts.ready')
 metrics=[]
 for i,r in enumerate(rows):
  card=cards.nth(i);expect(card).to_contain_text(r['body']);expect(card).to_contain_text('Đã mua hàng');expect(card).to_contain_text('Khách hàng GRIP')
  if r['title']:expect(card).to_contain_text(r['title'])
  title=card.locator('strong'); expect(title).to_have_count(1 if r['title'] else 0)
  card.screenshot(path=f'{tag}-{r["rating"]}-card.png',animations='disabled')
  # Read real layout across card and descendants, including rating semantic accessible label.
  m=card.evaluate('''e=>{const root=e.getBoundingClientRect();const rect=f=>{const r=f.getBoundingClientRect(),s=getComputedStyle(f);return {x:r.x-root.x,y:r.y-root.y,w:r.width,h:r.height,font:s.font,color:s.color,background:s.backgroundColor,radius:s.borderRadius,overflow:s.overflowWrap}};const a={root:rect(e)};for(const [k,s] of Object.entries({title:'strong',body:'p',meta:'small',rating:'.published-review-rating'})){let f=e.querySelector(s);if(f)a[k]=rect(f)};return a}''')
  rating=card.get_by_role('img',name=f'{r["rating"]} / 5 sao',exact=True);expect(rating).to_have_count(1);rating.screenshot(path=f'{tag}-{r["rating"]}-stars.png',animations='disabled')
  assert rating.locator('svg path').count()==5
  assert rating.locator('svg path[data-filled=true]').count()==r['rating']
  if r['title']:expect(title).to_have_text(r['title'],use_inner_text=True)
  assert m['rating']['w']==73 and m['rating']['h']==16 and m['rating']['color']=='rgb(128, 95, 36)',m
  assert m['root']['radius']=='8px' and m['root']['overflow']=='anywhere',m
  assert m['body']['x']==m['meta']['x']==104 and m['rating']['x']==24,m
  assert m['meta']['y']>=m['body']['y']+m['body']['h'],m
  if r['title']:assert m['title']['x']==104 and m['body']['y']>=m['title']['y']+m['title']['h'],m
  else:assert 'title' not in m,m
  if tag.startswith('moc'):
   w=p.viewport_size['width'];assert (m['root']['w'],m['root']['h'])==((720,112) if w==1440 else (342,126)),m
  assert card.evaluate('(e)=>e.scrollWidth<=e.clientWidth'),m
  assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
  expect(card.locator('p')).to_have_text(r['body'],use_inner_text=True)
  if len(r['body'])==4000:assert m['root']['h']>126 and m['body']['h']>112,m
  # Dates must stay the backend publication date, not authored sample.
  expected_date=p.evaluate('(d)=>new Date(d).toLocaleDateString("vi-VN")',r['published_at'])
  expect(card.locator('small')).to_have_text('Đã mua hàng · Khách hàng GRIP · '+expected_date)
  assert 'Synthetic Card CUSTOMER' not in card.inner_text() and 'Synthetic Card OTHER' not in card.inner_text() and '0900000000' not in card.inner_text()
  metrics.append({'rating':r['rating'],'title_present':bool(r['title']),'metrics':m})
 if tag.startswith('moc'):
  gap=cards.nth(1).bounding_box()['y']-cards.nth(0).bounding_box()['y']-cards.nth(0).bounding_box()['height'];assert abs(gap-16)<0.01,gap
 p.screenshot(path=f'{tag}-page.png',full_page=True,animations='disabled')
 ROWS.append({'case':tag,'viewport':p.viewport_size,'dpr':p.evaluate('devicePixelRatio'),'route':urlsplit(p.url).fragment,'actual':metrics,'fit':p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')})
def publish(staff,id):return req(staff,'POST','/admin/engagement/reviews/'+id+'/moderate',{'action':'approve','reason':None})
def browser_review_get(r,pid,query):
 u=urlsplit(r.url);origin=urlsplit(W)
 return r.request.method=='GET' and (u.scheme,u.netloc)==(origin.scheme,origin.netloc) and u.path=='/api/v1/engagement/products/'+pid+'/reviews' and parse_qsl(u.query)==query
def browser_full(p,pid,count,avg):
 # Observe the genuine PDP request at its natural preview limit=3 and
 # strict backend projection. A smaller forced limit would be invalid.
 with p.expect_response(lambda r:browser_review_get(r,pid,[('limit','3')])) as pdp_response:
  p.goto(W+'/#/products/'+pid)
 response=pdp_response.value;assert response.status==200
 preview=response.json()
 assert preview['count']==count and preview['average']==avg and preview['revision'] and len(preview['reviews'])==count and preview['next_offset'] is None
 section=p.locator('section.review');expect(section).to_contain_text(f'{avg:.1f} / 5 · {count} đánh giá')
 expect(section).to_contain_text(f'{preview["average"]:.1f} / 5 · {preview["count"]} đánh giá')
 preview_cards=section.locator('.review-preview-list article.preview-card');expect(preview_cards).to_have_count(len(preview['reviews']))
 for i,row in enumerate(preview['reviews']):
  assert row['product_id']==pid and row['verified_purchase'] is True and row['author_display']=='Khách hàng GRIP' and set(row)=={'id','product_id','rating','title','body','published_at','author_display','verified_purchase'}
  card=preview_cards.nth(i);expect(card.get_by_role('img',name=f'{row["rating"]} / 5 sao',exact=True)).to_be_visible()
  expect(card.locator('p')).to_have_text(row['body'],use_inner_text=True)
  if row['title']:expect(card.locator('strong')).to_have_text(row['title'],use_inner_text=True)
  else:expect(card.locator('strong')).to_have_count(0)
 with p.expect_response(lambda r:browser_review_get(r,pid,[])) as full_response:
  section.get_by_role('link',name='Xem tất cả đánh giá',exact=False).click()
 expect(p).to_have_url(W+'/#/engagement/reviews?product='+pid)
 full=full_response.value;assert full.status==200;assert full.json()==preview
 expect(p.get_by_role('heading',name=f'{avg:.1f} / 5 · {count} đánh giá',exact=True)).to_be_visible()
 expect(p.get_by_role('heading',name=f'{preview["average"]:.1f} / 5 · {preview["count"]} đánh giá',exact=True)).to_be_visible()
 # Full-page cards are matched to these same public fixtures by capture().
 # PDP count=2 fits the preview, so this proves direct aggregate projection,
 # not that the PDP could never derive the same value from all two rows.
def genuine_small_page(page,observed):
 # Controlled pagination with authentic backend limit=1; no fake response, no changed product/offset or data.
 def smaller(route):
  parts=urlsplit(route.request.url)
  if parts.path!='/api/v1/engagement/products/moc/reviews' or route.request.method!='GET':return route.continue_()
  query=dict(parse_qsl(parts.query));assert 'limit' not in query
  query['limit']='1'; response=route.fetch(url=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query),parts.fragment)))
  assert response.ok and response.status==200;data=response.json();observed.append({'offset':int(query.get('offset',0)),'count':data['count'],'revision':data['revision'],'next_offset':data['next_offset'],'average':data['average'],'ratings':[r['rating'] for r in data['reviews']],'ids':[r['id'] for r in data['reviews']]})
  route.fulfill(response=response)
 page.route('**/api/v1/engagement/products/moc/reviews*',smaller)
with sync_playwright() as pw:
 staff=pw.request.new_context();public=pw.request.new_context();req(staff,'POST','/admin/session',cred('STAFF'),204)
 req(public,'GET','/admin/engagement/reviews?state=pending',want=401)
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 records={}
 fixture=[('CUSTOMER',5,'Ghế băng phù hợp','Ghế chắc chắn, ngồi thoải mái.',2,'T'*140,'B'*4000),('OTHER',4,'Gọn và chắc','Lắp đặt rõ ràng, đứng vững.',3,'','Nệm ghế phù hợp.')]
 for role,rating,title,body,nrating,ntitle,nbody in fixture:
  owner=pw.request.new_context();req(owner,'POST','/auth/login',cred(role));real_delivery(owner,staff,role)
  req(owner,'GET','/admin/engagement/reviews?state=pending',want=401)
  ctx=b.new_context(viewport={'width':390,'height':920},device_scale_factor=1);p=ctx.new_page();p.set_default_timeout(15000)
  sign_in(p,role,'moc')
  for pid,score,t,txt in [('moc',rating,title,body),('noma',nrating,ntitle,nbody)]:
   if pid!='moc':p.goto(W+'/#/engagement/reviews?product='+pid)
   write=p.get_by_role('button',name='Viết đánh giá',exact=True);expect(write).to_be_visible();write.click()
   form=p.locator('form').filter(has=p.locator('input[name=rating]'));form.get_by_role('radio',name=f'{score} sao',exact=True).click()
   form.locator('input[name=title]').fill(t);form.locator('textarea[name=body]').fill(txt)
   with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/api/v1/engagement/products/'+pid+'/reviews') as response:
    form.get_by_role('button',name='Gửi đánh giá',exact=True).click()
   sent=response.value;assert sent.status==201 and sent.request.post_data_json=={'rating':score,'title':t,'body':txt}
   expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible()
   assert eligibility(owner,pid)=={'eligible':False,'already_submitted':True}
   id=sent.json()['id'];records[(role,pid)]=id
   assert public_reviews(public,pid)['count']==0
  owner.dispose();ctx.close()
 for key,id in records.items():
  row=publish(staff,id);assert row['id']==id and row['state']=='published'
 for pid,avg in [('moc',4.5),('noma',2.5)]:
  data=public_reviews(public,pid);assert data['count']==2 and data['average']==avg and len(data['reviews'])==2 and data['next_offset'] is None
  assert all(r['verified_purchase'] and r['author_display']=='Khách hàng GRIP' and set(r)=={'id','product_id','rating','title','body','published_at','author_display','verified_purchase'} for r in data['reviews'])
 m=public_reviews(public); short=m['reviews'];assert {r['rating'] for r in short}=={4,5}
 for w,h in [(390,1400),(1440,1200)]:
  c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);p=c.new_page();browser_full(p,'moc',2,4.5)
  expect(p.get_by_role('link',name='Đăng nhập để kiểm tra quyền đánh giá',exact=True)).to_be_visible()
  expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0)
  expect(p.get_by_role('button',name='Xem thêm đánh giá',exact=True)).to_have_count(0)
  capture(p,f'moc-guest-{w}',short);sign_in(p,'CUSTOMER','moc')
  expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible()
  browser_full(p,'moc',2,4.5);expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible()
  capture(p,f'moc-owner-{w}',short);c.close()
 stress=public_reviews(public,'noma')['reviews'];assert sorted(len(r['title']) for r in stress)==[0,140] and max(len(r['body']) for r in stress)==4000
 for w,h in [(320,920),(390,1400),(1440,1200)]:
  c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);p=c.new_page();browser_full(p,'noma',2,2.5)
  capture(p,f'noma-stress-{w}',stress);c.close()
 # Actual server paging contract independently before controlled small page in browser.
 first=public_reviews(public,query='?limit=1');second=public_reviews(public,query='?limit=1&offset=1');assert first['next_offset']==1 and second['next_offset'] is None
 assert first['revision']==second['revision']==m['revision'];assert [first['reviews'][0]['id'],second['reviews'][0]['id']]==[r['id'] for r in short]
 c=b.new_context(viewport={'width':390,'height':1400},device_scale_factor=1);p=c.new_page();obs=[];genuine_small_page(p,obs)
 p.goto(W+'/#/engagement/reviews?product=moc');expect(card_loc(p)).to_have_count(1)
 # Genuine server limit=1 returns one actual integer rating, while the
 # full-review UI must still render the authoritative aggregate of both.
 assert len(obs)==1 and obs[0]['count']==2 and obs[0]['average']==4.5 and obs[0]['ratings']==[first['reviews'][0]['rating']]
 assert obs[0]['ratings'][0] in (4,5) and obs[0]['ratings'][0]!=obs[0]['average']
 expect(p.get_by_role('heading',name='4.5 / 5 · 2 đánh giá',exact=True)).to_be_visible()
 expect(card_loc(p).get_by_role('img',name=f'{obs[0]["ratings"][0]} / 5 sao',exact=True)).to_be_visible()
 more=p.get_by_role('button',name='Xem thêm đánh giá',exact=True);expect(more).to_be_visible();more.click();expect(card_loc(p)).to_have_count(2);expect(more).to_have_count(0)
 expect(p.get_by_role('heading',name='4.5 / 5 · 2 đánh giá',exact=True)).to_be_visible()
 assert [(x['offset'],x['count']) for x in obs]==[(0,2),(1,2)],obs
 assert [x['average'] for x in obs]==[4.5,4.5],obs
 p.reload();expect(card_loc(p)).to_have_count(1);expect(more).to_be_visible()
 hidden=short[0];active=short[1];result=req(staff,'POST','/admin/engagement/reviews/'+hidden['id']+'/moderate',{'action':'hide','reason':'off_topic'});assert result['state']=='hidden'
 after=public_reviews(public);assert after['count']==1 and after['average']==active['rating'] and after['revision']!=m['revision'] and [r['id'] for r in after['reviews']]==[active['id']]
 more.click();expect(p.get_by_text('Đã tải lại đánh giá từ đầu để giữ danh sách hiện tại.',exact=True)).to_be_visible()
 expect(p.get_by_role('heading',name=f'{active["rating"]:.1f} / 5 · 1 đánh giá',exact=True)).to_be_visible()
 expect(card_loc(p)).to_have_count(1);expect(card_loc(p)).to_contain_text(active['title']);expect(card_loc(p)).not_to_contain_text(hidden['title']);expect(more).to_have_count(0)
 assert [(x['offset'],x['count']) for x in obs]==[(0,2),(1,2),(0,2),(1,1),(0,1)],obs
 assert [x['average'] for x in obs]==[4.5,4.5,4.5,active['rating'],active['rating']],obs
 ROWS.append({'case':'genuine_backend_paging_hide','actual':obs,'hidden':True,'public_revision_changed':True})
 p.reload();expect(card_loc(p)).to_have_count(1);expect(card_loc(p)).not_to_contain_text(hidden['title']);c.close()
 Path('result.json').write_text(json.dumps(ROWS,ensure_ascii=False,indent=2)+'\n')
 print('PASS two actual owners four UI submitted reviews via real orders/staff; public guest/owner cards, paging/hidden revision, privacy/omission/long body')
 b.close()
