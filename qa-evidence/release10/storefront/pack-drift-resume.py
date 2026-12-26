try:
 stages=[('label','QA Hộp 4','4'),('quantity','QA Hộp 4','6'),('combined','QA Bộ 8 mới','8')]
 for stage,label,amount in stages:
  save_master(label,int(amount))
  for slug,title,sku,kind in products:
   d,v,r,code=variant_current(g,slug,label,int(amount),initial[kind]['variants'][0]['id']);dump(f'{stage}-{kind}-projection',{'detail':d,'resolve':r,'http':code});print('STAGE',stage,kind,'variant',v,'resolved',r.get('variant'),flush=True)
   # derive pack details from actual initial and current response (validate known fields below separately if schema differs)
   rv=r.get('variant') or {};basev=initial[kind]['variants'][0]
   verdict(f'{stage}-{kind}-identity-label',v.get('id')==basev['id'] and v.get('sku')==sku and v.get('price_vnd')==120000 and v.get('pack')==label and code==200 and rv.get('id')==basev['id'] and rv.get('pack')==label and all((x.get('pack_details') or {}).get('reference_id')==basev['pack_details']['reference_id'] and (x.get('pack_details') or {}).get('name')==label and (x.get('pack_details') or {}).get('quantity')==int(amount) and (x.get('pack_details') or {}).get('selling_unit')=='bộ' and (x.get('pack_details') or {}).get('base_unit')=='chiếc' for x in [v,rv]),{'detail_variant':v,'resolved_variant':rv,'dimensions':d.get('typed_dimensions'),'fixed':d.get('fixed_values')})
   # Real fresh anonymous PDP and Cart checkout current; both widths final and stage label on mobile, quantity on desktop.
   for w in ([390,1440] if stage=='combined' else [390] if stage=='label' else [1440]):
    c,q=public_page(w,slug);p=q;q.get_by_role('button',name='Tăng số lượng').click();q.wait_for_timeout(400);t=body();k=f'{stage}-{kind}-{w}';snap(k+'-pdp');verdict(k+'-PDP',sku in t and ('2 bộ × '+label) in t and q.get_by_role('spinbutton').input_value()=='2' and f'({amount} chiếc/bộ)' in t,t)
    net=[];q.on('request',lambda x:net.append({'path':x.url.split('/api/v1/')[-1],'method':x.method,'body':x.post_data_json}) if '/api/v1/' in x.url and x.method=='POST' and ('quote' in x.url or 'eligibility' in x.url) else None)
    btn('Thêm vào giỏ');q.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=12000);go('/cart');q.get_by_text('2 bộ × '+label,exact=True).last.wait_for(timeout=12000);q.wait_for_timeout(350);t=body();snap(k+'-cart');line=t.split('\nSản phẩm\n',1)[-1];verdict(k+'-cart',line.count('2 bộ × '+label)==1 and f'1 bộ gồm {amount} chiếc' in line and '240.000' in t and '2 bộ' in t,{'body':t,'requests':net[-8:]})
    btn('Tiếp tục đặt hàng');q.get_by_role('heading',name='Thông tin người mua & giao hàng').wait_for(timeout=10000);t=body();snap(k+'-checkout');verdict(k+'-checkout','2 bộ × '+label in t and '240.000' in t,t);c.close()
 # stale pages originally opened before all master mutations; Add should explicitly revalidate or recover without SKU/qty loss, no dup cart.
 for slug,title,sku,kind in products:
  for w in (390,1440):
   c,q=stale[(kind,w)];p=q;k=f'stale-{kind}-{w}';t=body();snap(k+'-before');q.get_by_role('button',name='Thêm vào giỏ',exact=True).click();q.wait_for_timeout(1000);after=body();snap(k+'-after');print('stale outcome',k,after[-1000:],flush=True)
   # If click yields notice success and line current then good. If explicit refresh required, use actual refresh button or reload and preserve selected SKU/qty as observed.
   if 'Đã thêm vào giỏ hàng' not in after:
    record(k+'-initial-result','OBSERVED',{'before':t,'after':after,'qty':q.get_by_role('spinbutton').input_value()})
    retry=q.get_by_role('button',name=re.compile('Kiểm tra lại|Thử lại|Cập nhật lựa chọn'))
    if retry.count() and retry.first.is_visible():retry.first.click();q.wait_for_timeout(700)
    else:q.reload();q.get_by_role('radio',name='Red').wait_for(timeout=12000)
    if q.get_by_role('spinbutton').input_value()!='2':record(k+'-qty-recovery','FAIL',{'qty_after_recovery':q.get_by_role('spinbutton').input_value(),'ui':body()});q.get_by_role('button',name='Tăng số lượng').click()
    if q.get_by_role('button',name='Thêm vào giỏ',exact=True).is_enabled():btn('Thêm vào giỏ');q.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=10000)
   go('/cart');q.wait_for_timeout(750);t=body();snap(k+'-cart');verdict(k+'-settled','2 bộ × QA Bộ 8 mới' in t and '240.000' in t and '2 bộ trong giỏ hàng' in t,{'before':after,'cart':t});c.close()
except Exception as ex:record('PACK-DRIFT-harness','BLOCKED',str(ex)[:1800]);snap('pack-drift-harness')
