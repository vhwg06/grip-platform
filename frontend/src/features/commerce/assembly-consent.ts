import type {CartLine} from './domain';
import type {FulfillmentInput,QuoteSnapshot} from './checkout-state';

/** Consent is an explicit acceptance of one service, date, per-unit fee and exact
 * purchase-line selections. It never becomes valid again simply by toggling
 * back to an old service choice; the store clears it on any relevant change. */
export function assemblyConsentKey(f:FulfillmentInput,cart:readonly CartLine[]):string|null {
 if(!f.assembly_lines.length||f.method!=='delivery'||!f.zone||!f.option_id||!f.slot||
    f.assembly_unit_fee_vnd===null||!Number.isSafeInteger(f.assembly_unit_fee_vnd)||f.assembly_unit_fee_vnd<0)return null;
 const seen=new Set<string>();
 const lines=[];
 for(const a of f.assembly_lines){
  const matching=cart.filter(l=>l.id===a.product_id&&l.variantId===a.variant_id);
  const id=JSON.stringify([a.product_id,a.variant_id]);
  if(seen.has(id)||matching.length!==1||!Number.isInteger(a.quantity)||a.quantity<1||a.quantity>matching[0].quantity)return null;
  seen.add(id);
  lines.push([a.product_id,a.variant_id,a.quantity,matching[0].quantity,matching[0].configuration??matching[0].variant]);
 }
 lines.sort((a,b)=>JSON.stringify(a)<JSON.stringify(b)?-1:JSON.stringify(a)>JSON.stringify(b)?1:0);
 return JSON.stringify([f.zone,f.option_id,f.method,f.slot,f.assembly_unit_fee_vnd,lines]);
}
export function currentAssemblyConsent(f:FulfillmentInput,cart:readonly CartLine[]):boolean {
 const key=assemblyConsentKey(f,cart);
 return key!==null&&f.assembly_consent_key===key;
}
export function clearStaleAssemblyConsent(f:FulfillmentInput,cart:readonly CartLine[]):FulfillmentInput {
 return f.assembly_consent_key!==null&&!currentAssemblyConsent(f,cart)?{...f,assembly_consent_key:null}:f;
}
/** A provider fee/selection/date may change between service selection and quote.
 * Do not expose a quote as accepted until the terms returned by the server
 * are exactly the terms the customer confirmed. */
export function assemblyQuoteMatches(f:FulfillmentInput,cart:readonly CartLine[],snapshot:QuoteSnapshot):boolean{
 const actual=snapshot.assembly_lines??[];
 if(!f.assembly_lines.length)return actual.length===0&&snapshot.assembly_vnd===0;
 if(!currentAssemblyConsent(f,cart)||snapshot.assembly_consent!==true||
    snapshot.fulfillment.id!==f.option_id||snapshot.fulfillment.zone!==f.zone||
    snapshot.fulfillment.method!==f.method||snapshot.fulfillment.slot!==f.slot||
    snapshot.assembly_service?.schedule_mode!=='same_day_delivery'||snapshot.assembly_service?.slot!==f.slot||
    actual.length!==f.assembly_lines.length||f.assembly_unit_fee_vnd===null)return false;
 const fee=f.assembly_unit_fee_vnd;
 const qty=f.assembly_lines.reduce((n,a)=>n+a.quantity,0);
 if(snapshot.assembly_vnd!==qty*fee)return false;
 return f.assembly_lines.every(a=>actual.filter(b=>b.product_id===a.product_id&&b.variant_id===a.variant_id&&
    b.quantity===a.quantity&&b.unit_fee_vnd===fee&&b.total_vnd===a.quantity*fee).length===1);
}
