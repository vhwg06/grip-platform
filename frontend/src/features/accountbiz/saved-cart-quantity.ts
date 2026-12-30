type QuantityLine={id:string;variantId?:string;quantity:number};

export function exactSavedCartQuantity(lines:readonly QuantityLine[],productId:string,variantId:string):number{
 return lines.filter(l=>l.id===productId&&l.variantId===variantId).reduce((total,l)=>total+l.quantity,0);
}

/** A previously validated quantity cannot authorize a different/silently capped cart add. */
export function assertSavedCartQuantityUnchanged(previous:number,lines:readonly QuantityLine[],productId:string,variantId:string):void{
 if(exactSavedCartQuantity(lines,productId,variantId)!==previous)throw Error('Giỏ hàng đã thay đổi. Hãy thử lại để giữ đúng số lượng.');
}
