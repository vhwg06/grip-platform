import os,json,datetime as dt
from pathlib import Path
from suite import *
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651'
OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def promo(name,**kw):
 v=dict(name=name,kind='coupon',code=name,effect='percent',value=10,apply_to='all',target_ids=[],minimum_vnd=0,usage_limit=None,valid_from=None,valid_until=None);v.update(kw)
 s,z=req(staff,'POST','/admin/promotions',v);assert good(s),(s,z)
 s,_=req(staff,'POST','/admin/promotions/'+z['id']+'/activate');return s,z
def run():
 login();dl,pu=options()
 s,_=promo('QA-AUTO',kind='automatic',code=None,apply_to='products',target_ids=['moc'],value=10);assert good(s)
 ba=body(dl,model='moc');bn=body(dl,model='noma')
 s,a=quote(customer,ba);t,n=quote(customer,bn);ck('G07-AUTO','PRO-I01',s==t==200 and a['snapshot']['total_vnd']==2951000 and n['snapshot']['total_vnd']==2560000,'selected product automatic effective price distinct; unrelated regular unchanged',{'http':[s,t],'totals':[a['snapshot']['total_vnd'],n['snapshot']['total_vnd']]})
 s,_=promo('QATARGET',apply_to='products',target_ids=['moc'],minimum_vnd=2871000);assert good(s)
 s,x=quote(customer,dict(ba,coupon_code='QATARGET'));t,y=quote(customer,dict(bn,coupon_code='QATARGET'));u,m=quote(customer,dict(ba,items=ba['items']+bn['items'],coupon_code='QATARGET'))
 ck('G07-STACK','Promotion §§5,8,10',s==200 and x['snapshot']['total_vnd']==2663900 and t==409 and u==200 and m['snapshot']['total_vnd']==5143900,'coupon on eligible post-auto subtotal, unrelated lines excluded',{'http':[s,t,u],'eligible':(x or {}).get('snapshot',{}).get('total_vnd'),'mixed':(m or {}).get('snapshot',{}).get('total_vnd')})
 s,_=promo('QAMIN',apply_to='products',target_ids=['moc'],minimum_vnd=2871001);assert good(s);s,z=quote(customer,dict(ba,coupon_code='QAMIN'));ck('G07-MIN','Promotion §8',s==409,'one VND above eligible available subtotal rejects coupon',{'http':s,'error':z.get('error')})
 s,z=quote(customer,dict(ba,coupon_code='  qatarget '));ck('G07-NORMALIZE','Promotion §7',s==200 and z['snapshot']['total_vnd']==2663900,'trimmed case-insensitive coupon same result',{'http':s,'total':(z or {}).get('snapshot',{}).get('total_vnd')})
 now=dt.datetime.now(dt.timezone.utc);fmt=lambda t:t.isoformat()
 for name,dates in [('QAFUTURE',dict(valid_from=fmt(now+dt.timedelta(days=2)),valid_until=fmt(now+dt.timedelta(days=4)))),('QAEXPIRED',dict(valid_from=fmt(now-dt.timedelta(days=4)),valid_until=fmt(now-dt.timedelta(days=2))))]:
  act,z=promo(name,**dates);s,d=quote(customer,dict(ba,coupon_code=name));ck('G07-'+name,'PRO-I04 / Promotion §§6,7',s==409,'non-effective window rejects quote',{'activate':act,'http':s,'error':d.get('error')})
 s,z=promo('QAFLOOR',effect='fixed',value=10000000);assert good(s);s,d=quote(customer,dict(bn,coupon_code='QAFLOOR'));ck('G08-FLOOR','PRO-I05',not good(s) or d['snapshot']['total_vnd']>=dl['fee_vnd'],'discount cannot make payable merchandise negative',{'http':s,'total':(d or {}).get('snapshot',{}).get('total_vnd')})
 s,px=promo('QAHISTEDIT',value=10);assert good(s);bb=dict(bn,coupon_code='QAHISTEDIT');s,z=quote(customer,bb);assert good(s);s,o=place(customer,ob(z,bb));assert good(s)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(8000);p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Khuyến mãi',exact=True).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#/admin/promotions');p.get_by_text('QAHISTEDIT',exact=True).last.click()
  logs=[];p.on('response',lambda r:logs.append({'method':r.request.method,'path':r.url.split('/api/v1')[-1],'status':r.status}) if '/api/v1/admin/promotions' in r.url and r.request.method!='GET' else None)
  p.get_by_role('button',name='Tắt khuyến mãi',exact=True).click();p.get_by_text('Xác nhận',exact=True).last.click();p.get_by_role('button',name='Kích hoạt',exact=True).wait_for()
  dis,_=quote(customer,bb);p.get_by_role('button',name='Chỉnh sửa',exact=True).click();p.locator('input[type=number]').first.fill('20');p.get_by_text('Lưu',exact=True).last.click();p.get_by_role('button',name='Kích hoạt',exact=True).wait_for();p.get_by_role('button',name='Kích hoạt',exact=True).click();p.get_by_text('Xác nhận',exact=True).last.click();p.get_by_role('button',name='Tắt khuyến mãi',exact=True).wait_for()
  s,new=quote(customer,bb);t,h=req(customer,'GET','/orders/'+o['id'])
  ck('G08-VALUE-EDIT','PRO-I07',dis==409 and s==200 and new['snapshot']['total_vnd']==2064000 and t==200 and h['checkout_snapshot']==o['checkout_snapshot'] and h['total_vnd']==2312000,'disable→edit→activate 20%, new quote changes, old historical full snapshot stays',{'disabled_http':dis,'new_quote_http':s,'new_total':(new or {}).get('snapshot',{}).get('total_vnd'),'old_total':h['total_vnd'],'same_snapshot':h['checkout_snapshot']==o['checkout_snapshot'],'operator_requests':logs})
  p.screenshot(path=str(OUT/'promotion-edited.png'));b.close()
 block('G07-category','Promotion SelectedCategories','Distinct eligible/ineligible category fixture not established')
 block('G07-one-code-ui','PRO-I03','One-code replacement/removal actual UI not exercised in this direct API suite; prior scoped UI evidence remains separate')
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'promotion-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))

