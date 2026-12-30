import { derived, get, writable } from 'svelte/store';
import { addLine, changeQuantity, sumLines, createOrder, canCancel, canRequestAfterSale } from './domain';
import type { ProductSelection, CartLine, Order, AfterSale } from './domain';
import {purchaseContext,guardOrdinaryCartEdit} from './purchase-context';

type Data = {cart:CartLine[]; orders:Order[]; requests:AfterSale[]};
const STORAGE='grip.commerce.v1';
const empty = ():Data=>({cart:[],orders:[],requests:[]});
const isLine = (v: unknown): v is CartLine => {
  if (typeof v !== 'object' || v === null) return false;
  const o=v as Partial<CartLine>;
  return typeof o.key==='string' && typeof o.id==='string' && typeof o.name==='string' &&
    typeof o.variant==='string' && Number.isSafeInteger(o.price) && o.price!>=0 &&
    Number.isInteger(o.quantity) && o.quantity!>0 && o.quantity!<=99;
};
function decode(raw:string|null):Data {
  if (!raw) return empty();
  try {
    const d=JSON.parse(raw);
    return {
      cart:Array.isArray(d.cart)? d.cart.filter(isLine) : [],
      orders:Array.isArray(d.orders)?d.orders.filter((o:Order)=>o&&typeof o.id==='string'&&
        Array.isArray(o.lines)&&o.lines.every(isLine)&&Number.isSafeInteger(o.total)&&
        ['confirmed','processing','shipping','delivered','cancelled'].includes(o.status)):[],
      requests:Array.isArray(d.requests)?d.requests.filter((r:AfterSale)=>r&&typeof r.id==='string'&&typeof r.orderId==='string'&&typeof r.reason==='string'):[]
    };
  }catch{return empty();}
}
function initial() {try{return typeof window==='undefined'?empty():decode(window.localStorage.getItem(STORAGE));}catch{return empty();}}
const state = writable<Data>(initial());
state.subscribe(v=>{try{if(typeof window!=='undefined')window.localStorage.setItem(STORAGE,JSON.stringify(v));}catch{/* memory-only mode when storage unavailable */}});
if(typeof window!=='undefined')window.addEventListener('storage',e=>{if(e.key===STORAGE)state.set(decode(e.newValue));});
export const cartLines=derived(state,s=>s.cart);
export const cartCount=derived(cartLines,lines=>lines.reduce((n,l)=>n+l.quantity,0));
export const cartSubtotal=derived(cartLines,sumLines);
export const orders=derived(state,s=>s.orders);
export const afterSaleRequests=derived(state,s=>s.requests);
const ordinaryEdit=(edit:()=>void)=>guardOrdinaryCartEdit(get(purchaseContext),edit);
export const addToCart=(p:ProductSelection)=>ordinaryEdit(()=>state.update(s=>({...s,cart:addLine(s.cart,p)})));
export const updateQuantity=(key:string,qty:number)=>ordinaryEdit(()=>state.update(s=>({...s,cart:changeQuantity(s.cart,key,qty)})));
export const removeLine=(key:string)=>ordinaryEdit(()=>state.update(s=>({...s,cart:s.cart.filter(l=>l.key!==key)})));
const ref=(prefix:string)=>prefix+'-'+crypto.randomUUID().slice(0,8).toUpperCase();
/** Local mock adapter: all mutations are synchronous; no real order or payment is sent. */
export function placeMockOrder(delivery:Order['delivery'],fee=0,discount=0,coupon=''):Order {
  let order=createOrder(get(state).cart,delivery,ref('GR'),new Date().toISOString(),fee);
  if(!Number.isSafeInteger(discount)||discount<0||discount>order.subtotal)throw new Error('Ưu đãi không hợp lệ.');
  order={...order,discount,couponCode:coupon,total:order.total-discount};
  state.update(s=>({...s,cart:[],orders:[order,...s.orders]}));return order;
}
export function cancelMockOrder(id:string):void {
  state.update(s=>{
    const o=s.orders.find(x=>x.id===id); if(!o||!canCancel(o))throw new Error('Không thể hủy đơn hàng này.');
    return {...s,orders:s.orders.map(x=>x.id===id?{...x,status:'cancelled'}:x)};
  });
}
export function submitMockAfterSale(orderId:string,lineKey:string,kind:AfterSale['kind'],reason:string,quantity=1):AfterSale {
  const s=get(state), o=s.orders.find(x=>x.id===orderId);
  if(!o||!canRequestAfterSale(o)||!o.lines.some(l=>l.key===lineKey))throw new Error('Sản phẩm không đủ điều kiện gửi yêu cầu.');
  if(!Number.isInteger(quantity)||quantity<1||quantity>(o.lines.find(l=>l.key===lineKey)?.quantity??0))throw new Error('Số lượng không hợp lệ.');
  if(!reason.trim()||reason.trim().length>500)throw new Error('Nhập lý do từ 1 đến 500 ký tự.');
  const previously=s.requests.filter(r=>r.orderId===orderId&&r.lineKey===lineKey).reduce((n,r)=>n+(r.quantity||1),0);
  if(quantity+previously>(o.lines.find(l=>l.key===lineKey)?.quantity??0))throw new Error('Số lượng vượt phần còn có thể yêu cầu.');
  const r:AfterSale={id:ref('AS'),orderId,lineKey,kind,quantity,reason:reason.trim(),createdAt:new Date().toISOString(),status:'submitted'};
  state.update(old=>({...old,requests:[r,...old.requests]}));return r;
}
/** Clear only quantities that were accepted, preserving items added during a request. */
export function consumeCart(submitted:CartLine[]):void {
  const quantities=new Map(submitted.map(l=>[l.key,l.quantity]));
  state.update(s=>({...s,cart:s.cart.map(l=>({...l,quantity:l.quantity-(quantities.get(l.key)??0)})).filter(l=>l.quantity>0)}));
}
/** Explicit, opt-in demo fixture; doesn't change a real customer order or call an API. */
export function addDeliveredExample():string {
  const id='DEMO-GR-001';
  state.update(s=>{
    if(s.orders.some(o=>o.id===id))return s;
    const lines=addLine([],{id:'moc',name:'Ghế băng Mộc',price:3190000,variant:'Sage · chân gỗ'});
    const order={...createOrder(lines,'standard',id,new Date().toISOString()),status:'delivered' as const};
    return {...s,orders:[order,...s.orders]};
  });return id;
}
/** Demo-only operator transitions, never call these in live mode. */
export function updateMockOrderAsAdmin(id:string,status:'shipping'|'delivered'|'cancelled'):void {
  state.update(s=>{
    const o=s.orders.find(o=>o.id===id);
    const next:Partial<Record<Order['status'],Order['status'][]>>={confirmed:['shipping','cancelled'],processing:['shipping','cancelled'],shipping:['delivered']};
    if(!o||!next[o.status]?.includes(status))throw new Error('Chuyển trạng thái đơn không hợp lệ.');
    return {...s,orders:s.orders.map(x=>x.id===id?{...x,status}:x)};
  });
}
export function updateMockAfterSaleAsAdmin(id:string,status:'approved'|'closed'):void {
  state.update(s=>{
    const r=s.requests.find(r=>r.id===id);
    if(!r||!((r.status==='submitted'&&status==='approved')||(r.status==='approved'&&status==='closed')))throw new Error('Chuyển trạng thái yêu cầu không hợp lệ.');
    return {...s,requests:s.requests.map(x=>x.id===id?{...x,status}:x)};
  });
}
export function replaceCart(items: ProductSelection[]):void {
  const next=items.reduce<CartLine[]>((xs,p)=>addLine(xs,p),[]);
  state.update(s=>({...s,cart:next}));
}
