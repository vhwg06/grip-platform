# Independent supplemental MODEL007, MODEL005 and stable slug identity. Uses actual UI and known normal ProductModel commands documented in own QA observations.
try:
 p=staff;ref('Danh mục','QA R9 Retire','qa_r9_retire');save_ref();go('/admin/products/new');lab('Đường dẫn').fill('qa-r9-nameless');sel('Danh mục','QA R9 Retire');lab('Mô tả').fill('QA incomplete private fixture')
 create_net=[];p.on('request',lambda r:create_net.append({'url':r.url,'method':r.method,'data':r.post_data_json}) if '/api/v1/admin/products' in r.url and r.method=='POST' else None)
 btn('Tạo bản nháp');p.wait_for_timeout(500)
 data=get('/admin/products');draft=next((x for x in data if x['slug']=='qa-r9-nameless'),None)
 # If ordinary form blocks, direct authorized creation via normal endpoint and prior UI-observed payload; not a synthetic internal fixture.
 if draft is None:
  payload={'id':'qa-r9-nameless','slug':'qa-r9-nameless','name':'','description':'QA incomplete private fixture','category':'QA R9 Retire','status':'draft','price_vnd':0,'stock':0,'preserve_variants':False,'variants':[]}
  rr=p.request.post(api+'/admin/products',data=payload);record('MODEL007-create-api-support','PASS' if rr.status==201 else 'BLOCKED',{'http_status':rr.status,'body':rr.text()});draft=next((x for x in get('/admin/products') if x['slug']=='qa-r9-nameless'),None)
 if not draft:record('SC-GREEN-MODEL-007','BLOCKED','Supported UI and normal create endpoint reject nameless draft; exact Given not reached')
 else:
  ident=draft['id'];draftpath='/admin/products/'+ident;go('/admin/references');btn('Danh mục');lk('QA R9 Retire');lab('Đang dùng cho phép gán mới').uncheck();btn('Lưu thay đổi');go(draftpath);p.wait_for_timeout(500);snap('model007-readiness')
  orig=next(v for v in get('/admin/products') if v['id']==ident);r1=get(draftpath+'/readiness');r2=get(draftpath+'/readiness');postread=next(v for v in get('/admin/products') if v['id']==ident)
  allowed={'MISSING_NAME','INVALID_CATEGORY','MISSING_PRIMARY_MEDIA','NO_SALE_READY_VARIANT'};blockers=r2['blockers'];structured=all({'code','scope','target_id','section','field','message'}<=set(x) for x in blockers)
  payload={k:orig[k] for k in ['id','slug','name','category','description','price_vnd','stock','revision','variants']};payload.update(status='published',preserve_variants=False)
  rr=p.request.put(api+draftpath,data=payload);after=next(v for v in get('/admin/products') if v['id']==ident)
  gp=b.new_page(viewport={'width':390,'height':844});glist=gp.request.get(api+'/catalog/products?limit=100').json();gdetail=gp.request.get(api+'/catalog/products/qa-r9-nameless');p=gp;go('/catalog');p.wait_for_timeout(500);public_ui=body();snap('model007-public-list');p=staff
  actual_given=(not orig['name'].strip() and not orig.get('image') and not orig['variants'] and orig['status']=='draft')
  valid=actual_given and not r2['ready'] and allowed<={x['code'] for x in blockers} and structured and 'PRODUCT_NOT_PUBLISHABLE' in rr.text() and rr.status>=400 and after['status']=='draft' and orig['revision']==postread['revision']==after['revision'] and not any('percentage' in k or 'readiness' in k for k in after) and gdetail.status==404 and ident not in [x['id'] for x in glist['items']] and 'QA incomplete private fixture' not in public_ui
  record('SC-GREEN-MODEL-007','PASS' if valid else ('FAIL' if actual_given else 'PARTIAL'),{'actual_draft':orig,'create_request':create_net,'readiness':r2,'readiness_repeat_same':r1==r2,'issue_structure':structured,'publish_http':rr.status,'publish_response':rr.text(),'revision_before_after':[orig['revision'],postread['revision'],after['revision']],'after':after,'public_status':gdetail.status,'public_items':[x['id'] for x in glist['items']],'public_ui_hidden':'QA incomplete private fixture' not in public_ui,'percentage_scope':'black-box repeat readiness and aggregate DTO/version unchanged; no direct persistence inspection'})
except Exception as e:record('MODEL007-harness','BLOCKED',str(e)[:2000]);snap('model007-blocker')
# fresh Draft and two independently created distinct gallery images then move row, switch primary
try:
 p=staff;new('qa-r9-media','QA R9 Media');mpath=p.url.split('#')[-1];mid=mpath.split('/')[-1]
 btn('Thêm ảnh');btn('Thêm ảnh');lab('Đường dẫn ảnh 1').fill(im1);lab('Chú thích').first.fill('QA first');lab('Đường dẫn ảnh 2').fill(im2);lab('Chú thích').last.fill('QA second');btn('Lưu thư viện ảnh');p.reload();pause();g1=get(mpath+'/gallery')
 print('gallery initial',g1,flush=True);snap('model005-gallery-initial')
 # use actual enabled arrow and primary control in second row
 p.get_by_role('button',name='↑',exact=True).last.click();pause();btn('Lưu thư viện ảnh');p.reload();pause();g2=get(mpath+'/gallery');print('gallery reorder',g2,flush=True);snap('model005-gallery-reorder')
 # after reorder first row (formerly second) non-primary should be set now
 p.get_by_role('button',name='Đặt ảnh chính',exact=True).first.click();pause();btn('Lưu thư viện ảnh');p.reload();pause();g3=get(mpath+'/gallery');print('gallery primary change',g3,flush=True);snap('model005-gallery-primary')
 def rows(g):return g if isinstance(g,list) else g.get('media',g.get('gallery',g.get('items',[])))
 a,b1,c=rows(g1),rows(g2),rows(g3)
 # strict ordering based on observed public IDs; verify single primary and change, and new separate identical path owns distinct image IDs.
 new('qa-r9-media-other','QA R9 Media Other');other=p.url.split('#')[-1];btn('Thêm ảnh');lab('Đường dẫn ảnh 1').fill(im1);lab('Chú thích').fill('QA other image');btn('Lưu thư viện ảnh');p.reload();pause();d=rows(get(other+'/gallery'))
 record('SC-GREEN-MODEL-005','PASS' if len(a)==len(b1)==len(c)==2 and [x['alt'] for x in a]==['QA first','QA second'] and [x['id'] for x in b1]==list(reversed([x['id'] for x in a])) and [x['id'] for x in c]==[x['id'] for x in b1] and sum(x['primary_image'] for x in a)==1 and sum(x['primary_image'] for x in c)==1 and next(x['id'] for x in c if x['primary_image'])!=next(x['id'] for x in a if x['primary_image']) and len(d)==1 and not set(x['id'] for x in a)&set(x['id'] for x in d) else 'FAIL',{'initial':g1,'reordered':g2,'new_primary':g3,'other_model_media':d})
except Exception as e:record('MODEL005-harness','BLOCKED',str(e)[:1600]);snap('model005-blocker')
