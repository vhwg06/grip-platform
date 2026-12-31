import type {CatalogProduct} from './catalog';
import {chosenKey,type Group} from './configuration.ts';
export type SavedPdpHint={kind:'none'}|{kind:'invalid'}|{kind:'exact';productId:string;variantId:string};
type RestoredSave={variantId:string;quantity?:number};
type InitialSelection={kind:'default'}|{kind:'unavailable';quantity:number}|{kind:'selected';quantity:number;variantId:string;chosen:Record<string,string>;restoredFromAuth:boolean};

const publicIdentifier=(value:string)=>value.length>=1&&value.length<=90&&!/[^A-Za-z0-9_-]/.test(value);
/** The optional query is only a public Catalog selection hint, never list/owner identity. */
export function savedPdpHref(productId:string,slug:string,variantId?:string):string{
 const route='#/products/'+encodeURIComponent(slug);
 return variantId?route+'?savedProduct='+encodeURIComponent(productId)+'&savedVariant='+encodeURIComponent(variantId):route;
}
export function parseSavedPdpHint(params:Pick<URLSearchParams,'getAll'>):SavedPdpHint{
 const products=params.getAll('savedProduct'),variants=params.getAll('savedVariant');
 if(!products.length&&!variants.length)return {kind:'none'};
 if(products.length!==1||variants.length!==1||!publicIdentifier(products[0])||!publicIdentifier(variants[0]))return {kind:'invalid'};
 return {kind:'exact',productId:products[0],variantId:variants[0]};
}
/** Authenticated Save continuation wins. An ordinary revisit restores only exact
 * current ready Variant/dimensions, not old price/stock or an automatic mutation. */
export function initialSavedPdpSelection(product:CatalogProduct,groups:readonly Group[],hint:SavedPdpHint,restored?:RestoredSave):InitialSelection{
 if(!restored&&hint.kind==='none')return {kind:'default'};
 const quantity=restored?.quantity??1;
 if(!restored&&(hint.kind!=='exact'||hint.productId!==product.id))return {kind:'unavailable',quantity};
 const variantId=restored?.variantId??(hint.kind==='exact'?hint.variantId:undefined);
 const target=product.variants?.find(v=>v.id===variantId);
 if(!target||groups.some(g=>!chosenKey(target,g)))return {kind:'unavailable',quantity};
 return {kind:'selected',quantity,variantId:target.id,chosen:Object.fromEntries(groups.map(g=>[g.key,chosenKey(target,g)])),restoredFromAuth:!!restored};
}

/** PDP query hints change only view selection; the existing product fetch is scoped to slug + retry. */
export function productDetailRequestKey(slug:string,retry:number):string{
 return JSON.stringify([slug,retry]);
}
