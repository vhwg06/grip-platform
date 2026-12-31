/** A transient Account service response must not make public review reading private.
 * Unknown/transport failures and explicit permission errors remain blocked. */
export function canShowDegradedPublicReviews(route:string,sessionStatus:number|undefined):boolean{
 return route==='/engagement/reviews'&&(sessionStatus===500||sessionStatus===502||sessionStatus===503||sessionStatus===504);
}
/** A cached viewer is not an authenticated author during degraded public-only reading. */
export function reviewAuthor<T>(publicOnly:boolean,viewer:T|null):T|null{
 return publicOnly?null:viewer;
}
export type PublicReviewRequest={path:string;init:{method:'GET';credentials:'omit';redirect:'error';cache:'no-store';headers:{Accept:'application/json'}}};
export type ReviewProductProjection={id:string;slug:string;name:string;description:string;image:string};
const validId=(id:string)=>id.length>=1&&id.length<=90&&!/[^A-Za-z0-9_-]/.test(id);
function publicGet(path:string):PublicReviewRequest{
 return {path,init:{method:'GET',credentials:'omit',redirect:'error',cache:'no-store',headers:{Accept:'application/json'}}};
}
/** Only these existing public GETs are available in the degraded branch. */
export function anonymousReviewPageRequest(id:string,offset?:number):PublicReviewRequest|undefined{
 if(!validId(id)||offset!==undefined&&(!Number.isSafeInteger(offset)||offset<0||offset>1_000_000))return;
 return publicGet('/engagement/products/'+encodeURIComponent(id)+'/reviews'+(offset===undefined?'':'?offset='+offset));
}
export function anonymousReviewProductRequest(id:string):PublicReviewRequest|undefined{
 if(!validId(id))return;
 return publicGet('/products/'+encodeURIComponent(id));
}
/** Keep the exact current ProductModel identity and only the public card fields. */
export function publicReviewProductProjection(id:string,value:unknown):ReviewProductProjection|undefined{
 if(!validId(id)||!value||typeof value!=='object')return;
 const p=value as Partial<ReviewProductProjection>;
 if(p.id!==id||typeof p.slug!=='string'||!validId(p.slug)||typeof p.name!=='string'||typeof p.description!=='string')return;
 // Keep the degraded card text-only; do not trigger an additional credential-bearing asset fetch.
 return {id,slug:p.slug,name:p.name,description:p.description,image:''};
}
