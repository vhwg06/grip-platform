export interface ConsultationSchedule {
 dateTime:string;
 label:string;
}

/** A consultation's scheduled instant is optional and distinct from its
 * creation time. Display in the reader's timezone; never invent a schedule. */
export function consultationSchedule(value:string|null|undefined,timeZone?:string):ConsultationSchedule|null {
 if(!value)return null;
 const date=new Date(value);
 if(!Number.isFinite(date.getTime()))return null;
 return {
  dateTime:value,
  label:new Intl.DateTimeFormat('vi-VN',{
   year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23',
   timeZoneName:'short',...(timeZone?{timeZone}:{})
  }).format(date)
 };
}
