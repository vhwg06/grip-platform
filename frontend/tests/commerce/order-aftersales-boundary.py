"""Developer UI regression on a live-mode static build using in-browser synthetic API responses.
No product backend, checkout, provider or outbound communication.
Run VITE_API_MODE=live npm run build, then CHROMIUM=/path/to/chromium python tests/commerce/order-aftersales-boundary.py.
"""
from playwright.sync_api import sync_playwright
import os,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from urllib.parse import urlsplit
root=str(Path(__file__).resolve().parents[2]/'dist')
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
order={'id':'example','code':'DEMO','status':'confirmed','created_at':'2026-01-10T00:00:00Z','total_vnd':1000,'can_cancel':True,'can_return':False,'items':[{'line_id':'line','name':'Dòng minh họa','quantity':1,'variant_label':'Cấu hình','unit_price_vnd':1000}],'payment_method':'cod'}
group={'id':'sample-group','method':'delivery','label':'Giao nhận','slot':'2026-01-12','version':2,'status':'preparing','reschedule_slots':['2026-01-13','2026-01-14'],'allocations':[{'line_id':'line','quantity':1}],'events':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for w in [390,1440]:
  p=b.new_page(viewport={'width':w,'height':900});p.set_default_timeout(4500);writes=[]; fixture={'stale':False,'fail_read':False,'case_error':False}; order.update(status='confirmed',can_return=False);group['status']='preparing'
  def route(r):
   key=urlsplit(r.request.url).path.removeprefix('/api/v1')
   if r.request.method!='GET':
    if key=='/admin/orders/example/fulfillments/sample-group/reschedule' and fixture.get('stale_staff'):
     group['reschedule_slots']=[]
     return r.fulfill(status=409,json={'error':'Lịch đã đổi.'})
    if key=='/orders/example/returns' and fixture['stale']:
     order['can_return']=False
     return r.fulfill(status=409,json={'error':'Điều kiện đã thay đổi.'})
    writes.append((r.request.method,key));return r.abort()
   if fixture['case_error'] and key=='/support-cases':return r.fulfill(status=503,json={'error':'Tạm thời không sẵn sàng.'})
   d={'/support-cases':[{'id':'dev-case','order_id':'example','line_id':'line','quantity':1,'status':'in_review','intent':'damaged','description':'Ví dụ mô tả','next_step':'Thông tin từ hồ sơ thử','created_at':order['created_at']}],'/admin/session':{'role':'admin'},'/orders':[order],'/orders/example':order,'/admin/orders':[order],'/admin/orders/example/fulfillment':{'groups':[group],'history':[]},'/orders/example/fulfillment':{'groups':[group],'history':[]}}.get(key,[])
   r.fulfill(json=d)
  p.route('**/api/v1/**',route)
  p.goto(base+'#/orders/example/cancel')
  keep=p.get_by_role('button',name='Giữ đơn hàng')
  keep.wait_for(); assert p.locator('.destructive').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(168, 61, 51)'; keep.click()
  p.get_by_role('button',name='Đổi lịch giao nhận').click()
  for staff in [False,True]:
   if staff:
    p.goto(base+'#/admin/orders/example');p.get_by_role('button',name='Hủy đơn hàng',exact=True).click()
    p.get_by_role('heading',name='Xác nhận hủy đơn').wait_for();keep.click();p.get_by_role('button',name='Đổi lịch giao nhận').click()
   radios=p.get_by_role('radio');assert radios.count()==2
   assert p.get_by_role('button',name='Xác nhận đổi lịch').is_disabled()
   p.locator('.schedule label').last.click();assert radios.last.is_checked() and p.get_by_role('button',name='Xác nhận đổi lịch').is_enabled()
   bounds=p.locator('.schedule').bounding_box();assert bounds['x']>=0 and bounds['x']+bounds['width']<=w+1
   p.get_by_role('button',name='Quay lại đơn hàng').click()
   assert not p.locator('.schedule').is_visible()
   if staff:
    p.get_by_role('button',name='Đổi lịch giao nhận').click();p.locator('.schedule label').first.click()
    fixture['stale_staff']=True;p.get_by_role('button',name='Xác nhận đổi lịch').click()
    p.get_by_text('Tải lại nhóm để kiểm tra trạng thái mới.',exact=False).wait_for();assert not p.get_by_role('button',name='Đổi lịch giao nhận').count()
    p.get_by_role('button',name='Tải lại',exact=True).click();p.get_by_role('heading',name='Nhóm giao nhận').wait_for()
    assert not p.get_by_role('button',name='Đổi lịch giao nhận').count()
    group['reschedule_slots']=['2026-01-13','2026-01-14']
  p.goto(base+'#/aftersales/new/example')
  p.locator('.landing').wait_for()
  assert p.locator('.landing a').count()==6 and p.locator('.landing aside').inner_text().find('Dòng minh họa')!=-1
  assert p.get_by_role('heading',name='Chưa đủ điều kiện trả hàng').count()==0
  for slug in ['missing','damaged','part','quality','warranty','return']:
   p.locator('.landing a[href$="/'+slug+'"]').click()
   assert p.url.endswith('/'+slug)
   p.locator('.landing').wait_for(state='hidden')
   p.locator('.gr-commerce>a.back').click();p.locator('.landing').wait_for()
  p.goto(base+'#/aftersales/new/example/missing');p.get_by_role('heading',name='Các đợt giao của đơn hàng').wait_for()
  assert p.get_by_role('link',name='Theo dõi giao hàng').is_visible() and not p.get_by_role('button',name='Gửi yêu cầu hỗ trợ').count()
  order.update(status='delivered',can_return=True);group['status']='completed'
  for slug in ['missing','damaged','quality','warranty','part','return']:
   p.goto(base+'#/aftersales/new/example/'+slug);p.reload()
   desc=p.locator('textarea');desc.wait_for()
   submit=p.get_by_role('button',name='Gửi yêu cầu trả hàng' if slug=='return' else 'Gửi yêu cầu hỗ trợ')
   assert submit.is_disabled();desc.fill('Nội dung thử');assert submit.is_enabled()
   assert p.locator('.item-card').inner_text().find('Dòng minh họa')!=-1
   if slug=='missing':assert p.get_by_text('Hoàn thành ·',exact=False).is_visible()
   if slug=='damaged':assert p.get_by_role('heading',name='Kênh hỗ trợ khả dụng').is_visible()
   if slug=='warranty':assert p.get_by_role('heading',name='Phạm vi bảo hành').is_visible()
   if slug=='part':assert p.get_by_role('heading',name='Đường hỗ trợ hiện tại').is_visible()
   assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  fixture['stale']=True;submit.click();p.get_by_role('heading',name='Kiểm tra lại yêu cầu').wait_for()
  p.get_by_role('heading',name='Chưa đủ điều kiện trả hàng').wait_for();assert not p.locator('textarea').count()
  fixture['case_error']=True;p.goto(base+'#/aftersales/dev-case');p.get_by_role('heading',name='Không thể tải hồ sơ').wait_for()
  assert 'dev-case' in p.locator('.case-detail').inner_text()
  fixture['case_error']=False;p.get_by_role('button',name='Thử lại').click();p.get_by_role('heading',name='Hồ sơ hỗ trợ sau mua').wait_for()
  assert 'Thông tin từ hồ sơ thử' in p.locator('.case-detail').inner_text()
  print('PASS boundary: active missing guard, delivered six intents, reason gating, stale return rejection/re-evaluation, case read failure/retry, width',w)
  print('PASS grouped landing 6 intent routes/back, order context, width',w)
  assert writes==[];print('PASS developer boundary fixture: customer + staff cancel keep, radio selection + back, initial disabled, no writes; width',w)
  p.close()
 b.close()
server.shutdown()
