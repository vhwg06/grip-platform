"""Real local published PDP previews: no direct review POST, no fabricated responses."""
import os,json,uuid,subprocess,secrets,time
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect,Error
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
ROWS=[]
CREDS={r:{'email':os.environ['QA_'+r+'_EMAIL'],'password':os.environ['QA_'+r+'_PASSWORD']} for r in ('CUSTOMER','OTHER','STAFF')}
def req(ctx,method,path,data=None,want=200,headers=None):
 kw={'method':method}
 if data is not None:kw['data']=data
 if headers:kw['headers']=headers
 r=ctx.fetch(A+path,**kw);assert r.status==want,(method,path,r.status,want)
 return r.json() if want!=204 else None
def eligibility(ctx,pid):return req(ctx,'GET','/engagement/products/'+pid+'/eligibility')
def pub(ctx,pid='moc',limit=None):return req(ctx,'GET','/engagement/products/'+pid+'/reviews'+('' if limit is None else '?limit='+str(limit)))
def new_owner(role):
 email=f'preview-{uuid.uuid4().hex}@example.test';password=secrets.token_hex(20)
 subprocess.run([os.environ['GRIP_PROVISION_BIN'],email,'Synthetic preview owner'],input=password.encode(),stdout=subprocess.DEVNULL,check=True)
 CREDS[role]={'email':email,'password':password}
def deliver(ctx,staff,role,pids):
 for pid in pids:assert eligibility(ctx,pid)=={'eligible':False,'already_submitted':False}
 items=[{'product_id':p,'variant_id':'natural','quantity':1} for p in pids]
 opt=next(x for x in req(ctx,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
 q=req(ctx,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
 order=req(ctx,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic preview '+role,'phone':'0900000000','delivery_address':'Synthetic local test fixture','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
 for state in ('confirmed','shipping','delivered'):req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})
 for pid in pids:assert eligibility(ctx,pid)=={'eligible':True,'already_submitted':False}
def signin(p,role,pid):
 p.goto(W+'/#/engagement/reviews?product='+pid);p.get_by_role('link',name='Đăng nhập để kiểm tra quyền đánh giá',exact=True).click()
 p.get_by_label('Email',exact=True).fill(CREDS[role]['email']);p.get_by_label('Mật khẩu',exact=True).fill(CREDS[role]['password']);p.get_by_role('button',name='Đăng nhập',exact=True).click();expect(p).to_have_url(W+'/#/engagement/reviews?product='+pid)
def submit(p,ctx,role,pid,rating,title,body):
 if not p.url.endswith('/engagement/reviews?product='+pid):p.goto(W+'/#/engagement/reviews?product='+pid)
 write=p.get_by_role('button',name='Viết đánh giá',exact=True);expect(write).to_be_visible();write.click()
 form=p.locator('form').filter(has=p.locator('input[name=rating]'));form.get_by_role('radio',name=f'{rating} sao',exact=True).click();form.locator('input[name=title]').fill(title);form.locator('textarea[name=body]').fill(body)
 with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/api/v1/engagement/products/'+pid+'/reviews') as response:form.get_by_role('button',name='Gửi đánh giá',exact=True).click()
 sent=response.value;assert sent.status==201 and sent.request.post_data_json=={'rating':rating,'title':title,'body':body}
 expect(p.get_by_text('Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.',exact=True)).to_be_visible();assert eligibility(ctx,pid)=={'eligible':False,'already_submitted':True}
 return sent.json()['id']
def moderate(staff,id,action='approve',reason=None):
 r=req(staff,'POST','/admin/engagement/reviews/'+id+'/moderate',{'action':action,'reason':reason});assert r['id']==id and r['state']==('published' if action=='approve' else 'hidden')
def review_moderation_snapshot(staff,public,ids):
 return {'queues':{state:req(staff,'GET','/admin/engagement/reviews?state='+state+'&limit=100&offset=0') for state in ('pending','published','rejected','hidden')},
  'history':{ident:req(staff,'GET','/admin/engagement/reviews/'+ident+'/history') for ident in ids},
  'moc':pub(public,'moc'),'noma':pub(public,'noma')}
def approve_compliant_criticism(browser,staff,public,records):
 ident=records[('FOURTH','moc')];ids=list(records.values());before=review_moderation_snapshot(staff,public,ids)
 assert len(before['queues']['pending'])==1 and before['history'][ident]==[]
 canonical=before['queues']['pending'][0]
 assert canonical['id']==ident and canonical['product_id']=='moc' and canonical['rating']==3 and canonical['title']=='Đánh giá chờ' and canonical['body']=='Ghế hơi cứng.' and canonical['verified_purchase'] is True and canonical['state']=='pending' and canonical['published_at'] is None
 assert before['moc']['count']==3 and all(row['id']!=ident for row in before['moc']['reviews'])
 ctx=browser.new_context(viewport={'width':1440,'height':900},device_scale_factor=1)
 try:
  p=ctx.new_page();p.set_default_timeout(15000);errors=[];writes=[]
  p.on('pageerror',lambda error:errors.append(True))
  def observe(request):
   path=urlsplit(request.url).path
   if request.method not in ('GET','HEAD','OPTIONS') and path.startswith('/api/v1/admin/engagement/reviews'):writes.append((request.method,path))
  p.on('request',observe)
  p.goto(W+'/#/admin/reviews');expect(p.get_by_role('heading',name='Đăng nhập quản trị',exact=True)).to_be_visible()
  p.get_by_label('Email quản trị',exact=True).fill(CREDS['STAFF']['email']);p.get_by_label('Mật khẩu quản trị',exact=True).fill(CREDS['STAFF']['password'])
  queue_path='/api/v1/admin/engagement/reviews'
  with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==queue_path) as queue_read:
   p.get_by_role('button',name='Đăng nhập',exact=True).click()
  response=queue_read.value;assert response.status==200 and response.url.startswith(W+queue_path+'?')
  assert parse_qs(urlsplit(response.url).query)=={'state':['pending'],'limit':['100'],'offset':['0']} and response.json()==before['queues']['pending']
  expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
  assert p.url==W+'/#/admin/reviews'
  row=p.locator('article.queue-row');expect(row).to_have_count(1);expect(row.get_by_text(canonical['title'],exact=True)).to_be_visible()
  history_path=queue_path+'/'+ident+'/history'
  with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+history_path) as history_read:
   row.get_by_role('button',name='Xem đánh giá',exact=True).click()
  assert history_read.value.status==200 and history_read.value.json()==[]
  detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=canonical['title'],exact=True))
  expect(detail).to_be_visible();expect(detail.locator(':scope > p').first).to_have_text(canonical['product_name']+' · 3/5 · Chờ duyệt')
  expect(detail.get_by_text(canonical['body'],exact=True)).to_be_visible()
  expect(detail.get_by_text('Đã xác minh đơn mua hàng.',exact=True)).to_be_visible()
  expect(detail.get_by_text('Chưa có lịch sử.',exact=True)).to_be_visible()
  assert detail.locator('input,textarea,select,[contenteditable=true]').count()==0
  detail.get_by_role('button',name='Từ chối',exact=True).click()
  reason=detail.get_by_label('Lý do');confirm=detail.get_by_role('button',name='Xác nhận',exact=True)
  expect(reason).to_have_value('');expect(confirm).to_be_disabled()
  assert reason.locator('option').evaluate_all("options=>options.map(o=>[o.value,o.textContent.trim()])")==[['','Chọn lý do'],['spam','Nội dung rác'],['off_topic','Không liên quan'],['abusive','Nội dung xúc phạm'],['private_information','Thông tin riêng tư']]
  assert confirm.evaluate('e=>e.tagName==="BUTTON"&&e.disabled===true')
  confirm.scroll_into_view_if_needed();box=confirm.bounding_box();assert box
  point={'x':box['x']+box['width']/2,'y':box['y']+box['height']/2}
  assert confirm.evaluate('(e,pt)=>e.contains(document.elementFromPoint(pt.x,pt.y))',point)
  p.mouse.click(point['x'],point['y']);expect(confirm).to_be_disabled();expect(reason).to_have_value('')
  assert writes==[] and review_moderation_snapshot(staff,public,ids)==before
  detail.get_by_role('button',name='Hủy',exact=True).click();expect(reason).to_have_count(0);expect(confirm).to_have_count(0)
  assert writes==[] and review_moderation_snapshot(staff,public,ids)==before
  detail.get_by_role('button',name='Phê duyệt',exact=True).click()
  confirm=detail.get_by_role('button',name='Xác nhận',exact=True);expect(confirm).to_be_enabled();expect(detail.get_by_label('Lý do')).to_have_count(0)
  moderate_path=queue_path+'/'+ident+'/moderate'
  with p.expect_response(lambda response:response.request.method=='POST' and response.url==W+moderate_path) as approval:
   confirm.click()
  ack=approval.value;assert ack.status==200 and ack.request.post_data_json=={'action':'approve','reason':None}
  reply=ack.json();assert reply['id']==ident and reply['state']=='published' and reply['published_at']
  assert all(reply[k]==canonical[k] for k in ('product_id','rating','title','body'))
  expect(p.get_by_text('Đã cập nhật trạng thái kiểm duyệt.',exact=True)).to_be_visible();expect(p.locator('article.queue-row')).to_have_count(0)
  after=review_moderation_snapshot(staff,public,ids)
  assert after['queues']['pending']==[] and after['queues']['rejected']==before['queues']['rejected'] and after['queues']['hidden']==before['queues']['hidden']
  current=[r for r in after['queues']['published'] if r['id']==ident];assert len(current)==1 and current[0]['published_at']
  assert current[0]=={**canonical,'state':'published','published_at':current[0]['published_at']}
  assert [r for r in after['queues']['published'] if r['id']!=ident]==before['queues']['published']
  events=after['history'][ident];assert len(events)==1
  assert events[0]['action']=='approve' and events[0]['reason'] is None and events[0]['prior_state']=='pending' and events[0]['new_state']=='published' and events[0]['actor_id'] and events[0]['acted_at']
  assert all(after['history'][key]==before['history'][key] for key in ids if key!=ident)
  assert after['noma']==before['noma'] and after['moc']['count']==4 and after['moc']['average']==4.25 and after['moc']['revision']!=before['moc']['revision']
  published=[r for r in after['moc']['reviews'] if r['id']==ident];assert len(published)==1 and all(published[0][k]==canonical[k] for k in ('product_id','rating','title','body'))
  assert [r for r in after['moc']['reviews'] if r['id']!=ident]==before['moc']['reviews'] and writes==[('POST',moderate_path)] and not errors
  ROWS.append({'tag':'ENG-MOD-006 actual compliant critical review approved','rating':3,'civil_product_criticism_visible':True,'exact_supported_reasons_no_sentiment_or_rating':True,'blank_rejection_disabled_no_write':True,'real_cancel_no_write':True,'actual_single_approve_200':True,'authored_content_and_other_reviews_unchanged':True,'public_count':4,'average':4.25,'public_exact_criticism_visible':True})
 finally:ctx.close()
def actual_reads(p):
 observed=[]
 p.on('request',lambda r:observed.append(r.url) if r.method=='GET' and '/engagement/products/' in r.url and urlsplit(r.url).path.endswith('/reviews') else None)
 return observed
def assert_review_url(p,pid):
 href='#/engagement/reviews?product='+pid
 link=p.locator('section.review').get_by_role('link',name='Xem tất cả đánh giá',exact=False);expect(link).to_have_attribute('href',href)
 expect(p.locator('.price-proof a')).to_have_attribute('href',href)
 expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0)
 return link
def cards(p):return p.locator('section.review article.published-review-card')
def empty(p):
 expect(p.locator('.review.review-empty')).to_be_visible();expect(p.locator('.review-empty-message')).to_have_text('Chưa có đánh giá được hiển thị.')
 expect(cards(p)).to_have_count(0);expect(p.locator('.price-proof a')).to_have_count(0);expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0)
def raw_expected(public,pid):
 page=pub(public,pid,3);allrows=pub(public,pid)
 assert page['count']==allrows['count'] and page['average']==allrows['average'] and page['revision']==allrows['revision'] and page['reviews']==allrows['reviews'][:3]
 assert all(r['product_id']==pid and r['verified_purchase'] and r['author_display']=='Khách hàng GRIP' and set(r)=={'id','product_id','rating','title','body','published_at','author_display','verified_purchase'} for r in page['reviews'])
 return page
def inspect(p,public,pid,tag,capture=True):
 page=raw_expected(public,pid);c=cards(p);section=p.locator('section.review')
 display=p.evaluate('(v)=>v.toFixed(1)',page['average'])
 expect(section.locator('p').first).to_contain_text(f'{display} / 5 · {page["count"]} đánh giá');assert_review_url(p,pid)
 expected=page['reviews'][:3 if p.viewport_size['width']>=760 else 2]
 expect(c).to_have_count(len(expected));metric=[]
 for i,r in enumerate(expected):
  card=c.nth(i);rating=card.get_by_role('img',name=f'{r["rating"]} / 5 sao',exact=True);expect(rating).to_have_count(1)
  assert rating.locator('svg path[data-filled=true]').count()==r['rating']
  expect(card.locator('p')).to_have_text(r['body'],use_inner_text=True)
  if r['title']:expect(card.locator('strong')).to_have_text(r['title'],use_inner_text=True)
  else:expect(card.locator('strong')).to_have_count(0)
  date=p.evaluate('(d)=>new Date(d).toLocaleDateString("vi-VN")',r['published_at'])
  expect(card.locator('small')).to_have_text('Đã mua hàng · Khách hàng GRIP · '+date)
  assert 'Synthetic preview' not in card.inner_text() and '0900000000' not in card.inner_text()
  m=card.evaluate('''e=>{const rr=e.getBoundingClientRect(),rect=f=>{const r=f.getBoundingClientRect();return {x:r.x-rr.x,y:r.y-rr.y,w:r.width,h:r.height}};return {root:rect(e),rating:rect(e.querySelector('.published-review-rating')),body:rect(e.querySelector('p')),meta:rect(e.querySelector('small')),scroll:e.scrollWidth,client:e.clientWidth}}''')
  assert m['rating']['x']==24 and m['rating']['w']==73 and m['rating']['h']==16 and m['body']['x']==104,m
  assert m['meta']['y']>=m['body']['y']+m['body']['h'] and m['scroll']<=m['client'],m
  if pid=='moc' and p.viewport_size['width'] in (390,1440):
   assert (m['root']['w'],m['root']['h'])==((294,110) if p.viewport_size['width']==390 else (992,92)),m
  if len(r['body'])==4000:assert m['body']['h']>110,m
  metric.append({'rating':r['rating'],'title_present':bool(r['title']),'card':m})
  if capture:card.screenshot(path=f'{tag}-{i}-{r["rating"]}-card.png',animations='disabled');rating.screenshot(path=f'{tag}-{i}-{r["rating"]}-stars.png',animations='disabled')
 assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
 if capture:
  section.screenshot(path=f'{tag}-section.png',animations='disabled');p.screenshot(path=f'{tag}-page.png',full_page=True,animations='disabled')
 ROWS.append({'tag':tag,'viewport':p.viewport_size,'dpr':p.evaluate('devicePixelRatio'),'count':page['count'],'average':page['average'],'expected_ratings':[r['rating'] for r in expected],'actual_cards':metric})
 return page
with sync_playwright() as pw:
 staff=pw.request.new_context();public=pw.request.new_context();req(staff,'POST','/admin/session',CREDS['STAFF'],204)
 req(public,'GET','/admin/engagement/reviews?state=pending',want=401)
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True)
 new_owner('THIRD');new_owner('FOURTH')
 records={};spec=[('CUSTOMER',5,'Ghế chắc','Ngồi êm.'),('OTHER',4,'Gọn','Lắp ráp dễ.'),('THIRD',5,'Tốt','Phù hợp.'),('FOURTH',3,'Đánh giá chờ','Ghế hơi cứng.')]
 for i,(role,r,t,body) in enumerate(spec):
  owner=pw.request.new_context();req(owner,'POST','/auth/login',CREDS[role]);pids=['moc','noma'] if i<2 else ['moc'];deliver(owner,staff,role,pids)
  ctx=b.new_context(viewport={'width':390,'height':920},device_scale_factor=1);p=ctx.new_page();p.set_default_timeout(15000);signin(p,role,'moc')
  records[(role,'moc')]=submit(p,owner,role,'moc',r,t,body)
  if i<2:records[(role,'noma')]=submit(p,owner,role,'noma',2+i,'T'*140 if i==0 else '', 'B'*4000 if i==0 else 'Nệm phù hợp.')
  assert pub(public)['count']==0
  owner.dispose();ctx.close()
 # True empty PDP even though all reviews are pending.
 c=b.new_context(viewport={'width':390,'height':820},device_scale_factor=1);p=c.new_page();p.goto(W+'/#/products/moc');empty(p);c.close()
 for role in ('CUSTOMER','OTHER','THIRD'):moderate(staff,records[(role,'moc')])
 for role in ('CUSTOMER','OTHER'):moderate(staff,records[(role,'noma')])
 assert pub(public)['count']==3 and abs(pub(public)['average']-14/3)<1e-9
 for w,h in [(390,820),(1440,900)]:
  ctx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);p=ctx.new_page();observed=actual_reads(p);p.goto(W+'/#/products/moc')
  inspect(p,public,'moc',f'guest-{w}')
  assert len(observed)==1 and parse_qs(urlsplit(observed[0]).query)=={'limit':['3']},observed
  signin(p,'FOURTH','moc');p.goto(W+'/#/products/moc');inspect(p,public,'moc',f'owner-{w}')
  assert all('Đánh giá chờ' not in c.inner_text() for c in cards(p).all())
  # Both price and bottom link lead to authoritative full destination.
  assert_review_url(p,'moc').click();expect(p).to_have_url(W+'/#/engagement/reviews?product=moc');expect(p.locator('main article.published-review-card')).to_have_count(3)
  p.goto(W+'/#/products/moc');assert_review_url(p,'moc');p.locator('.price-proof a').click();expect(p).to_have_url(W+'/#/engagement/reviews?product=moc')
  ctx.close()
 approve_compliant_criticism(b,staff,public,records);assert pub(public)['count']==4
 ctx=b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1);p=ctx.new_page()
 # ENG-CAT-001: genuine bounded PDP preview of four independently
 # delivered/approved reviews, not the arithmetic of three visible cards.
 def real_moc_review_get(response,query):
  url=urlsplit(response.url);origin=urlsplit(W)
  return response.request.method=='GET' and (url.scheme,url.netloc)==(origin.scheme,origin.netloc) and url.path=='/api/v1/engagement/products/moc/reviews' and parse_qs(url.query,keep_blank_values=True)==query
 with p.expect_response(lambda response:real_moc_review_get(response,{'limit':['3']})) as preview_read:
  p.goto(W+'/#/products/moc')
 response=preview_read.value;assert response.status==200
 actual_preview=response.json();authority=inspect(p,public,'moc','bounded-4',False)
 assert actual_preview==authority and authority['count']==4 and authority['average']==4.25 and authority['revision'] and authority['next_offset']==3 and len(authority['reviews'])==3
 full_authority=pub(public,'moc');assert full_authority['count']==4 and full_authority['average']==4.25 and full_authority['revision']==authority['revision'] and full_authority['next_offset'] is None
 assert sorted(r['rating'] for r in full_authority['reviews'])==[3,4,5,5] and full_authority['reviews'][:3]==authority['reviews']
 expect(cards(p)).to_have_count(3)
 rendered_ratings=cards(p).locator('.published-review-rating').evaluate_all("""es=>es.map(e=>({rating:Number(e.getAttribute('aria-label').split(' ')[0]),filled:e.querySelectorAll('svg path[data-filled="true"]').length}))""")
 assert rendered_ratings==[{'rating':r['rating'],'filled':r['rating']} for r in authority['reviews']]
 visible_average=sum(r['rating'] for r in rendered_ratings)/len(rendered_ratings)
 provider_display=p.evaluate('(v)=>v.toFixed(1)',authority['average']);visible_display=p.evaluate('(v)=>v.toFixed(1)',visible_average)
 assert provider_display=='4.3' and visible_average!=authority['average'] and visible_display!=provider_display
 expect(p.locator('section.review p').first).to_contain_text(f'{provider_display} / 5 · 4 đánh giá')
 expect(p.locator('section.review p').first).not_to_contain_text(f'{visible_display} / 5')
 expect(p.locator('.price-proof a')).to_contain_text(f'{provider_display} · 4 đánh giá')
 with p.expect_response(lambda response:real_moc_review_get(response,{})) as full_read:
  assert_review_url(p,'moc').click()
 actual_full=full_read.value;assert actual_full.status==200 and actual_full.json()==full_authority
 expect(p).to_have_url(W+'/#/engagement/reviews?product=moc')
 expect(p.get_by_role('heading',name=f'{provider_display} / 5 · 4 đánh giá',exact=True)).to_be_visible()
 expect(p.locator('main article.published-review-card')).to_have_count(4)
 for i,row in enumerate(full_authority['reviews']):
  card=p.locator('main article.published-review-card').nth(i);expect(card.get_by_role('img',name=f'{row["rating"]} / 5 sao',exact=True)).to_be_visible();expect(card.locator('p')).to_have_text(row['body'],use_inner_text=True)
 ROWS.append({'tag':'ENG-CAT-001 actual bounded provider aggregate','count':authority['count'],'average':authority['average'],'actual_preview_rows':len(rendered_ratings),'provider_display':provider_display,'visible_subset_average':visible_average,'visible_subset_display':visible_display,'full_route_authority_matches':True,'actual_provider_aggregate_differs_from_visible_subset':True})
 hidden=records[('FOURTH','moc')];moderate(staff,hidden,'hide','off_topic');assert pub(public)['count']==3
 p.goto(W+'/#/products/moc');inspect(p,public,'moc','after-hide',False);expect(p.locator('section.review')).not_to_contain_text('Đánh giá chờ');ctx.close()
 for w in (320,390,1440):
  ctx=b.new_context(viewport={'width':w,'height':820},device_scale_factor=1);p=ctx.new_page();p.goto(W+'/#/products/noma');inspect(p,public,'noma',f'long-{w}');ctx.close()
 # Hold an authentic real Mộc GET across actual product navigation; no fabricated response.
 ctx=b.new_context(viewport={'width':390,'height':820},device_scale_factor=1);p=ctx.new_page();held=[]
 def hold(route):
  response=route.fetch();assert response.ok;held.append((route,response));return
 p.route('**/api/v1/engagement/products/moc/reviews*',hold);p.goto(W+'/#/products/moc')
 expect(p.locator('section.review p').first).to_contain_text('Đang tải đánh giá…');expect(cards(p)).to_have_count(0)
 deadline=time.monotonic()+10
 while not held and time.monotonic()<deadline:p.wait_for_timeout(20) # pump the actual request handler, bounded on real response
 assert len(held)==1
 p.goto(W+'/#/products/noma');inspect(p,public,'noma','route-before-release',False)
 route,response=held[0]
 try:route.fulfill(response=response)
 except Error:pass # expected if actual request aborted on product switch
 inspect(p,public,'noma','route-after-release',False)
 expect(p.locator('section.review')).not_to_contain_text('Ghế chắc')
 p.unroute('**/api/v1/engagement/products/moc/reviews*',hold)
 p.route('**/api/v1/engagement/products/moc/reviews*',lambda route:route.abort('failed'))
 p.goto(W+'/#/products/moc');expect(p.locator('section.review p').first).to_have_text('Chưa tải được đánh giá.');expect(cards(p)).to_have_count(0);expect(p.locator('.price-proof a')).to_have_count(0)
 p.unroute('**/api/v1/engagement/products/moc/reviews*')
 p.reload();inspect(p,public,'moc','after-error-refresh',False)
 for role in ('CUSTOMER','OTHER'):moderate(staff,records[(role,'noma')],'hide','off_topic')
 assert pub(public,'noma')['count']==0
 p.goto(W+'/#/products/noma');empty(p);ctx.close()
 Path('result.json').write_text(json.dumps(ROWS,ensure_ascii=False,indent=2)+'\n')
 print('PASS authentic delivered owner UI submits, bounded published preview, exact aggregate/links, pending/hidden/long/omitted title, old response/error/empty controls')
 b.close()
