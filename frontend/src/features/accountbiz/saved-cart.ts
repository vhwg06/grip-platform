import {get} from 'svelte/store';
import {addToCart,cartLines} from '../commerce/cart';
import {getCatalogDetail,cartEligibility,advisoryMessage} from '../storefront/repository';
import {LIVE} from './api';

// A saved reference is intent, not a reservation: re-resolve current catalog/variant,
// validate current quantity entitlement, and only then add to the shopper's own cart.
export async function addSavedToCart(slug:string,productId:string,variantId:string):Promise<void>{
 const ctl=new AbortController(),p=await getCatalogDetail(slug,ctl.signal);
 if(!p||p.id!==productId)throw Error('Sản phẩm này không còn khả dụng.');
 if(!variantId&&p.variants?.length!==1)throw Error('Mở chi tiết và chọn biến thể trước khi thêm vào giỏ.');
 const v=p.variants?.find(v=>v.id===(variantId||p.defaultVariantId));
 if(!v||v.available===false)throw Error('Biến thể này không còn khả dụng.');
 const desired=get(cartLines).filter(l=>l.id===productId&&l.variantId===v.id).reduce((n,l)=>n+l.quantity,1);
 if(LIVE){const check=await cartEligibility(p.id,v.id,desired,ctl.signal);if(!check.eligible)throw Error(advisoryMessage(check.reason));}
 else if(desired>99)throw Error('Đã đạt giới hạn mua.');
 const label=[v.finish,v.size,v.pack].filter(Boolean).join(' · ');
 addToCart({id:p.id,variantId:v.id,name:p.name,price:v.price_vnd,quantity:1,variant:label||v.label,configuration:label,pack:v.pack||undefined,image:v.image||p.image});
}
