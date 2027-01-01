import {bindCatalogOffer,currentCatalogOffer} from './catalog-offer';
import { products, type CatalogProduct, type CatalogVariant, type Filters, type Offer,type TypedDim, type Info, type GalleryImage } from './catalog';
import {validatedStartingPrice} from './similar-price';
import { isLive, apiBase } from '../../lib/api-config';
import {collectCatalogWindow} from './catalog-page-continuation';
import {PUBLIC_REVIEW_PREVIEW_LIMIT,publicReviewPreview,type ReviewPreviewSnapshot} from '../accountbiz/public-review-preview';
interface Model {id:string;slug:string;default_variant_id:string;name:string;category:string;description:string;warranty_summary?:string|null;price_vnd:number;image?:string|null;variant_count:number;merchandising?:CatalogProduct["merchandising"]}
type DetailDto={measurements?:CatalogProduct["measurements"];fixed_values?:CatalogProduct["fixedValues"];typed_dimensions?:TypedDim[]|null;model:Model;variants:CatalogVariant[];gallery:GalleryImage[];information:Info[];related:{slug:string;name:string;reason:string}[]};
export interface CatalogPage {items:CatalogProduct[];total:number;page:number;hasMore:boolean;revision?:string}
export const categoryCode = (c:string) => c==='Ghế băng'?'bench':c==='Ghế sofa'?'sofa':c;
export const categoryLabel=(c:string)=>c==='bench'?'Ghế băng':c==='sofa'?'Ghế sofa':c;
export const categoryOptions=async(signal:AbortSignal)=>isLive?(await request<string[]>('/catalog/categories',signal)).map(c=>({key:categoryCode(c),label:c})):[];
const relativeAsset=(p?:string|null)=>p?.startsWith('/')&&!p.startsWith('//')&&!p.includes('\\')&&!p.split('/').includes('..')?p:'';
const positiveMoney=(n:unknown): n is number=>Number.isSafeInteger(n)&&Number(n)>0;
function fromModel(m:Model):CatalogProduct{
  if(!m||!m.id||!m.slug||!m.default_variant_id||!positiveMoney(m.price_vnd)||typeof m.name!=='string')throw Error('Dữ liệu sản phẩm không hợp lệ.');
  
  return {id:m.id,slug:m.slug,defaultVariantId:m.default_variant_id,name:m.name,category:categoryCode(m.category),merchandising:m.merchandising,categoryLabel:m.category,variantCount:m.variant_count,description:m.description||'',warrantySummary:m.warranty_summary??null,
   price:m.price_vnd,image:relativeAsset(m.image),options:m.variant_count>1?m.variant_count+' lựa chọn':'',materials:[],finishes:[]};
}
async function request<T>(path:string,signal:AbortSignal,post?:unknown):Promise<T>{
 const r=await fetch(apiBase+path,{signal,credentials:'include',method:post===undefined?'GET':'POST',headers:{Accept:'application/json',...(post===undefined?{}:{'Content-Type':'application/json'})},...(post===undefined?{}:{body:JSON.stringify(post)})});
 if(!r.ok)throw Error(r.status===404?'Không tìm thấy sản phẩm.':'Không tải được dữ liệu (HTTP '+r.status+').');
 return r.json() as Promise<T>;
}
export async function fetchOffers(items:{product_id:string;variant_id:string}[],signal:AbortSignal):Promise<Map<string,Offer>>{
 if(!isLive||!items.length)return new Map();
 const data=await request<{lines:{product_id:string;variant_id:string;base_unit_vnd:number;effective_unit_vnd:number;automatic?:{name:string;valid_until?:string|null}|null}[]}>('/promotions/catalog-prices',signal,{items});
 const result=new Map<string,Offer>();
 for(const l of data.lines){if(l.automatic&&positiveMoney(l.base_unit_vnd)&&Number.isSafeInteger(l.effective_unit_vnd)&&l.effective_unit_vnd>=0&&l.effective_unit_vnd<l.base_unit_vnd){
  result.set(l.product_id+'|'+l.variant_id,{base:l.base_unit_vnd,effective:l.effective_unit_vnd,name:l.automatic.name,validUntil:l.automatic.valid_until});}}
 return result;
}
export async function listCatalogPage(f:Filters,page:number,signal:AbortSignal):Promise<CatalogPage>{
 const params=new URLSearchParams({page:String(page),limit:'12',sort:f.sort});
 if(f.q.trim())params.set('q',f.q.trim());
 if(f.category!=='all') params.set('category',categoryLabel(f.category));
 if(f.material)params.set('material',f.material);if(f.maxPrice!=null)params.set('max_price',String(f.maxPrice));
 const result=await request<{items:Model[];total:number;page:number;has_more:boolean;revision?:unknown}>('/catalog/products?'+params,signal);
 const rows=result.items.map(fromModel);
 // Promotion service is independent. Its failure can never fabricate a sale or hide the base catalog.
 try{const mapped=await fetchOffers(rows.map(p=>({product_id:p.id,variant_id:p.defaultVariantId!})),signal);for(const p of rows)p.offer=currentCatalogOffer(bindCatalogOffer(mapped.get(p.id+'|'+p.defaultVariantId),p.id,p.defaultVariantId),p.id,p.defaultVariantId,p.price);}catch(e){if(signal.aborted)throw e}
 return {items:rows,total:result.total,page:result.page,hasMore:result.has_more,revision:typeof result.revision==='string'&&result.revision?result.revision:undefined};
}
function mapVariant(v:CatalogVariant):CatalogVariant{return {...v,image:relativeAsset(v.image),gallery:v.gallery===null?null:v.gallery?.map(g=>({...g,path:relativeAsset(g.path)})).filter(g=>g.path)};}
export async function getCatalogDetail(slug:string,signal:AbortSignal):Promise<CatalogProduct|undefined>{
 if(!isLive)return products.find(p=>p.slug===slug);
 const d=await request<DetailDto>('/catalog/products/'+encodeURIComponent(slug),signal);const p=fromModel(d.model);
 if(!d.variants.some(v=>v.id===p.defaultVariantId))throw Error('Sản phẩm chưa có lựa chọn mặc định hợp lệ.');
 p.measurements=d.measurements;p.fixedValues=d.fixed_values;p.typedDimensions=d.typed_dimensions??undefined;p.variants=d.variants.map(mapVariant);p.finishes=[...new Set(p.variants.map(v=>v.finish).filter(Boolean))];
 p.gallery=d.gallery.map(g=>({...g,path:relativeAsset(g.path)})).filter(g=>g.path);p.information=d.information;p.related=d.related;return p;
}
export async function checkConfiguration(slug:string,dimensions:Record<string,unknown>,signal:AbortSignal):Promise<CatalogVariant|null>{
 const d=await request<{variant:CatalogVariant|null}>('/catalog/products/'+encodeURIComponent(slug)+'/resolve',signal,{dimensions});return d.variant?mapVariant(d.variant):null;
}
export async function reviews(id:string,signal:AbortSignal):Promise<ReviewPreviewSnapshot> {
 const d=await request<unknown>('/engagement/products/'+encodeURIComponent(id)+'/reviews?limit='+PUBLIC_REVIEW_PREVIEW_LIMIT,signal);
 return publicReviewPreview(id,d);
}
/** Full catalog snapshot for saved/content pickers. Browse itself paginates on demand. */
export async function listCatalog(signal:AbortSignal):Promise<CatalogProduct[]> {
 if(!isLive)return products;
 const f:Filters={category:'all',material:'',maxPrice:null,q:'',sort:'relevant'};
 // Pickers need a coherent full result, not partial items from different public sets.
 for(let attempt=0;attempt<2;attempt++){const result=await collectCatalogWindow(page=>listCatalogPage(f,page,signal),100_000);
  if(result){if(result.hasMore)throw Error('Danh mục chưa tải đủ. Vui lòng thử lại.');return result.items}}
 throw Error('Danh mục đã thay đổi hoặc chưa tải đủ. Vui lòng thử lại.');
}

export type Advisory={eligible:boolean;reason:null|'unavailable'|'out_of_stock'|'quantity_limit'|'insufficient_quantity'};
export const advisoryMessage=(r:Advisory['reason'])=>r==='out_of_stock'?'Tạm hết hàng.':r==='quantity_limit'?'Đã đạt giới hạn mua.':r==='insufficient_quantity'?'Không đủ số lượng cho lựa chọn này.':'Lựa chọn không còn khả dụng.';
export function cartEligibility(product_id:string,variant_id:string,requested_qty:number,signal:AbortSignal):Promise<Advisory>{
 return isLive?request('/cart/eligibility',signal,{product_id,variant_id,requested_qty}):Promise.resolve({eligible:requested_qty<=99,reason:requested_qty>99?'quantity_limit':null});
}
export type FulfillmentOption={id:string;label:string;method:string;fee_vnd:number;slots:string[]};
export function fulfillmentOptions(zone:string,signal:AbortSignal):Promise<{options:FulfillmentOption[]}>{
 return request('/checkout/options?zone='+encodeURIComponent(zone),signal);
}

export async function curatedSuggestions(slug:string,signal:AbortSignal):Promise<CatalogProduct[]>{
 const rows=await request<{model:Model;reason:string;starting_price_vnd?:unknown}[]>('/catalog/products/'+encodeURIComponent(slug)+'/recommendations',signal);
 return rows.map(({model,reason,starting_price_vnd})=>{const p=fromModel(model);return {...p,reason,startingPrice:validatedStartingPrice(starting_price_vnd,p.price,p.variantCount)}});
}
