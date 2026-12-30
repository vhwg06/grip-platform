import type {Pricing} from './checkout-state';
export const couponErrors:Record<string,string>={
 INVALID_CODE:'Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.',NOT_STARTED:'Mã chưa bắt đầu.',EXPIRED:'Mã đã hết hạn.',MINIMUM_NOT_MET:'Giỏ hàng chưa đạt giá trị tối thiểu.',
 NOT_APPLICABLE:'Mã không áp dụng cho các sản phẩm này.',USAGE_LIMIT_REACHED:'Mã đã hết lượt sử dụng.'
};
/** Used only when mock mode is visibly identified. Never intermix demo and live prices. */
export function demoPricing(subtotal:number,code:string):Pricing{
 const clean=code.trim().toUpperCase();let effect=0,error:string|null=null;
 if(clean==='GRIP10')effect=Math.floor(subtotal*.1);
 else if(clean==='MIN5M') {if(subtotal<5000000)error='MINIMUM_NOT_MET';else effect=500000;}
 else if(clean)error=({FUTURE:'NOT_STARTED',EXPIRED:'EXPIRED',OTHER:'NOT_APPLICABLE',LIMIT:'USAGE_LIMIT_REACHED'} as Record<string,string>)[clean]||'INVALID_CODE';
 return {regular_merchandise_vnd:subtotal,automatic_discount_vnd:0,coupon_discount_vnd:effect,shipping_vnd:0,shipping_discount_vnd:0,total_vnd:subtotal-effect,coupon_error:error,coupon:clean&&!error?{name:'Ưu đãi mẫu',code:clean}:null};
}
