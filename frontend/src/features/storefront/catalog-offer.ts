import type {Offer} from './catalog';

export type CatalogOffer=Offer&{productId:string;variantId:string};

/** Bind an exact projection key when reading that key from the public offer response. */
export function bindCatalogOffer(offer:Offer|undefined,productId:string,variantId:string|undefined):CatalogOffer|undefined{
 if(!offer||!productId||!variantId)return;
 return {...offer,productId,variantId};
}

/** An optional offer never replaces a mismatching, expired or invalid current regular price. */
export function currentCatalogOffer(offer:CatalogOffer|undefined,productId:string,variantId:string|undefined,base:number,now=Date.now()):CatalogOffer|undefined{
 if(!offer||!productId||!variantId||offer.productId!==productId||offer.variantId!==variantId||offer.base!==base)return;
 if(!Number.isSafeInteger(base)||base<=0||!Number.isSafeInteger(offer.effective)||offer.effective<0||offer.effective>=base)return;
 if(offer.validUntil!=null){const end=Date.parse(offer.validUntil);if(!Number.isFinite(end)||end<=now)return;}
 return offer;
}

export type PDPAvailabilityEvidence={product:object;variant:object;requestedQty:number;reason:string|null};
/** Only the current exact projection and request context can establish unavailability.
 * A stock shortage is not loss of the public-ready selection. */
export function currentPdpUnavailable(evidence:PDPAvailabilityEvidence|undefined,product:object,variant:object|undefined,requestedQty:number):boolean{
 return !!evidence&&!!variant&&evidence.product===product&&evidence.variant===variant&&evidence.requestedQty===requestedQty&&evidence.reason==='unavailable';
}
export type PDPPricePresentation={kind:'resolved';regular:number;display:number;offer:CatalogOffer|undefined}|{kind:'selection-required'|'unavailable'|'refresh-required'};
/** A PDP price is the exact currently selected ready Variant's price, never a
 * fallback ProductModel default when the shopper's configuration is unresolved. */
export function pdpPricePresentation(productId:string,selected:{id:string;price_vnd:number}|undefined,offer:CatalogOffer|undefined,unavailableSelection:boolean,missingSelection:boolean,refreshRequired:boolean,now=Date.now()):PDPPricePresentation{
 if(refreshRequired)return {kind:'refresh-required'};
 if(unavailableSelection)return {kind:'unavailable'};
 if(!selected)return {kind:missingSelection?'selection-required':'unavailable'};
 const regular=selected.price_vnd,matched=currentCatalogOffer(offer,productId,selected.id,regular,now);
 return {kind:'resolved',regular,display:matched?.effective??regular,offer:matched};
}

/** Known expiry only; no timer for an untimed, malformed or already-ended projection. */
export function catalogOfferExpiryDelay(offer:Offer|undefined,now:number):number|undefined{
 if(offer?.validUntil==null)return;
 const end=Date.parse(offer.validUntil);
 if(!Number.isFinite(end)||end<=now)return;
 return Math.min(2_147_483_647,Math.max(1,end-now));
}

/** Recheck the absolute deadline on each timer wake, including long delays and early wakes. */
export function watchCatalogOfferExpiry(offer:Offer|undefined,onExpiry:()=>void):()=>void{
 let timer:ReturnType<typeof setTimeout>|undefined;
 const schedule=(delay:number)=>{timer=setTimeout(()=>{
  const remaining=catalogOfferExpiryDelay(offer,Date.now());
  if(remaining===undefined)onExpiry();else schedule(remaining);
 },delay)};
 const now=Date.now(),delay=catalogOfferExpiryDelay(offer,now);
 if(delay!==undefined)schedule(delay);
 else if(offer?.validUntil!=null&&Date.parse(offer.validUntil)<=now)onExpiry();
 return ()=>{if(timer!==undefined)clearTimeout(timer)};
}
