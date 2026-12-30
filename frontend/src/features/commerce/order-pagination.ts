export interface OrderPage<T>{orders:T[];next_cursor:string|null}
export const ORDER_PAGE_SIZE=10;
export const RECENT_ORDER_SIZE=2;
/** Opaque server cursor, never client-calculated, decoded or combined across scopes. */
export function orderPagePath(limit:number,cursor:string|null=null):string{
 const params=new URLSearchParams({limit:String(limit)});if(cursor!==null)params.set('cursor',cursor);
 return '/orders/page?'+params.toString();
}
export interface HistoryState<T>{
 orders:T[];nextCursor:string|null;initialPending:boolean;initialError:string;morePending:boolean;moreError:string;
}
const initial=<T>():HistoryState<T>=>({orders:[],nextCursor:null,initialPending:false,initialError:'',morePending:false,moreError:''});
export const emptyOrderHistory=initial;
type Identified={id:string};
export function mergeOrderPage<T extends Identified>(previous:readonly T[],page:OrderPage<T>,cursor:string|null,limit:number):{orders:T[];nextCursor:string|null}{
 if(!page||!Array.isArray(page.orders)||page.orders.length>limit||(page.next_cursor!==null&&(typeof page.next_cursor!=='string'||!page.next_cursor.length||page.next_cursor===cursor||!page.orders.length)))throw Error('Chưa thể xác nhận trang đơn hàng tiếp theo. Vui lòng thử lại.');
 const orders=[...previous],seen=new Set(orders.map(x=>x.id));
 for(const item of page.orders){
  if(!item||typeof item.id!=='string'||!item.id.length)throw Error('Dữ liệu đơn hàng chưa hợp lệ. Vui lòng thử lại.');
  if(!seen.has(item.id)){seen.add(item.id);orders.push(item)}
 }
 return {orders,nextCursor:page.next_cursor};
}
/** Stateless across scopes except for the explicitly loaded pages in this
 * instance. Failed "more" keeps the last successful list and exact cursor.
 * No history-count assertion is made from sparse pages. */
export function createOrderHistoryPager<T extends Identified>(publish:(s:HistoryState<T>)=>void,limit=ORDER_PAGE_SIZE){
 let state=initial<T>(),generation=0;
 let fetchPage:((cursor:string|null)=>Promise<OrderPage<T>>)|undefined;
 const set=(next:HistoryState<T>)=>{state=next;publish(next)};
 const cancel=()=>{generation++;fetchPage=undefined};
 const clear=()=>{cancel();set(initial<T>())};
 const errorText=(e:unknown)=>e instanceof Error&&e.message?e.message:'Chưa thể tải đơn hàng. Vui lòng thử lại.';
 async function load(first:boolean){
  const fetch=fetchPage,cursor=first?null:state.nextCursor,token=generation;
  if(!fetch||state.initialPending||state.morePending||(!first&&cursor===null))return;
  set({...state,initialPending:first,initialError:first?'':state.initialError,morePending:!first,moreError:''});
  try{
   const page=await fetch(cursor);if(generation!==token)return;
   const next=mergeOrderPage(first?[]:state.orders,page,cursor,limit);
   set({...state,...next,initialPending:false,morePending:false});
  }catch(e){if(generation===token)set({...state,initialPending:false,morePending:false,...(first?{initialError:errorText(e)}:{moreError:errorText(e)})})}
 }
 return {
  start(fetch:(cursor:string|null)=>Promise<OrderPage<T>>){cancel();fetchPage=fetch;set(initial<T>());return load(true)},
  more:()=>load(false),clear,cancel
 };
}
