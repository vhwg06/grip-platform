"""Named-list deletion presentation, focus and exact mutation on ordinary local fake saved data."""
import os,json,pathlib,hashlib
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright,expect
W=os.environ['QA_WEB_URL'];A=os.environ['QA_API_URL'];assert urlsplit(W).hostname==urlsplit(A).hostname=='127.0.0.1'
results=[]
def req(ctx,m,path,data=None,want=200):
 r=ctx.fetch(A+path,method=m,**({'data':data} if data is not None else {}));assert r.status==want,(m,path,r.status,want);return r.json() if want!=204 else None
def lists(ctx):return req(ctx,'GET','/engagement/lists')
def refs(row):return {(v['product_id'],v['variant_id']) for v in row['selections']}
def local_rect(loc,parent=None):
 b=loc.bounding_box();assert b
 if parent:
  p=parent.bounding_box();b['x']-=p['x'];b['y']-=p['y']
 return {k:round(v,2) for k,v in b.items()}
# Native confirmation references both depict the same synthetic Góc đọc target.
# Retain only dialog pixels and bounded metadata; the surrounding saved hub is excluded.
REPO=pathlib.Path(__file__).resolve().parents[2]
SOURCE={
 1440:('1004:10506','State-Delete-confirmation__1004-10506.svg','73ce71e0512dd7358ef2c11b71090800f94776b8',(640,240),(16,152,100,40),(132,152,150,40)),
 390:('1004:10526','State-Delete-confirmation__1004-10526.svg','eb0bc46597af0c0ac1598e6090940ed5390a9204',(350,218),(14,136,88,40),(114,136,132,40)),
}
native_evidence=[]
def png_evidence(path):
 data=path.read_bytes()
 assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR' and 0<len(data)<=65536
 return {'file':path.name,'sha256':hashlib.sha256(data).hexdigest(),'dimensions':[int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')],'bytes':len(data)}
def source_capture(browser,width):
 node,name,blob,canvas,cancel,confirm=SOURCE[width]
 path=REPO/'figma/08-module-engagement/public-saved-lists-preserve-and-organize-purchas'/name
 data=path.read_bytes();assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob,'unexpected named-delete reference'
 root=ET.fromstring(data);assert (int(root.attrib['width']),int(root.attrib['height']))==canvas and root.attrib['viewBox']==f'0 0 {canvas[0]} {canvas[1]}'
 rects=[r.attrib for r in root.iter() if r.tag.rsplit('}',1)[-1]=='rect']
 specs=[('panel',(0,0,*canvas),9.5),('cancel',cancel,8.5),('confirm',confirm,8.5)]
 for part,(x,y,w,h),radius in specs:
  def matches(r):return (float(r.get('x','0')),float(r.get('y','0')),float(r['width']),float(r['height']),float(r.get('rx','0')))==(x+.5,y+.5,w-1,h-1,radius)
  assert sum(matches(r) and r.get('fill')=='#F1ECE4' for r in rects)==1,part
  assert sum(matches(r) and r.get('stroke')=='#D9D0C5' for r in rects)==1,part
 ctx=browser.new_context(viewport={'width':canvas[0],'height':canvas[1]},device_scale_factor=1,offline=True)
 page=ctx.new_page();page.goto(path.as_uri());svg=page.locator('svg')
 assert svg.bounding_box()=={'x':0,'y':0,'width':canvas[0],'height':canvas[1]} and page.evaluate('devicePixelRatio')==1
 out=pathlib.Path(f'named-delete-{width}-source.png');crop={'x':0,'y':0,'width':canvas[0],'height':canvas[1]}
 page.screenshot(path=str(out),clip=crop,animations='disabled',omit_background=True);ctx.close()
 rendered=png_evidence(out);assert rendered['dimensions']==list(canvas)
 return {'node':node,'source_blob':blob,'source_file':name,'source_svg_sha256':hashlib.sha256(data).hexdigest(),'source_canvas':canvas,'source_crop':crop,'source_png':rendered,'source_controls':{'cancel':list(cancel),'confirm':list(confirm)}}
def exact_rows(ctx):
 return {r['id']:r for r in lists(ctx)}
def capture_delete(p,dialog,trigger,cancel,confirm,source,width,height,ident):
 assert p.viewport_size=={'width':width,'height':height} and p.evaluate('devicePixelRatio')==1
 assert p.url==W+'/#/saved?list='+ident+'&manage=1'
 expect(dialog).to_be_visible();expect(trigger).to_be_enabled();expect(trigger).to_have_attribute('aria-expanded','true');expect(trigger).to_be_focused()
 expect(cancel).to_be_enabled();expect(confirm).to_be_enabled();expect(cancel).not_to_be_focused();expect(confirm).not_to_be_focused()
 assert not cancel.evaluate('(e)=>e.matches(":focus-visible")') and not confirm.evaluate('(e)=>e.matches(":focus-visible")')
 # Exact synthetic visible labels; no contact, saved items or underlying frame in the capture.
 assert ' '.join(dialog.inner_text().split())=='XÓA DANH SÁCH Xóa danh sách “Góc đọc”? Sản phẩm không bị xóa khỏi Catalog. Hủy Xóa danh sách'
 assert dialog.get_by_role('button').all_text_contents()==['Hủy','Xóa danh sách']
 assert dialog.locator('input,textarea,select,img,svg,a').count()==0
 box=local_rect(dialog);assert [box['width'],box['height']]==source['source_png']['dimensions']
 controls={part:local_rect(control,dialog) for part,control in [('cancel',cancel),('confirm',confirm)]}
 assert {part:[r[k] for k in ('x','y','width','height')] for part,r in controls.items()}==source['source_controls'],controls
 def colors(loc):return loc.evaluate('(e)=>{const s=getComputedStyle(e);return {bg:s.backgroundColor,fg:s.color,border:s.borderColor,radius:s.borderRadius,outline:s.outlineStyle}}')
 panel_style=colors(dialog);control_styles={part:colors(control) for part,control in [('cancel',cancel),('confirm',confirm)]}
 assert panel_style['bg']=='rgb(241, 236, 228)' and panel_style['border']=='rgb(217, 208, 197)'
 assert all(st['bg']=='rgba(0, 0, 0, 0)' and st['border']=='rgb(217, 208, 197)' and st['fg']=='rgb(36, 33, 29)' and st['outline']=='none' for st in control_styles.values()),control_styles
 assert p.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
 p.evaluate('document.fonts.ready');out=pathlib.Path(f'named-delete-{width}-actual.png')
 dialog.screenshot(path=str(out),animations='disabled',omit_background=True);actual=png_evidence(out)
 assert actual['dimensions']==source['source_png']['dimensions']
 expect(trigger).to_be_focused();expect(dialog).to_be_visible();expect(cancel).not_to_be_focused();expect(confirm).not_to_be_focused()
 assert not cancel.evaluate('(e)=>e.matches(":focus-visible")') and not confirm.evaluate('(e)=>e.matches(":focus-visible")')
 assert colors(cancel)['outline']=='none' and colors(confirm)['outline']=='none'
 return {'node':source['node'],'source_evidence':source,'actual_png':actual,'route_template':'/saved?list=<synthetic-list>&manage=1','fixture':'synthetic signed-in owner, real named Góc đọc list with Mộc/dark membership; same list dialog both viewports','state':'open named-list delete confirmation, buttons neutral; actual focus on expanded opener outside dialog crop','viewport':[width,height],'dpr':1,'actual_panel':box,'actual_controls':controls,'panel_style':panel_style,'control_styles':control_styles,'scope':'native bounded confirmation dialog only; source title shorter, mobile warning wording differs, panel/button corner radius and subtle typography residual; no underlying page or pixel parity','revision':os.environ.get('GITHUB_SHA','local')}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox']);c=b.new_context(viewport={'width':1440,'height':900},device_scale_factor=1);p=c.new_page();p.set_default_timeout(15000);errors=[];deletes=[];mutations=[]
 sources={width:source_capture(b,width) for width in (1440,390)}
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('request',lambda r:mutations.append((r.method,urlsplit(r.url).path)) if r.method not in ('GET','HEAD','OPTIONS') and '/engagement/lists' in urlsplit(r.url).path else None)
 p.on('request',lambda r:deletes.append(r.url.split('/api/v1',1)[1]) if r.method=='DELETE' and '/engagement/lists/' in r.url else None)
 p.goto(W+'/#/account/sign-in');p.locator('input[type=email]').fill(os.environ['QA_CUSTOMER_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_CUSTOMER_PASSWORD']);p.get_by_role('button',name='Đăng nhập',exact=True).click();p.wait_for_url('**/#/account')
 api=c.request
 for pid,variant in [('moc','dark'),('noma','natural')]:req(api,'PUT','/engagement/lists/default/items/'+pid+'?variant_id='+variant,want=204)
 targets={}
 for name,pid,variant in [('Góc đọc','moc','dark'),('Góc làm việc','moc','dark'),('Giữ lại','noma','natural')]:
  ident=req(api,'POST','/engagement/lists',{'name':name},201)['id'];targets[name]=ident
  req(api,'PUT','/engagement/lists/'+ident+'/items/'+pid+'?variant_id='+variant,want=204)
 before={r['id']:refs(r) for r in lists(api)}
 assert before['default']=={('moc','dark'),('noma','natural')}
 p.goto(W+'/#/saved?list=default&manage=1');expect(p.get_by_role('button',name='Đóng quản lý',exact=True)).to_be_visible()
 expect(p.get_by_role('button',name='Xóa danh sách',exact=True)).to_have_count(0)
 p.locator('.hub-cards article').filter(has=p.get_by_role('heading',name='Ghế băng Mộc',exact=True)).get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click()
 expect(p.get_by_text('Đã thêm lựa chọn vào giỏ hàng.',exact=True)).to_be_visible()
 def cart_snapshot():
  p.set_viewport_size({'width':1440,'height':900})
  # Both snapshots must observe the same fully bound authoritative quote, not
  # the temporary 'Đang xác nhận…' text while the live cart is pricing.
  with p.expect_response(lambda r:urlsplit(r.url).path=='/api/v1/promotions/quote' and r.request.method=='POST') as pricing:
   p.goto(W+'/#/cart')
  response=pricing.value;assert response.ok,response.status
  assert response.request.post_data_json=={'items':[{'product_id':'moc','variant_id':'dark','quantity':1}],'coupon_code':None}
  quote=response.json();assert len(quote['lines'])==1
  line=quote['lines'][0]
  assert (line['product_id'],line['variant_id'],line['quantity'],line['base_unit_vnd'],line['effective_unit_vnd'],line['coupon_vnd'])==('moc','dark',1,3190000,3190000,0)
  assert (quote['regular_merchandise_vnd'],quote['automatic_discount_vnd'],quote['coupon_discount_vnd'],quote['total_vnd'])==(3190000,0,0,3190000)
  expect(p.get_by_role('button',name='Xóa Ghế băng Mộc',exact=True)).to_be_visible()
  # Require the expected rendered amount in every originally compared price
  # location rather than dropping, masking or normalizing dynamic content.
  amount='3.190.000 ₫'
  expect(p.locator('.cartline .line-total strong')).to_have_text(amount)
  expect(p.locator('.summary .summary-items strong')).to_have_text(amount)
  expect(p.locator('.summary .rows > div').filter(has=p.get_by_text('Tạm tính',exact=True)).locator('dd')).to_have_text(amount)
  expect(p.locator('.summary .rows .total dd')).to_have_text(amount)
  return p.locator('body').inner_text()
 cart_before=cart_snapshot()
 for width,height,name,source in [(1440,900,'Góc đọc','1004:10506'),(390,844,'Góc làm việc','1004:10526')]:
  ident=targets[name];p.set_viewport_size({'width':width,'height':height});p.goto(W+'/#/saved?list='+ident+'&manage=1')
  trigger=p.locator('.list-management').get_by_role('button',name='Xóa danh sách',exact=True);expect(trigger).to_be_visible();expect(trigger).to_be_enabled()
  before_dialog=exact_rows(api);before_mutation_count=len(mutations)
  trigger.focus();p.keyboard.press('Enter')
  dialog=p.get_by_role('dialog',name='Xóa danh sách “'+name+'”?',exact=True);expect(dialog).to_be_visible()
  expect(dialog.get_by_text('Sản phẩm không bị xóa khỏi Catalog.',exact=True)).to_be_visible()
  cancel=dialog.get_by_role('button',name='Hủy',exact=True);confirm=dialog.get_by_role('button',name='Xóa danh sách',exact=True)
  expect(cancel).to_be_focused();assert dialog.get_by_role('button').all_text_contents()==['Hủy','Xóa danh sách']
  r=local_rect(dialog);assert r['width']==(640 if width==1440 else 350) and r['height']==(240 if width==1440 else 218),r
  assert p.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth')
  p.screenshot(path=f'{width}-delete-dialog.png',full_page=True)
  before_delete_count=len(deletes)
  results.append({'phase':'confirmation geometry','width':width,'reference':source,'panel':r,'heading':local_rect(dialog.get_by_role('heading'),dialog),'eyebrow':local_rect(dialog.locator('.delete-eyebrow'),dialog),'description':local_rect(dialog.locator('#delete-list-description'),dialog),'cancel':local_rect(cancel,dialog),'confirm':local_rect(confirm,dialog),'initial_focus':'Hủy'})
  # Escape and explicit cancel are non-mutating and return focus to opener.
  p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
  assert len(deletes)==before_delete_count and {r['id']:refs(r) for r in lists(api)}==before
  assert exact_rows(api)==before_dialog and len(mutations)==before_mutation_count
  trigger.click();expect(cancel).to_be_focused()
  if name=='Góc đọc':
   # Capture both native sources from this same real target, before any confirmed deletion.
   authority=exact_rows(api);assert set(authority)==set(before) and all(refs(r)==before[i] for i,r in authority.items())
   assert authority[ident]['name']=='Góc đọc' and not authority[ident]['is_default'] and refs(authority[ident])=={('moc','dark')}
   mutation_count=len(mutations);captures=[]
   # Opening intentionally focuses the safe Cancel action. Genuine reverse keyboard
   # traversal in this inline non-modal dialog moves focus outside the neutral crop.
   expect(cancel).to_be_focused();expect(dialog).to_have_attribute('aria-modal','false')
   p.keyboard.press('Shift+Tab');expect(trigger).to_be_focused();expect(trigger).to_be_enabled();expect(trigger).to_have_attribute('aria-expanded','true');expect(dialog).to_be_visible()
   assert exact_rows(api)==authority and len(deletes)==before_delete_count and len(mutations)==mutation_count
   for capture_width,capture_height in ((1440,900),(390,844)):
    p.set_viewport_size({'width':capture_width,'height':capture_height})
    native=capture_delete(p,dialog,trigger,cancel,confirm,sources[capture_width],capture_width,capture_height,ident)
    assert exact_rows(api)==authority and len(deletes)==before_delete_count and len(mutations)==mutation_count
    captures.append(native)
   p.set_viewport_size({'width':width,'height':height});expect(dialog).to_be_visible();expect(trigger).to_be_focused()
   p.keyboard.press('Tab');expect(cancel).to_be_focused();assert cancel.evaluate('(e)=>e.matches(":focus-visible")')
   assert cancel.evaluate('(e)=>{const s=getComputedStyle(e);return [s.outlineStyle,s.outlineWidth,s.outlineColor]}')==['solid','2px','rgb(128, 95, 36)']
   assert exact_rows(api)==authority and len(deletes)==before_delete_count and len(mutations)==mutation_count
   for native in captures:
    native.update({'same_real_target_both_viewports':True,'initial_cancel_autofocus':True,'capture_focus_target':'expanded delete opener outside dialog crop','capture_buttons_focus_visible':False,'keyboard_shift_tab_outside':True,'keyboard_tab_cancel_restored_visible_outline':True,'entire_saved_authority_unchanged':True,'no_engagement_writes_during_capture':True})
    native_evidence.append(native)
  cancel.click();expect(dialog).to_have_count(0);expect(trigger).to_be_focused()
  assert len(deletes)==before_delete_count and {r['id']:refs(r) for r in lists(api)}==before
  assert exact_rows(api)==before_dialog and len(mutations)==before_mutation_count
  trigger.click();expect(cancel).to_be_focused();p.keyboard.press('Tab');expect(confirm).to_be_focused()
  before_confirm=exact_rows(api);assert before_confirm==before_dialog and len(mutations)==before_mutation_count
  with p.expect_response(lambda r:r.request.method=='DELETE' and urlsplit(r.url).path=='/api/v1/engagement/lists/'+ident) as deleted:
   p.keyboard.press('Enter')
  p.wait_for_url('**/#/saved');assert deleted.value.status==204
  assert deletes[before_delete_count:]==['/engagement/lists/'+ident]
  assert exact_rows(api)=={i:r for i,r in before_confirm.items() if i!=ident}
  assert mutations[before_mutation_count:]==[('DELETE','/api/v1/engagement/lists/'+ident)]
  if name=='Góc đọc':
   for native in native_evidence:native.update({'escape_and_cancel_zero_delete':True,'exact_confirmed_target_delete_204':True,'exact_nontarget_rows_unchanged':True})
  del before[ident]
  fresh={r['id']:refs(r) for r in lists(api)};assert fresh==before
  results.append({'phase':'safe cancel/confirm','width':width,'escape_zero_delete':True,'cancel_zero_delete':True,'focus_restored':True,'tab_confirm_exact_one_delete':True,'default_and_other_memberships_unchanged':True})
 assert cart_snapshot()==cart_before
 assert req(api,'GET','/products/moc')['name']=='Ghế băng Mộc'
 assert req(api,'GET','/products/noma')['name']=='Ghế băng Noma'
 assert not errors,errors
 results.append({'phase':'invariants','cart_visible_snapshot_unchanged':True,'catalog_products_available':True,'default_saved_count':2,'retained_named_selection_count':1,'total_delete_count':len(deletes)})
 assert len(native_evidence)==2 and {n['node'] for n in native_evidence}=={'1004:10506','1004:10526'}
 for native in native_evidence:native.update({'cart_visible_snapshot_unchanged':True,'catalog_products_available':True,'default_and_other_memberships_unchanged':True})
 c.close();b.close()
print(json.dumps(results,ensure_ascii=False,indent=2));pathlib.Path('named-delete-r26-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
pathlib.Path('named-delete-native-evidence.json').write_text(json.dumps(native_evidence,ensure_ascii=False,indent=2)+'\n')
