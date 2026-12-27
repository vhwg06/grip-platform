import os,json,pathlib,uuid,re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-extended');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[];trace=[];quotes=[];placed=[]
def go(p,r):p.goto(web.rstrip('/')+'/#'+r);p.wait_for_timeout(500)
def body(p):return p.locator('body').inner_text()
def ss(p,k):p.screenshot(path=str(D/(k+'.png')),full_page=True)
def btn(p,t):p.get_by_role('button',name=t,exact=True).last.click();p.wait_for_timeout(300)
def click(p,t):p.get_by_text(t,exact=True).filter(visible=True).last.click();p.wait_for_timeout(300)
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'g29-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'g29-trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
def watch(p,role):
 def cap(r):
  path=urlparse(r.url).path
  if '/api/v1/' not in path:return
  trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
  if r.request.method=='POST':
   if path.endswith('/checkout/quote'):
    try:quotes.append({'role':role,'request':r.request.post_data_json,'response':r.json(),'status':r.status})
    except:pass
   if path.endswith('/orders'):
    try:placed.append((role,r.request,r.status,r.json()))
    except:pass
 p.on('response',cap)
def prepare(p,finish='Gỗ tự nhiên',coupon=None):
 go(p,'/products/moc');p.get_by_label(finish,exact=True).check();p.get_by_label('Số lượng',exact=True).fill('1');btn(p,'Thêm vào giỏ');p.wait_for_timeout(650);go(p,'/cart')
 if coupon:
  p.locator('summary').filter(has_text='Mã khuyến mãi').click();p.get_by_placeholder('Nhập mã khuyến mãi').fill(coupon);btn(p,'Áp dụng')
 go(p,'/checkout');p.get_by_label('Họ tên').fill('QA Synthetic Buyer');p.get_by_label('Số điện thoại').fill('0900000021');p.get_by_label('Địa chỉ giao hàng').fill('QA Synthetic Address');p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');p.wait_for_timeout(450);p.get_by_label('Hình thức nhận hàng').select_option(index=1);p.get_by_label('Lịch khả dụng').select_option(index=1);btn(p,'Tiếp tục thanh toán');p.get_by_label('Thanh toán khi nhận hàng').check();p.locator('input[type=checkbox]').check();btn(p,'Kiểm tra đơn hàng');return quotes[-1]
def fresh(b,role,width=390):
 p=b.new_context(viewport={'width':width,'height':844 if width==390 else 900}).new_page();p.set_default_timeout(8000);watch(p,role);return p
def concurrent(p,requests):
 return p.evaluate("""async rs=>Promise.all(rs.map(async x=>{let r=await fetch('/api/v1/orders',{method:'POST',headers:{'content-type':'application/json','idempotency-key':x.key},body:JSON.stringify(x.body)});let j=await r.json();return {status:r.status,id:j.id,code:j.code,total_vnd:j.total_vnd,error:j.error,snapshot:j.checkout_snapshot};}))""",requests)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);print('Chromium',b.version,flush=True)
 try:
  p=fresh(b,'baseline-UI',1440);q0=prepare(p,'Gỗ tối');btn(p,'Xác nhận đặt hàng');p.wait_for_timeout(650);assert placed[-1][2]==201;req=placed[-1][1];base=req.post_data_json;original=placed[-1][3];click(p,'Xem chi tiết đơn hàng');ss(p,'g29-baseline');note('G29-baseline','PASS',{'status':placed[-1][2],'sku':original['items'][0]['sku'],'total':original['total_vnd']})
  p2=fresh(b,'logical-retry',390);q=prepare(p2,'Gỗ tối');assert q['status']==200
  body0=dict(base,quote_id=q['response']['id'],customer_name='QA Retry Synthetic');key=str(uuid.uuid4());pair=[{'key':key,'body':body0},{'key':key,'body':body0}];out=concurrent(p2,pair);repeat=concurrent(p2,pair[:1])[0];print('IDEMP',out,repeat,flush=True)
  same=(sorted(x['status'] for x in out)==[200,201] and out[0]['id']==out[1]['id']==repeat['id'] and repeat['status']==200 and out[0]['snapshot']==out[1]['snapshot']==repeat['snapshot'])
  note('G29-idempotency','PASS' if same else 'FAIL',{'statuses':[x['status'] for x in out]+[repeat['status']],'same_id':out[0]['id']==out[1]['id']==repeat['id'],'same_receipt_snapshot':out[0]['snapshot']==out[1]['snapshot']==repeat['snapshot']})
  (D/'g29-idempotency-evidence.json').write_text(json.dumps({'actual_quote':q,'same_logical_two_overlaps':out,'ordinary_exact_retry':repeat},ensure_ascii=False,indent=2))
 except Exception as e:note('G29-harness','BLOCKED',str(e))
 b.close()
