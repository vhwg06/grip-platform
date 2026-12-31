const unknownStatus='Trạng thái chưa xác định';
const supportIntents=['damaged','missing','part','quality','warranty'];

/** Render only the implemented status vocabulary for this case's intent.
 * Return receipt is not a financial settlement or a warranty decision.
 * The local demo has its own smaller lifecycle. */
export function aftersalesStatusLabel(intent:string,status:string,live:boolean):string {
 if(intent==='return'){
  if(!live){
   switch(status){
    case 'submitted':return 'Đã gửi';
    case 'approved':return 'Đã chấp thuận trả hàng';
    case 'closed':return 'Đã đóng';
    default:return unknownStatus;
   }
  }
  switch(status){
   case 'requested':return 'Đã gửi';
   case 'approved':return 'Đã chấp thuận trả hàng';
   case 'rejected':return 'Không được duyệt';
   case 'received':return 'Đã nhận hàng trả';
   default:return unknownStatus;
  }
 }
 if(live&&supportIntents.includes(intent)){
  switch(status){
   case 'submitted':return 'Đã gửi';
   case 'in_review':return 'Đang xem xét';
   case 'closed':return 'Đã đóng';
   default:return unknownStatus;
  }
 }
 return unknownStatus;
}
