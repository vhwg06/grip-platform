export type Media={id:string;path:string;alt:string;primary_image:boolean};
export type Assignment={media_id:string;primary_image:boolean};
type Mutation={previous_schema_revision?:number;schema_revision?:number};
export type Gallery={revision:number;media:Media[]}&Mutation;
export type VariantGallery={revision:number;images:Assignment[]}&Mutation;
export type MediaEditScope={productId:string;variantId:string;generation:number};

export function mediaScopeCurrent(scope:MediaEditScope,productId:string,variantId:string,generation:number,alive:boolean):boolean{
 return alive&&scope.productId===productId&&scope.variantId===variantId&&scope.generation===generation;
}
function revisionNumber(value:unknown):value is number{return typeof value==='number'&&Number.isSafeInteger(value)&&value>=0;}
/** Both staff gallery endpoints return the same ProductModel media revision. */
export function mediaSnapshotRevision(galleryRevision:unknown,variantRevision:unknown,variantRequired:boolean):number{
 if(!revisionNumber(galleryRevision)||(variantRequired&&(!revisionNumber(variantRevision)||variantRevision!==galleryRevision)))throw Error('Thư viện và ảnh phiên bản đã thay đổi hoặc chưa tải đầy đủ. Tải lại trước khi lưu.');
 return galleryRevision;
}
/** Return an atomic, coherent editor snapshot or no result when superseded.
 * A failed second read must never expose the first as a complete editor. */
export async function readMediaSnapshot(readGallery:()=>Promise<Gallery>,readVariant:(()=>Promise<VariantGallery>)|null,current:()=>boolean){
 if(!current())return null;
 const gallery=await readGallery();
 if(!current())return null;
 const variant=readVariant?await readVariant():null;
 if(!current())return null;
 if(!gallery||!Array.isArray(gallery.media)||(readVariant&&(!variant||!Array.isArray(variant.images))))throw Error('Chưa đọc được thư viện ảnh đầy đủ.');
 mediaSnapshotRevision(gallery.revision,variant?.revision,!!readVariant);
 return {gallery,variant};
}
function ackRevision(expected:number,actual:unknown):boolean{return revisionNumber(expected)&&revisionNumber(actual)&&actual===expected+1;}
function objectRecord(value:unknown):Record<string,unknown>|null{return value!==null&&typeof value==='object'?value as Record<string,unknown>:null;}
export function productGalleryAcknowledged(revision:number,expected:readonly Media[],reply:unknown):boolean{
 const r=objectRecord(reply),rows=r?.media;if(!r||!ackRevision(revision,r.revision)||!Array.isArray(rows)||rows.length!==expected.length)return false;
 return expected.every((m,i)=>{const x=objectRecord(rows[i]);return !!x&&x.id===m.id&&x.path===m.path&&x.alt===m.alt&&x.primary_image===m.primary_image;});
}
export function variantGalleryAcknowledged(revision:number,expected:readonly Assignment[],reply:unknown):boolean{
 const r=objectRecord(reply),rows=r?.images;if(!r||!ackRevision(revision,r.revision)||!Array.isArray(rows)||rows.length!==expected.length)return false;
 return expected.every((m,i)=>{const x=objectRecord(rows[i]);return !!x&&x.media_id===m.media_id&&x.primary_image===m.primary_image;});
}
export function moveMediaItem<T>(items:T[],index:number,delta:number):T[]{
 const next=index+delta;if(!Number.isInteger(index)||!Number.isInteger(next)||index<0||index>=items.length||next<0||next>=items.length)return items;
 const result=[...items];[result[index],result[next]]=[result[next],result[index]];return result;
}
export function toggleVariantAssignment(images:Assignment[],mediaId:string,on:boolean):Assignment[]{
 if(on)return images.some(x=>x.media_id===mediaId)?images:[...images,{media_id:mediaId,primary_image:false}];
 return images.filter(x=>x.media_id!==mediaId);
}
export function setMediaPrimary<T extends {primary_image:boolean}>(items:T[],selected:string,identity:(item:T)=>string):T[]{
 if(!items.some(item=>identity(item)===selected))return items;
 return items.map(item=>({...item,primary_image:identity(item)===selected}));
}
