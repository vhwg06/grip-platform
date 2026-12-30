import {get} from 'svelte/store';
import {addToCart,cartLines} from '../commerce/cart';
import {getCatalogDetail,checkConfiguration,cartEligibility,advisoryMessage} from '../storefront/repository';
import {LIVE} from './api';
import {MAX_QUANTITY,type PackDetails} from '../commerce/domain';
import {exactSavedCartQuantity,assertSavedCartQuantityUnchanged} from './saved-cart-quantity';
function samePack(a?:PackDetails|null,b?:PackDetails|null):boolean{return a&&b?a.reference_id===b.reference_id&&a.name===b.name&&a.selling_unit===b.selling_unit&&a.base_unit===b.base_unit&&a.quantity===b.quantity:a===b;}

// A saved reference is intent, not a reservation: re-resolve current catalog/variant,
// validate current quantity entitlement, and only then add to the shopper's own cart.
export async function addSavedToCart(slug:string,productId:string,variantId:string):Promise<void>{
 const ctl=new AbortController(),p=await getCatalogDetail(slug,ctl.signal);
 if(!p||p.id!==productId)throw Error('Sản phẩm này không còn khả dụng.');
 if(!variantId&&p.variants?.length!==1)throw Error('Mở chi tiết và chọn biến thể trước khi thêm vào giỏ.');
 const original=p.variants?.find(v=>v.id===(variantId||p.defaultVariantId));
 if(!original||original.available===false)throw Error('Biến thể này không còn khả dụng.');
 let v=original;
 const count=()=>exactSavedCartQuantity(get(cartLines),productId,original.id);
 if(LIVE){
  const dimensions=v.typed_selection??Object.fromEntries(Object.entries({finish:v.finish,size:v.size,pack:v.pack}).filter(([,value])=>value));
  const confirmed=await checkConfiguration(p.slug??slug,dimensions,ctl.signal);
  if(!confirmed||confirmed.id!==v.id||confirmed.sku!==v.sku)throw Error('Biến thể này không còn khả dụng.');
  if(confirmed.price_vnd!==v.price_vnd||confirmed.pack!==v.pack||!samePack(confirmed.pack_details,v.pack_details)||confirmed.label!==v.label)throw Error('Lựa chọn, quy cách hoặc giá đã thay đổi. Hãy xem lại sản phẩm trước khi thêm.');
  if(confirmed.pack_details===undefined)throw Error('Chưa xác minh được quy cách hiện tại. Vui lòng thử lại.');
  const previous=count(),desired=previous+1;
  if(desired>MAX_QUANTITY)throw Error(advisoryMessage('quantity_limit'));
  const check=await cartEligibility(p.id,confirmed.id,desired,ctl.signal);if(!check.eligible)throw Error(advisoryMessage(check.reason));
  assertSavedCartQuantityUnchanged(previous,get(cartLines),productId,original.id);
  v=confirmed;
 }
 else if(count()+1>MAX_QUANTITY)throw Error(advisoryMessage('quantity_limit'));
 const label=v.typed_selection?v.label:[v.finish,v.size,v.pack].filter(Boolean).join(' · ');
 addToCart({id:p.id,variantId:v.id,name:p.name,price:v.price_vnd,quantity:1,variant:label||v.label,configuration:label,pack:v.pack||undefined,...(v.pack_details===undefined?{}:{packDetails:v.pack_details}),image:v.image||p.image});
}
