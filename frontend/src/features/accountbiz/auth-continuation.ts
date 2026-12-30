export type AuthContinuationKind='saved-list'|'cart-save'|'product-save';
export type ContinuationGuard=()=>boolean;
type Job={kind:AuthContinuationKind;run:(back:string,stillCurrent:ContinuationGuard)=>Promise<unknown>};
export type AuthContinuationNotice={path:string;ownerId:string;failed:AuthContinuationKind[]};

/** Authentication already succeeded. Attempt each distinct existing one-shot continuation once. */
export async function runAuthContinuations(back:string,jobs:readonly Job[],stillCurrent:ContinuationGuard):Promise<AuthContinuationKind[]>{
 const failed:AuthContinuationKind[]=[];
 for(const job of jobs){if(!stillCurrent())break;try{await job.run(back,stillCurrent)}catch{failed.push(job.kind)}}
 return failed;
}
/** Once an actor/route boundary is crossed, this continuation may never resume. */
export function createContinuationGuard(isCurrent:ContinuationGuard){
 let valid=true;
 return {check:()=>{if(valid&&!isCurrent())valid=false;return valid},invalidate:()=>{valid=false}};
}
export function continuationNoticeMatches(notice:AuthContinuationNotice,path:string,ownerId:string|undefined):boolean{
 return notice.path===path&&notice.ownerId===ownerId;
}
export const continuationIssueText:Record<AuthContinuationKind,string>={
 'saved-list':'Chưa xác nhận được dữ liệu hoặc thao tác trong Đã lưu.',
 'cart-save':'Chưa xác nhận được thao tác lưu để mua sau.',
 'product-save':'Chưa xác nhận được thao tác lưu lựa chọn sản phẩm.'
};
