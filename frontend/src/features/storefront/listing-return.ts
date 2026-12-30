import type {Filters} from './catalog';
import {canonicalCatalogEntryPath} from '../accountbiz/return-path.ts';
const key='grip:v1:catalog-save-listing-return',ttl=15*60*1000;
type ListingReturn={path:string;at:number;filters:Filters;pages:number;limit:number};
const sorts=new Set(['relevant','price-asc','price-desc','name']);
function valid(v:unknown,path:string,now:number):v is ListingReturn{
 if(!v||typeof v!=='object')return false;const x=v as ListingReturn,f=x.filters;
 return x.path===path&&Number.isFinite(x.at)&&x.at<=now&&now-x.at<=ttl&&
 Number.isInteger(x.pages)&&x.pages>=1&&x.pages<=100&&Number.isInteger(x.limit)&&x.limit>=6&&x.limit<=1200&&
 !!f&&typeof f.category==='string'&&f.category.length<=120&&typeof f.material==='string'&&f.material.length<=120&&typeof f.q==='string'&&f.q.length<=1000&&
 (f.maxPrice===null||Number.isFinite(f.maxPrice)&&f.maxPrice>=0)&&sorts.has(f.sort);
}
/** Only an explicit contextual Save auth click captures the browsing state.
 * Never store product/price authority or user credentials. Exact route + TTL,
 * single use on return; all result pages are reloaded from current catalog. */
export function storeListingReturn(path:string,filters:Filters,pages:number,limit:number){
 try{const canonical=canonicalCatalogEntryPath(path),v={path:canonical,filters,pages,limit,at:Date.now()};if(valid(v,canonical,v.at))sessionStorage.setItem(key,JSON.stringify(v));}catch{/* ordinary route remains available */}
}
export function takeListingReturn(path:string):ListingReturn|undefined{
 try{const canonical=canonicalCatalogEntryPath(path),raw=sessionStorage.getItem(key);if(!raw)return;const v=JSON.parse(raw);if(v?.path!==canonical)return;sessionStorage.removeItem(key);return valid(v,canonical,Date.now())?v:undefined;}catch{return undefined}
}
