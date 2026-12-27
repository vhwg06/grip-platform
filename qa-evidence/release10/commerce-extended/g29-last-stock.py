import os,json,pathlib,asyncio
from urllib.parse import urlparse
from playwright.async_api import async_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-extended-promo');web=os.environ['QA_WEB_URL'];cases=[];trace=[];out=[];quotes=[]
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'stock-race-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'stock-race-trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
async def watch(r,role):
 path=urlparse(r.url).path
 if '/api/v1/' not in path:return
 trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
 if r.request.method=='POST' and path.endswith('/checkout/quote'):
  try:quotes.append({'role':role,'status':r.status,'snapshot':(await r.json()).get('snapshot')})
  except:pass
 if r.request.method=='POST' and path.endswith('/orders'):
  try:
   j=await r.json();out.append({'role':role,'status':r.status,'id':j.get('id'),'total':j.get('total_vnd'),'error':j.get('error'),'snapshot':j.get('checkout_snapshot')})
  except:pass
async def go(p,r):await p.goto(web.rstrip('/')+'/#'+r);await p.wait_for_timeout(500)
async def btn(p,t):await p.get_by_role('button',name=t,exact=True).last.click();await p.wait_for_timeout(350)
async def ss(p,t):await p.screenshot(path=str(D/(t+'.png')),full_page=True)
async def direct(b,role,width,phone):
 c=await b.new_context(viewport={'width':width,'height':900 if width==1440 else 844});p=await c.new_page();p.set_default_timeout(8000);p.on('response',lambda r:asyncio.create_task(watch(r,role)))
 await go(p,'/products/qa-last-stock');await ss(p,role+'-last-stock-pdp');await btn(p,'Thêm vào giỏ');await p.wait_for_timeout(550)
 await buyer(p,phone);await ss(p,role+'-last-stock-review');return p
async def buyer(p,phone):
 await go(p,'/checkout');await p.get_by_label('Họ tên').fill('QA Final Unit');await p.get_by_label('Số điện thoại').fill(phone);await p.get_by_label('Địa chỉ giao hàng').fill('QA Synthetic');await p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');await p.wait_for_timeout(450);await p.get_by_label('Hình thức nhận hàng').select_option(index=1);await p.get_by_label('Lịch khả dụng').select_option(index=1);await btn(p,'Tiếp tục thanh toán');await p.get_by_label('Thanh toán khi nhận hàng').check();await p.locator('input[type=checkbox]').check();await btn(p,'Kiểm tra đơn hàng')
async def run():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
  try:
   p1=await direct(b,'stock-1',390,'0900000031');p2=await direct(b,'stock-2',1440,'0900000032');await asyncio.sleep(.5);note('G29-last-stock-quotes','PASS' if len(quotes)==2 and all(q['status']==200 and q['snapshot']['lines'][0]['sku']=='qa-last-one' and q['snapshot']['lines'][0]['quantity']==1 for q in quotes) else 'FAIL',quotes)
   await asyncio.gather(p1.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click(),p2.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click());await asyncio.sleep(1);await ss(p1,'stock-1-result');await ss(p2,'stock-2-result');initial=list(out);note('G29-last-stock-race','PASS' if sorted(x['status'] for x in initial)==[201,409] and sum(bool(x['id']) for x in initial)==1 else 'FAIL',initial)
   (D/'stock-race-evidence.json').write_text(json.dumps({'quotes':quotes,'placements':out},ensure_ascii=False,indent=2))
   lose=next(o for o in initial if o['status']!=201);loser=p1 if lose['role']=='stock-1' else p2;txt=await loser.locator('body').inner_text();note('G29-last-stock-rejection-visible','PASS' if 'Chưa có báo giá hợp lệ' in txt and 'Đã đặt hàng thành công' not in txt else 'FAIL',txt[-1250:])
   fresh=await b.new_page(viewport={'width':390,'height':844});fresh.on('response',lambda r:asyncio.create_task(watch(r,'fresh-after-stock')));await go(fresh,'/products/qa-last-stock');await asyncio.sleep(.6);aft=await fresh.locator('body').inner_text();await ss(fresh,'last-unit-fresh-after');c=fresh.get_by_role('button',name='Thêm vào giỏ',exact=True);blocked=await c.count()==0 or await c.is_disabled();note('G29-last-unit-public-depleted','PASS' if blocked or ('hết hàng' in aft.lower() or 'không còn' in aft.lower()) else 'FAIL',aft[-1000:])
   await go(loser,'/cart');await ss(loser,'stock-loser-cart');await loser.get_by_role('button',name='Xóa',exact=True).first.click();await loser.wait_for_timeout(450);await go(loser,'/products/moc');await loser.get_by_label('Gỗ tự nhiên',exact=True).check();await btn(loser,'Thêm vào giỏ');await loser.wait_for_timeout(500);await buyer(loser,'0900000033');await btn(loser,'Xác nhận đặt hàng');await asyncio.sleep(.8);last=out[-1];await ss(loser,'stock-loser-recovered');note('G29-last-unit-alternative','PASS' if last['status']==201 and last['snapshot']['lines'][0]['sku']=='MOC-NATURAL' else 'FAIL',last)
   (D/'stock-race-evidence.json').write_text(json.dumps({'quotes':quotes,'placements':out,'fresh_public':aft},ensure_ascii=False,indent=2))
  except Exception as e:note('G29-stock-harness','BLOCKED',str(e))
  await b.close()
asyncio.run(run())
