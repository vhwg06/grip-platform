import sys
sys.path.insert(0,'/workspace/shared/grip-qa-results/api-r2')
from suite import *
from playwright.sync_api import sync_playwright
def run():
 login()
 dl,pu=options()
 pb=dict(name='QA historical coupon',kind='coupon',code='QAHISTORY',effect='percent',value=10,apply_to='all',target_ids=[],minimum_vnd=0,usage_limit=3,valid_from=None,valid_until=None)
 s,z=req(staff,'POST','/admin/promotions',pb);assert good(s)
 pid=z['id'];s,_=req(staff,'POST','/admin/promotions/'+pid+'/activate');assert good(s)
 # Two synthetic customers each place a normal purchase in their own account.
 owned=[]
 for cli,model,coupon in [(customer,'moc','QAHISTORY'),(other,'noma',None)]:
  b=body(dl,model=model,coupon=coupon);s,z=quote(cli,b);assert good(s)
  s,o=place(cli,ob(z,b));assert good(s)
  owned.append(o['id'])
 h1=hist(customer);h2=hist(other)
 ck('SRS-GAP-ORDER-AS05','Order AS-05 / ORD-PUB-ACC-003',owned[0]!=owned[1] and owned[0] in [x['id'] for x in h1] and owned[1] in [x['id'] for x in h2] and owned[0] not in [x['id'] for x in h2] and owned[1] not in [x['id'] for x in h1],'Each independently purchased actual order appears only in owner ordinary history',{'customer_count':len(h1),'other_count':len(h2),'distinct_owned_orders':owned[0]!=owned[1],'own_history_separated':set(x['id'] for x in h1).isdisjoint(x['id'] for x in h2)})
 before=next(x for x in h1 if x['id']==owned[0])
 # Real staff UI for a documented normal promotion state change.
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(4000);p.goto(os.environ['QA_WEB_URL']+'/#/admin')
  p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Khuyến mãi',exact=True).last.wait_for()
  p.goto(os.environ['QA_WEB_URL']+'/#/admin/promotions');p.get_by_text('QA historical coupon',exact=True).last.click();p.wait_for_timeout(350)
  buttons=p.get_by_role('button').all_text_contents();print('Visible promo buttons',buttons,flush=True)
  if 'Tắt' in buttons:label='Tắt'
  elif 'Vô hiệu hóa' in buttons:label='Vô hiệu hóa'
  elif 'Ngừng kích hoạt' in buttons:label='Ngừng kích hoạt'
  elif 'Tắt khuyến mãi' in buttons:label='Tắt khuyến mãi'
  else:label=None
  if label:
   p.get_by_role('button',name=label,exact=True).click();p.get_by_text('Xác nhận',exact=True).last.click();p.wait_for_timeout(400)
   s,_=quote(customer,body(dl,model='moc',coupon='QAHISTORY'));after=next(x for x in hist(customer) if x['id']==owned[0])
   ck('SRS-GAP-PRO-I07','PRO-I07',s==409 and before['checkout_snapshot']==after['checkout_snapshot'] and before['total_vnd']==after['total_vnd'],'Disabling coupon rejects a new purchase while prior discount and entire accepted price snapshot remain immutable',{'new_quote_status':s,'purchase_total_before':before['total_vnd'],'purchase_total_after':after['total_vnd'],'same_snapshot':before['checkout_snapshot']==after['checkout_snapshot']})
  else:block('SRS-GAP-PRO-I07','PRO-I07','Disable control label not identified: '+str(buttons))
  b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)));raise
 finally:
  Path('/workspace/shared/grip-qa-results/srs-gaps-r2/cross-journeys.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))
