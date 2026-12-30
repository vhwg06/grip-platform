/** Current Catalog public-ready identity, pricing and Pack metadata own saved shopping.
 * The legacy response contributes only its shopper-safe availability flag on an exact ID. */
export function publicReadySavedVariants<T extends {id:string}>(ready:readonly T[],legacy:readonly {id:string;available?:boolean}[]):Array<T&{available?:boolean}>{
 const available=new Map(legacy.map(v=>[v.id,typeof v.available==='boolean'?v.available:undefined]));
 return ready.map(v=>({...v,available:available.get(v.id)}));
}
