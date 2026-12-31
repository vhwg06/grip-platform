import { get,writable } from 'svelte/store';
import {validBuyerPhone} from './buyer-validation';
import {createCheckoutDeliveryIntent} from './saved-address-choice';
import type {ApiOrder, ApiReturn, CheckoutFields} from './api';
import type {Order, AfterSale} from './domain';
export const statusLabel:Record<string,string>={in_review:'Đang xem xét',pending:'Chờ xác nhận',confirmed:'Đã xác nhận',processing:'Đang chuẩn bị',shipping:'Đang giao',shipped:'Đang giao',delivered:'Đã giao',completed:'Đã giao',cancelled:'Đã hủy',canceled:'Đã hủy',submitted:'Đã gửi',requested:'Đã gửi',approved:'Đã tiếp nhận',closed:'Đã đóng',rejected:'Không được duyệt'};
export const dateText=(iso:string)=>new Intl.DateTimeFormat('vi-VN',{dateStyle:'medium'}).format(new Date(iso));
export const toView=(o:Order):ApiOrder=>({id:o.id, code:o.id, status:o.status,total_vnd:o.total,
  can_cancel:['confirmed','processing'].includes(o.status),can_return:o.status==='delivered',created_at:o.createdAt,items:o.lines.map(l=>({line_id:l.key,product_id:l.id,variant_id:l.variantId,variant_label:l.variant,pack:l.pack,pack_details:l.packDetails,name:l.name,quantity:l.quantity,unit_price_vnd:l.price})),payment_method:'cod'});
export const toRequest=(r:AfterSale):ApiReturn=>({id:r.id,order_id:r.orderId,line_id:r.lineKey,quantity:r.quantity,reason:r.reason,status:r.status,created_at:r.createdAt});
export const startDraft=():CheckoutFields&{email:string;recipient:string;accepted:boolean}=>({customer_name:'',email:'',phone:'',delivery_address:'',recipient:'',note:'',accepted:false});
/** Session-memory only; never writes contact info to local storage. */
export const draft=writable(startDraft());
export const checkoutDeliveryIntent=createCheckoutDeliveryIntent(get(draft));
// Synchronous store observation also sees manual edits made through bound inputs.
draft.subscribe(checkoutDeliveryIntent.observe);
/** The existing checkout completion reset is the only new-draft boundary. */
export function resetCheckoutDraft(){
 const next=startDraft();checkoutDeliveryIntent.reset(next);draft.set(next);
}
export const checkoutComplete=(d:CheckoutFields,requireAddress=true)=>d.customer_name.trim().length>0 && validBuyerPhone(d.phone) && (!requireAddress||d.delivery_address.trim().length>0);
export const navigate=(route:string)=>{window.location.hash=route;};
export const errText=(e:unknown)=>e instanceof Error?e.message:'Không thể hoàn tất. Vui lòng thử lại.';
