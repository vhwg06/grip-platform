// Only ordinary in-app hash routes may be resumed after authentication.
export function localReturnPath(raw: string | null): string {
  return raw && /^\/(?:account|business|saved|catalog|search|collections|content|products?|orders|checkout|cart|engagement)(?:[/?#]|$)/.test(raw) && !/[\\\u0000-\u001f]/.test(raw)
    ? raw.split('#')[0] : '/account';
}

/** The hash router renders the no-hash landing and root hash as Catalog Browse.
 * Only contextual Save uses this alias: ordinary login without a return target
 * must still land on Account. Keep non-root route/query strings unchanged.
 * Call localReturnPath for the existing destination allowlist and guard. */
export function canonicalCatalogEntryPath(raw: string): string {
  if(raw===''||raw==='/')return '/catalog';
  if(raw.startsWith('/?'))return '/catalog'+raw.slice(1);
  return raw;
}
