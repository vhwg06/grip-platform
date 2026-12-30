type Variant={id:string;available?:boolean};
type Product={defaultVariantId:string;variants:readonly Variant[]};
export type SavedPurchaseState='missing'|'unavailable'|'requires-options'|'can-attempt';

/** Current ready selection and observed availability determine the action and its explanation.
 * Unknown availability permits validation, but is never represented as observed unavailable. */
export function savedPurchaseState(product:Product|undefined,variantId:string):SavedPurchaseState{
 if(!product)return 'missing';
 if(variantId){const variant=product.variants.find(v=>v.id===variantId);return !variant?'missing':variant.available===false?'unavailable':'can-attempt';}
 if(!product.variants.length)return 'missing';
 if(product.variants.every(v=>v.available===false))return 'unavailable';
 if(product.variants.length===1&&product.variants[0].id===product.defaultVariantId)return 'can-attempt';
 return 'requires-options';
}
