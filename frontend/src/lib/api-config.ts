/** Shared base already includes the API version. Never put secrets in VITE_* variables. */
export const isLive = import.meta.env.VITE_API_MODE === 'live';
export const apiBase = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '');
