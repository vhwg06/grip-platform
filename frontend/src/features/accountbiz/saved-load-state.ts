/** A missing share reference before any list was read is different from a transient
 * product projection failure. Do not label a valid list revoked when its products fail. */
export function savedLoadFailure({share,listLoaded,projectionStarted,status,fallback}:{share:boolean;listLoaded:boolean;projectionStarted:boolean;status?:number;fallback:string}):{retry:boolean;message:string}{
 const shareMissing=share&&!listLoaded&&status===404;
 return {retry:!shareMissing,message:shareMissing?'Không tìm thấy danh sách được chia sẻ. Liên kết có thể đã thu hồi.':projectionStarted?'Chưa thể tải thông tin sản phẩm. Vui lòng thử lại.':fallback};
}
export function showSavedEmpty(count:number,loading:boolean,error:string,mode:string):boolean{
 return !count&&!loading&&!error&&mode!=='create';
}
