import type {Pricing} from './checkout-state';

export type HistoricalCommercialRow =
 | {key:string;label:string;kind:'amount';amount:number;discount:boolean}
 | {key:'code';label:string;kind:'code';code:string};

/** Display purchase-time amounts exactly as captured. No promotion lookup,
 * revalidation, or grand-total calculation belongs in this projection. */
export function historicalCommercialRows(pricing:Pricing):HistoricalCommercialRow[]{
 const amount=(key:string,label:string,value:number,discount=false):HistoricalCommercialRow=>
  ({key,label,kind:'amount',amount:value,discount});
 const rows:HistoricalCommercialRow[]=[
  amount('merchandise','Giá sản phẩm',pricing.regular_merchandise_vnd),
  amount('automatic','Ưu đãi sản phẩm',pricing.automatic_discount_vnd,true)
 ];
 if(pricing.coupon?.code)rows.push({key:'code',label:'Mã đã áp dụng',kind:'code',code:pricing.coupon.code});
 if(pricing.coupon_discount_vnd>0)rows.push(amount('coupon','Giảm theo mã',pricing.coupon_discount_vnd,true));
 rows.push(amount('shipping','Giao nhận',pricing.shipping_vnd));
 if(pricing.shipping_discount_vnd>0)rows.push(amount('shipping-discount','Ưu đãi giao nhận',pricing.shipping_discount_vnd,true));
 return rows;
}
