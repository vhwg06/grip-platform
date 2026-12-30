/** Persisted timezone labels describe the scheduling author’s chosen local
 * zone. Formatting never depends on the later viewer's browser timezone. */
export function validScheduleTimezone(zone:string):boolean{
 if(!/^[A-Za-z0-9/_+\-]{1,100}$/.test(zone))return false;
 try{new Intl.DateTimeFormat('en',{timeZone:zone});return true;}catch{return false;}
}
function formatInZone(value:Date,zone:string):string{
 const parts=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23',timeZone:zone,timeZoneName:'shortOffset'}).formatToParts(value).map(p=>[p.type,p.value]));
 return parts.day+'/'+parts.month+'/'+parts.year+' '+parts.hour+':'+parts.minute+' '+parts.timeZoneName;
}
export function formatScheduledTime(iso:string,zone?:string|null):string{
 const date=new Date(iso);
 if(!Number.isFinite(date.getTime()))return 'Thời điểm không hợp lệ';
 if(zone){
  try{return formatInZone(date,zone)+' · '+zone;}catch{return formatInZone(date,'UTC')+' · UTC (múi giờ đã lưu '+zone+' không được hỗ trợ)';}
 }
 return formatInZone(date,'UTC')+' · UTC (múi giờ gốc chưa được lưu)';
}
