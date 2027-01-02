"""Read-only actual R33 reviews empty states; no purchases, new reviews or moderation writes."""
import os,json,pathlib
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1';rows=[]
def rect(loc,root=None):
 r=loc.bounding_box();assert r
 if root:
  q=root.bounding_box();r['x']-=q['x'];r['y']-=q['y']
 return {k:round(v,2) for k,v in r.items()}
def fit(p):assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
def no_write(p):expect(p.get_by_role('button',name='Viết đánh giá',exact=True)).to_have_count(0);expect(p.get_by_role('button',name='Gửi đánh giá',exact=True)).to_have_count(0)
def no_score(p):assert '0 / 5' not in p.locator('main').inner_text() and '0/5' not in p.locator('main').inner_text()
def no_moderate(p):
 for t in ('Phê duyệt','Ẩn đánh giá','Từ chối','Xác nhận'):
  # Từ chối state pill is legitimately named Đã từ chối, not transition action.
  expect(p.get_by_role('button',name=t,exact=True)).to_have_count(0)
def login(p,role):
 p.locator('input[type=email]:visible').fill(os.environ['QA_'+role+'_EMAIL']);p.locator('input[type=password]:visible').fill(os.environ['QA_'+role+'_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click()
def denied_ui(p):
 expect(p.get_by_role('heading',name='Kiểm duyệt đánh giá',exact=True)).to_have_count(0)
 expect(p.locator('.review-queue-empty, article.queue-row, .moderation-event')).to_have_count(0)
 expect(p.get_by_role('button',name='Xem đánh giá',exact=True)).to_have_count(0);no_moderate(p)
def observe_review_request(r,observed):
 path=urlsplit(r.url).path
 if path=='/api/v1/admin/engagement/reviews' or path.startswith('/api/v1/admin/engagement/reviews/'):observed.append(True)
def denied_login_shell(p):
 observed=[]
 def listener(r):observe_review_request(r,observed)
 p.on('request',listener)
 try:
  with p.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/api/v1/admin/session') as session:
   p.goto(W+'/#/admin/reviews')
  assert session.value.status==401
  expect(p.get_by_role('heading',name='Đăng nhập quản trị',exact=True)).to_be_visible()
  assert p.url==W+'/#/admin/reviews'
  expect(p.get_by_role('navigation',name='Nghiệp vụ quản trị',exact=True)).to_have_count(0)
  denied_ui(p);assert observed==[]
 finally:p.remove_listener('request',listener)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 all_writes=[]
 def guard(page):
  page.on('request',lambda r:all_writes.append({'method':r.method,'kind':'product review/order/moderation'}) if r.method not in ('GET','HEAD','OPTIONS') and '/api/v1/' in r.url and any(x in r.url for x in ('/reviews','/orders')) else None)
 for w,h in ((390,600),(720,620),(1440,900)):
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(15000);guard(p)
  assert c.request.get(A+'/admin/engagement/reviews?state=pending').status==401
  denied_login_shell(p)
  rows.append({'case':'ENG-ADM-001 guest moderation boundary','width':w,'actual_admin_session_401':True,'actual_admin_sign_in_shell':True,'no_moderation_mount_or_request':True})
  p.goto(W+'/#/products/moc');section=p.locator('.review.review-empty');expect(section).to_be_visible()
  expect(section.get_by_text('Chưa có đánh giá được hiển thị.',exact=True)).to_be_visible()
  expect(section.get_by_text('Nội dung sẽ xuất hiện sau khi có đánh giá được duyệt.',exact=True)).to_be_visible()
  expect(section.get_by_text('Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể viết đánh giá.',exact=True)).to_be_visible()
  summary=c.request.get(A+'/engagement/products/moc/reviews').json();assert summary['count']==0 and summary['average'] is None and summary['reviews']==[]
  no_write(p);no_score(p);fit(p)
  detail=section.get_by_role('link',name='Xem tất cả đánh giá',exact=False);expect(detail).to_be_visible()
  rows.append({'width':w,'state':'pdp_empty','reference':'1002:9845' if w==390 else '1002:9844','panel':rect(section),'heading':rect(section.get_by_role('heading'),section),'helper':rect(section.locator('.review-empty-explainer'),section),'read_link':rect(detail,section),'api_count':0,'api_average':None,'write_cta':False})
  detail.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/engagement/reviews?product=moc')
  empty=p.get_by_role('region',name='Chưa có đánh giá đã được duyệt cho sản phẩm này.',exact=True);expect(empty).to_be_visible()
  expect(empty.get_by_text('Nội dung sẽ xuất hiện sau khi có đánh giá được duyệt.',exact=True)).to_be_visible()
  sign=p.get_by_role('link',name='Đăng nhập để kiểm tra quyền đánh giá',exact=True);expect(sign).to_be_visible();no_write(p);no_score(p);fit(p)
  sign.focus();p.keyboard.press('Enter');p.wait_for_url('**/#/account/sign-in?returnTo=*')
  assert parse_qs(urlsplit(p.url).fragment.split('?',1)[1])['returnTo']==['/engagement/reviews?product=moc']
  login(p,'CUSTOMER');p.wait_for_url('**/#/engagement/reviews?product=moc')
  expect(p.get_by_text('Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể đánh giá.',exact=True)).to_be_visible()
  elig=c.request.get(A+'/engagement/products/moc/eligibility').json();assert elig=={'eligible':False,'already_submitted':False},elig
  expect(empty).to_be_visible();no_write(p);no_score(p);fit(p)
  assert c.request.get(A+'/admin/engagement/reviews?state=pending').status==401
  rows.append({'width':w,'state':'guest_to_ordinary_reviews','empty_card':rect(empty),'exact_sign_in_return':True,'eligible':False,'already_submitted':False,'write_cta':False,'admin_boundary':401})
  p.get_by_role('link',name='← Sản phẩm',exact=True).click();p.wait_for_url('**/#/products/moc')
  denied_login_shell(p)
  # The customer remains authenticated to the public account, but is not a moderator.
  assert c.request.get(A+'/engagement/products/moc/eligibility').json()==elig
  assert c.request.get(A+'/admin/engagement/reviews?state=pending').status==401
  rows.append({'case':'ENG-ADM-001 ordinary customer moderation boundary','width':w,'actual_admin_session_401':True,'actual_admin_sign_in_shell':True,'customer_session_unchanged':True,'no_moderation_mount_or_request':True})
  c.close()
 for w,h in ((390,620),(1440,900)):
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(15000);guard(p)
  denied_login_shell(p)
  observed=[]
  def listener(r):observe_review_request(r,observed)
  p.on('request',listener)
  try:
   login(p,'SUPPORT');p.wait_for_url('**/#/admin/customers')
   expect(p.get_by_role('heading',name='Khách hàng',exact=True)).to_be_visible()
   nav=p.get_by_role('navigation',name='Nghiệp vụ quản trị',exact=True)
   expect(nav.get_by_role('link')).to_have_count(1);expect(nav.get_by_role('link',name='Khách hàng',exact=True)).to_have_attribute('href','#/admin/customers')
   session=c.request.get(A+'/admin/session');assert session.status==200 and session.json()['role']=='support'
   assert c.request.get(A+'/admin/engagement/reviews?state=pending').status==403
   # Actual same-document protected deep link, not a fabricated permission state.
   p.goto(W+'/#/admin/reviews');p.wait_for_url('**/#/admin/reviews')
   expect(p.get_by_role('heading',name='Không có quyền truy cập',exact=True)).to_be_visible()
   expect(p.get_by_text('Nhân viên hỗ trợ chỉ được xem hồ sơ khách hàng.',exact=True)).to_be_visible()
   expect(nav.get_by_role('link')).to_have_count(1);expect(nav.get_by_role('link',name='Đánh giá',exact=True)).to_have_count(0)
   denied_ui(p);assert observed==[]
   assert c.request.get(A+'/admin/engagement/reviews?state=pending').status==403
   rows.append({'case':'ENG-ADM-001 support moderation boundary','width':w,'actual_support_session':True,'customers_only_navigation':True,'actual_deep_link_denied':True,'actual_queue_api_403':True,'no_moderation_mount_or_request':True})
  finally:p.remove_listener('request',listener)
  c.close()
 for w,h in ((390,620),(720,520),(1440,900)):
  c=b.new_context(viewport={'width':w,'height':h});p=c.new_page();p.set_default_timeout(15000);guard(p)
  p.goto(W+'/#/admin');login(p,'STAFF');p.get_by_text('QA admin',exact=True).wait_for()
  p.goto(W+'/#/admin/reviews')
  panel=p.locator('.review-queue-empty')
  pending=panel.get_by_role('heading',name='Không có đánh giá nào đang chờ kiểm duyệt.',exact=True)
  expect(pending).to_be_visible();expect(panel.get_by_text('0 chờ',exact=True)).to_be_visible()
  expect(panel.get_by_text('Bộ lọc hiện tại: Chờ duyệt',exact=True)).to_be_visible()
  assert c.request.get(A+'/admin/engagement/reviews?state=pending').json()==[]
  expect(p.get_by_role('button',name='Trang trước',exact=True)).to_be_disabled();expect(p.get_by_role('button',name='Trang sau',exact=True)).to_be_disabled();no_moderate(p);fit(p)
  rows.append({'width':w,'state':'staff_pending_empty','reference':'1003:10117' if w==390 else '1003:10116','panel':rect(panel),'heading':rect(pending,panel),'count':rect(panel.get_by_text('0 chờ',exact=True),panel),'filter_context':rect(panel.locator('.review-filter-context'),panel),'applied_state':'pending','authoritative_rows':0})
  search=p.get_by_role('searchbox');search.fill('QA synthetic no-result')
  # Unsubmitted filter input is not yet authoritative.
  expect(pending).to_be_visible()
  p.get_by_label('Số sao').select_option('4');p.get_by_label('Từ ngày',exact=True).fill('2026-12-27');p.get_by_label('Đến ngày',exact=True).fill('2026-12-28')
  with p.expect_response(lambda r:'/admin/engagement/reviews?' in r.url and 'q=' in r.url) as response:
   p.get_by_role('button',name='Lọc đánh giá',exact=True).click()
  res=response.value;assert res.ok and res.json()==[]
  params=parse_qs(urlsplit(res.url).query);assert params['q']==['QA synthetic no-result'] and params['rating']==['4'] and params['state']==['pending'] and params['offset']==['0']
  assert params['submitted_after']==['2026-12-26T17:00:00.000Z'] and params['submitted_before']==['2026-12-28T17:00:00.000Z']
  generic=panel.get_by_role('heading',name='Không có đánh giá phù hợp.',exact=True);expect(generic).to_be_visible();expect(panel.get_by_text('0 chờ',exact=True)).to_have_count(0)
  context=panel.locator('.review-filter-context');expect(context).to_have_text('Bộ lọc hiện tại: Chờ duyệt · Có từ khóa tìm kiếm · 4 sao · Từ 2026-12-27 · Đến 2026-12-28')
  no_moderate(p);fit(p)
  search.fill('');p.get_by_label('Số sao').select_option('');p.get_by_label('Từ ngày',exact=True).fill('');p.get_by_label('Đến ngày',exact=True).fill('')
  for status,label in (('published','Đã đăng'),('rejected','Đã từ chối'),('hidden','Đã ẩn')):
   with p.expect_response(lambda r:('/admin/engagement/reviews?' in r.url and ('state='+status) in r.url)) as pending_res:
    p.get_by_role('button',name=label,exact=True).click()
   assert pending_res.value.ok and pending_res.value.json()==[]
   expect(generic).to_be_visible();expect(panel.get_by_text('0 chờ',exact=True)).to_have_count(0)
   expect(context).to_have_text('Bộ lọc hiện tại: '+label);no_moderate(p);fit(p)
  p.get_by_role('button',name='Chờ duyệt',exact=True).click();expect(pending).to_be_visible();expect(panel.get_by_text('0 chờ',exact=True)).to_be_visible()
  rows.append({'width':w,'state':'staff_filter_no_match','applied_pending_search_rating_date':True,'distinct_generic_no_global_count':True,'local_day_bounds_preserved':True,'other_states':['published','rejected','hidden'],'pending_restored':True,'paging_disabled_on_empty':True,'moderation_actions_absent':True})
  c.close()
 assert not all_writes,all_writes
 b.close()
rows.append({'state':'mutation_guard','review_or_order_or_moderation_writes':0})
print(json.dumps(rows,ensure_ascii=False,indent=2));pathlib.Path('review-empty-r33-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
