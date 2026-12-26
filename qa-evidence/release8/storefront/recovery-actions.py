for w in [390,1440]:
 for action in ['Thử lại','Bỏ yêu cầu']:
  key=str(w)+'-'+action
  try:
   p=b.new_page(viewport={'width':w,'height':844 if w==390 else 900});p.set_default_timeout(8000);go('/products/moc');p.get_by_role('radio',name='Gỗ tối').check();btn('Tăng số lượng');failures=[]
   def drop(route):
    if not failures:failures.append(True);route.abort('failed')
    else:route.continue_()
   p.route('**/catalog/products/moc/resolve',drop);p.get_by_role('button',name='Thêm vào giỏ',exact=True).click();p.get_by_role('link',name=re.compile('GRIP, trang chủ')).click();p.wait_for_timeout(1600);regions=p.locator('[role=alert]').all_inner_texts();result(key+'-detached-alert',bool(failures) and any('Không thể kết nối' in x and 'Gỗ tối' in x and 'Số lượng 2' in x for x in regions) and 'Đã thêm vào giỏ hàng' not in body(),regions);snap(key+'-error')
   p.get_by_role('link',name=re.compile('Giỏ hàng')).first.click();p.get_by_text('Chưa có sản phẩm đã xác nhận',exact=True).wait_for(timeout=10000);t=body();result(key+'-pending-excluded','chưa được tính vào giỏ hàng và tổng tiền' in t and 'Gỗ tối · Số lượng: 2' in t and 'Chưa có sản phẩm đã xác nhận' in t,t[-800:]);p.unroute('**/catalog/products/moc/resolve',drop);btn(action);p.wait_for_timeout(1400);t=body();okay=('Gỗ tối' in t and '6.380.000' in t and '2 sản phẩm' in t) if action=='Thử lại' else ('Giỏ hàng đang trống' in t and 'Ghế băng Mộc' not in t);result(key+'-settled',okay,t[-800:]);snap(key+'-settled');p.close()
  except Exception as e:record(key+'-harness','BLOCKED',str(e)[:1000]);snap(key+'-blocker')
