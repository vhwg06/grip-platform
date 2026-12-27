import os,json,pathlib,asyncio,time
from urllib.parse import urlparse
from playwright.async_api import async_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-extended-promo');web=os.environ['QA_WEB_URL'];api=os.environ['QA_API_URL'];cases=[];trace=[];out=[];quotes=[];cartq=[]
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'coupon-race-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'coupon-race-trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
async def watch(r,role):
 path=urlparse(r.url).path
 if '/api/v1/' not in path:return
 trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
 if r.request.method=='POST' and path.endswith('/checkout/quote'):
  try:quotes.append({'role':role,'status':r.status,'snapshot':(await r.json()).get('snapshot')})
  except:pass
 if r.request.method=='POST' and path.endswith('/promotions/quote'):
  try:cartq.append({'role':role,'status':r.status,'response':await r.json()})
  except:pass
 if r.request.method=='POST' and path.endswith('/orders'):
  try:
   j=await r.json();out.append({'role':role,'status':r.status,'id':j.get('id'),'total':j.get('total_vnd'),'error':j.get('error'),'snapshot':j.get('checkout_snapshot')})
  except:pass
async def go(p,r):await p.goto(web.rstrip('/')+'/#'+r);await p.wait_for_timeout(500)
async def btn(p,t):await p.get_by_role('button',name=t,exact=True).last.click();await p.wait_for_timeout(350)
async def click(p,t):await p.get_by_text(t,exact=True).filter(visible=True).last.click();await p.wait_for_timeout(350)
async def ss(p,t):await p.screenshot(path=str(D/(t+'.png')),full_page=True)
async def cart(b,role,width,phone):
 c=await b.new_context(viewport={'width':width,'height':900 if width==1440 else 844});p=await c.new_page();p.set_default_timeout(8000);p.on('response',lambda r:asyncio.create_task(watch(r,role)))
 await go(p,'/products/moc');await p.get_by_label('Gỗ tự nhiên',exact=True).check();await btn(p,'Thêm vào giỏ');await p.wait_for_timeout(550);await go(p,'/cart');await p.locator('summary').filter(has_text='Mã khuyến mãi').click();await p.get_by_placeholder('Nhập mã khuyến mãi').fill('QAEXT10');await btn(p,'Áp dụng')
 return p
async def prepare(p,role,phone):
 await go(p,'/checkout');await p.get_by_label('Họ tên').fill('QA Promo '+role);await p.get_by_label('Số điện thoại').fill(phone);await p.get_by_label('Địa chỉ giao hàng').fill('QA Synthetic');await p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');await p.wait_for_timeout(450);await p.get_by_label('Hình thức nhận hàng').select_option(index=1);await p.get_by_label('Lịch khả dụng').select_option(index=1);await btn(p,'Tiếp tục thanh toán');await p.get_by_label('Thanh toán khi nhận hàng').check();await p.locator('input[type=checkbox]').check();await btn(p,'Kiểm tra đơn hàng');await ss(p,role+'-coupon-review')
async def run():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
  try:
   p1=await cart(b,'coupon-race-1',390,'0900000021');await prepare(p1,'coupon-race-1','0900000021');p2=await cart(b,'coupon-race-2',1440,'0900000022');await prepare(p2,'coupon-race-2','0900000022');await asyncio.sleep(.5)
   note('G30-one-use-quotes','PASS' if len(quotes)==2 and all(q['status']==200 and q['snapshot']['commercial']['coupon_discount_vnd']==319000 for q in quotes) else 'FAIL',{'quotes':quotes})
   await asyncio.gather(p1.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click(),p2.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click());await asyncio.sleep(1.1);await ss(p1,'coupon-race-1-after');await ss(p2,'coupon-race-2-after');initial=list(out)
   note('G30-one-use-placement','PASS' if sorted(x['status'] for x in initial)==[201,409] and sum(bool(x['id']) for x in initial)==1 else 'FAIL',initial)
   win=next(o for o in initial if o['status']==201);lose=next(o for o in initial if o['status']!=201);winner=p1 if win['role']=='coupon-race-1' else p2;loser=p1 if lose['role']=='coupon-race-1' else p2
   await click(winner,'Xem chi tiết đơn hàng');before=await (await winner.request.get(api+'/orders/'+win['id']+'/receipt')).json()
   await go(loser,'/cart');await loser.locator('summary').filter(has_text='Mã khuyến mãi').click();await loser.get_by_placeholder('Nhập mã khuyến mãi').fill('QAEXT10');await btn(loser,'Áp dụng');await asyncio.sleep(.5);exhaust=cartq[-1];await ss(loser,'coupon-exhausted');note('G30-reason-usage-exhausted','PASS' if exhaust['response']['coupon_error']=='USAGE_EXHAUSTED' and exhaust['response']['total_vnd']==3190000 else 'FAIL',{'api':exhaust,'visible':(await loser.locator('body').inner_text())[-550:]})
   s=await b.new_page(viewport={'width':1440,'height':900});s.set_default_timeout(8000);s.on('response',lambda r:asyncio.create_task(watch(r,'staff')));await go(s,'/admin/promotions');await s.get_by_label('Email quản trị').fill(os.environ['QA_STAFF_EMAIL']);await s.get_by_label('Mật khẩu quản trị').fill(os.environ['QA_STAFF_PASSWORD']);await btn(s,'Đăng nhập');await s.get_by_role('button',name='Đăng xuất',exact=True).wait_for(timeout=18000);await go(s,'/admin/promotions');await click(s,'QA QAEXT10');await asyncio.sleep(.3);t=await s.locator('body').inner_text();await ss(s,'coupon-usage-one');note('G30-one-use-admin','PASS' if '1 / 1' in t else 'FAIL',t[-600:])
   await btn(s,'Tắt khuyến mãi');await btn(s,'Xác nhận');await click(s,'Chỉnh sửa');await s.get_by_label('Giá trị giảm (%)').fill('15');await s.get_by_label('Giới hạn sử dụng').fill('5');await btn(s,'Lưu');await btn(s,'Kích hoạt');await btn(s,'Xác nhận');await asyncio.sleep(.3);await ss(s,'coupon-edited')
   fresh=await cart(b,'edited-rule-cart',390,'0900000023');await asyncio.sleep(.6);new=cartq[-1];after=await (await winner.request.get(api+'/orders/'+win['id']+'/receipt')).json();note('G30-historical-rule-edit','PASS' if new['response']['coupon_discount_vnd']==478500 and after['items']==before['items'] and after['snapshot']==before['snapshot'] and after['total_vnd']==before['total_vnd'] else 'FAIL',{'new_quote':new,'old_receipt_unchanged':after['snapshot']==before['snapshot'],'old_total':before['total_vnd'],'new_quote_total':new['response']['total_vnd']});await ss(fresh,'coupon-new-cart')
   (D/'coupon-race-evidence.json').write_text(json.dumps({'quotes':quotes,'placements':out,'exhausted':exhaust,'prior_receipt':{'items':before['items'],'snapshot':before['snapshot'],'total':before['total_vnd']},'later_receipt':{'items':after['items'],'snapshot':after['snapshot'],'total':after['total_vnd']},'edited_rule_quote':new},ensure_ascii=False,indent=2))
  except Exception as e:note('G30-race-harness','BLOCKED',str(e))
  await b.close()
asyncio.run(run())
