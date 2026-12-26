import os,sys,json,time,pathlib,re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-r4')
web=os.environ['QA_WEB_URL']; api=os.environ['QA_API_URL']; records=[]; trace=[]
def save_case(k,ok,details):
 records.append({'id':k,'status':ok,'details':details});(D/'cases-g11.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));print(k,ok,details,flush=True)
def run(w,b):
 c=b.new_context(viewport={'width':w,'height':900 if w==1440 else 844})
 p=c.new_page();p.set_default_timeout(5000); quotes=[];p.on('response',lambda r:trace.append({'method':r.request.method,'path':urlparse(r.url).path,'status':r.status}) if '/api/v1/' in r.url else None)
 def cap(r):
  if r.request.method=='POST' and r.url.endswith('/checkout/quote'):
   try:quotes.append({'request':r.request.post_data_json,'status':r.status,'snapshot':r.json().get('snapshot')})
   except:pass
 p.on('response',cap)
 def go(r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(550)
 def body():return p.locator('body').inner_text()
 def ss(s):p.screenshot(path=str(D/(str(w)+'-'+s+'.png')),full_page=True)
 def btn(t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(350)
 def product(label,n):
  go('/products/moc');p.get_by_label(label,exact=True).check();p.get_by_label('Số lượng',exact=True).fill(str(n));btn('Thêm vào giỏ');p.wait_for_timeout(600)
 def checkout():
  go('/checkout');p.get_by_label('Họ tên').fill('QA R7 synthetic');p.get_by_label('Số điện thoại').fill('0901234567');p.get_by_label('Địa chỉ giao hàng').fill('QA Synthetic Address');p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(400);p.get_by_label('Hình thức nhận hàng').select_option(index=1);p.get_by_label('Lịch khả dụng').select_option(index=1)
 def payreview():p.get_by_label('Thanh toán khi nhận hàng',exact=False).check();p.locator('input[type=checkbox]').check();btn('Kiểm tra đơn hàng')
 def proceed_without_consent(case):
  cnt=len(quotes); cur=p.get_by_label('Tôi đồng ý phí và lịch lắp đặt đã chọn.').is_checked()
  # User-visible action only; native validation or disabled button both count as refusal.
  nxt=p.get_by_role('button',name='Tiếp tục thanh toán',exact=True)
  if not nxt.is_disabled():nxt.click();p.wait_for_timeout(600)
  still=p.url.endswith('#/checkout'); okay=not cur and still and len(quotes)==cnt
  save_case(str(w)+'-'+case,'PASS' if okay else 'FAIL',{'consent_checked':cur,'stayed_buyer':still,'new_quotes':len(quotes)-cnt,'body':body()[-900:]});ss(case)
  if not still:raise RuntimeError('Unexpected advance before renewed consent')
  p.get_by_label('Tôi đồng ý phí và lịch lắp đặt đã chọn.').check();btn('Tiếp tục thanh toán');payreview()
 product('Gỗ tự nhiên',2);product('Gỗ tối',2);checkout()
 p.get_by_label('Lắp đặt Ghế băng Mộc · Gỗ tối').check()
 p.get_by_label('Số lượng lắp đặt · Ghế băng Mộc · Gỗ tối').select_option('1')
 p.get_by_label('Tôi đồng ý phí và lịch lắp đặt đã chọn.').check()
 btn('Tiếp tục thanh toán');payreview();ss('g11-original-review')
 date0=quotes[-1]['snapshot']['assembly_service']['slot']; p.get_by_text('Chỉnh sửa',exact=True).first.click();p.wait_for_timeout(400)
 p.get_by_label('Lịch khả dụng').select_option(index=2);p.wait_for_timeout(400)
 proceed_without_consent('G11-date')
 date1=quotes[-1]['snapshot']['assembly_service']['slot'];save_case(str(w)+'-G11-date-snapshot','PASS' if date1!=date0 and quotes[-1]['request']['assembly_consent'] else 'FAIL',{'original':date0,'changed':date1,'snapshot':quotes[-1]['snapshot']['assembly_service']})
 p.get_by_text('Chỉnh sửa',exact=True).first.click();p.wait_for_timeout(400)
 p.get_by_label('Số lượng lắp đặt · Ghế băng Mộc · Gỗ tối').select_option('2');p.wait_for_timeout(450)
 proceed_without_consent('G11-qty-fee')
 s=quotes[-1]['snapshot'];save_case(str(w)+'-G11-qty-snapshot','PASS' if s['assembly_vnd']==300000 and s['assembly_lines'][0]['quantity']==2 else 'FAIL',{'assembly_lines':s['assembly_lines'],'fee':s['assembly_vnd']})
 p.get_by_text('Chỉnh sửa',exact=True).first.click();p.wait_for_timeout(400)
 p.get_by_label('Lắp đặt Ghế băng Mộc · Gỗ tự nhiên').check();p.wait_for_timeout(400)
 proceed_without_consent('G11-line-fee')
 s=quotes[-1]['snapshot'];save_case(str(w)+'-G11-line-snapshot','PASS' if s['assembly_vnd']==600000 and len(s['assembly_lines'])==2 else 'FAIL',{'assembly_lines':s['assembly_lines'],'fee':s['assembly_vnd']});ss('g11-renewed-review');(D/('quotes-'+str(w)+'.json')).write_text(json.dumps(quotes,ensure_ascii=False,indent=2));c.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);print('Chromium',b.version,flush=True)
 for w in [390,1440]:
  try:run(w,b)
  except Exception as ex:save_case(str(w)+'-harness','BLOCKED',str(ex))
 b.close()
(D/'trace-g11.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2))
