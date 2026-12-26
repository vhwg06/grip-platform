import os,json,re
from pathlib import Path
from suite import *
from promotions import promo
from playwright.sync_api import sync_playwright
SHA='9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd';OUT=Path('/workspace/shared/grip-qa-results/api-r4')
def run():
 login()
 for code,value in [('QAFIRST',10),('QASECOND',20)]:s,_=promo(code,value=value);assert good(s)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(12000)
  p.goto(os.environ['QA_WEB_URL']+'/#/products/moc');p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.get_by_text('Xem giỏ hàng',exact=False).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/cart')
  field=p.get_by_label('Mã khuyến mãi',exact=True);p.wait_for_timeout(400);print('CART CONTROLS',p.get_by_role('button').all_text_contents(),flush=True)
  if not field.is_visible():
   print('SUMMARY',p.locator('summary:visible').all_text_contents(),flush=True)
   shown=p.get_by_text('Mã khuyến mãi',exact=True).filter(visible=True)
   if shown.count():shown.first.click()
   elif p.locator('summary:visible').count():p.locator('summary:visible').first.click()
   else:block('G07-one-code-ui','PRO-I03','No visible coupon disclosure control located');return
  field.wait_for();print('BEFORE',p.locator('body').inner_text()[-850:],flush=True);traces=[]
  def trace(r):
   if '/api/v1/promotions/quote' in r.url:
    traces.append({'http':r.status,'request':r.request.post_data_json,'response':r.json()})
  p.on('response',trace)
  field.fill('QAFIRST');p.get_by_role('button',name='Áp dụng',exact=True).click();p.wait_for_timeout(700)
  first=p.locator('body').inner_text();print('FIRST',first[-1100:],flush=True);buttons=p.get_by_role('button').all_text_contents();print('BUTTONS',buttons,flush=True)
  # Actual applied coupon state may allow replacing directly through input.
  if field.is_visible() and field.is_editable() and p.get_by_role('button',name='Áp dụng',exact=True).is_visible():
   field.fill('QASECOND');p.get_by_role('button',name='Áp dụng',exact=True).click();p.wait_for_timeout(700);middle=p.locator('body').inner_text()
  else:middle=''
  if not middle:
   remove=[x for x in buttons if any(t in x.lower() for t in ('gỡ','mã','hủy ưu đãi')) and x.strip() not in ('Mã khuyến mãi','Áp dụng')]
   print('REMOVE CANDIDATES',remove,flush=True)
   if len(remove)==1:
    p.get_by_role('button',name=remove[0].strip(),exact=True).click();p.wait_for_timeout(400)
    restored=p.locator('body').inner_text();field.fill('QASECOND');p.get_by_role('button',name='Áp dụng',exact=True).click();p.wait_for_timeout(700);middle=p.locator('body').inner_text()
   else:block('G07-one-code-ui','PRO-I03','Unknown actual remove control; see rendered buttons');return
  print('SECOND',middle[-1100:],flush=True)
  ck('G07-one-code-ui','PRO-I03',('2.871.000' in first and '2.552.000' in middle and 'QASECOND' in middle and 'QAFIRST' not in middle),'normal cart coupon first 10% then 20% replacement; one discount not stacked',{'first_price':'2.871.000' in first,'second_price':'2.552.000' in middle,'second_only':'QASECOND' in middle and 'QAFIRST' not in middle,'requests':traces})
  p.screenshot(path=str(OUT/'coupon-single-code.png'));b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'coupon-ui-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
