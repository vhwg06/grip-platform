import type {Product, ProductDraft, ProductStatus} from './catalog';
export type ReadinessIssue={code:string;scope:string;target_id:string;section:string;field:string;message:string};
export type Readiness={ready:boolean;passed_count:number;total_count:number;blockers:ReadinessIssue[];warnings:ReadinessIssue[]};
export class ApiError extends Error {status:number;readiness?:Readiness;constructor(status:number,msg:string,readiness?:Readiness){super(msg);this.status=status;this.readiness=readiness;}}
type RemoteVariant={id:string;label:string;stock:number;sku?:string;price_vnd?:number;finish?:string;size?:string;pack?:string};
type RemoteProduct={revision?:number;preserve_variants?:boolean;id:string; name:string;slug?:string;category:string;description:string;warranty_summary?:string|null;price_vnd:number;stock:number;default_variant_id?:string;status:ProductStatus;variants?:RemoteVariant[];image?:string};
export interface ApiProduct extends Product {basePrice:number;baseStock:number;image?:string;}
export type AdminOrder={id:string;status:string;total_vnd?:number;created_at?:string;items?:unknown[];[key:string]:unknown};
export function createAdminApi(base='/api/v1', run:typeof fetch=fetch){
  const prefix=base.replace(/\/$/,'');
  async function request<T>(path:string,method='GET',data?:unknown):Promise<T>{
    const r=await run(prefix+path,{method,credentials:'include',headers:{Accept:'application/json',...(data==null?{}:{'Content-Type':'application/json'})},...(data==null?{}:{body:JSON.stringify(data)})});
    if(!r.ok){
      const payload=await r.json().catch(()=>null);throw new ApiError(r.status,typeof payload?.error==='string'?payload.error:('API trả về lỗi '+r.status+'.'),payload?.readiness);
    }
    if(r.status===204)return undefined as T;
    const t=await r.text();return t ? JSON.parse(t) as T : undefined as T;
  }
  const decode=(p:RemoteProduct):ApiProduct=>({id:p.id,name:p.name,slug:p.slug||p.id,category:p.category,description:p.description,warranty:p.warranty_summary??'',status:p.status,revision:p.revision??0,basePrice:p.price_vnd,baseStock:p.stock,image:p.image,primaryImage:p.image,defaultVariantId:p.default_variant_id,
    variants:(p.variants||[]).map(v=>({id:v.id,sku:v.sku??'',label:v.label,price:v.price_vnd??p.price_vnd,stock:v.stock,active:true,pack:v.pack,finish:v.finish,size:v.size}))});
  return {
    async login(token:string){await request('/admin/session','POST',{token});},
    async logout(){await request('/admin/session','DELETE');},
    async readiness(id:string){return request<Readiness>('/admin/products/'+encodeURIComponent(id)+'/readiness');},
    async readinessList(){return request<Record<string,Readiness>>('/admin/readiness/products');},
    async products(){return (await request<RemoteProduct[]>('/admin/products')).map(decode);},
    async save(draft:ProductDraft,id:string|undefined,price:number,stock:number,image?:string,revision?:number,typed=false){
      if(!Number.isSafeInteger(price)||price<0||!Number.isSafeInteger(stock)||stock<0)throw new Error('Giá và tồn kho tổng phải là số nguyên không âm.');
      const body:RemoteProduct={id:id || draft.slug, name:draft.name,slug:draft.slug,description:draft.description,warranty_summary:draft.warranty??null,category:draft.category,status:draft.status,
        price_vnd:price,stock,...(id?{revision}:{}),preserve_variants:typed,default_variant_id:draft.defaultVariantId||undefined,...(image?{image}:{}),variants:typed?[]:draft.variants.map(v=>({id:v.id,label:v.label,sku:v.sku,price_vnd:v.price,stock:v.stock,finish:v.finish||'',size:v.size||'',pack:v.pack||''}))};
      return decode(await request<RemoteProduct>(id?'/admin/products/'+encodeURIComponent(id):'/admin/products',id?'PUT':'POST',body));
    },
    async orders(){return request<AdminOrder[]>('/admin/orders');},
    async setOrderStatus(id:string,status:string){return request<AdminOrder>('/admin/orders/'+encodeURIComponent(id),'PATCH',{status});}
  };
}
