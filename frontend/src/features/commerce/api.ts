import type { CartLine,PackDetails } from './domain';
import {orderPagePath,type OrderPage} from './order-pagination.ts';
import {currentAssemblyConsent} from './assembly-consent.ts';
import type {Accepted,DeliveryOption,FulfillmentInput,BusinessSource,Pricing,QuoteSnapshot} from './checkout-state';

export interface CheckoutFields {customer_name:string;phone:string;customer_email?:string;delivery_address:string;note:string}
export interface ApiLine {line_id?:string; variant_id?:string;sku?:string;variant_label?:string;finish?:string;size?:string;pack?:string;pack_details?:PackDetails|null;product_id:string;name:string;quantity:number;unit_price_vnd:number}
export interface ApiOrder {
  id:string;code:string;status:string;total_vnd:number;created_at:string;items:ApiLine[];
  checkout_snapshot?:QuoteSnapshot;can_cancel?:boolean;can_return?:boolean; customer_name?:string;phone?:string;customer_email?:string|null;delivery_address?:string;payment_method?:string;note?:string
}
export interface ApiReturn {id:string;order_id:string;line_id?:string;product_id?:string;quantity?:number;reason:string;status:string;created_at:string}
export type LookupOrder=Pick<ApiOrder,'code'|'status'|'created_at'|'total_vnd'> & {items:Pick<ApiLine,'name'|'quantity'|'variant_label'>[];fulfillment_groups?:Pick<FulfillmentGroup,'label'|'method'|'slot'|'status'>[]};
export interface FulfillmentGroup{id:string;service_id:string;label:string;method:string;slot:string;status:string;version:number;allocations:{line_id:string;quantity:number}[];events:{event:string;slot:string;created_at:string}[];reschedule_slots:string[];reschedule_blocked_reason?:string|null}
export interface FulfillmentView{groups:FulfillmentGroup[];history:{status:string;created_at:string}[]}
export interface ApiCase{id:string;order_id:string;line_id:string;quantity:number;intent:string;description:string;status:string;next_step?:string;created_at:string}
export type TenderMethod='cod'|'sandbox';
export type TenderAttempt={id:string;status:'authorized'|'declined';expires_at:string;amount_vnd:number;quote_id:string};
export interface OrderService {
  paymentMethods():Promise<{methods:{id:TenderMethod;label:string}[]}>;
  paymentAttempt(quote_id:string,outcome:'approve'|'decline'):Promise<TenderAttempt>;
  eligibility(line:CartLine,qty:number):Promise<{eligible:boolean;reason:string|null}>;
  lookup(reference:string,phone:string):Promise<LookupOrder>;fulfillment(id:string):Promise<FulfillmentView>;
  reschedule(id:string,group:string,slot:string,version:number):Promise<FulfillmentView>; receipt(id:string):Promise<{kind:string;reference:string;issued_at:string;currency:string;items:ApiLine[];total_vnd:number;note:string}>;
  cases():Promise<ApiCase[]>;support(id:string,line_id:string,quantity:number,intent:string,description:string):Promise<ApiCase>;
  list():Promise<ApiOrder[]>; listPage(limit:number,cursor?:string|null):Promise<OrderPage<ApiOrder>>; detail(id:string):Promise<ApiOrder>;
  options(zone:string):Promise<{options:DeliveryOption[]}>; price(lines:CartLine[],coupon:string):Promise<Pricing>;
  quote(lines:CartLine[],f:FulfillmentInput,coupon:string,source:BusinessSource|null):Promise<Accepted>;
  businesses():Promise<{id:string;name:string;status:string}[]>; addresses():Promise<{id:string;label:string;contact:string;address:string;primary:boolean}[]>;
  place(lines:CartLine[],fields:CheckoutFields,quoteId:string,method?:TenderMethod,attemptId?:string,handoffRevalidationAccepted?:boolean):Promise<ApiOrder>;
  cancel(id:string):Promise<ApiOrder>; returns():Promise<ApiReturn[]>; requestReturn(orderId:string, reason:string,lineId?:string,quantity?:number):Promise<ApiReturn>;
}
export class ServiceError extends Error {status:number;constructor(status:number,text:string){super(text);this.status=status;}}
/** Optional captured order contact; never substitute the signed-in profile email. */
export function normalizeOrderEmail(value?:string):string|undefined {
  const address=(value??'').trim();
  if(!address)return undefined;
  const [local,domain,...extra]=address.split('@');
  const invalid=()=>new ServiceError(422,'Email người mua không hợp lệ.');
  if(extra.length||!domain||address.length>254||local.length>64||!local||local.startsWith('.')||local.endsWith('.')||local.includes('..')
    ||!/^[A-Za-z0-9.!#$%&'*+\-/=?^_`{|}~]+$/.test(local)
    ||!domain.includes('.')||domain.split('.').some(label=>!label||label.length>63||label.startsWith('-')||label.endsWith('-')||!/^[A-Za-z0-9-]+$/.test(label)))throw invalid();
  return local+'@'+domain.toLowerCase();
}
export const isOrderEmailValid=(value?:string):boolean=>{try{normalizeOrderEmail(value);return true;}catch{return false;}};

export function makeOrderApi(baseUrl:string,fetcher:typeof fetch=fetch):OrderService {
  const base=baseUrl.replace(/\/+$/,'');
  let lastIntent:{payload:string,key:string}|null=null;
  async function request<T>(path:string, method='GET', payload?:unknown,extra:Record<string,string>={}):Promise<T> {
    const headers: Record<string,string>={Accept:'application/json',...extra};
    if(payload!==undefined)headers['Content-Type']='application/json';
    let r:Response;
    try {r=await fetcher(base+path,{method,credentials:'include',headers,...(payload===undefined?{}:{body:JSON.stringify(payload)})});}
    catch {throw new ServiceError(0,'Không thể kết nối dịch vụ. Hãy kiểm tra kết nối và thử lại.');}
    if(!r.ok) {
      let server='';
      try {const b=await r.json(); server=typeof b?.message==='string'?b.message:typeof b?.error==='string'?b.error:typeof b?.error?.message==='string'?b.error.message:'';} catch {/* not a JSON error */}
      throw new ServiceError(r.status,server||('Yêu cầu không thành công ('+r.status+').'));
    }
    return r.json() as Promise<T>;
  }
  const items=(lines:CartLine[])=>lines.map(l=>({product_id:l.id,...(l.variantId?{variant_id:l.variantId}:{}),quantity:l.quantity}));
  return {
    paymentMethods:()=>request('/checkout/payment-methods'),
    paymentAttempt:(quote_id,outcome)=>request('/checkout/payment-attempts','POST',{quote_id,outcome}),
    eligibility:(line,qty)=>request('/cart/eligibility','POST',{product_id:line.id,variant_id:line.variantId,requested_qty:qty}),
    lookup:(reference,phone)=>request('/orders/lookup','POST',{reference,phone}),
    fulfillment:id=>request('/orders/'+encodeURIComponent(id)+'/fulfillment'),
    reschedule:(id,group,slot,version)=>request('/orders/'+encodeURIComponent(id)+'/fulfillments/'+encodeURIComponent(group)+'/reschedule','POST',{slot,version}),
    receipt:id=>request('/orders/'+encodeURIComponent(id)+'/receipt'),
    cases:()=>request('/support-cases'),support:(id,line_id,quantity,intent,description)=>request('/orders/'+encodeURIComponent(id)+'/support','POST',{line_id,quantity,intent,description}),
    options:zone=>request('/checkout/options?zone='+encodeURIComponent(zone)),
    businesses:()=>request('/membership/businesses'),addresses:()=>request('/me/addresses'),
    price:(lines,coupon)=>request('/promotions/quote','POST',{items:items(lines),coupon_code:coupon||null}),
    quote:(lines,f,coupon,source)=>request('/checkout/quote','POST',{items:items(lines),zone:f.zone,option_id:f.option_id,slot:f.slot,assembly_lines:f.assembly_lines,assembly_consent:currentAssemblyConsent(f,lines),alternate_collector:f.alternate_collector.trim()||null,coupon_code:coupon||null,business_id:source?.businessId||null,handoff_id:source?.handoffId||null}),
    list:()=>request('/orders'),
    listPage:(limit,cursor=null)=>request(orderPagePath(limit,cursor)),
    detail:(id)=>request('/orders/'+encodeURIComponent(id)),
    place:async(lines,fields,quoteId,method='cod',attemptId,handoffRevalidationAccepted=false)=>{
      // API establishes inventory/prices itself; it never accepts a client-supplied total.
      if(!quoteId)throw new ServiceError(422,'Cần kiểm tra lại báo giá trước khi đặt.');
      const customer_email=normalizeOrderEmail(fields.customer_email);
      const body={items:items(lines),quote_id:quoteId,
        customer_name:fields.customer_name.trim(),phone:fields.phone.trim(),...(customer_email?{customer_email}:{}),delivery_address:fields.delivery_address.trim(),
        payment_method:method,...(handoffRevalidationAccepted?{handoff_revalidation_accepted:true}:{}),...(method==='sandbox'&&attemptId?{payment_attempt_id:attemptId}:{}),note:fields.note.trim()};
      const signature=JSON.stringify(body);
      if(!lastIntent||lastIntent.payload!==signature) lastIntent={payload:signature,key:crypto.randomUUID()};
      const accepted=await request<ApiOrder>('/orders','POST',body,{'Idempotency-Key':lastIntent.key});
      lastIntent=null;return accepted;
    },
    cancel:(id)=>request('/orders/'+encodeURIComponent(id)+'/cancel','POST'),
    returns:()=>request('/returns'),
    requestReturn:(orderId,reason,lineId,quantity)=>request('/orders/'+encodeURIComponent(orderId)+'/returns','POST',{reason:reason.trim(),...(lineId && quantity ? {line_id:lineId,quantity}: {})})
  };
}
