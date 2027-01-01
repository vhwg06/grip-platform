import {api, ApiError} from './api';
import {exactProductProjection} from './exact-product-projection';
import {publicReadySavedVariants} from './public-ready-saved-variants';
import type {CatalogProduct} from '../storefront/catalog';
import type {PackDetails} from '../commerce/domain';
type SavedVariantDto={id:string;sku?:string;label:string;price_vnd:number;available?:boolean;image?:string|null;pack?:string|null;pack_details?:PackDetails|null};
type ProductSummaryDto={id:string;slug:string;name:string;price_vnd:number;description:string;category:string;image:string|null;default_variant_id:string};
type ProductDto=ProductSummaryDto&{variants:SavedVariantDto[]};
type PublicDetailDto={model:ProductSummaryDto;variants:SavedVariantDto[];gallery:{path:string;primary_image:boolean}[]};
const localAsset=(source:string|undefined|null)=>source?.startsWith('/')&&!source.startsWith('//')&&!source.includes('\\')&&!source.split('/').includes('..')?source:'';
export type SavedProduct = Pick<CatalogProduct,'id'|'name'|'price'|'description'|'image'> & {slug:string;variants:ProductDto['variants'];defaultVariantId:string};
// Request only products actually visible in this saved list. A 404 is unavailable,
// whereas a server error must not be misrepresented as removal from the catalog.
export async function savedProjection(ids:string[],withGallery=false,signal?:AbortSignal):Promise<SavedProduct[]> {
 const queue=[...new Set(ids)],out:SavedProduct[]=[];
 async function run(){while(queue.length){if(signal?.aborted)throw signal.reason;const id=queue.shift()!;try{const p=exactProductProjection(id,await api<ProductDto>('/products/'+encodeURIComponent(id),'GET',undefined,false,signal));if(!p)continue;
 const detail=withGallery?await api<PublicDetailDto>('/catalog/products/'+encodeURIComponent(p.slug),'GET',undefined,false,signal):undefined;
 if(detail&&!exactProductProjection(id,detail.model))throw Error('Dữ liệu sản phẩm không hợp lệ.');
 // Saved shopping uses the current canonical public-ready set, not the legacy active-only variant list.
 const model=detail?.model??p,variants=detail?publicReadySavedVariants(detail.variants,p.variants??[]):p.variants??[];
 const gallery=detail?.gallery??[],image=localAsset(model.image)||localAsset(gallery.find(g=>g.primary_image)?.path)||localAsset(gallery[0]?.path);out.push({id:model.id,slug:model.slug,name:model.name,price:model.price_vnd,description:model.description,image,variants:variants.map(v=>({...v,image:localAsset(v.image)})),defaultVariantId:model.default_variant_id})}
 catch(e){if(!(e instanceof ApiError&&e.status===404))throw e}}}
 await Promise.all(Array.from({length:Math.min(4,queue.length)},run));return out;
}
