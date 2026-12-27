import os,json,pathlib,asyncio,time
from urllib.parse import urlparse
from playwright.async_api import async_playwright
D=pathlib.Path('/workspace/shared/grip-qa-results/commerce-extended-capacity');web=os.environ['QA_WEB_URL'];F=json.loads(os.environ['QA_FIXTURE_JSON']);cases=[];trace=[];outcomes=[];qs=[]
def note(k,ok,detail):
 cases.append({'id':k,'status':ok,'detail':detail});(D/'capacity-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));(D/'capacity-trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2));print(k,ok,detail,flush=True)
async def watch(r,role):
 path=urlparse(r.url).path
 if '/api/v1/' not in path:return
 trace.append({'role':role,'method':r.request.method,'path':path,'status':r.status})
 if r.request.method=='POST' and path.endswith('/checkout/quote'):
  try:qs.append({'role':role,'status':r.status,'snapshot':(await r.json()).get('snapshot')})
  except:pass
 if r.request.method=='POST' and path.endswith('/orders'):
  try:
   j=await r.json();outcomes.append({'role':role,'status':r.status,'id':j.get('id'),'total':j.get('total_vnd'),'error':j.get('error'),'snapshot':j.get('checkout_snapshot')})
  except:pass
async def go(p,r):await p.goto(web.rstrip('/')+'/#'+r);await p.wait_for_timeout(500)
async def btn(p,t):await p.get_by_role('button',name=t,exact=True).last.click();await p.wait_for_timeout(300)
async def ss(p,t):await p.screenshot(path=str(D/(t+'.png')),full_page=True)
async def prepare(b,role,width,phone):
 c=await b.new_context(viewport={'width':width,'height':900 if width==1440 else 844});p=await c.new_page();p.set_default_timeout(8000);p.on('response',lambda r:asyncio.create_task(watch(r,role)))
 await go(p,'/products/moc');await p.get_by_label('Gỗ tự nhiên',exact=True).check();await btn(p,'Thêm vào giỏ');await p.wait_for_timeout(600)
 await go(p,'/checkout');await p.get_by_label('Họ tên').fill('QA Capacity '+role);await p.get_by_label('Số điện thoại').fill(phone);await p.get_by_label('Khu vực nhận hàng').select_option(label='TP. Hồ Chí Minh');await p.wait_for_timeout(450);await p.get_by_label('Hình thức nhận hàng').select_option(index=2);await p.get_by_label('Lịch khả dụng').select_option(label=F['slot']);await btn(p,'Tiếp tục thanh toán');await p.get_by_label('Thanh toán khi nhận hàng').check();await p.locator('input[type=checkbox]').check();await btn(p,'Kiểm tra đơn hàng');await ss(p,role+'-review');return p
async def run():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);print('BUILD FIXTURE',F,'Browser',b.version,flush=True)
  try:
   p1=await prepare(b,'shopper-1',390,'0900000021');p2=await prepare(b,'shopper-2',1440,'0900000022');await asyncio.sleep(0.6)
   note('G29-capacity-quotes','PASS' if len(qs)==2 and all(q['status']==200 and q['snapshot']['fulfillment']['slot']==F['slot'] for q in qs) else 'FAIL',{'fixture':F,'quotes':[{k:v for k,v in q.items() if k!='snapshot'} for q in qs]})
   start=time.monotonic();await asyncio.gather(p1.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click(),p2.get_by_role('button',name='Xác nhận đặt hàng',exact=True).click());await asyncio.sleep(1.1)
   await ss(p1,'shopper-1-after');await ss(p2,'shopper-2-after');actual=list(outcomes);print('ACTUAL',[(o['role'],o['status'],o['id'],o['error']) for o in actual],flush=True)
   note('G29-capacity-placement','PASS' if sorted(x['status'] for x in actual)==[201,409] and sum(bool(x['id']) for x in actual)==1 else 'FAIL',{'outcomes':actual,'elapsed_s':time.monotonic()-start})
   bad=next((o for o in actual if o['status']!=201),None);pbad=p1 if bad['role']=='shopper-1' else p2;txt=await pbad.locator('body').inner_text();print('LOSER',txt[-1100:],flush=True);note('G29-capacity-loser-visible','PASS' if 'Kiểm tra & đặt' in txt and 'Đã đặt hàng thành công' not in txt else 'FAIL',txt[-1100:])
   await pbad.get_by_text('Chỉnh sửa',exact=True).first.click();await pbad.wait_for_timeout(650);opts=await pbad.get_by_label('Lịch khả dụng').locator('option').all_text_contents();print('ALT',opts,flush=True);await ss(pbad,'loser-fresh-slots')
   # Choose a normal different available slot; do not inject provider data.
   alt=next(x for x in opts if x.startswith('202') and x!=F['slot']);await pbad.get_by_label('Lịch khả dụng').select_option(label=alt);await btn(pbad,'Tiếp tục thanh toán');await pbad.get_by_label('Thanh toán khi nhận hàng').check();await pbad.locator('input[type=checkbox]').check();await btn(pbad,'Kiểm tra đơn hàng');await btn(pbad,'Xác nhận đặt hàng');await asyncio.sleep(0.8);await ss(pbad,'loser-recovered-order')
   latest=outcomes[-1];note('G29-capacity-alternative','PASS' if F['slot'] not in opts and latest['status']==201 and latest['snapshot']['fulfillment']['slot']==alt else 'FAIL',{'old_slot':F['slot'],'fresh_slots':opts,'accepted_alt':latest})
   (D/'capacity-evidence.json').write_text(json.dumps({'fixture':F,'quotes':qs,'placements':outcomes},ensure_ascii=False,indent=2))
  except Exception as e:note('G29-capacity-harness','BLOCKED',str(e))
  await b.close()
asyncio.run(run())
