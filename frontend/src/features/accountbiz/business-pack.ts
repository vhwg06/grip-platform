import {configurationWithoutPack,packName} from '../commerce/purchase-labels.ts';
import type {Line,CurrentHandoffLine,PackDetails} from './b2b-api';
import type {ProductSelection} from '../commerce/domain';

type PublicHandoffProduct={id:string;variants:readonly {id:string;sku?:string;image?:string|null}[]};

// Catalog canonical variant.image already includes the server-owned ProductModel
// primary fallback. Only a public static asset for the exact current SKU is
// eligible; never borrow a different variant/model/quote's image.
function currentHandoffImage(line:CurrentHandoffLine,products:readonly PublicHandoffProduct[]):string|undefined{
 const exact=products.filter(p=>p.id===line.product_id);
 if(exact.length!==1)return;
 const variants=exact[0].variants.filter(v=>v.id===line.variant_id);
 if(variants.length!==1||variants[0].sku!==line.sku)return;
 const image=variants[0].image;
 return typeof image==='string'&&/^\/assets\/[\w./-]+\.(?:png|jpe?g|webp|avif|gif|svg)$/i.test(image)&&!image.includes('//')&&!image.split('/').some(p=>p==='..'||p==='.')?image:undefined;
}

type PackLine={name:string;label:string;quantity:number;pack?:string|null;pack_details?:PackDetails|null};
/** Only the server-owned structured reference may establish a selling/base unit. */
function packDetails(pack?:PackDetails|null):PackDetails|undefined {
 return pack&&typeof pack.reference_id==='string'&&pack.reference_id.trim()&&typeof pack.name==='string'&&pack.name.trim()
  &&typeof pack.selling_unit==='string'&&pack.selling_unit.trim()&&typeof pack.base_unit==='string'&&pack.base_unit.trim()
  &&Number.isFinite(pack.quantity)&&pack.quantity>0?pack:undefined;
}
export function businessSelectionLabel(name:string,label:string,pack?:string|null):string {
 const selection=configurationWithoutPack(label,pack);
 return [name,selection,packName(pack)?'Quy cách: '+packName(pack):''].filter(Boolean).join(' · ');
}
export function businessLineLabel(line:PackLine):string{
 const selection=[line.name,configurationWithoutPack(line.label,line.pack)].filter(Boolean).join(' · ');
 const details=packDetails(line.pack_details);
 const unit=details?.selling_unit??'đơn vị bán';
 const quantity=packName(line.pack)?line.quantity+' '+unit+' × '+packName(line.pack):'';
 const composition=quantity&&details?' (Mỗi '+details.selling_unit+' gồm '+details.quantity+' '+details.base_unit+')':'';
 return selection+(quantity?' · '+quantity+composition:' × '+line.quantity)+(typeof line.pack==='string'?'':' · Quy cách chưa ghi nhận');
}
export function businessUnitLabel(pack?:string|null,details?:PackDetails|null):string{return packName(pack)?'/ '+(packDetails(details)?.selling_unit??'đơn vị bán'):''}
/**
 * Accepted quotations remain immutable. The current authorized handoff
 * projection must have exactly the same SKU IDs and quantities as the quote.
 * The cart shows current pack/reference facts; the purchase quantity and
 * historical quote facts remain separate; the cart uses current price and never expands pack quantity.
 */
export function handoffSelections(quoted:readonly Line[],current:readonly CurrentHandoffLine[],publicProducts:readonly PublicHandoffProduct[]=[]):ProductSelection[]{
 if(quoted.length!==current.length)throw Error('Dòng sản phẩm trong báo giá hiện không còn khả dụng.');
 const seen=new Set<string>();
 return quoted.map(line=>{
  const matches=current.filter(v=>v.product_id===line.product_id&&v.variant_id===line.variant_id);
  const v=matches[0],key=JSON.stringify([line.product_id,line.variant_id]);
  if(matches.length!==1||seen.has(key)||!v||v.sku!==line.sku||v.quantity!==line.quantity)throw Error('Cấu hình hoặc số lượng trong báo giá không còn khớp.');
  seen.add(key);
  if(typeof v.pack!=='string'||!Number.isSafeInteger(v.current_unit_price_vnd)||v.current_unit_price_vnd<0)throw Error('Chưa xác minh được quy cách hiện tại. Vui lòng thử lại.');
  const image=currentHandoffImage(v,publicProducts);
  return {id:line.product_id,variantId:line.variant_id,name:v.name,price:v.current_unit_price_vnd,quantity:line.quantity,variant:v.label,configuration:v.label,pack:v.pack,packDetails:v.pack_details??null,...(image?{image}:{})};
 });
}
