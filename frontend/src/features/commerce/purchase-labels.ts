import type {ApiLine} from './api';
import type {CartLine} from './domain';
import type {QuoteLineSnapshot} from './checkout-state';
export interface HistoricalAllocation {line_id:string;quantity:number}

export function packName(pack?:string|null):string{return typeof pack==='string'?pack.trim():'';}
/** Keep the actual sellable unit count. A fixed pack label is not a multiplier. */
export function packQuantityLabel(quantity:number,pack?:string|null):string{
 const label=packName(pack);return label?quantity+' bộ × '+label:'';
}
/** A Pack dimension may already be included in the configuration label.
 * Display the unique pack once, separately alongside its quantity. */
export function configurationWithoutPack(configuration?:string|null,pack?:string|null):string{
 const label=typeof configuration==='string'?configuration.trim():'',p=packName(pack);
 if(!p)return label;
 return label.split(/\s*·\s*/).filter(part=>part.trim()!==p).join(' · ');
}

/** Group allocation quantities and labels come only from the immutable
 * purchased line referred to by line_id, never the current Catalog. */
export function historicalAllocationLabel(items:readonly ApiLine[],allocation:HistoricalAllocation):string{
 const line=items.find(l=>l.line_id===allocation.line_id);
 if(!line)return 'Chi tiết dòng sản phẩm đã mua chưa khả dụng × '+allocation.quantity;
 const choice=configurationWithoutPack(line.variant_label?.trim()||(line.variant_id?'Biến thể: '+line.variant_id:''),line.pack);
 const sku=line.sku?.trim();
 const parts=[line.name,choice,sku?'SKU: '+sku:''];
 const packed=packQuantityLabel(allocation.quantity,line.pack);
 return parts.filter(Boolean).join(' · ')+(packed?' · '+packed:' × '+allocation.quantity);
}

// Exact SKU/cart line identity; old single-variant carts resolve only when the
// product has one quote line. Never infer a pack from a product title.
export function quotePurchaseLine(cart:CartLine,lines:readonly QuoteLineSnapshot[]):QuoteLineSnapshot|undefined{
 const found=lines.filter(l=>l.product_id===cart.id&&(!cart.variantId||l.variant_id===cart.variantId));
 return found.length===1?found[0]:undefined;
}
export function purchasePacksMatchQuote(cart:readonly CartLine[],lines:readonly QuoteLineSnapshot[]):boolean{
 return cart.length===lines.length&&cart.every(l=>{
   const q=quotePurchaseLine(l,lines);
   return !!q&&q.quantity===l.quantity&&packName(q.pack)===packName(l.pack);
 });
}
