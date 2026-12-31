import type {CatalogProduct,CatalogVariant} from './catalog';
import type {PackDetails} from '../commerce/domain';

type SelectionIdentity={productId:string;variantId:string;price:number};
type PurchaseSnapshot=Pick<CatalogVariant,'sku'|'label'|'finish'|'size'>;
type ExpectedSelection={variantId:string;price:number;pack?:string;packDetails?:PackDetails|null;snapshot?:PurchaseSnapshot};

/** Direct add may not substitute the default of a different or newly configurable model. */
export function currentSingleVariant(product:CatalogProduct|undefined,expected:SelectionIdentity):CatalogVariant|undefined{
 const variant=product?.variants?.find(v=>v.id===product.defaultVariantId);
 if(!product||product.id!==expected.productId||!variant||variant.id!==expected.variantId||product.variants?.length!==1||variant.price_vnd!==expected.price)return;
 return variant;
}
function samePack(a:PackDetails|null|undefined,b:PackDetails|null|undefined){
 if(!a||!b)return !a&&!b;
 return a.reference_id===b.reference_id&&a.name===b.name&&a.selling_unit===b.selling_unit&&a.base_unit===b.base_unit&&a.quantity===b.quantity;
}
/** Do not silently convert a user's exact requested selection to a changed price/Pack/SKU. */
export function purchaseProjectionStatus(confirmed:CatalogVariant|null|undefined,expected:ExpectedSelection):'current'|'changed'|'unavailable'{
 if(!confirmed||confirmed.id!==expected.variantId)return 'unavailable';
 const snapshot=expected.snapshot;
 if(confirmed.price_vnd!==expected.price||(confirmed.pack||'')!==(expected.pack||'')||!samePack(confirmed.pack_details,expected.packDetails)||
    (snapshot&&(confirmed.sku!==snapshot.sku||confirmed.label!==snapshot.label||confirmed.finish!==snapshot.finish||confirmed.size!==snapshot.size)))return 'changed';
 return 'current';
}
export const addIntentKey=(productId:string,variantId:string)=>JSON.stringify([productId,variantId]);
export function pendingIntentMatches(entries:readonly {id:string;phase:string}[],productId:string,variantId?:string):boolean{
 return !!variantId&&entries.some(r=>r.id===addIntentKey(productId,variantId)&&r.phase==='pending');
}
/** Keep canonical preview on storefront routes; detached feedback must not overlap checkout/cart/admin. */
export function localCartPreviewAllowed(route:string):boolean{
 const path=route.split('?')[0];return !path||path==='/'||/^\/(?:catalog|collections|search|products)(?:\/|$)/.test(path);
}
export function detachedSuccessAllowed(hash:string):boolean{
 const path=hash.replace(/^#/, '').split('?')[0];return !/^\/(?:cart|checkout|admin)(?:\/|$)/.test(path);
}
