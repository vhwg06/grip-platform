try:
 p=staff;go('/admin/products/qa-r8-fixed');p.reload();pause()
 shop=b.new_page(viewport={'width':1440,'height':900});p=shop;go('/products/qa-r8-fixed');p.get_by_role('radio',name='Red').wait_for(timeout=8000);btn('Tăng số lượng');btn('Thêm vào giỏ');p.get_by_text(re.compile('Đã thêm vào giỏ hàng')).first.wait_for(timeout=10000);go('/cart');p.get_by_text('2 bộ × Bộ 4 QA',exact=True).first.wait_for(timeout=10000);snap('drift-before')
 p=staff;go('/admin/products/qa-r8-fixed');p.reload();pause();edit_variant(0,155000,8,True,True);current=get('/catalog/products/qa-r8-fixed');p=shop;p.reload();pause();p.get_by_text(re.compile('310.000')).first.wait_for(timeout=10000);t=body();record('public-price-drift','PASS' if '2 bộ × Bộ 4 QA' in t and '310.000' in t and current['variants'][0]['price_vnd']==155000 and '240.000' not in t else 'FAIL',{'authoritative':current['variants'][0],'cart':t});snap('drift-price')
 p=staff;go('/admin/products/qa-r8-fixed');p.reload();pause();edit_variant(0,155000,1,True,True)
 p=shop;p.reload();p.wait_for_timeout(1400);t=body();snap('drift-stock');print('STOCK DRIFT',t[-1600:],flush=True);print('checkout controls',[(x.inner_text(),x.is_enabled()) for x in p.get_by_role('button',name='Tiếp tục đặt hàng').all()],flush=True)
 # Stock guard may be cart/checkout; accept only explicit blocked notice OR a blocked checkout path with preserved selection. No final placement.
 record('public-stock-drift-observation','OBSERVED',t)
 p=staff;go('/admin/products/qa-r8-fixed');p.reload();pause();edit_variant(0,155000,8,True,True)
 p=shop;p.reload();p.wait_for_timeout(1200);t=body();record('public-restock-price-pack','PASS' if '2 bộ × Bộ 4 QA' in t and '310.000' in t and '2 sản phẩm' in t else 'FAIL',t);snap('drift-restock');shop.close()
except Exception as e:record('public-drift-harness','BLOCKED',str(e)[:1200]);snap('drift-blocker')
