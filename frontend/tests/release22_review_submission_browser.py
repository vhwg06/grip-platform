"""Actual authorized review submission → staff queue/detail → moderation history.
Only a disposable loopback GRIP test stack; no external payment/shipment/message."""
import os,json,pathlib,time,uuid,hashlib,math,re
from xml.etree import ElementTree as ET
from datetime import datetime,timedelta,timezone
from urllib.parse import urlsplit,parse_qs,urlencode
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL']
assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
VN=timezone(timedelta(hours=7));results=[]
def dt(value):return datetime.fromisoformat(value.replace('Z','+00:00'))
def creds(role):return {'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']}
def login(page,role):
 page.goto(W+'/#/admin/reviews');page.locator('input[type=email]:visible').fill(creds(role)['email']);page.locator('input[type=password]:visible').fill(creds(role)['password']);page.get_by_role('button',name='Đăng nhập',exact=True).click()
 expect(page.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
def req(ctx,method,path,data=None,want=200,headers=None):
 opts={'method':method}
 if data is not None:opts['data']=data
 if headers:opts['headers']=headers
 r=ctx.fetch(A+path,**opts);assert r.status==want,(method,path,r.status,want)
 return r.json() if r.status!=204 else None
def query(ctx,state='pending',**kwargs):
 return req(ctx,'GET','/admin/engagement/reviews?'+urlencode({'state':state,**kwargs}))
def matched_queue(page,title):
 row=page.locator('article.queue-row').filter(has_text=title);expect(row).to_have_count(1);return row
def original(container,record):
 line=container.locator('.submitted-time');expect(line).to_have_count(1);expect(line).to_contain_text('Ngày gửi:')
 t=line.locator('time');expect(t).to_have_attribute('datetime',record['submitted_at'])
 expected=t.evaluate('e=>new Intl.DateTimeFormat("vi-VN",{dateStyle:"medium",timeStyle:"medium",timeZone:"Asia/Ho_Chi_Minh"}).format(new Date(e.dateTime))+" (giờ Việt Nam)"')
 expect(t).to_have_text(expected);assert 'Không ghi nhận' not in line.inner_text()
 return expected
def immutable_review_detail(detail,record,state):
 # Only explicit policy decisions are available; authored content/rating is read-only.
 labels={'pending':'Chờ duyệt','published':'Đã đăng','rejected':'Đã từ chối','hidden':'Đã ẩn'}
 buttons={'pending':['Về danh sách','Phê duyệt','Từ chối'],'published':['Về danh sách','Ẩn đánh giá'],'rejected':['Về danh sách'],'hidden':['Về danh sách']}
 expect(detail).to_be_visible()
 expect(detail.get_by_role('heading',name=record['title'],exact=True)).to_have_count(1)
 expect(detail.get_by_text(record['body'],exact=True)).to_have_count(1)
 product_label=(record['product_name'] or '').strip() or record['product_id']
 expect(detail.locator(':scope > p').first).to_have_text(f'{product_label} · {record["rating"]}/5 · {labels[state]}')
 expect(detail.get_by_text('Đã xác minh đơn mua hàng.',exact=True)).to_be_visible()
 original(detail,record)
 assert detail.locator('input,textarea,select,[contenteditable],[role=textbox],[role=spinbutton],form').count()==0
 expect(detail.get_by_role('button')).to_have_count(len(buttons[state]))
 assert [v.strip() for v in detail.get_by_role('button').all_text_contents()]==buttons[state],'unexpected review detail action'
 for label in buttons[state]:expect(detail.get_by_role('button',name=label,exact=True)).to_be_enabled()
def fits(page):
 assert page.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
def moderation_authority(staff,public,fixtures):
 return {'pending':query(staff),'published':query(staff,'published'),'rejected':query(staff,'rejected'),'hidden':query(staff,'hidden'),
  'history':{r['id']:req(staff,'GET','/admin/engagement/reviews/'+r['id']+'/history') for r in fixtures},
  'public':{r['product_id']:req(public,'GET','/engagement/products/'+r['product_id']+'/reviews') for r in fixtures}}
# Original pinned generic pending-empty designs; only neutral body crops.
REPO=pathlib.Path(__file__).resolve().parents[2]
EMPTY_SOURCE={
 720:('1003:10116','State-Engagement-Admin-Reviews-Pending-empty-Desktop-720__1003-10116.svg','0cd91c35234e91aa80183ec633755aa0e669ba34',(720,520),(0,92,720,220)),
 390:('1003:10117','State-Engagement-Admin-Reviews-Pending-empty-Mobile-390__1003-10117.svg','ff6787d86a1716044d9c88640046e663c0129949',(390,620),(0,128,390,204)),
}
def empty_png(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def empty_source_capture(browser,width):
 node,name,blob,canvas,body=EMPTY_SOURCE[width]
 path=REPO/'figma/08-module-engagement/admin-review-moderation-decide-whether-feedback'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 try:
  page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
  assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
  crop=dict(zip(('x','y','width','height'),body));out=pathlib.Path(f'reviews-pending-empty-{width}-source.png')
  page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True)
  rendered=empty_png(out);assert rendered['dimensions']==[crop['width'],crop['height']]
  return {'node':node,'source_blob':blob,'source_file':str(path.relative_to(REPO)),'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered}
 finally:ctx.close()
def pending_empty_capture(p,source,width,height,staff,public,fixtures,authority,writes):
 assert p.viewport_size=={'width':width,'height':height} and p.evaluate('devicePixelRatio')==1 and p.url==W+'/#/admin/reviews'
 assert authority['pending']==[] and len(authority['published'])==1 and len(authority['rejected'])==1 and authority['hidden']==[]
 assert all(len(events)==1 for events in authority['history'].values())
 panel=p.locator('.review-queue-empty');expect(panel).to_be_visible()
 heading=panel.get_by_role('heading',name='Không có đánh giá nào đang chờ kiểm duyệt.',exact=True);expect(heading).to_be_visible()
 count=panel.get_by_text('0 chờ',exact=True);expect(count).to_be_visible()
 eyebrow=panel.get_by_text('ĐANG CHỜ',exact=True);expect(eyebrow).to_be_visible()
 helper=panel.get_by_text('Hiện không có đánh giá nào cần xử lý.',exact=True);expect(helper).to_be_visible()
 context=panel.locator('.review-filter-context');expect(context).to_have_text('Bộ lọc hiện tại: Chờ duyệt')
 # Strict structural/text allowlist, not a fragile concatenated whitespace boundary.
 assert panel.locator(':scope > *').count()==4 and panel.locator('.review-empty-top > *').count()==2
 assert panel.locator('a,img,svg,input,button,textarea,select,video,audio,iframe,object,embed,canvas').count()==0
 expect(p.get_by_role('button',name='Chờ duyệt',exact=True)).to_have_attribute('aria-pressed','true')
 expect(p.locator('article.queue-row')).to_have_count(0)
 expect(p.get_by_role('button',name='Trang trước',exact=True)).to_be_disabled();expect(p.get_by_role('button',name='Trang sau',exact=True)).to_be_disabled()
 for label in ('Phê duyệt','Từ chối','Ẩn đánh giá','Xác nhận'):expect(p.get_by_role('button',name=label,exact=True)).to_have_count(0)
 assert writes==[] and moderation_authority(staff,public,fixtures)==authority
 p.evaluate('document.fonts.ready')
 # Real browser scroll only: position the actual native panel clear of the
 # application header; no DOM/style/fixture changes to manufacture the image.
 panel.evaluate("(e)=>window.scrollTo({top:Math.max(0,e.getBoundingClientRect().top+scrollY-80),behavior:'instant'})")
 def measure(loc):
  return loc.evaluate("""e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {rect:{x:r.x,y:r.y,width:r.width,height:r.height},bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,font:s.fontSize,line:s.lineHeight,weight:s.fontWeight}}""")
 panel_geo=measure(panel);box=panel_geo['rect'];context_geo=measure(context);end=context_geo['rect']['y']+context_geo['rect']['height']+16
 assert end<=box['y']+box['height'] and end>box['y']
 x,y=math.floor(box['x']),math.floor(box['y']);right,bottom=math.ceil(box['x']+box['width']),math.ceil(end)
 clip={'x':x,'y':y,'width':right-x,'height':bottom-y}
 padding={'left':box['x']-x,'top':box['y']-y,'right':right-box['x']-box['width'],'bottom':bottom-end}
 assert x>=0 and y>=0 and right<=width and bottom<=height and all(0<=v<1 for v in padding.values()),clip
 for loc in (eyebrow,count,heading,helper,context):
  assert loc.evaluate("""e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}""")
 assert panel.evaluate("e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+3))}")
 assert not panel.evaluate('e=>e.contains(document.activeElement)||!!e.querySelector(":focus-visible")')
 scroll=p.evaluate('()=>({x:scrollX,y:scrollY})')
 metrics={'panel':panel_geo,'eyebrow':measure(eyebrow),'count':measure(count),'heading':measure(heading),'helper':measure(helper),'filter_context':context_geo}
 out=pathlib.Path(f'reviews-pending-empty-{width}-actual.png')
 p.screenshot(path=str(out),clip=clip,animations='disabled');actual=empty_png(out)
 assert actual['dimensions']==[clip['width'],clip['height']]
 assert measure(panel)==panel_geo and measure(context)==context_geo and p.evaluate('()=>({x:scrollX,y:scrollY})')==scroll
 assert not panel.evaluate('e=>e.contains(document.activeElement)||!!e.querySelector(":focus-visible")')
 assert writes==[] and moderation_authority(staff,public,fixtures)==authority
 return {'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':'/admin/reviews','fixture':'isolated synthetic staff; actual Mộc approved and Noma rejected; all prior pending reviews decided','state':'canonical pending queue empty, unfiltered default, zero pending, generic neutral body','viewport':[width,height],'dpr':1,'actual_panel':box,'actual_pixel_clip':clip,'actual_edge_padding_css_px':padding,'scroll':scroll,'metrics':metrics,'scope':'bounded generic empty body only through filter context plus16px; source navigation/header and actual trailing minimum-height blank/underlying shell/private context excluded. Source helper/count/filter wording or placement may differ; no whole-frame or pixel parity','revision':os.environ.get('GITHUB_SHA','local'),'functional':'PASS_SCOPED','assertions':{'actual_pending_queue_get_200_empty':True,'all_prior_decisions_done':True,'published_rejected_history_public_unchanged':True,'no_moderation_actions_or_capture_writes':True}}
with sync_playwright() as pw:
 customer=pw.request.new_context();staff=pw.request.new_context();public=pw.request.new_context();support=pw.request.new_context()
 req(customer,'POST','/auth/login',creds('CUSTOMER'));req(staff,'POST','/admin/session',creds('STAFF'),204);req(support,'POST','/admin/session',creds('SUPPORT'),204)
 req(public,'GET','/admin/engagement/reviews?state=pending',want=401)
 req(customer,'GET','/admin/engagement/reviews?state=pending',want=401)
 req(support,'GET','/admin/engagement/reviews?state=pending',want=403)
 # Minimal one authorized COD fixture containing two products; no provider/payment/shipment outside sandbox.
 items=[{'product_id':p,'variant_id':'natural','quantity':1} for p in ('moc','noma')]
 opt=next(x for x in req(customer,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
 q=req(customer,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
 order=req(customer,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic Review Fixture','phone':'0900000000','delivery_address':'Synthetic local test fixture','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
 for state in ('confirmed','shipping','delivered'):req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})
 fixtures=[]
 for pid,rating in [('moc',4),('noma',2)]:
  rp='/engagement/products/'+pid
  assert req(customer,'GET',rp+'/eligibility')['eligible']
  title='R22 submission '+pid
  req(customer,'POST',rp+'/reviews',{'rating':rating,'title':title,'body':'Synthetic local review timestamp test'},201)
  r=next(v for v in query(staff,q=title) if v['title']==title)
  assert r['verified_purchase'] and r['submitted_at'] and r['state']=='pending'
  assert req(public,'GET',rp+'/reviews')['count']==0
  assert 'phone' not in r and 'email' not in r
  fixtures.append(r)
 # Verify real API inclusive start/exclusive end at the *actual* authoritative submitted timestamp.
 for r in fixtures:
  stamp=r['submitted_at'];k={'q':r['title']}
  assert len(query(staff,submitted_after=stamp,**k))==1
  assert query(staff,submitted_before=stamp,**k)==[]
 results.append({'case':'exact API submitted timestamp boundary','inclusive_after':True,'exclusive_before':True,'records':len(fixtures),'role_denied':[401,401,403]})
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 empty_sources={w:empty_source_capture(b,w) for w in (720,390)};empty_evidence=[]
 pages=[]
 context_before=moderation_authority(staff,public,fixtures)
 assert context_before['pending']==fixtures and context_before['published']==[] and context_before['rejected']==[] and context_before['hidden']==[]
 assert all(events==[] for events in context_before['history'].values())
 for width in (390,1440):
  c=b.new_context(viewport={'width':width,'height':900},device_scale_factor=1);p=c.new_page();p.set_default_timeout(15000);errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
  login(p,'STAFF');pages.append((width,c,p,errs))
  expect(p.locator('article.queue-row')).to_have_count(2)
  # ENG-MOD-002: exact actual pending queue response and read-only
  # decision-relevant detail. Do not follow account/order links or emit IDs.
  context_writes=[]
  def observe_context_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/admin/'):
    context_writes.append(request.method)
  p.on('request',observe_context_write)
  try:
   queue_path='/api/v1/admin/engagement/reviews'
   with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==queue_path) as queue_read:
    p.reload()
   response=queue_read.value;assert response.status==200 and response.url.startswith(W+queue_path+'?')
   assert parse_qs(urlsplit(response.url).query,keep_blank_values=True)=={'state':['pending'],'limit':['100'],'offset':['0']}
   assert response.json()==context_before['pending']
   expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
   assert p.url==W+'/#/admin/reviews' and p.viewport_size=={'width':width,'height':900} and p.evaluate('devicePixelRatio')==1
   expect(p.locator('article.queue-row')).to_have_count(2)
   for r in fixtures:
    assert set(r)=={'id','product_id','product_name','rating','title','body','state','submitted_at','published_at','verified_purchase','owner_id','order_id'}
    assert r['state']=='pending' and r['verified_purchase'] is True and isinstance(r['rating'],int) and r['owner_id'] and r['order_id']
    row=matched_queue(p,r['title']);label=original(row,r);fits(p)
    history_path='/api/v1/admin/engagement/reviews/'+r['id']+'/history'
    with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==history_path) as history_read:
     row.get_by_role('button',name='Xem đánh giá',exact=True).click()
    history_response=history_read.value;assert history_response.status==200 and history_response.url==W+history_path and history_response.json()==context_before['history'][r['id']]==[]
    detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=r['title'],exact=True));expect(detail).to_be_visible();assert original(detail,r)==label
    expect(detail.get_by_role('heading',name=r['title'],exact=True)).to_have_count(1)
    product_label=(r['product_name'] or '').strip() or r['product_id']
    expect(detail.locator(':scope > p').first).to_have_text(f'{product_label} · {r["rating"]}/5 · Chờ duyệt')
    expect(detail.get_by_text(r['body'],exact=True)).to_have_count(1)
    expect(detail.get_by_text('Đã xác minh đơn mua hàng.',exact=True)).to_be_visible()
    refs=[('Mở sản phẩm','#/admin/products/'+r['product_id']),('Mở hồ sơ khách hàng','#/admin/customers/'+r['owner_id']),('Mở đơn hàng','#/admin/orders/'+r['order_id'])]
    assert detail.get_by_role('link').count()==len(refs)
    for name,href in refs:
     link=detail.get_by_role('link',name=name,exact=True);expect(link).to_be_visible()
     assert link.evaluate('(e,target)=>e.getAttribute("href")===target',href)
    # Canonical staff event context exposes only the permitted references;
    # no unrelated contact, delivery, payment or order contents in this detail.
    visible=detail.inner_text()
    assert all(value not in visible for value in (creds('CUSTOMER')['email'],'0900000000','Synthetic Review Fixture','Synthetic local test fixture','Mật khẩu','Số điện thoại','Địa chỉ giao hàng','Thanh toán','COD',r['owner_id'],r['order_id']))
    expect(detail.get_by_text('Chưa có lịch sử.',exact=True)).to_be_visible();fits(p)
    assert r['published_at'] is None
    immutable_review_detail(detail,r,'pending')
    results.append({'case':'ENG-MOD-007 immutable authored detail','width':width,'state':'pending','exact_rendered_author_fields_and_rating':True,'no_authored_edit_affordance':True,'only_allowed_decision_actions':True})
    p.get_by_role('button',name='Về danh sách',exact=True).click()
    assert p.url==W+'/#/admin/reviews' and context_writes==[] and moderation_authority(staff,public,fixtures)==context_before
    results.append({'case':'pending queue & detail','width':width,'product':r['product_id'],'original_iso':r['submitted_at'],'localized':label,'verified_purchase':True})
    results.append({'case':'ENG-MOD-002 exact decision-relevant detail','width':width,'actual_pending_queue_and_history_200':True,'rating_title_body_product_state_exact':True,'verified_purchase_and_submitted_time_exact':True,'appropriate_reference_hrefs_exact':True,'no_unrelated_contact_order_or_identity_content':True,'actual_no_write_or_navigation_authority_unchanged':True})
  finally:p.remove_listener('request',observe_context_write)
  # ENG-ADM-004: a moderator follows the selected review's real Catalog
  # link, not a reconstructed name/search result or a duplicated product view.
  # Keep both distinct real products and their canonical records intact.
  snapshots={x['id']:x for x in req(staff,'GET','/admin/products') if x['id'] in {f['product_id'] for f in fixtures}}
  assert set(snapshots)=={f['product_id'] for f in fixtures}
  assert len({x['name'] for x in snapshots.values()})==2
  order_before=next(x for x in req(staff,'GET','/admin/orders') if x['id']==order['id'])
  initial_queue=query(staff);history_before={f['id']:req(staff,'GET','/admin/engagement/reviews/'+f['id']+'/history') for f in fixtures}
  assert all(events==[] for events in history_before.values())
  navigation_writes=[]
  def navigation_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and any(part in urlsplit(request.url).path for part in ('/admin/products','/admin/engagement/reviews','/admin/orders','/admin/customers')):
    navigation_writes.append((request.method,urlsplit(request.url).path))
  p.on('request',navigation_write)
  for r in fixtures:
   pid=r['product_id'];canonical=snapshots[pid]
   matched_queue(p,r['title']).get_by_role('button',name='Xem đánh giá',exact=True).click()
   detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=r['title'],exact=True));expect(detail).to_be_visible()
   expect(detail.get_by_text('Chưa có lịch sử.',exact=True)).to_be_visible()
   expect(detail.get_by_text(canonical['name'],exact=False)).to_be_visible()
   link=detail.get_by_role('link',name='Mở sản phẩm',exact=True)
   expect(link).to_have_count(1);expect(link).to_have_attribute('href','#/admin/products/'+pid);expect(link).to_be_visible()
   preview_path='/admin/products/'+pid+'/storefront-preview'
   canonical_preview=req(staff,'GET',preview_path)
   assert canonical_preview['model']['name']==canonical['name'] and canonical_preview['model']['status']=='published'
   assert canonical_preview['default_variant'] and canonical_preview['default_variant']['sku']
   with p.expect_response(lambda response:urlsplit(response.url).path.endswith(preview_path) and response.request.method=='GET') as live_read:
    link.focus();expect(link).to_be_focused();p.keyboard.press('Enter')
    p.wait_for_url('**/#/admin/products/'+pid)
   response=live_read.value;assert response.ok and response.json()==canonical_preview
   lifecycle=p.locator('.lifecycle-view');expect(lifecycle).to_be_visible()
   expect(lifecycle.get_by_role('heading',name=canonical['name'],exact=True)).to_be_visible()
   expect(lifecycle.get_by_text('SKU: '+canonical_preview['default_variant']['sku'],exact=True)).to_be_visible()
   expect(lifecycle.get_by_role('button',name='Chỉnh sửa sản phẩm',exact=True)).to_be_enabled()
   expect(p.get_by_role('heading',name=r['title'],exact=True)).to_have_count(0)
   fits(p)
   p.go_back();p.wait_for_url('**/#/admin/reviews')
   expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
   matched_queue(p,r['title']);expect(p.locator('article.queue-row')).to_have_count(2)
   assert not navigation_writes,navigation_writes
   assert {x['id']:x for x in req(staff,'GET','/admin/products') if x['id'] in snapshots}==snapshots
   assert req(staff,'GET',preview_path)==canonical_preview
   assert query(staff)==initial_queue and req(staff,'GET','/admin/engagement/reviews/'+r['id']+'/history')==history_before[r['id']]
   assert next(x for x in req(staff,'GET','/admin/orders') if x['id']==order['id'])==order_before
   assert req(public,'GET','/engagement/products/'+pid+'/reviews')['count']==0
   results.append({'case':'ENG-ADM-004 canonical Catalog product navigation','width':width,'product':pid,'exact_href':True,'keyboard_enter':True,'canonical_lifecycle_and_default_sku':True,'browser_back_pending_queue':True,'read_only':True,'canonical_records_unchanged':True})
  p.remove_listener('request',navigation_write)
  # ENG-ADM-005: use the actual pending review's linked canonical evidence,
  # with the existing authorized staff session and one existing synthetic order.
  # Compare identities privately as booleans; never emit contacts, raw IDs,
  # account/Order response bodies, or screenshots of those destination pages.
  reference=next(v for v in fixtures if v['product_id']=='moc')
  assert reference['order_id']==order['id'] and all(v['owner_id']==reference['owner_id'] and v['order_id']==reference['order_id'] for v in fixtures)
  evidence_before=moderation_authority(staff,public,fixtures)
  profile_path='/admin/accounts/'+reference['owner_id'];order_path='/admin/orders';fulfillment_path=order_path+'/'+reference['order_id']+'/fulfillment'
  profile_before=req(staff,'GET',profile_path);assert profile_before['id']==reference['owner_id'] and profile_before['status']=='active' and profile_before['display_name']
  order_evidence_before=next(v for v in req(staff,'GET',order_path) if v['id']==reference['order_id'])
  assert order_evidence_before['id']==reference['order_id'] and order_evidence_before['status']=='delivered'
  fulfillment_before=req(staff,'GET',fulfillment_path);assert isinstance(fulfillment_before['groups'],list) and fulfillment_before['groups'] and isinstance(fulfillment_before['history'],list)
  evidence_writes=[]
  def observe_evidence_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/admin/'):evidence_writes.append(True)
  def canonical_evidence_unchanged():
   assert evidence_writes==[] and moderation_authority(staff,public,fixtures)==evidence_before
   assert req(staff,'GET',profile_path)==profile_before
   assert next(v for v in req(staff,'GET',order_path) if v['id']==reference['order_id'])==order_evidence_before
   assert req(staff,'GET',fulfillment_path)==fulfillment_before
  def open_linked_review():
   pending_row=matched_queue(p,reference['title'])
   with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+'/api/v1/admin/engagement/reviews/'+reference['id']+'/history') as linked_history:
    pending_row.get_by_role('button',name='Xem đánh giá',exact=True).click()
   assert linked_history.value.status==200 and linked_history.value.json()==evidence_before['history'][reference['id']]
   detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=reference['title'],exact=True))
   expect(detail).to_be_visible();expect(detail.get_by_text('Chưa có lịch sử.',exact=True)).to_be_visible()
   immutable_review_detail(detail,reference,'pending')
   return detail
  def back_to_pending():
   with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/admin/engagement/reviews') as pending_read:
    p.go_back()
   response=pending_read.value;assert response.status==200 and response.url.startswith(W+'/api/v1/admin/engagement/reviews?')
   assert parse_qs(urlsplit(response.url).query)=={'state':['pending'],'limit':['100'],'offset':['0']} and response.json()==evidence_before['pending']
   assert p.url==W+'/#/admin/reviews'
   expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
   expect(p.get_by_role('button',name='Chờ duyệt',exact=True)).to_have_attribute('aria-pressed','true')
   expect(p.locator('article.queue-row')).to_have_count(2);matched_queue(p,reference['title']);canonical_evidence_unchanged()
  p.on('request',observe_evidence_write)
  try:
   detail=open_linked_review()
   account_link=detail.get_by_role('link',name='Mở hồ sơ khách hàng',exact=True)
   account_route='/admin/customers/'+reference['owner_id']
   assert account_link.evaluate('(e,target)=>e.getAttribute("href")==="#"+target',account_route)
   account_link.focus();expect(account_link).to_be_focused()
   with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+'/api/v1'+profile_path) as account_read:
    p.keyboard.press('Enter')
   response=account_read.value;assert response.status==200 and response.json()==profile_before
   p.wait_for_url(W+'/#'+account_route);assert p.url==W+'/#'+account_route
   account_panel=p.locator('section.panel').filter(has=p.get_by_role('heading',name='Thông tin tài khoản',exact=True));expect(account_panel).to_be_visible()
   assert p.locator('h1').evaluate('(e,name)=>e.textContent.trim()===name',profile_before['display_name'])
   assert account_panel.locator(':scope > p').first.evaluate('e=>e.textContent.trim().endsWith(" · Hoạt động")')
   expect(p.get_by_role('heading',name=reference['title'],exact=True)).to_have_count(0)
   canonical_evidence_unchanged();back_to_pending()
   detail=open_linked_review()
   order_link=detail.get_by_role('link',name='Mở đơn hàng',exact=True)
   order_route=order_path+'/'+reference['order_id']
   assert order_link.evaluate('(e,target)=>e.getAttribute("href")==="#"+target',order_route)
   order_link.focus();expect(order_link).to_be_focused()
   with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+'/api/v1'+order_path) as order_read:
    with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+'/api/v1'+fulfillment_path) as fulfillment_read:
     p.keyboard.press('Enter')
   response=order_read.value;assert response.status==200
   assert [v for v in response.json() if v['id']==reference['order_id']]==[order_evidence_before]
   response=fulfillment_read.value;assert response.status==200 and response.json()==fulfillment_before
   p.wait_for_url(W+'/#'+order_route);assert p.url==W+'/#'+order_route
   order_panel=p.locator('section.panel').filter(has=p.get_by_role('heading',name='Chi tiết đơn hàng',exact=True));expect(order_panel).to_be_visible()
   assert p.locator('#admin-order-heading').evaluate('(e,code)=>e.textContent.trim()===code',order_evidence_before.get('code') or order_evidence_before['id'])
   expect(order_panel.get_by_text('Đã giao',exact=True)).to_be_visible()
   actions=p.locator('aside.panel').filter(has=p.get_by_role('heading',name='Thao tác',exact=True));expect(actions.get_by_text('Không có thao tác ở trạng thái này.',exact=True)).to_be_visible();expect(actions.get_by_role('button')).to_have_count(0)
   fulfillment_panel=p.locator('section.panel').filter(has=p.get_by_role('heading',name='Nhóm giao nhận',exact=True));expect(fulfillment_panel).to_be_visible()
   groups=fulfillment_panel.locator('article.variant');expect(groups).to_have_count(len(fulfillment_before['groups']))
   labels={'preparing':'Đang chuẩn bị','in_transit':'Đang vận chuyển','ready':'Sẵn sàng nhận','completed':'Hoàn thành','cancelled':'Đã hủy'}
   for i,g in enumerate(fulfillment_before['groups']):
    assert groups.nth(i).locator('h3').evaluate('(e,t)=>e.textContent.trim()===t',f'Nhóm {i+1} · {g["label"]}')
    expect(groups.nth(i).get_by_text(labels.get(g['status'],g['status']),exact=True)).to_be_visible()
   for action in ('Tách nhóm','Đổi lịch giao nhận','Xác nhận'):expect(fulfillment_panel.get_by_role('button',name=action,exact=True)).to_have_count(0)
   expect(p.get_by_role('heading',name=reference['title'],exact=True)).to_have_count(0)
   canonical_evidence_unchanged();back_to_pending()
   results.append({'case':'ENG-ADM-005 canonical Account and Order evidence navigation','width':width,'exact_actual_account_link_keyboard_and_get200':True,'exact_canonical_account_heading_and_status':True,'exact_actual_order_link_keyboard_and_get200':True,'canonical_delivered_order_and_fulfillment_get200':True,'terminal_no_transition_controls':True,'actual_back_pending_queue_both':True,'all_canonical_evidence_unchanged_no_write':True})
  finally:p.remove_listener('request',observe_evidence_write)
  # ENG-ADM-002: actual pending queue search by visible Catalog product name
  # (no internal ID) and exact operational rating, with real positive and
  # conflicting filters. Keep the original date and later state tests below.
  filter_before=moderation_authority(staff,public,fixtures)
  assert filter_before['pending']==fixtures
  search=p.get_by_role('searchbox');rating_filter=p.get_by_label('Số sao')
  expect(search).to_have_value('');expect(rating_filter).to_have_value('')
  expect(p.get_by_label('Từ ngày',exact=True)).to_have_value('');expect(p.get_by_label('Đến ngày',exact=True)).to_have_value('')
  assert len({r['product_name'] for r in fixtures})==2 and all(isinstance(r['product_name'],str) and r['product_name'].strip() for r in fixtures)
  filter_writes=[]
  def observe_filter_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/admin/'):filter_writes.append(True)
  p.on('request',observe_filter_write)
  def apply_filter(name,rating,expected):
   search.fill(name);rating_filter.select_option(rating)
   with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/admin/engagement/reviews') as filtered:
    p.get_by_role('button',name='Lọc đánh giá',exact=True).click()
   response=filtered.value;assert response.status==200 and response.url.startswith(W+'/api/v1/admin/engagement/reviews?')
   params={'state':['pending'],'limit':['100'],'offset':['0']}
   if name:params['q']=[name]
   if rating:params['rating']=[rating]
   assert parse_qs(urlsplit(response.url).query)==params,'review filter exact query mismatch'
   assert response.json()==expected,'review filter canonical rows mismatch'
   expect(p.locator('article.queue-row')).to_have_count(len(expected))
   for record in expected:
    row=matched_queue(p,record['title'])
    expect(row.get_by_text(record['product_name']+' · '+str(record['rating'])+'/5',exact=True)).to_be_visible()
   if not expected:expect(p.get_by_role('heading',name='Không có đánh giá phù hợp.',exact=True)).to_be_visible()
   assert filter_writes==[] and moderation_authority(staff,public,fixtures)==filter_before
  try:
   for record in fixtures:
    product_name=record['product_name'];other_rating=next(str(r['rating']) for r in fixtures if r['id']!=record['id'])
    assert str(record['rating'])!=other_rating
    apply_filter(product_name,'',[record])
    apply_filter(product_name,str(record['rating']),[record])
    apply_filter(product_name,other_rating,[])
   apply_filter('','',filter_before['pending'])
   expect(search).to_have_value('');expect(rating_filter).to_have_value('')
   expect(p.get_by_role('button',name='Chờ duyệt',exact=True)).to_have_attribute('aria-pressed','true')
   assert filter_writes==[] and moderation_authority(staff,public,fixtures)==filter_before
   results.append({'case':'ENG-ADM-002 visible product and rating filters','width':width,'actual_product_name_search_positive_both':True,'actual_matching_rating_both':True,'actual_conflicting_rating_empty_both':True,'exact_pending_get_params_and_authority':True,'cleared_filters_restore_actual_pending':True,'no_modification_or_internal_id_search':True})
  finally:p.remove_listener('request',observe_filter_write)
  # Filter same observed local day and verify prior local day excludes. Inspect actual request bounds.
  selected_day=dt(fixtures[0]['submitted_at']).astimezone(VN).date()
  for day,found in [(selected_day-timedelta(days=1),False),(selected_day,True)]:
   p.get_by_label('Từ ngày',exact=True).fill(day.isoformat());p.get_by_label('Đến ngày',exact=True).fill(day.isoformat())
   with p.expect_response(lambda r:'/admin/engagement/reviews?' in r.url and 'submitted_after' in r.url) as pending:
    p.get_by_role('button',name='Lọc đánh giá',exact=True).click()
   resp=pending.value;assert resp.ok
   params=parse_qs(urlsplit(resp.url).query)
   start=datetime.combine(day,datetime.min.time(),tzinfo=VN).astimezone(timezone.utc)
   end=start+timedelta(days=1)
   assert dt(params['submitted_after'][0])==start and dt(params['submitted_before'][0])==end
   expect(p.locator('article.queue-row')).to_have_count(2 if found else 0)
   results.append({'case':'observed local date filter','width':width,'day':day.isoformat(),'visible':2 if found else 0,'inclusive_after':params['submitted_after'][0],'exclusive_before':params['submitted_before'][0]})
  assert not errs,errs
 # Let real clock progress to verify timestamp distinction, then moderate through actual staff UI.
 time.sleep(1.2)
 _,_,p,_=pages[1]
 for r in fixtures:
  matched_queue(p,r['title']).get_by_role('button',name='Xem đánh giá',exact=True).click()
  action='Phê duyệt' if r['product_id']=='moc' else 'Từ chối'
  p.get_by_role('button',name=action,exact=True).click()
  moderation_path='/api/v1/admin/engagement/reviews/'+r['id']+'/moderate'
  # ENG-MOD-004: actual blank reason must not permit a moderation write.
  # Use the real existing pending Noma record and genuine native pointer input,
  # then retain the supported-reason rejection and complete backend authority.
  rejecting=action=='Từ chối';reject_writes=[]
  def observe_reject_write(request):
   path=urlsplit(request.url).path
   if request.method not in ('GET','HEAD','OPTIONS') and '/api/v1/admin/engagement/reviews' in path:
    reject_writes.append((request.method,path))
  p.on('request',observe_reject_write)
  try:
   if rejecting:
    before_reject=moderation_authority(staff,public,fixtures)
    assert before_reject['pending']==[r] and before_reject['rejected']==[] and before_reject['hidden']==[] and before_reject['history'][r['id']]==[]
    other=next(x for x in fixtures if x['id']!=r['id'])
    assert len(before_reject['published'])==1 and before_reject['published'][0]['id']==other['id'] and len(before_reject['history'][other['id']])==1
    empty_public=before_reject['public'][r['product_id']]
    assert empty_public['count']==0 and empty_public['average'] is None and empty_public['reviews']==[] and empty_public['next_offset'] is None
    reason=p.get_by_label('Lý do');confirm=p.get_by_role('button',name='Xác nhận',exact=True)
    expect(reason).to_have_value('');expect(confirm).to_be_disabled()
    assert confirm.evaluate('e=>e.tagName==="BUTTON"&&e.disabled===true')
    assert reason.locator('option').evaluate_all('(options)=>options.filter(o=>o.value==="off_topic").length')==1
    confirm.scroll_into_view_if_needed();box=confirm.bounding_box();assert box
    point={'x':box['x']+box['width']/2,'y':box['y']+box['height']/2}
    assert confirm.evaluate('(e,pt)=>e.contains(document.elementFromPoint(pt.x,pt.y))',point)
    p.mouse.click(point['x'],point['y']);expect(confirm).to_be_disabled();expect(reason).to_have_value('')
    assert reject_writes==[] and moderation_authority(staff,public,fixtures)==before_reject
    expect(p.get_by_role('heading',name=r['title'],exact=True)).to_be_visible()
    p.get_by_label('Lý do').select_option('off_topic')
    expect(reason).to_have_value('off_topic');expect(confirm).to_be_enabled()
    assert reject_writes==[] and moderation_authority(staff,public,fixtures)==before_reject
   with p.expect_response(lambda response:response.request.method=='POST' and urlsplit(response.url).path==moderation_path) as moderated:
    p.get_by_role('button',name='Xác nhận',exact=True).click()
   ack=moderated.value;assert ack.ok
   assert ack.json()['id']==r['id'] and ack.json()['state']==('published' if action=='Phê duyệt' else 'rejected')
   assert ack.status==200 and ack.request.post_data_json==({'action':'reject','reason':'off_topic'} if rejecting else {'action':'approve','reason':None})
   assert reject_writes==[('POST',moderation_path)] and all(ack.json()[key]==r[key] for key in ('product_id','title','body','rating'))
   expect(p.locator('article.queue-row').filter(has_text=r['title'])).to_have_count(0)
   if rejecting:
    assert ack.status==200 and ack.request.post_data_json=={'action':'reject','reason':'off_topic'}
    assert reject_writes==[('POST',moderation_path)]
    after_reject=moderation_authority(staff,public,fixtures)
    assert after_reject['pending']==[] and after_reject['hidden']==before_reject['hidden'] and after_reject['published']==before_reject['published']
    assert len(after_reject['rejected'])==1 and after_reject['rejected'][0]=={**r,'state':'rejected'}
    assert after_reject['public']==before_reject['public']
    assert after_reject['history'][other['id']]==before_reject['history'][other['id']]
    events=after_reject['history'][r['id']];assert len(events)==1
    event=events[0];assert event['action']=='reject' and event['reason']=='off_topic' and event['prior_state']=='pending' and event['new_state']=='rejected' and event['actor_id'] and dt(event['acted_at'])>dt(r['submitted_at'])
    results.append({'case':'ENG-MOD-004 exact supported reason rejection','viewport':p.viewport_size,'dpr':p.evaluate('devicePixelRatio'),'blank_reason_confirm_disabled':True,'trusted_pointer_no_write':True,'reason_selected':'off_topic','exact_single_reject_post_200':True,'pending_to_rejected_once':True,'rejected_public_empty_unchanged':True,'other_published_and_history_unchanged':True})
  finally:
   p.remove_listener('request',observe_reject_write)
  if action=='Phê duyệt':
   # ENG-ADM-003: test default queue priority while pending and published
   # reviews coexist, without adding another order, review or moderation write.
   pending_fixture=next(x for x in fixtures if x['id']!=r['id'])
   expect(matched_queue(p,pending_fixture['title'])).to_be_visible()
   pending_rows=query(staff);published_rows=query(staff,'published')
   assert pending_rows==[pending_fixture]
   assert len(published_rows)==1 and published_rows[0]['id']==r['id'] and published_rows[0]['state']=='published'
   history_at_midpoint={x['id']:req(staff,'GET','/admin/engagement/reviews/'+x['id']+'/history') for x in fixtures}
   assert history_at_midpoint[pending_fixture['id']]==[] and len(history_at_midpoint[r['id']])==1
   for width,_,probe,errs in pages:
    writes=[]
    def observe_write(request):
     if request.method not in ('GET','HEAD','OPTIONS') and '/api/v1/admin/engagement/reviews' in urlsplit(request.url).path:
      writes.append((request.method,urlsplit(request.url).path))
    probe.on('request',observe_write)
    try:
     # Reload directly from the previously used staff route, not a tab click.
     # The response and rendered queue must both select the same pending row.
     with probe.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/admin/engagement/reviews') as default_read:
      probe.reload()
     response=default_read.value;assert response.ok
     params=parse_qs(urlsplit(response.url).query,keep_blank_values=True)
     assert params=={'state':['pending'],'limit':['100'],'offset':['0']},params
     assert response.json()==pending_rows
     expect(probe.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_be_visible()
     assert probe.url==W+'/#/admin/reviews' and probe.viewport_size=={'width':width,'height':900}
     assert probe.evaluate('devicePixelRatio')==1
     expect(probe.get_by_role('searchbox')).to_have_value('')
     expect(probe.get_by_label('Số sao')).to_have_value('')
     for label in ('Từ ngày','Đến ngày'):
      expect(probe.get_by_label(label,exact=True)).to_have_value('')
     expect(probe.get_by_role('button',name='Chờ duyệt',exact=True)).to_have_attribute('aria-pressed','true')
     for label in ('Đã đăng','Đã từ chối','Đã ẩn'):
      expect(probe.get_by_role('button',name=label,exact=True)).to_have_attribute('aria-pressed','false')
     expect(probe.locator('article.queue-row')).to_have_count(1)
     pending_row=matched_queue(probe,pending_fixture['title'])
     expect(pending_row.get_by_text('Chờ duyệt',exact=True)).to_be_visible()
     expect(probe.locator('article.queue-row').filter(has_text=r['title'])).to_have_count(0)
     original(pending_row,pending_fixture);fits(probe)
     assert not writes,writes
     assert query(staff)==pending_rows and query(staff,'published')==published_rows
     assert all(req(staff,'GET','/admin/engagement/reviews/'+x['id']+'/history')==history_at_midpoint[x['id']] for x in fixtures)
     results.append({'case':'ENG-ADM-003 mixed-state default queue','width':width,'height':900,'dpr':1,'route':'/admin/reviews','pending_product':pending_fixture['product_id'],'published_product':r['product_id'],'default_query':params,'exact_pending_only':True,'published_not_in_queue':True,'no_new_moderation_write':True,'authority_unchanged':True})
    finally:probe.remove_listener('request',observe_write)
 audit_before=moderation_authority(staff,public,fixtures)
 for width,c,p,errs in pages:
  audit_writes=[]
  def observe_audit_write(request):
   if request.method not in ('GET','HEAD','OPTIONS') and urlsplit(request.url).path.startswith('/api/v1/admin/'):
    audit_writes.append(request.method)
  p.on('request',observe_audit_write)
  try:
   # Same actual post-decision pending queue at original standalone source
   # native viewport; keep the existing audit reload and restore old viewport.
   native_width=390 if width==390 else 720
   native_height=620 if width==390 else 520
   p.set_viewport_size({'width':native_width,'height':native_height})
   queue_path='/api/v1/admin/engagement/reviews'
   with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==queue_path) as pending_empty_read:
    p.reload()
   response=pending_empty_read.value;assert response.status==200 and response.url.startswith(W+queue_path+'?')
   assert parse_qs(urlsplit(response.url).query,keep_blank_values=True)=={'state':['pending'],'limit':['100'],'offset':['0']}
   assert response.json()==audit_before['pending']==[]
   expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá')).to_be_visible()
   empty_evidence.append(pending_empty_capture(p,empty_sources[native_width],native_width,native_height,staff,public,fixtures,audit_before,audit_writes))
   p.set_viewport_size({'width':width,'height':900})
   assert p.viewport_size=={'width':width,'height':900}
   expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá')).to_be_visible()
   assert audit_writes==[] and moderation_authority(staff,public,fixtures)==audit_before
   for r in fixtures:
    state='published' if r['product_id']=='moc' else 'rejected'
    label='Đã đăng' if state=='published' else 'Đã từ chối'
    p.get_by_role('button',name=label,exact=True).click()
    current=next(v for v in query(staff,state,q=r['title']) if v['title']==r['title'])
    assert current['submitted_at']==r['submitted_at']
    # Same staff projection: every authored field, purchase identity/reference
    # and verified evidence must remain literally unchanged on moderation.
    if state=='published':
     assert isinstance(current['published_at'],str) and dt(current['published_at']).utcoffset()==timedelta(0) and dt(current['published_at'])>=dt(r['submitted_at'])
    else:assert current['published_at'] is None
    assert current=={**r,'state':state,'published_at':current['published_at']}
    row=matched_queue(p,r['title']);original(row,r)
    history_path='/api/v1/admin/engagement/reviews/'+r['id']+'/history'
    # ENG-MOD-008: observe the real browser history GET and compare to the
    # canonical staff read; check the complete rendered event on both widths.
    with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==history_path) as audit_read:
     row.get_by_role('button',name='Xem đánh giá',exact=True).click()
    detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=r['title'],exact=True));original(detail,r)
    events=req(staff,'GET','/admin/engagement/reviews/'+r['id']+'/history')
    response=audit_read.value;assert response.status==200 and response.url==W+history_path and not urlsplit(response.url).query and response.json()==events
    assert len(events)==1 and dt(events[0]['acted_at'])>dt(r['submitted_at'])
    event=events[0];approved=state=='published'
    assert event['action']==('approve' if approved else 'reject') and event['reason']==(None if approved else 'off_topic')
    assert event['prior_state']=='pending' and event['new_state']==state and isinstance(event['actor_id'],str) and bool(event['actor_id'].strip())
    event_panel=detail.locator('.moderation-event');expect(event_panel).to_have_count(1)
    event_header=event_panel.locator('p').first
    # The compiled Svelte conditional text adjoins the strong element
    # without a leading space; verify action and reason exactly.
    expect(event_header.locator('strong')).to_have_text('Phê duyệt' if approved else 'Từ chối')
    expect(event_header).to_have_text('Phê duyệt' if approved else 'Từ chối· Không liên quan')
    assert event_header.evaluate("e=>Array.from(e.childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim()")==('' if approved else '· Không liên quan')
    # The actor ID is a canonical synthetic staff value. Evaluate equality
    # in-browser as a boolean; never append the value to result data/logs.
    assert event_panel.locator('p').nth(1).evaluate('(e,actor)=>e.textContent.trim()==="Mã người kiểm duyệt: "+actor',event['actor_id'])
    expect(event_panel.locator('small')).to_have_text('Chờ duyệt → '+label)
    actiontime=detail.locator('.moderation-event time');expect(actiontime).to_have_attribute('datetime',events[0]['acted_at'])
    assert actiontime.get_attribute('datetime')!=detail.locator('.submitted-time time').get_attribute('datetime')
    assert actiontime.evaluate("""(e,t)=>e.textContent.trim()===new Intl.DateTimeFormat('vi-VN',{dateStyle:'medium',timeStyle:'medium',timeZone:'Asia/Ho_Chi_Minh'}).format(new Date(t))+' (giờ Việt Nam)'""",event['acted_at'])
    immutable_review_detail(detail,r,state)
    results.append({'case':'ENG-MOD-007 immutable authored detail','width':width,'state':state,'exact_rendered_author_fields_and_rating':True,'same_staff_projection_authored_and_purchase_identity_unchanged':True,'no_authored_edit_affordance':True,'only_allowed_decision_actions':True})
    fits(p);p.get_by_role('button',name='Về danh sách',exact=True).click()
    results.append({'case':'moderated original vs action time','width':width,'product':r['product_id'],'state':state,'submitted_iso':r['submitted_at'],'moderated_iso':events[0]['acted_at'],'distinct':True})
    results.append({'case':'ENG-MOD-008 exact rendered audit','width':width,'state':state,'actual_history_get_200':True,'canonical_event_equal':True,'actual_action_and_reason_equal':True,'actual_moderator_equal':True,'actual_time_and_transition_equal':True})
   assert audit_writes==[] and moderation_authority(staff,public,fixtures)==audit_before
  finally:p.remove_listener('request',observe_audit_write)
  assert not errs,errs
 # Preserve all original post-approve/reject public authority and privacy
 # assertions BEFORE exercising the additional genuine staff Hide action.
 pub=req(public,'GET','/engagement/products/moc/reviews');assert pub['count']==1 and pub['average']==4 and len(pub['reviews'])==1
 row=pub['reviews'][0];assert row['verified_purchase'] and row['author_display']=='Khách hàng GRIP'
 assert not set(row).intersection({'submitted_at','owner_id','order_id','email','phone','delivery_address','acted_at','actor_id'})
 assert req(public,'GET','/engagement/products/noma/reviews')['count']==0
 results.append({'case':'public aggregate privacy unchanged','published_count':1,'average':4,'rejected_count':0,'staff_time_private':True})
 # ENG-MOD-005: existing real published Mộc, no new order/review/fixture.
 # Reuse the existing authenticated staff page after both-width audit.
 _,_,p,errs=pages[-1]
 hide_before=moderation_authority(staff,public,fixtures)
 assert hide_before==audit_before and hide_before['pending']==[] and hide_before['hidden']==[] and len(hide_before['published'])==1 and len(hide_before['rejected'])==1
 target=next(r for r in fixtures if r['product_id']=='moc');other=next(r for r in fixtures if r['product_id']=='noma')
 canonical=hide_before['published'][0];assert canonical['id']==target['id'] and canonical['state']=='published' and canonical['published_at']
 assert hide_before['rejected'][0]['id']==other['id'] and hide_before['public']['moc']==pub
 prior_events=hide_before['history'][target['id']];assert len(prior_events)==1 and prior_events[0]['action']=='approve' and prior_events[0]['reason'] is None
 assert prior_events[0]['prior_state']=='pending' and prior_events[0]['new_state']=='published'
 hide_writes=[]
 def observe_hide_write(request):
  path=urlsplit(request.url).path
  if request.method not in ('GET','HEAD','OPTIONS') and path.startswith('/api/v1/admin/'):hide_writes.append((request.method,path))
 p.on('request',observe_hide_write)
 try:
  queue_path='/api/v1/admin/engagement/reviews'
  with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==queue_path and parse_qs(urlsplit(response.url).query).get('state')==['published']) as published_read:
   p.get_by_role('button',name='Đã đăng',exact=True).click()
  response=published_read.value;assert response.status==200 and response.url.startswith(W+queue_path+'?')
  assert parse_qs(urlsplit(response.url).query)=={'state':['published'],'limit':['100'],'offset':['0']} and response.json()==hide_before['published']
  item=matched_queue(p,target['title']);original(item,target)
  item.get_by_role('button',name='Xem đánh giá',exact=True).click()
  detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=target['title'],exact=True));expect(detail).to_be_visible()
  detail.get_by_role('button',name='Ẩn đánh giá',exact=True).click()
  reason=p.get_by_label('Lý do');confirm=p.get_by_role('button',name='Xác nhận',exact=True)
  expect(reason).to_have_value('');expect(confirm).to_be_disabled();assert confirm.evaluate('e=>e.tagName==="BUTTON"&&e.disabled===true')
  assert reason.locator('option').evaluate_all('(options)=>options.filter(o=>o.value==="off_topic").length')==1
  confirm.scroll_into_view_if_needed();box=confirm.bounding_box();assert box
  point={'x':box['x']+box['width']/2,'y':box['y']+box['height']/2}
  assert confirm.evaluate('(e,pt)=>e.contains(document.elementFromPoint(pt.x,pt.y))',point)
  p.mouse.click(point['x'],point['y']);expect(confirm).to_be_disabled();expect(reason).to_have_value('')
  assert hide_writes==[] and moderation_authority(staff,public,fixtures)==hide_before
  expect(detail).to_be_visible();reason.select_option('off_topic');expect(reason).to_have_value('off_topic');expect(confirm).to_be_enabled()
  assert hide_writes==[] and moderation_authority(staff,public,fixtures)==hide_before
  hide_path='/api/v1/admin/engagement/reviews/'+target['id']+'/moderate'
  with p.expect_response(lambda response:response.request.method=='POST' and response.url==W+hide_path) as hide_ack:
   confirm.click()
  ack=hide_ack.value;assert ack.status==200 and ack.request.post_data_json=={'action':'hide','reason':'off_topic'}
  reply=ack.json()
  assert reply['id']==target['id'],'Hide acknowledgement review identity mismatch'
  assert reply['state']=='hidden','Hide acknowledgement state mismatch'
  for key in ('product_id','rating','title','body'):assert reply[key]==canonical[key],'Hide acknowledgement authored field mismatch: '+key
  # Chrono UTC and PostgreSQL JSON timestamps can differ textually (Z / +00:00).
  # Require exact UTC instants, without any tolerance; later staff queue equality
  # still requires literal preservation in the original canonical projection.
  for key in ('published_at','submitted_at'):
   expected=canonical[key];actual=reply[key]
   for value in (expected,actual):
    assert isinstance(value,str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)',value) is not None,'Hide acknowledgement invalid UTC timestamp syntax: '+key
   try:expected_instant,actual_instant=dt(expected),dt(actual)
   except ValueError:raise AssertionError('Hide acknowledgement invalid UTC timestamp: '+key) from None
   assert expected_instant.utcoffset()==actual_instant.utcoffset()==timedelta(0),'Hide acknowledgement non-UTC timestamp: '+key
   assert actual_instant==expected_instant,'Hide acknowledgement changed timestamp instant: '+key
  expect(p.locator('article.queue-row').filter(has_text=target['title'])).to_have_count(0)
  expect(p.get_by_text('Đã cập nhật trạng thái kiểm duyệt.',exact=True)).to_be_visible()
  hide_after=moderation_authority(staff,public,fixtures)
  assert hide_after['pending']==[] and hide_after['published']==[] and hide_after['rejected']==hide_before['rejected']
  assert hide_after['hidden']==[{**canonical,'state':'hidden'}]
  events=hide_after['history'][target['id']];assert len(events)==2 and events[:1]==prior_events
  event=events[1];assert event['action']=='hide' and event['reason']=='off_topic' and event['prior_state']=='published' and event['new_state']=='hidden' and event['actor_id'] and dt(event['acted_at'])>dt(prior_events[0]['acted_at'])
  assert hide_after['history'][other['id']]==hide_before['history'][other['id']]
  assert hide_after['public']['noma']==hide_before['public']['noma']
  hidden_public=hide_after['public']['moc']
  assert hidden_public['count']==0 and hidden_public['average'] is None and hidden_public['reviews']==[] and hidden_public['next_offset'] is None and hidden_public['revision']!=hide_before['public']['moc']['revision']
  assert hide_writes==[('POST',hide_path)]
  # Real hidden queue read confirms the user-visible canonical transition.
  with p.expect_response(lambda response:response.request.method=='GET' and urlsplit(response.url).path==queue_path and parse_qs(urlsplit(response.url).query).get('state')==['hidden']) as hidden_read:
   p.get_by_role('button',name='Đã ẩn',exact=True).click()
  response=hidden_read.value;assert response.status==200 and response.url.startswith(W+queue_path+'?')
  assert parse_qs(urlsplit(response.url).query)=={'state':['hidden'],'limit':['100'],'offset':['0']} and response.json()==hide_after['hidden']
  hidden_row=matched_queue(p,target['title']);expect(hidden_row.get_by_text('Đã ẩn',exact=True)).to_be_visible();original(hidden_row,target)
  hidden_history_path=queue_path+'/'+target['id']+'/history'
  with p.expect_response(lambda response:response.request.method=='GET' and response.url==W+hidden_history_path) as hidden_history:
   hidden_row.get_by_role('button',name='Xem đánh giá',exact=True).click()
  assert hidden_history.value.status==200 and hidden_history.value.json()==events
  hidden_detail=p.locator('section.panel').filter(has=p.get_by_role('heading',name=target['title'],exact=True))
  expect(hidden_detail.locator('.moderation-event')).to_have_count(2)
  immutable_review_detail(hidden_detail,target,'hidden')
  assert hide_after['hidden']==[{**canonical,'state':'hidden'}]
  hidden_detail.get_by_role('button',name='Về danh sách',exact=True).click();matched_queue(p,target['title'])
  results.append({'case':'ENG-MOD-007 immutable authored detail','width':p.viewport_size['width'],'state':'hidden','exact_rendered_author_fields_and_rating':True,'same_staff_projection_authored_and_purchase_identity_unchanged':True,'published_at_preserved':True,'no_authored_edit_affordance':True,'only_allowed_decision_actions':True})
  assert hide_writes==[('POST',hide_path)] and moderation_authority(staff,public,fixtures)==hide_after and not errs
  results.append({'case':'ENG-MOD-005 published review hide','blank_reason_disabled_trusted_pointer_no_write':True,'exact_supported_hide_post_200':True,'published_to_hidden_only_published_at_preserved':True,'prior_approve_and_second_audit_event_exact':True,'public_count_zero_average_null_empty_rows_revision_changed':True,'other_rejected_history_public_unchanged':True,'actual_hidden_queue_200':True,'exact_single_write':True})
 finally:p.remove_listener('request',observe_hide_write)
 assert len(empty_evidence)==2 and {x['node'] for x in empty_evidence}=={'1003:10116','1003:10117'}
 pathlib.Path('reviews-pending-empty-native-evidence.json').write_text(json.dumps(empty_evidence,ensure_ascii=False,indent=2)+'\n')
 for _,c,_,errors in pages:assert not errors,errors;c.close()
 b.close()
 for ctx in (customer,staff,public,support):ctx.dispose()
print(json.dumps(results,ensure_ascii=False,indent=2))
pathlib.Path('r22-review-submission-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
