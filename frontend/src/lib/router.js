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
