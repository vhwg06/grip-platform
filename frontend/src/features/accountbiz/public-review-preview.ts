/** Bounded public review projection. Unknown/malformed snapshots are unavailable,
 * not zero reviews; build a fresh public-only record and verify its product. */
export const PUBLIC_REVIEW_PREVIEW_LIMIT=3;
export type PublishedReviewCardRow={id:string;rating:number;title:string;body:string;published_at:string;verified_purchase:boolean;author_display:string};
export type ReviewPreviewSnapshot={productId:string;count:number;average:number|null;revision:string;reviews:PublishedReviewCardRow[]};
function object(value:unknown):value is Record<string,unknown>{return typeof value==='object'&&value!==null&&!Array.isArray(value);}
function validText(value:unknown,max:number,required=false):value is string{return typeof value==='string'&&(!required||value.trim().length>0)&&Array.from(value).length<=max;}
export function publicReviewPreview(productId:string,value:unknown):ReviewPreviewSnapshot{
 if(!object(value)||typeof value.count!=='number'||!Number.isSafeInteger(value.count)||value.count<0||typeof value.revision!=='string'||!value.revision||!Array.isArray(value.reviews)||value.reviews.length!==Math.min(value.count,PUBLIC_REVIEW_PREVIEW_LIMIT))throw Error('Dữ liệu đánh giá không hợp lệ.');
 const count=value.count,average=value.average;
 if(value.next_offset!==(count>PUBLIC_REVIEW_PREVIEW_LIMIT?PUBLIC_REVIEW_PREVIEW_LIMIT:null))throw Error('Dữ liệu đánh giá không hợp lệ.');
 if(count===0?average!==null:typeof average!=='number'||!Number.isFinite(average)||average<1||average>5)throw Error('Dữ liệu đánh giá không hợp lệ.');
 const seen=new Set<string>(),rows:PublishedReviewCardRow[]=[];
 const fields=new Set(['id','product_id','rating','title','body','published_at','author_display','verified_purchase']);
 for(const row of value.reviews){
  if(!object(row)||Object.keys(row).some(key=>!fields.has(key))||row.product_id!==productId||typeof row.id!=='string'||!row.id||seen.has(row.id)||typeof row.rating!=='number'||!Number.isInteger(row.rating)||row.rating<1||row.rating>5||!validText(row.title,140)||!validText(row.body,4000,true)||typeof row.published_at!=='string'||!/^\d{4}-\d{2}-\d{2}T/.test(row.published_at)||!Number.isFinite(Date.parse(row.published_at))||row.author_display!=='Khách hàng GRIP'||row.verified_purchase!==true)throw Error('Dữ liệu đánh giá không hợp lệ.');
  seen.add(row.id);rows.push({id:row.id,rating:row.rating,title:row.title,body:row.body,published_at:row.published_at,author_display:row.author_display,verified_purchase:row.verified_purchase});
 }
 return {productId,count,average:average as number|null,revision:value.revision,reviews:rows};
}
