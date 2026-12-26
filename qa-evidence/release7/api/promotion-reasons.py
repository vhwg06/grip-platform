import os,json,datetime as dt
from pathlib import Path
from suite import *
from promotions import promo
from playwright.sync_api import sync_playwright
SHA='9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd';OUT=Path('/workspace/shared/grip-qa-results/api-r4')
def run():
 login();dl,pu=options()
 now=dt.datetime.now(dt.timezone.utc);fmt=lambda x:x.isoformat();items=[dict(product_id='moc',variant_id='natural',quantity=1)]
 for name,kw in [
 ('QA-NOTSTARTED',dict(valid_from=fmt(now+dt.timedelta(days=2)))),
 ('QA-EXPIRED',dict(valid_from=fmt(now-dt.timedelta(days=3)),valid_until=fmt(now-dt.timedelta(days=1)))),
 ('QA-MINIMUM',dict(minimum_vnd=3190001)),
 ('QA-NOTAPPLICABLE',dict(apply_to='products',target_ids=['noma'])),
 ('QA-ONCE',dict(usage_limit=1)),
 ('QA-REMOVE',dict(value=10))]:
  s,_=promo(name,**kw);assert good(s)
 b=body(dl,coupon='QA-ONCE');s,q=quote(customer,b);assert good(s);s,z=place(customer,ob(q,b));assert good(s)
 for tag,code in [('INVALID_CODE','QA-NOTFOUND'),('NOT_STARTED','QA-NOTSTARTED'),('EXPIRED','QA-EXPIRED'),('MINIMUM_NOT_MET','QA-MINIMUM'),('NOT_APPLICABLE','QA-NOTAPPLICABLE'),('USAGE_LIMIT_REACHED','QA-ONCE')]:
  s,z=req(customer,'POST','/promotions/quote',dict(items=items,coupon_code=code))
  err=z.get('coupon_error');ck('G07-REASON-'+tag,'Promotions §7',s==200 and (err==tag or isinstance(err,dict) and err.get('code')==tag) and z.get('coupon_discount_vnd')==0,'normal cart invalid/ineligible coupon returns canonical actionable reason and no discount',{'http':s,'coupon_error':err,'coupon_discount':z.get('coupon_discount_vnd')})
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(12000);p.goto(os.environ['QA_WEB_URL']+'/#/products/moc');p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.get_by_text('Xem giỏ hàng',exact=False).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/cart')
  p.locator('summary:visible').filter(has_text='Mã khuyến mãi').click();p.get_by_label('Mã khuyến mãi',exact=True).fill('QA-REMOVE');p.get_by_role('button',name='Áp dụng',exact=True).click();p.get_by_text('Đã áp dụng QA-REMOVE.',exact=True).wait_for();before=p.locator('body').inner_text();p.get_by_role('button',name='Gỡ mã',exact=True).click();p.wait_for_timeout(650);after=p.locator('body').inner_text()
  ck('G07-REMOVE','PRO-I03 / Promotion §12','2.871.000' in before and '3.190.000' in after and 'QA-REMOVE' not in after and '2.871.000' not in after,'actual shopper removes applied coupon and restores regular subtotal',{'old_discounted':'2.871.000' in before,'restored':'3.190.000' in after,'coupon_removed':'QA-REMOVE' not in after})
  b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'promotion-reasons-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
