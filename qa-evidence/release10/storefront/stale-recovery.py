try:
 p=staff
 old={}
 for slug,title,sku,kind in products:
  for w in [390,1440]:
   ctx,pg=public_page(w,slug);pg.get_by_role('button',name='Tăng số lượng').click();pg.wait_for_timeout(220);old[(kind,w)]=(ctx,pg);p=pg;snap('current8-'+kind+'-'+str(w)+'-before')
 save_master('QA Bộ 10 xác nhận',10)
 for slug,title,sku,kind in products:
  for w in [390,1440]:
   ctx,pg=old[(kind,w)];p=pg;k=f'explicit-recovery-{kind}-{w}';pg.get_by_role('button',name='Thêm vào giỏ',exact=True).click();pg.get_by_role('button',name='Tải lại thông tin sản phẩm',exact=True).wait_for(timeout=12000);t=body();snap(k+'-error');verdict(k+'-blocked','Lựa chọn, quy cách hoặc giá đã thay đổi' in t and '2 bộ × QA Bộ 8 mới' in t and sku in t and pg.get_by_role('spinbutton').input_value()=='2' and 'Đã thêm vào giỏ hàng' not in t,t)
   btn('Tải lại thông tin sản phẩm');pg.wait_for_function("document.body.innerText.includes('QA Bộ 10 xác nhận')",timeout=12000);t=body();snap(k+'-current');v=pg.get_by_role('spinbutton').input_value();verdict(k+'-current-uncommitted',v=='2' and sku in t and '10 chiếc/bộ' in t and 'QA Bộ 8 mới' not in t and 'Đã thêm vào giỏ hàng' not in t,t)
   btn('Thêm vào giỏ');pg.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=12000);go('/cart');pg.get_by_text('2 bộ × QA Bộ 10 xác nhận',exact=True).last.wait_for(timeout=10000);t=body();snap(k+'-cart');line=t.split('\nSản phẩm\n',1)[-1];verdict(k+'-cart-exact-once',line.count('2 bộ × QA Bộ 10 xác nhận')==1 and '1 bộ gồm 10 chiếc' in line and '240.000' in t and '2 bộ trong giỏ hàng' in t,t);ctx.close()
except Exception as e:record('explicit-recovery-harness','BLOCKED',str(e)[:1500]);snap('explicit-recovery-blocker')
