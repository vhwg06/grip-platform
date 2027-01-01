import { isLive, apiBase } from '../../lib/api-config';
export const LIVE = isLive;

export class ApiError extends Error {
  constructor(public status: number, message: string, public body?:unknown) { super(message); }
}

export async function api<T>(path: string, method = 'GET', payload?: unknown, captureConflict=false, signal?:AbortSignal): Promise<T> {
  const response = await fetch(apiBase + path, {
    method, credentials: 'include', ...(signal?{signal}:{}),
    headers: payload === undefined ? { Accept: 'application/json' } : { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  if (!response.ok) {
    const msg = response.status === 401 ? 'Vui lòng đăng nhập để tiếp tục.'
      : response.status === 403 ? 'Bạn không có quyền thực hiện thao tác này.'
      : response.status === 409 ? 'Dữ liệu đã thay đổi hoặc email đã được sử dụng.'
      : response.status === 400 || response.status === 422 ? 'Vui lòng kiểm tra các trường vừa nhập.'
      : 'Chưa thể hoàn tất thao tác. Vui lòng thử lại.';
    const body=captureConflict&&response.status===409?await response.json().catch(()=>undefined):undefined;
    throw new ApiError(response.status, msg,body);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Không kết nối được máy chủ. Vui lòng thử lại.';
}
