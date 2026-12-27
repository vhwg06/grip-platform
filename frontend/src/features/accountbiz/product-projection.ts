import {api, ApiError} from './api';
import type {CatalogProduct} from '../storefront/catalog';
import type {PackDetails} from '../commerce/domain';
type ProductDto = {id:string;slug:string;name:string;price_vnd:number;description:string;category:string;image:string|null;default_variant_id:string;variants:{id:string;label:string;price_vnd:number;available:boolean;image?:string;pack?:string|null;pack_details?:PackDetails|null}[]};
const localAsset=(source:string|undefined|null)=>source?.startsWith('/')&&!source.startsWith('//')&&!source.includes('\\')?source:'';
export type SavedProduct = Pick<CatalogProduct,'id'|'name'|'price'|'description'|'image'> & {slug:string;variants:ProductDto['variants'];defaultVariantId:string};
// Request only products actually visible in this saved list. A 404 is unavailable,
// whereas a server error must not be misrepresented as removal from the catalog.
export async function savedProjection(ids:string[]):Promise<SavedProduct[]> {
 const queue=[...new Set(ids)],out:SavedProduct[]=[];
 async function run(){while(queue.length){const id=queue.shift()!;try{const p=await api<ProductDto>('/products/'+encodeURIComponent(id));out.push({id:p.id,slug:p.slug,name:p.name,price:p.price_vnd,description:p.description,image:localAsset(p.image),variants:p.variants??[],defaultVariantId:p.default_variant_id})}
 catch(e){if(!(e instanceof ApiError&&e.status===404))throw e}}}
 await Promise.all(Array.from({length:Math.min(4,queue.length)},run));return out;
}
