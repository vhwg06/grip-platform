import type {ApiOrder,ApiReturn,ApiCase,OrderService} from './api';

export interface AftersalesCaseIndex {returns:ApiReturn[];support:ApiCase[]}

/** The case index has its own published read contracts; it does not require
 * materializing the account's entire, unrelated Order history. */
export async function readAftersalesCaseIndex(api:Pick<OrderService,'returns'|'cases'>):Promise<AftersalesCaseIndex>{
 const [returns,support]=await Promise.all([api.returns(),api.cases()]);
 return {returns,support};
}

/** Resolve the source Order reference supplied by the matched existing case,
 * never infer it from a history page or substitute another Order. */
export async function readAftersalesCaseSource(orderId:string,read:(id:string)=>Promise<ApiOrder>):Promise<ApiOrder>{
 if(!orderId)throw Error('Hồ sơ chưa có mã đơn hàng nguồn.');
 const order=await read(orderId);
 if(order?.id!==orderId)throw Error('Chưa xác nhận được đơn hàng nguồn của hồ sơ.');
 return order;
}
