import { writable, get } from 'svelte/store';
import { LIVE, api, ApiError } from './api'; import { viewer, localReturnPath } from './session';
import { loadValue,saveValue } from './storage';
const key='grip:v1:saved-products',intentKey='grip:v1:pending-save';
const validIds=(value:unknown):value is string[]=>Array.isArray(value)&&value.length<=1000&&value.every(id=>typeof id==='string'&&id.length<150);
function demoActive(){try{return sessionStorage.getItem('grip:v1:demo-session')==='active'}catch{return false}}
const readDemo=()=>loadValue(key,['moc','noma'],validIds);
export const savedIds=writable<string[]>(!LIVE&&demoActive()?readDemo():[]);
export async function refreshSaved(){
 if(!LIVE){savedIds.set(demoActive()||get(viewer)?readDemo():[]);return;}
 const ids=await api<string[]>('/saved');if(!validIds(ids))throw new Error('Dữ liệu sản phẩm không hợp lệ.');savedIds.set(ids);
}
function requireSignIn(id:string):never {
 const back=localReturnPath(location.hash.slice(1));
 try{sessionStorage.setItem(intentKey,JSON.stringify({id,back,at:Date.now()}));}catch{/* cannot retain intent in private storage */}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
 throw new ApiError(401,'Đăng nhập để lưu sản phẩm và quay lại đúng vị trí.');
}
const changing=new Set<string>();
export async function toggleSaved(id:string) {
 if(!id||id.length>=150||changing.has(id))return;
 if(!LIVE&&!get(viewer)&&!demoActive())requireSignIn(id);
 changing.add(id);
 try{
  if(LIVE)await refreshSaved();
  const removing=get(savedIds).includes(id);
  if(LIVE)await api<void>('/saved/'+encodeURIComponent(id),removing?'DELETE':'PUT');
  savedIds.update(ids=>removing?ids.filter(i=>i!==id):[...new Set([...ids,id])].slice(-1000));
  if(!LIVE)saveValue(key,get(savedIds));
 }catch(e){if(e instanceof ApiError&&e.status===401)requireSignIn(id);throw e}finally{changing.delete(id)}
}
/** Complete only the exact product explicitly requested immediately before a contextual sign-in. */
export async function resumeSave(back:string){
 await refreshSaved();
 let raw:string|null=null;try{raw=sessionStorage.getItem(intentKey);sessionStorage.removeItem(intentKey)}catch{return}
 if(!raw)return;
 try{
  const intent=JSON.parse(raw) as {id?:unknown;back?:unknown;at?:unknown};
  if(typeof intent.id!=='string'||intent.id.length>150||typeof intent.at!=='number'||Date.now()-intent.at>900_000||intent.back!==back)return;
  if(!get(savedIds).includes(intent.id))await toggleSaved(intent.id);
 }catch(e){if(e instanceof SyntaxError)return;throw e}
}
