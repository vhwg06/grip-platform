import {apiBase} from '../../lib/api-config';import {ApiError} from './adminApi';
export async function staff<T>(path:string,method='GET',payload?:unknown):Promise<T>{
 const r=await fetch(apiBase+'/admin/'+path,{credentials:'include',method,headers:{Accept:'application/json',...(payload===undefined?{}:{'Content-Type':'application/json'})},...(payload===undefined?{}:{body:JSON.stringify(payload)})});
 if(!r.ok)throw new ApiError(r.status,await r.json().then(j=>typeof j.error==='string'?j.error:'').catch(()=>'')||('Không thể hoàn tất thao tác ('+r.status+').'));
 if(r.status===204)return undefined as T;const t=await r.text();return t?JSON.parse(t) as T:undefined as T;
}
