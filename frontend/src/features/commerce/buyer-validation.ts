import {isOrderEmailValid} from './api.ts';

/** Existing checkout formatting + order lookup's normalized ASCII digit range.
 *  No country-specific prefix or address-length rules are invented. */
export function validBuyerPhone(raw:string):boolean {
  const value=raw.trim();
  const digits=value.replace(/[^0-9]/g,'');
  return value.length<=24 && /^[0-9 +]+$/.test(value) && digits.length>=7 && digits.length<=18;
}
export type BuyerFieldErrors={name:string;email:string;phone:string;address:string;zone:string;service:string;slot:string;assembly:string};

interface BuyerFieldInput {
 draft:{customer_name:string;email:string;phone:string;delivery_address:string};
 pickup:boolean;live:boolean;zone:string;optionId:string;slot:string;
 assemblySelected:boolean;assemblyConsentCurrent:boolean;
}
/** Same field projection drives correction UI and submission guard. No
 * address/contact is saved or mutated, and no service is resolved here. */
export function buyerFieldErrors(input:BuyerFieldInput):BuyerFieldErrors{
 const {draft,pickup,live,zone,optionId,slot,assemblySelected,assemblyConsentCurrent}=input;
 return {
  name:!draft.customer_name.trim()?'Vui lòng nhập họ tên.':'',
  email:!isOrderEmailValid(draft.email)?'Email người mua không hợp lệ.':'',
  phone:!validBuyerPhone(draft.phone)?(draft.phone.trim()?'Số điện thoại chưa hợp lệ.':'Vui lòng nhập số điện thoại.'):'',
  address:!pickup&&!draft.delivery_address.trim()?'Vui lòng nhập địa chỉ giao hàng.':'',
  zone:live&&!zone?'Vui lòng chọn khu vực nhận hàng.':'',
  service:live&&zone&&!optionId?'Vui lòng chọn hình thức nhận hàng.':'',
  slot:live&&optionId&&!slot?'Vui lòng chọn lịch khả dụng.':'',
  assembly:live&&assemblySelected&&!assemblyConsentCurrent?'Vui lòng xác nhận phí, ngày và sản phẩm lắp đặt hiện tại.':''
 };
}
