// Native default sign-in frames only; all contextual/implicit auth entry
// surfaces keep their existing navigation. This affects presentation, never authorization.
const chrome = Object.freeze({
  desktop: Object.freeze({
    accountHref: '#/account', accountLabel: 'Tài khoản',
    backHref: '#/catalog', backLabel: '← Quay lại',
  }),
  mobile: Object.freeze({backHref: '#/catalog', backLabel: 'Quay lại'}),
});

/** Accept the router's canonical path, not arbitrary raw URLs or returnTo values. */
export function defaultSignInChrome(path:string) {
  // Keep the existing truthful Catalog exit: the signed-out Account route
  // renders an Auth gate too, so relabeling that exit "Tài khoản" would mislead.
  return path === '/account/sign-in' ? chrome : null;
}
