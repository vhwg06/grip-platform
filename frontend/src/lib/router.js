/** @typedef {'storefront'|'commerce'|'accountbiz'|'admin'|'content'|'notFound'} Feature */
/** The hash router needs no deployment-specific fallback and preserves each feature's query. */
export function resolveRoute(hash = '') {
  let path = hash.replace(/^#/, '') || '/';
  if (!path.startsWith('/')) path = '/' + path;
  const [pathname, ...query] = path.split('?');
  const segments = pathname.split('/').filter(Boolean);
  const alias = { order: 'orders', returns: 'aftersales', support: 'aftersales' };
  if (Object.hasOwn(alias, segments[0])) segments[0] = alias[segments[0]];
  const canon = '/' + segments.join('/') + (query.length ? '?' + query.join('?') : '');
  const first = segments[0] || '';
  /** @type {Feature} */ let feature = 'notFound';
  if (['', 'catalog', 'collections', 'products', 'search'].includes(first)) feature = 'storefront';
  else if (['cart', 'checkout', 'orders', 'aftersales'].includes(first)) feature = 'commerce';
  else if (['account', 'saved', 'business', 'login', 'register', 'engagement', 'notifications'].includes(first)) feature = 'accountbiz';
  else if (first === 'admin' && segments[1] === 'content') feature = 'content';
  else if (first === 'admin') feature = 'admin';
  else if (['content','ideas','guides','about'].includes(first)) feature = 'content';
  return { feature, path: canon, admin: first === 'admin' };
}

/** Immediate meaningful title during lazy loading; the active page heading supplies the final title. */
export function routeTitle(path) {
  const {feature, path: canon} = resolveRoute(path);
  const [first='',second='',third=''] = canon.split('?')[0].split('/').filter(Boolean);
  if (feature === 'storefront') {
    if(first==='products'||first==='catalog'&&second==='product') return 'Chi tiết sản phẩm';
    return ({search:'Tìm kiếm sản phẩm',collections:'Bộ sưu tập'})[first] || 'Khám phá sản phẩm';
  }
  if (feature === 'commerce') {
    if(first==='cart') return 'Giỏ hàng';
    if(first==='checkout') return ({delivery:'Giao nhận',payment:'Thanh toán',review:'Kiểm tra đơn hàng',success:'Đặt hàng thành công'})[second] || 'Thanh toán đơn hàng';
    if(first==='orders') return second?'Chi tiết đơn hàng':'Đơn hàng';
    return second?'Yêu cầu hậu mãi':'Hỗ trợ sau mua';
  }
  if (feature === 'accountbiz') {
    if(first==='login'||second==='sign-in') return 'Đăng nhập';
    if(first==='register'||second==='register') return 'Đăng ký';
    if(first==='saved'||second==='saved') return 'Sản phẩm đã lưu';
    if(first==='engagement') return second==='reviews'?'Đánh giá':'Sản phẩm đã lưu';
    if(first==='notifications') return 'Thông báo';
    if(first==='business') return second?'Hồ sơ giải pháp doanh nghiệp':'Business Solutions';
    return ({addresses:'Địa chỉ giao hàng',security:'Bảo mật tài khoản',profile:'Hồ sơ cá nhân',orders:'Đơn hàng',membership:'Thành viên'})[second] || 'Tài khoản';
  }
  if (feature === 'admin' || first === 'admin') {
    return 'Quản trị · '+(({products:'Sản phẩm',references:'Danh mục & thuộc tính',promotions:'Khuyến mãi',orders:'Đơn hàng',checkout:'Checkout',aftersales:'Hậu mãi',business:'Business Solutions',customers:'Khách hàng',membership:'Doanh nghiệp',reviews:'Đánh giá',content:'Nội dung',access:'Quyền truy cập'})[second]||'Trang quản trị')+(third?' · Chi tiết':'');
  }
  if (feature === 'content') return first==='guides'?'Cẩm nang':second?'Chi tiết nội dung':'Ý tưởng và cẩm nang';
  return 'Không tìm thấy trang';
}
