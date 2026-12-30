import {apiBase,isLive} from '../../lib/api-config';
import {applySchedules,assertUniqueSlug,documentOf,mutate,projectDoc,publicItems,saveDraft,schedule,validDocument,
 taxonomy,type Doc,type RecordItem,type PublicItem,type Mutation,type CategoryOption} from './domain';
import {seeds} from './seeds';
import {products} from '../storefront/catalog';
import {categoryLabel} from '../storefront/repository';
export type StaffItem=Omit<RecordItem,'live'|'queued'>;
const key='grip.content.v1';const taxKey='grip.content.taxonomy.v1';
let localTags:string[]=[...taxonomy];
function tags(){try{const data=JSON.parse(localStorage.getItem(taxKey)??'null');if(Array.isArray(data)&&data.every(t=>typeof t==='string'&&t.trim()===t&&t.length>0&&t.length<=80))localTags=data;}catch{}return [...localTags];}
function addTag(label:string){const n=label.trim();const current=tags();if(!n||n.length>80||current.some(t=>t.toLocaleLowerCase('vi')===n.toLocaleLowerCase('vi')))throw Error('Nhãn trống, quá dài hoặc đã tồn tại.');localTags=[...current,n];try{localStorage.setItem(taxKey,JSON.stringify(localTags));}catch{}return [...localTags];}

const productIds=()=>products.map(p=>p.id);
const now=()=>new Date().toISOString();
class LocalContent {
 private memory:RecordItem[]|null=null;
 read(){let a:RecordItem[]|null=null;try{const raw=localStorage.getItem(key);if(raw){const parsed=JSON.parse(raw);if(Array.isArray(parsed)&&parsed.every(i=>i&&typeof i.id==='string'&&Array.isArray(i.blocks)&&Array.isArray(i.tags)&&!validDocument(i,false,undefined,tags()).length))a=parsed;}}catch{/* unsupported/corrupted browser storage */}
  const orig=a??this.memory??seeds();const checked=applySchedules(orig,now(),productIds(),tags());if(checked.some((r,i)=>r!==orig[i]))this.write(checked);return checked;}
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
 async upload(file:File):Promise<string>{if(!isLive)throw Error('Tải ảnh yêu cầu chế độ live.');
  if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>4*1024*1024)throw Error('Chọn PNG, JPEG hoặc WebP không quá 4 MiB.');
  const res=await fetch(apiBase+'/admin/editorial-media',{method:'POST',credentials:'include',headers:{'Content-Type':file.type},body:file});
  if(!res.ok){let reason='Không thể tải ảnh.';try{reason=(await res.json()).error??reason;}catch{}throw new ContentError(res.status,reason);}
  return (await res.json()).value;
 },
 categories:async(signal?:AbortSignal):Promise<CategoryOption[]>=>isLive?fetchJson('/content-categories','GET',undefined,signal):[...new Set(products.map(p=>p.category))].map(key=>({key,label:categoryLabel(key)})),
 taxonomy:async(signal?:AbortSignal):Promise<string[]>=>isLive?fetchJson('/content-taxonomy','GET',undefined,signal):tags(),
 addTag:async(label:string):Promise<string[]>=>isLive?fetchJson('/admin/content/taxonomy','POST',{label}):addTag(label),
 public:async(signal?:AbortSignal):Promise<PublicItem[]> => isLive?fetchJson('/content','GET',undefined,signal):publicItems(local.read()),
 inventory:async(signal?:AbortSignal):Promise<StaffItem[]> => isLive?fetchJson('/admin/content','GET',undefined,signal):local.read(),
 async create(d:Doc):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content','POST',d);
   const rs=local.read(),err=validDocument(d,false,undefined,tags());if(err.length)throw Error(err.join(' '));assertUniqueSlug(rs,d);
   const id=crypto.randomUUID(),r=projectDoc(d,id,now());local.write([r,...rs]);return r;},
 async save(id:string,rev:number,d:Doc):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id),'PUT',{...documentOf(d),revision:rev});
   return local.edit(id,rev,(r,rs)=>{assertUniqueSlug(rs,d,id);return saveDraft(r,d,now(),tags());});},
 async action(id:string,revision:number,action:Mutation):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/'+action,'POST',{revision});
   return local.edit(id,revision,r=>mutate(r,action,now(),productIds(),r,tags()));},
 async schedule(id:string,revision:number,publish_at:string|null,unpublish_at:string|null):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/schedule','PUT',{revision,publish_at,unpublish_at});
   return local.edit(id,revision,r=>schedule(r,publish_at,unpublish_at,now(),productIds(),tags()));},
 async feature(id:string,revision:number,featured_rank:number|null):Promise<StaffItem>{if(isLive)return fetchJson('/admin/content/'+encodeURIComponent(id)+'/feature','PUT',{revision,featured_rank});
   return local.edit(id,revision,r=>{if(featured_rank!==null&&(r.status!=='published'||!Number.isInteger(featured_rank)||featured_rank<0||featured_rank>10000))throw Error('Chỉ xếp thứ tự nội dung đã xuất bản.');return {...r,revision:revision+1,featured_rank,updated_at:now()};});}
};
