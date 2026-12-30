import type { FulfillmentGroup } from './api';
/** The displayed ordinal follows the canonical API group ordering. Mutations
 * continue to use the chosen group's immutable ID and current version. */
export const groupReference=(group:Pick<FulfillmentGroup,'method'>,index:number)=> (group.method==='pickup'?'Nhận':'Giao')+' '+(index+1);
export const fulfillmentState:Record<string,string>={preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng nhận',completed:'Hoàn thành',cancelled:'Đã hủy'};
export const fulfillmentDate=(s:string)=>/^\d{4}-\d{2}-\d{2}$/.test(s)?s.split('-').reverse().join('/'):s;
