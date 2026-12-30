import type {ApiLine} from './api';
import type {CartLine,PackDetails,ProductSelection} from './domain';
import type {QuoteLineSnapshot} from './checkout-state';
export interface HistoricalAllocation {line_id:string;quantity:number}

export function packName(pack?:string|null):string{return typeof pack==='string'?pack.trim():'';}
/** Keep the actual sellable unit count. A fixed pack label is not a multiplier. */
export function packUnit(pack?:string|null,details?:PackDetails|null):string{
 return packName(pack)?(typeof details?.selling_unit==='string'&&details.selling_unit.trim()?details.selling_unit.trim():'bộ'):'sản phẩm';
}
export function packQuantityLabel(quantity:number,pack?:string|null,details?:PackDetails|null):string{
 const label=packName(pack);return label?quantity+' '+packUnit(pack,details)+' × '+label:'';
}
export function cartUnitsLabel(lines:readonly Pick<CartLine,'quantity'|'pack'|'packDetails'>[]):string{
 const counts=new Map<string,number>();
 for(const line of lines){const unit=packUnit(line.pack,line.packDetails);counts.set(unit,(counts.get(unit)||0)+line.quantity);}
 // Stable readable order; mixed packs and individual products are never multiplied.
 return [...counts.entries()].map(([u,n])=>n+' '+u).join(' · ');
}
export function packCompositionLabel(pack?:string|null,details?:PackDetails|null):string{
 return packName(pack)&&details&&Number.isInteger(details.quantity)&&details.quantity>0&&details.selling_unit&&details.base_unit?
   '1 '+details.selling_unit+' gồm '+details.quantity+' '+details.base_unit:'';
}
export function describePack(pack:string|null|undefined,details?:PackDetails|null):string{
 if(pack===null||pack===undefined)return 'Không có dữ liệu quy cách trong báo giá cũ';
 const label=packName(pack);if(!label)return 'Không có quy cách đóng gói';
 const composition=packCompositionLabel(pack,details);return composition?label+' · '+composition:label;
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
 const packed=packQuantityLabel(allocation.quantity,line.pack,line.pack_details);
 return parts.filter(Boolean).join(' · ')+(packed?' · '+packed:' × '+allocation.quantity);
}

// Exact SKU/cart line identity; old single-variant carts resolve only when the
// product has one quote line. Never infer a pack from a product title.
export function quotePurchaseLine(cart:CartLine,lines:readonly QuoteLineSnapshot[]):QuoteLineSnapshot|undefined{
 const found=lines.filter(l=>l.product_id===cart.id&&(!cart.variantId||l.variant_id===cart.variantId));
 return found.length===1?found[0]:undefined;
}
function packDetailsEqual(a:PackDetails|null,b:PackDetails|null|undefined):boolean{
 if(a===null)return b===null;
 return !!b&&typeof a.reference_id==='string'&&a.reference_id===b.reference_id&&a.name===b.name&&
   a.selling_unit===b.selling_unit&&a.base_unit===b.base_unit&&Number.isInteger(a.quantity)&&a.quantity>0&&a.quantity===b.quantity;
}
export function purchasePacksMatchQuote(cart:readonly CartLine[],lines:readonly QuoteLineSnapshot[],requireDetails=false):boolean{
 return cart.length===lines.length&&cart.every(l=>{
   const q=quotePurchaseLine(l,lines);
   return !!q&&q.quantity===l.quantity&&packName(q.pack)===packName(l.pack)&&
     (!requireDetails||l.packDetails!==undefined)&&
     (l.packDetails==null?q.pack_details==null:packDetailsEqual(l.packDetails,q.pack_details));
 });
}

// Explicit direct-cart refresh only: exact one-to-one SKU and quantity, never
// substitute a different variant or silently merge multiple stale selections.
export function refreshPackSelections(cart:readonly CartLine[],lines:readonly QuoteLineSnapshot[]):ProductSelection[]|null{
 if(cart.length!==lines.length||new Set(cart.map(l=>JSON.stringify([l.id,l.variantId]))).size!==cart.length)return null;
 const result:ProductSelection[]=[];
 for(const l of cart){
  const q=quotePurchaseLine(l,lines);
  if(!q||!l.variantId||q.variant_id!==l.variantId||q.quantity!==l.quantity)return null;
  if(purchasePacksMatchQuote([l],[q])){result.push(l);continue;}
  result.push({...l,name:q.name,variant:q.variant_label,configuration:q.variant_label,pack:q.pack||undefined,packDetails:q.pack_details??null,price:q.unit_price_vnd});
 }
 return result;
}
