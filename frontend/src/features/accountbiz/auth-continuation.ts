export type AuthContinuationKind='saved-list'|'cart-save'|'product-save';
type Job={kind:AuthContinuationKind;run:(back:string)=>Promise<unknown>};
export type AuthContinuationNotice={path:string;ownerId:string;failed:AuthContinuationKind[]};

/** Authentication already succeeded. Attempt each distinct existing one-shot continuation once. */
export async function runAuthContinuations(back:string,jobs:readonly Job[],stillCurrent:()=>boolean):Promise<AuthContinuationKind[]>{
 const failed:AuthContinuationKind[]=[];
 for(const job of jobs){if(!stillCurrent())break;try{await job.run(back)}catch{failed.push(job.kind)}}
 return failed;
}
export function continuationNoticeMatches(notice:AuthContinuationNotice,path:string,ownerId:string|undefined):boolean{
 return notice.path===path&&notice.ownerId===ownerId;
}
export const continuationIssueText:Record<AuthContinuationKind,string>={
 'saved-list':'Chưa xác nhận được dữ liệu hoặc thao tác trong Đã lưu.',
 'cart-save':'Chưa xác nhận được thao tác lưu để mua sau.',
 'product-save':'Chưa xác nhận được thao tác lưu lựa chọn sản phẩm.'
};
