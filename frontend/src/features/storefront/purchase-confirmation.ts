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
/** A current exact-model detail with a ready default can prove a direct-add
 * projection changed. Missing/mismatched detail is not evidence of a change. */
export function directAddProjectionChanged(product:CatalogProduct|undefined,expected:SelectionIdentity):boolean{
 if(!product||product.id!==expected.productId||!product.variants?.some(v=>v.id===product.defaultVariantId))return false;
 return !currentSingleVariant(product,expected);
}
/** Failed immutable intents may only retry without review when not invalidated. */
export function canRetryPendingAdd(row:{phase:string;requiresReload?:boolean}|undefined):boolean{
 return row?.phase==='failed'&&row.requiresReload!==true;
}
/** Retain invalidation across component remounts of the same projection;
 * fresh reads construct new model instances. Never retain old objects strongly. */
export function createCardProjectionInvalidation(){
 const invalidated=new WeakSet<object>();
 return {invalidate:(projection:object)=>invalidated.add(projection),requiresReload:(projection:object)=>invalidated.has(projection)};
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
/** Only an actual canonical public reading route can host Content product feedback. */
export function publicContentReadingRoute(route:string):boolean{
 const path=route.split('?')[0];
 if(!path.startsWith('/content/'))return false;
 const slug=path.slice('/content/'.length);
 return slug.length>=1&&slug.length<=90&&!/[^a-z0-9-]/.test(slug)&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug);
}
/** Keep canonical preview on allowed public product surfaces, never checkout/cart/admin. */
export function localCartPreviewAllowed(route:string):boolean{
 const path=route.split('?')[0];return !path||path==='/'||/^\/(?:catalog|collections|search|products)(?:\/|$)/.test(path)||publicContentReadingRoute(route);
}
/** A locally presented Add belongs to the exact route, including query, where it started. */
export function localCartPreviewForOwner(ownerRoute:string|undefined,currentRoute:string):boolean{
 return ownerRoute!==undefined&&ownerRoute===currentRoute&&localCartPreviewAllowed(currentRoute);
}
/** Content renders the same canonical preview only after its current reading visit
 * has established ownership and cleared any prior visit's feedback. */
export function contentCartPreviewMatches(route:string,scope:string,readyScope:string,previewRoute:string|undefined):boolean{
 return !!scope&&scope===readyScope&&publicContentReadingRoute(route)&&localCartPreviewForOwner(previewRoute,route);
}
export function detachedSuccessAllowed(hash:string):boolean{
 const path=hash.replace(/^#/, '').split('?')[0];return !/^\/(?:cart|checkout|admin)(?:\/|$)/.test(path);
}
