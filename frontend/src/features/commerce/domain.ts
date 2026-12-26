/** Values are integer Vietnamese đồng. No card data is accepted by these types. */
export interface ProductSelection {
  id: string;
  name: string;
  price: number;
  variant?: string; variantId?:string; configuration?:string; pack?:string;
  image?: string;
  quantity?: number;
}
export interface CartLine {
  key: string; id: string; name: string; price: number; quantity: number;
  variant: string; variantId?:string; configuration?:string; pack?:string; image?: string;
}
export type OrderStatus = 'confirmed' | 'processing' | 'shipping' | 'delivered' | 'cancelled';
export type RequestStatus = 'submitted' | 'approved' | 'closed';
export interface Order {
  id: string; createdAt: string; status: OrderStatus; lines: CartLine[];
  subtotal: number; deliveryFee: number; total: number; discount?:number; couponCode?:string;
  payment: 'cod'; delivery: 'standard' | 'pickup';
}
export interface AfterSale {
  id: string; orderId: string; lineKey: string;
  kind: 'return' | 'exchange'; quantity?:number; reason: string; createdAt: string; status: RequestStatus;
}
export const MAX_QUANTITY = 99;
export const normalizeQuantity = (n: number) =>
  Math.min(MAX_QUANTITY, Math.max(1, Number.isFinite(n) ? Math.floor(n) : 1));
export const lineKey = (id: string, variant = '', configuration='', pack='') => JSON.stringify([id, variant, configuration, pack]);
export const sumLines = (lines: readonly CartLine[]) => lines.reduce((sum, l) => sum + l.quantity * l.price, 0);
export function money(value: number): string {
  return new Intl.NumberFormat('vi-VN', {style:'currency',currency:'VND',maximumFractionDigits:0}).format(value);
}
export function addLine(lines: readonly CartLine[], p: ProductSelection): CartLine[] {
  if (!p.id?.trim() || !p.name?.trim() || !Number.isSafeInteger(p.price) || p.price < 0) {
    throw new Error('Thông tin sản phẩm không hợp lệ.');
  }
  const key = lineKey(p.id, p.variantId ?? p.variant, p.configuration, p.pack);
  const qty = normalizeQuantity(p.quantity ?? 1);
  const exists = lines.some(l => l.key === key);
  return exists ? lines.map(l => l.key === key ? {...l, price:p.price, quantity:normalizeQuantity(l.quantity + qty)} : l)
    : [...lines, {key, id:p.id, name:p.name, price:p.price, quantity:qty, variant:p.variant ?? '', variantId:p.variantId, configuration:p.configuration, pack:p.pack, ...(p.image ? {image:p.image} : {})}];
}
export function changeQuantity(lines: readonly CartLine[], key: string, qty: number): CartLine[] {
  return lines.map(l => l.key === key ? {...l,quantity:normalizeQuantity(qty)} : l);
}
export function createOrder(lines: readonly CartLine[], delivery: Order['delivery'], id: string, now: string, deliveryFee=0): Order {
  if (!lines.length) throw new Error('Giỏ hàng đang trống.');
  if (!Number.isSafeInteger(deliveryFee) || deliveryFee < 0) throw new Error('Phí giao hàng không hợp lệ.');
  const subtotal = sumLines(lines);
  return {id, createdAt:now, status:'confirmed', lines:lines.map(l=>({...l})), subtotal,
    deliveryFee, total:subtotal+deliveryFee, payment:'cod', delivery};
}
export function canCancel(order: Order): boolean {return order.status === 'confirmed' || order.status === 'processing';}
export function canRequestAfterSale(order: Order): boolean {return order.status === 'delivered';}
