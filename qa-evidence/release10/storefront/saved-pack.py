try:
 saved_guests=[]
 for (slug,title,sku,kind),w,key in zip(products,[390,1440],['CUSTOMER','OTHER']):
  p=b.new_page(viewport={'width':w,'height':844 if w==390 else 900});p.set_default_timeout(10000);go('/products/'+slug);p.get_by_role('radio',name='Red').wait_for(timeout=10000);btn('Tăng số lượng');btn('Lưu sản phẩm');p.get_by_role('textbox',name=re.compile('Email',re.I)).fill(os.environ['QA_'+key+'_EMAIL']);p.locator('input[type=password]').fill(os.environ['QA_'+key+'_PASSWORD']);btn('Đăng nhập');p.get_by_role('radio',name='Red').wait_for(timeout=20000);p.wait_for_timeout(700);t=body();result('pack-G06-'+kind,sku in t and p.get_by_role('spinbutton').input_value()=='2' and 'QA Bộ 10 xác nhận' in t,t);snap('pack-G06-'+kind);go('/account/saved');p.get_by_text(title,exact=True).wait_for(timeout=12000);record('pack-saved-initial-'+kind,'OBSERVED',body());snap('pack-saved-initial-'+kind);saved_guests.append((p,slug,title,sku,kind))
 # change normal master; verify saved UI current projection and direct cart logic
 save_master('QA Bộ 12 sau lưu',12)
 for pg,slug,title,sku,kind in saved_guests:
  p=pg;p.reload();p.get_by_text(title,exact=True).wait_for(timeout=10000);t=body();snap('pack-saved-current-'+kind);result('pack-saved-current-'+kind,'QA Bộ 12 sau lưu' in t and 'QA Bộ 10 xác nhận' not in t,t)
  p.get_by_role('button',name='Thêm vào giỏ hàng',exact=True).click();p.wait_for_timeout(1300);go('/cart');p.get_by_text('1 bộ × QA Bộ 12 sau lưu',exact=True).last.wait_for(timeout=10000);t=body();snap('pack-saved-cart-'+kind);result('pack-saved-direct-current-'+kind,'1 bộ × QA Bộ 12 sau lưu' in t and '1 bộ gồm 12 chiếc' in t and '120.000' in t and '1 bộ trong giỏ hàng' in t,t)
  go('/account/saved');p.get_by_text(title,exact=True).wait_for(timeout=10000);result('pack-saved-retained-'+kind,'QA Bộ 12 sau lưu' in body() and 'Đã lưu · 1' in body(),body())
  pg.close()
except Exception as e:record('pack-saved-harness','BLOCKED',str(e)[:1500]);snap('pack-saved-blocker')
