import type {ApiOrder,FulfillmentView,OrderService} from './api';
export type OrderDetailSnapshot={order:ApiOrder;fulfillment:FulfillmentView};
/** Never publish just one half of a refresh. Ineligibility decisions use the
 * current Order projection and current fulfillment groups, never stale guesses. */
export async function refreshOrderDetail(api:Pick<OrderService,'detail'|'fulfillment'>,id:string):Promise<OrderDetailSnapshot>{
 const [order,fulfillment]=await Promise.all([api.detail(id),api.fulfillment(id)]);
 if(order.id!==id)throw Error('Không thể xác nhận đúng đơn hàng.');
 const groups=fulfillment.groups;
 const incompatible=groups.length>0&&((order.can_cancel===true&&groups.some(g=>g.status!=='preparing'))||
   (order.status==='cancelled'&&groups.some(g=>g.status!=='cancelled'))||
   (order.status==='delivered'&&groups.some(g=>!['completed','cancelled'].includes(g.status)))||
   (!['delivered','cancelled'].includes(order.status)&&groups.every(g=>['completed','cancelled'].includes(g.status))));
 if(incompatible)throw Error('Trạng thái đơn và nhóm giao nhận vừa thay đổi. Hãy tải lại thông tin.');
 return {order,fulfillment};
}
