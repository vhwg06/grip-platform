import os,json
from pathlib import Path
from bulk import setup
from catalog_support import get,sr
from suite import cases,evidence,ck,block,good
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def run():
 u,variants,media,other,foreign,pack=setup()
 default,nondefault,last=variants
 for v in [nondefault,last]:
  s,z=sr('PUT',u+'/typed-variants/'+v['variant_id'],dict(revision=get(u)['revision'],price_vnd=120000,stock=3,active=False));assert good(s),z
 state=get(u)['variants'];assert sum(x['active'] for x in state)==1 and all(x['price_vnd']==120000 for x in state)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(12000);p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#'+u);p.get_by_label('Chọn phiên bản').first.wait_for();p.wait_for_timeout(500)
  for i in [0,1]:p.get_by_label('Chọn phiên bản').nth(i).check()
  field=p.get_by_label('Giá hàng loạt (₫)',exact=True);field.fill('0');button=p.get_by_role('button',name='Áp dụng cho 2 phiên bản',exact=True)
  ui={'field_min':field.get_attribute('min'),'button_enabled':button.is_enabled(),'input_valid':field.evaluate('(e)=>e.checkValidity()')}
  if not ui['button_enabled'] or not ui['input_valid']:
   block('SC-GREEN-BULK-002','Catalog Gherkin exact','Normal bulk zero-price operation globally blocked by UI; cannot construct same requested price mixed case: '+str(ui));return
  writes=[]
  def track(r):
   if r.request.method=='PUT' and '/typed-variants/' in r.url:
    writes.append({'id':r.url.split('/')[-1],'http':r.status,'body':r.request.post_data_json,'result':r.json()})
  p.on('response',track);button.click();p.get_by_text('Kết quả từng phiên bản (2)',exact=True).wait_for(timeout=20000);p.wait_for_timeout(500)
  after=get(u)['variants'];vm={x['variant_id']:x for x in after};txt=p.locator('body').inner_text()
  mixed=len(writes)==2 and any(x['id']==default['variant_id'] and not good(x['http']) and x['result'].get('error') in ('DEFAULT_VARIANT_NOT_SALE_READY','VARIANT_NOT_SALE_READY') for x in writes) and any(x['id']==nondefault['variant_id'] and good(x['http']) for x in writes) and vm[default['variant_id']]['price_vnd']==120000 and vm[nondefault['variant_id']]['price_vnd']==0 and 'Đã cập nhật' in txt and 'Thất bại' in txt
  ck('SC-GREEN-BULK-002','Catalog Gherkin exact',mixed,'same zero-price request accepted for inactive Variant, rejected for last active default, per-item result, valid update retained',{'ui':ui,'writes':writes,'default_price':vm[default['variant_id']]['price_vnd'],'inactive_price':vm[nondefault['variant_id']]['price_vnd'],'per_item_updated':'Đã cập nhật' in txt,'per_item_failed':'Thất bại' in txt})
  p.screenshot(path=str(OUT/'bulk-mixed-price.png'));b.close()
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'bulk-price-mixed-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))

