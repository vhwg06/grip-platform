// Only ordinary in-app hash routes may be resumed after authentication.
export function localReturnPath(raw: string | null): string {
  return raw && /^\/(?:account|business|saved|catalog|search|collections|content|products?|orders|checkout|cart|engagement)(?:[/?#]|$)/.test(raw) && !/[\\\u0000-\u001f]/.test(raw)
    ? raw.split('#')[0] : '/account';
}
