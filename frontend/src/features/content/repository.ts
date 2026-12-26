import {apiBase,isLive} from '../../lib/api-config';
import {applySchedules,assertUniqueSlug,documentOf,mutate,projectDoc,publicItems,saveDraft,schedule,validDocument,
 type Doc,type RecordItem,type PublicItem,type Mutation} from './domain';
import {seeds} from './seeds';
import {products} from '../storefront/catalog';
export type StaffItem=Omit<RecordItem,'live'|'queued'>;
const key='grip.content.v1';
const productIds=()=>products.map(p=>p.id);
const now=()=>new Date().toISOString();
class LocalContent {
 private memory:RecordItem[]|null=null;
 read(){let a:RecordItem[]|null=null;try{const raw=localStorage.getItem(key);if(raw){const parsed=JSON.parse(raw);if(Array.isArray(parsed)&&parsed.every(i=>i&&typeof i.id==='string'&&Array.isArray(i.blocks)&&Array.isArray(i.tags)&&!validDocument(i,false).length))a=parsed;}}catch{/* unsupported/corrupted browser storage */}
  const orig=a??this.memory??seeds();const checked=applySchedules(orig,now(),productIds());if(checked.some((r,i)=>r!==orig[i]))this.write(checked);return checked;}
 write(rs:RecordItem[]){this.memory=rs;try{localStorage.setItem(key,JSON.stringify(rs));}catch{/* memory-only when quota or private browsing disallows storage */}}
 edit(id:string,revision:number,operation:(row:RecordItem,all:RecordItem[])=>RecordItem){const rs=this.read(),i=rs.findIndex(r=>r.id===id);if(i<0)throw Error('Không tìm thấy nội dung.');if(rs[i].revision!==revision)throw Error('Nội dung đã thay đổi. Tải lại trước khi lưu.');rs[i]=operation(rs[i],rs);this.write(rs);return rs[i];}
}
const local=new LocalContent();
export class ContentError extends Error{constructor(public status:number,msg:string){super(msg);}}
async function fetchJson<T>(path:string, method='GET',value?:unknown,signal?:AbortSignal):Promise<T>{
 const res=await fetch(apiBase+path,{method,credentials:'include',signal,headers:{Accept:'application/json',...(value!==undefined?{'Content-Type':'application/json'}:{})},body:value===undefined?undefined:JSON.stringify(value)});
 if(!res.ok){let message='Không thể tải hoặc lưu nội dung.';try{const b=await res.json();if(typeof b.error==='string')message=b.error;}catch{}throw new ContentError(res.status,message);}
 return res.json() as Promise<T>;
}
export const contentApi={
 public:async(signal?:AbortSignal):Promise<PublicItem[]> => isLive?fetchJson('/content','GET',undefined,signal):publicItems(local.read()),
 inventory:async(signal?:AbortSignal):Promise<StaffItem[]> => isLive?fetchJson('/admin/content','GET',undefined,signal):local.read(),
 async create(d:Doc):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content','POST',d);
   const rs=local.read(),err=validDocument(d,false);if(err.length)throw Error(err.join(' '));assertUniqueSlug(rs,d);
   const id=crypto.randomUUID(),r=projectDoc(d,id,now());local.write([r,...rs]);return r;},
 async save(id:string,rev:number,d:Doc):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id),'PUT',{...documentOf(d),revision:rev});
   return local.edit(id,rev,(r,rs)=>{assertUniqueSlug(rs,d,id);return saveDraft(r,d,now());});},
 async action(id:string,revision:number,action:Mutation):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/'+action,'POST',{revision});
   return local.edit(id,revision,r=>mutate(r,action,now(),productIds()));},
 async schedule(id:string,revision:number,publish_at:string|null,unpublish_at:string|null):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/schedule','PUT',{revision,publish_at,unpublish_at});
   return local.edit(id,revision,r=>schedule(r,publish_at,unpublish_at,now(),productIds()));},
 async feature(id:string,revision:number,featured_rank:number|null):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/feature','PUT',{revision,featured_rank});
   return local.edit(id,revision,r=>{if(featured_rank!==null&&(r.status!=='published'||!Number.isInteger(featured_rank)||featured_rank<0||featured_rank>10000))throw Error('Chỉ xếp thứ tự nội dung đã xuất bản.');return {...r,revision:revision+1,featured_rank,updated_at:now()};});}
};
