import {get,writable} from 'svelte/store';
import {cartLines,replaceCart} from './cart';
import {draft} from './order-view';
import {clearStaleAssemblyConsent} from './assembly-consent.ts';
import type {TenderMethod,TenderAttempt} from './api';
import type {ProductSelection,PackDetails} from './domain';
import {purchaseContext,type BusinessSource} from './purchase-context';
export {purchaseContext,type BusinessSource} from './purchase-context';
export interface AssemblySelection {product_id:string;variant_id:string;quantity:number}
export interface AssemblySnapshot extends AssemblySelection {sku:string;name:string;variant_label:string;unit_fee_vnd:number;total_vnd:number}
export interface FulfillmentInput {zone:string;option_id:string;method:''|'delivery'|'pickup';slot:string;assembly_lines:AssemblySelection[];assembly_unit_fee_vnd:number|null;assembly_consent_key:string|null;alternate_collector:string}
export interface DeliveryOption {id:string;label:string;method:'delivery'|'pickup';zone:string;fee_vnd:number;assembly_vnd:number|null;venue:string|null;assembly_eligible_variants:{product_id:string;variant_id:string}[];slots:string[]}
export interface Pricing {regular_merchandise_vnd:number;automatic_discount_vnd:number;coupon_discount_vnd:number;shipping_vnd:number;shipping_discount_vnd:number;total_vnd:number;coupon_error?:string|null;coupon?:{name:string;code:string;effect?:string}|null;lines?:{product_id:string;variant_id?:string;quantity:number;base_unit_vnd:number;effective_unit_vnd:number;automatic_vnd?:number;coupon_vnd?:number;automatic?:{name:string}|null}[]}
export interface QuoteLineSnapshot {product_id:string;variant_id:string;sku:string;name:string;variant_label:string;pack:string;pack_details?:PackDetails|null;quantity:number;unit_price_vnd:number}
export interface PackRevalidation {product_id:string;variant_id:string;quoted_pack:string|null;quoted_pack_details:PackDetails|null;current_pack:string;current_pack_details:PackDetails|null;reason:'changed'|'legacy_unknown'}
export interface HandoffQuotedLine {product_id:string;variant_id:string;quantity:number;quoted_unit_price_vnd:number}
export interface QuoteSnapshot {total_vnd:number;lines:QuoteLineSnapshot[];commercial:Pricing;fulfillment:{id:string;zone:string;label:string;method:string;fee_vnd:number;slot:string;venue?:string|null;alternate_collector?:string|null};assembly_vnd:number;assembly_lines?:AssemblySnapshot[];assembly_service?:{schedule_mode:string;slot:string}|null;assembly_consent:boolean;business?:{business_name?:string}|null;handoff?:{quotation_ref?:string;quoted_total_vnd?:number;revalidation_required?:boolean;pack_revalidation?:PackRevalidation[];lines?:HandoffQuotedLine[]|null}|null}
export interface Accepted {id:string;expires_at:string;snapshot:QuoteSnapshot}
export const emptySelection=():FulfillmentInput=>({zone:'',option_id:'',method:'',slot:'',assembly_lines:[],assembly_unit_fee_vnd:null,assembly_consent_key:null,alternate_collector:''});
export const fulfillment=writable(emptySelection());
export const deliveryOptionsRevision=writable(0);
/** Server-advertised selected option only, never an accepted checkout quote. */
export const deliveryPreview=writable<DeliveryOption|null>(null);
export const couponCode=writable('');
export const acceptedQuote=writable<Accepted|null>(null);
export const handoffAcknowledgedQuote=writable<string|null>(null);
export const promoSnapshot=writable<Pricing|null>(null);
export const tender=writable<TenderMethod>('cod');
export const tenderAttempt=writable<TenderAttempt|null>(null);
acceptedQuote.subscribe(q=>{tenderAttempt.set(null);if(get(handoffAcknowledgedQuote)!==q?.id)handoffAcknowledgedQuote.set(null);});
tender.subscribe(()=>tenderAttempt.set(null));
for(const dep of [cartLines,fulfillment,purchaseContext,couponCode])dep.subscribe(()=>acceptedQuote.set(null));
// A consent that is invalidated must not be resurrected when an old date or
// selection is restored. Always clear the stored acceptance on a relevant change.
function invalidateAssemblyConsent(){const before=get(fulfillment);const after=clearStaleAssemblyConsent(before,get(cartLines));if(after!==before)fulfillment.set(after);}
fulfillment.subscribe(invalidateAssemblyConsent);cartLines.subscribe(invalidateAssemblyConsent);
for(const dep of [cartLines,couponCode])dep.subscribe(()=>promoSnapshot.set(null));
let addressKey=get(draft).delivery_address;
draft.subscribe(d=>{if(d.delivery_address!==addressKey){addressKey=d.delivery_address;acceptedQuote.set(null);}});
export function purchaseHandoff(ctx:BusinessSource,lines:ProductSelection[],replaceConfirmed=false){
 if(!ctx.handoffId||!ctx.businessId||!lines.length)throw Error('Chưa có báo giá được chấp nhận.');
 if(get(cartLines).length&&!replaceConfirmed)throw Error('Cần xác nhận thay giỏ hàng hiện tại bằng sản phẩm trong báo giá.');
 replaceCart(lines);purchaseContext.set({...ctx});couponCode.set('');fulfillment.set(emptySelection());window.location.hash='/cart';
}
export function clearCheckout(){tender.set('cod');tenderAttempt.set(null);acceptedQuote.set(null);purchaseContext.set(null);couponCode.set('');fulfillment.set(emptySelection());promoSnapshot.set(null);}
