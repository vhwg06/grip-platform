export type SellingEditValues={price_vnd:number|undefined;stock:number|undefined;active:boolean;makeDefault:boolean};
export type SellingEditSnapshot=SellingEditValues&{productId:string;variantId:string;revision:number};
export type SellingChange={price_vnd?:number;stock?:number;active?:boolean;default_variant_id?:string};
function bounded(value:number|undefined,max:number,message:string):number{
 if(typeof value!=='number'||!Number.isSafeInteger(value)||value<0||value>max)throw Error(message);
 return value;
}
const priceValue=(v:number|undefined)=>bounded(v,1_000_000_000_000,'Nhập giá bán là số nguyên hợp lệ.');
const stockValue=(v:number|undefined)=>bounded(v,1_000_000,'Nhập số lượng tồn kho hợp lệ.');
export function sellingEditCurrent(snapshot:SellingEditSnapshot,productId:string,variantId:string,revision:number):boolean{
 return snapshot.productId===productId&&snapshot.variantId===variantId&&snapshot.revision===revision;
}
/** An unchanged stock field is only a stale read snapshot; never send it
 * alongside a deliberate price/status/default edit. */
export function sellingEditChange(snapshot:SellingEditSnapshot,values:SellingEditValues):SellingChange{
 const change:SellingChange={};
 if(values.price_vnd!==snapshot.price_vnd)change.price_vnd=priceValue(values.price_vnd);
 if(values.stock!==snapshot.stock)change.stock=stockValue(values.stock);
 if(values.active!==snapshot.active)change.active=values.active;
 if(values.makeDefault&&!snapshot.makeDefault)change.default_variant_id=snapshot.variantId;
 if(snapshot.makeDefault&&!values.makeDefault)throw Error('Chọn một phiên bản sẵn sàng bán khác làm mặc định trước.');
 return change;
}
/** Bulk price/status commands are semantic, not snapshots of every field. */
export function bulkSellingChange(operation:string,price:number|undefined):SellingChange{
 if(operation==='price')return {price_vnd:priceValue(price)};
 if(operation==='active')return {active:true};
 if(operation==='inactive')return {active:false};
 throw Error('Thao tác phiên bản không hợp lệ.');
}

/** A route generation is distinct from refresh/revision: returning to the same
 * product must not revive a command from an earlier visit. */
export type SellingScope={productId:string;generation:number};
export function sellingScopeCurrent(scope:SellingScope,productId:string,generation:number,alive:boolean):boolean{
 return alive&&scope.productId===productId&&scope.generation===generation;
}
