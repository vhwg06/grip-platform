export type QueueOrder={id:string;status:string;created_at?:string;code?:string;customer_name?:string;customer_email?:string|null;phone?:string};
export const QUEUE_FIRST='queue-first';
export const ACTIVE_ONLY='active-only';
/** Operational emphasis derives only from existing canonical order lifecycle. */
export const activeOrder=(status:string)=>['pending','confirmed','processing','shipping','shipped'].includes(status);
const digits=(value:string)=>value.replace(/\D/g,'');
/** Recognize an explicit Vietnamese international prefix for a full phone,
 * but never infer a country for an unrelated international contact. */
function domesticVietnam(value:string):string|null{
 const number=digits(value);
 if(/^0\d{9}$/.test(number))return number;
 if(/^\s*\+84/.test(value)&&/^84\d{9}$/.test(number))return '0'+number.slice(2);
 if(/^\s*0084/.test(value)&&/^0084\d{9}$/.test(number))return '0'+number.slice(4);
 return null;
}
export function matchesOrder(row:QueueOrder,query:string):boolean{
 const term=query.trim().toLocaleLowerCase('vi-VN');
 if(!term)return true;
 if([row.id,row.code,row.customer_name,row.customer_email].some(value=>value?.toLocaleLowerCase('vi-VN').includes(term)))return true;
 if(!row.phone||!/^\+?[\d\s().-]+$/.test(term))return false;
 const phone=digits(row.phone), needle=digits(term);
 if(needle.length<3)return false;
 if(phone.includes(needle))return true;
 const domestic=domesticVietnam(row.phone);
 return domestic!==null&&domesticVietnam(term)===domestic;
}
const time=(value?:string)=>value?Date.parse(value)||0:0;
export function visibleAdminOrders<T extends QueueOrder>(rows:readonly T[],query:string,filter:string=QUEUE_FIRST):T[]{
 return rows.filter(row=>(filter===QUEUE_FIRST||!filter||filter===ACTIVE_ONLY&&activeOrder(row.status)||row.status===filter)&&matchesOrder(row,query))
  .sort((a,b)=>(filter===QUEUE_FIRST?Number(activeOrder(b.status))-Number(activeOrder(a.status)):0)||time(b.created_at)-time(a.created_at)||(a.code||a.id).localeCompare(b.code||b.id,'en'));
}
