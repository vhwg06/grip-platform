import os,json
from pathlib import Path
from bulk import setup
from catalog_support import get,sr,expect
from suite import cases,evidence,ck,block,good
from playwright.sync_api import sync_playwright
SHA='c77dfa8019f375379ccb747024e72a135740a651';OUT=Path('/workspace/shared/grip-qa-results/api-r5')
def run():
 u,v,media,other,foreign,pack=setup()
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(15000)
  p.goto(os.environ['QA_WEB_URL']+'/#/admin');p.locator('input[type=email]').fill(os.environ['QA_STAFF_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_STAFF_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.get_by_role('link',name='Sản phẩm',exact=True).last.wait_for();p.goto(os.environ['QA_WEB_URL']+'/#'+u);p.get_by_label('Chọn phiên bản').first.wait_for();p.wait_for_timeout(500)
  writes=[]
  def capture(r):
   if r.request.method=='PUT' and '/typed-variants/' in r.url and r.url.endswith('/gallery'):
    writes.append(dict(path=r.url.split('/api/v1')[-1],request=r.request.post_data_json,http=r.status,response=r.json()))
  p.on('response',capture)
  for i in range(2):p.get_by_label('Chọn phiên bản').nth(i).check()
  p.get_by_label('Thao tác').select_option(label='Gán ảnh từ thư viện');p.get_by_label('QA synthetic image 0',exact=True).check();p.get_by_label('QA synthetic image 1',exact=True).check()
  p.locator('select').filter(has=p.locator('option[value="'+media[1]['id']+'"]')).select_option(media[1]['id'])
  p.get_by_role('button',name='Áp dụng cho 2 phiên bản',exact=True).click();p.get_by_text('Kết quả từng phiên bản (2)',exact=True).wait_for(timeout=20000);p.wait_for_timeout(500)
  selected=[x['id'] for x in media];ok=lambda z:[x['media_id'] for x in z['images']]==selected and [x['primary_image'] for x in z['images']]==[False,True]
  ck('BULK-005-ordered','SC-GREEN-BULK-005',len(writes)==2 and all(good(x['http']) and ok(x['response']) for x in writes),'actual bulk assigns ordered same-product images and chosen primary to both rows',{'writes':writes})
  rev=writes[-1]['response']['revision'];third=v[2]['variant_id'];thirdpath=u+'/typed-variants/'+third+'/gallery'
  s,z=sr('PUT',thirdpath,dict(revision=rev,images=[dict(media_id=foreign[0]['id'],primary_image=True)]))
  ck('BULK-005-foreign','SC-GREEN-BULK-005',not good(s) and z.get('error')=='INVALID_VARIANT_MEDIA_ASSIGNMENT','wrong ProductImage entity from second owned synthetic product rejected semantic',{'http':s,'error':z.get('error')})
  # Next ordinary same-product assignment using still-current gallery revision; reject must not invalidate successful prior operations.
  s,x=sr('PUT',thirdpath,dict(revision=rev,images=[dict(media_id=media[0]['id'],primary_image=True)]))
  ck('BULK-005-followup','SC-GREEN-BULK-005',good(s) and x.get('images')==[dict(media_id=media[0]['id'],primary_image=True)],'valid next item accepted after invalid assignment',{'http':s,'response':x})
  saved=[]
  for w in writes:
   st,val=sr('GET',w['path']);saved.append({'http':st,'images':(val or {}).get('images',[])})
  ck('BULK-005-persisted','SC-GREEN-BULK-005',len(saved)==2 and all(x['http']==200 and [a['media_id'] for a in x['images']]==selected and [a['primary_image'] for a in x['images']]==[False,True] for x in saved),'after invalid per-item foreign reference and successful next write, earlier valid ordered assignments persist on actual readback',{'persisted':saved})
  p.screenshot(path=str(OUT/'bulk-media-ordered.png'));b.close()
 block('BULK-005-mixed-exact','SC-GREEN-BULK-005','UI shared picker offers one same-product image selection for all chosen rows; actual per-item normal contracts allow independent reference validation, but mixed per-row gallery sets in the same batch were not exposed; no unsupported endpoint invented.')
 
if __name__=='__main__':
 try:run()
 except Exception as e:cases.append(dict(id='HARNESS',result='HARNESS_ERROR',detail=str(e)[:700]));raise
 finally:(OUT/'media-results.json').write_text(json.dumps(dict(build=SHA,cases=cases,http=evidence),ensure_ascii=False,indent=2))

