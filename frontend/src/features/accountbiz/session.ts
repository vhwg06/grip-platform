import { writable, get } from 'svelte/store';
import { LIVE, api, ApiError } from './api';
export interface Person { id: string; email: string; display_name: string; }
export const viewer = writable<Person | null>(null);
export const demoPerson: Person = { id:'demo-account', email:'hien@example.test', display_name:'Minh Anh' };

// Never use this UI state for authorization. In live mode the server enforces the cookie session.
export async function refreshViewerIfCurrent(stillCurrent:()=>boolean,acceptViewer:(person:Person|null)=>boolean=()=>true):Promise<Person|null|undefined>{
  if(!stillCurrent())return;
  if (!LIVE) {
    let active = false;
    try { active = sessionStorage.getItem('grip:v1:demo-session') === 'active'; } catch { /* ephemeral session */ }
    if (active) { if(!acceptViewer(demoPerson))return; viewer.set(demoPerson); }
    return get(viewer);
  }
  try {
    const person = await api<Person>('/me'); if(!stillCurrent()||!acceptViewer(person))return; viewer.set(person); return person;
  } catch (error) {
    if(!stillCurrent())return;
    if (error instanceof ApiError && error.status === 401) { if(!acceptViewer(null))return; viewer.set(null); return null; }
    throw error;
  }
}

export async function refreshViewer():Promise<Person|null>{return await refreshViewerIfCurrent(()=>true)??null}

export async function signIn(email: string, password: string): Promise<Person> {
  if (!LIVE) throw new Error('Chỉ sử dụng nút tài khoản demo ở chế độ mẫu.');
  const user = await api<Person>('/auth/login','POST',
    { email: email.trim(), password });
  viewer.set(user); return user;
}
export function startDemo() {
  if (LIVE) throw new Error('Không thể đăng nhập mẫu ở chế độ live.');
  try { sessionStorage.setItem('grip:v1:demo-session','active'); } catch { /* ephemeral session */ }
  viewer.set(demoPerson);
}
export async function signOut() {
  if (LIVE) await api<void>('/auth/session','DELETE');
  else { try { sessionStorage.removeItem('grip:v1:demo-session'); } catch { /* ephemeral session */ } }
  viewer.set(null);
}
export {localReturnPath} from './return-path';
