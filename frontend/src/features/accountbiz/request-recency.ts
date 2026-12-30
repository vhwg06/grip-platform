export interface RequestRecency {
 kind:'updated'|'created';
 dateTime:string;
 label:string;
}

/** Show the server's latest update; legacy creation dates remain explicitly
 * creation dates rather than fabricated updates. */
export function requestRecency(
 timestamps:{updated_at?:string|null;created_at?:string|null},timeZone?:string
):RequestRecency|null {
 const candidates=[['updated',timestamps.updated_at],['created',timestamps.created_at]] as const;
 for(const [kind,value] of candidates){
  if(!value)continue;
  const date=new Date(value);
  if(!Number.isFinite(date.getTime()))continue;
  const day=new Intl.DateTimeFormat('vi-VN',{
   year:'numeric',month:'2-digit',day:'2-digit',...(timeZone?{timeZone}:{})
  }).format(date);
  return {kind,dateTime:value,label:(kind==='updated'?'Cập nhật ':'Tạo ngày ')+day};
 }
 return null;
}
