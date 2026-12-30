import type {Offer} from '../storefront/catalog';

type Selection={product_id:string;variant_id:string};
type ReadyVariant={id:string;price_vnd:number};
type ReadyProduct={id:string;price:number;defaultVariantId:string;variants:readonly ReadyVariant[]};
type OfferReader=(items:Selection[],signal:AbortSignal)=>Promise<Map<string,Offer>>;
const offerKey=(productId:string,variantId:string)=>productId+'|'+variantId;

/** Exact saved Variant, or a model-only intent with exactly one resolved public-ready Variant. */
function resolvedVariant(selection:Selection,product:ReadyProduct|undefined):ReadyVariant|undefined{
 if(!product||product.id!==selection.product_id)return;
 if(selection.variant_id)return product.variants.find(v=>v.id===selection.variant_id);
 if(product.variants.length!==1)return;
 const variant=product.variants[0];return variant.id===product.defaultVariantId&&variant.price_vnd===product.price?variant:undefined;
}
export function savedOfferTargets(selections:readonly Selection[],products:readonly ReadyProduct[]):Selection[]{
 const productById=new Map(products.map(p=>[p.id,p])),targets=new Map<string,Selection>();
 for(const selection of selections){const variant=resolvedVariant(selection,productById.get(selection.product_id));if(variant)targets.set(offerKey(selection.product_id,variant.id),{product_id:selection.product_id,variant_id:variant.id})}
 return [...targets.values()];
}
/** Keep a fetched automatic offer only when it matches the exact current base price and selection. */
export function savedOfferForSelection(selection:Selection,product:ReadyProduct|undefined,offers:ReadonlyMap<string,Offer>,now=Date.now()):Offer|undefined{
 const variant=resolvedVariant(selection,product);if(!variant)return;
 const offer=offers.get(offerKey(selection.product_id,variant.id));
 if(offer&&!offerTimeCurrent(offer,now))return;
 return offer&&offer.base===variant.price_vnd&&Number.isSafeInteger(offer.base)&&offer.base>0&&Number.isSafeInteger(offer.effective)&&offer.effective>=0&&offer.effective<offer.base?offer:undefined;
}
function offerTimeCurrent(offer:Offer,now:number):boolean{
 if(offer.validUntil==null)return true;
 const expiry=Date.parse(offer.validUntil);return Number.isFinite(expiry)&&expiry>now;
}
export function nextSavedOfferExpiry(offers:ReadonlyMap<string,Offer>,now:number):number|undefined{
 let earliest:number|undefined;for(const offer of offers.values())if(offer.validUntil!=null){const expiry=Date.parse(offer.validUntil);if(Number.isFinite(expiry)&&expiry>now&&(earliest===undefined||expiry<earliest))earliest=expiry}return earliest;
}
export function unexpiredSavedOffers(offers:ReadonlyMap<string,Offer>,now:number):Map<string,Offer>{return new Map([...offers].filter(([,offer])=>offerTimeCurrent(offer,now)));
}
/** Existing public offer projection caps requests at 100. Failed optional batches retain only regular price. */
export async function fetchSavedOfferBatches(targets:readonly Selection[],read:OfferReader,signal:AbortSignal):Promise<Map<string,Offer>>{
 const result=new Map<string,Offer>();
 for(let offset=0;offset<targets.length;offset+=100){
  if(signal.aborted)return new Map();
  const batch=targets.slice(offset,offset+100),keys=new Set(batch.map(item=>offerKey(item.product_id,item.variant_id)));
  try{const found=await read(batch,signal);if(signal.aborted)return new Map();for(const [key,offer] of found)if(keys.has(key))result.set(key,offer)}
  catch{if(signal.aborted)return new Map()}
 }
 return result;
}
