/** PDP quantity range guard shared by purchase gating and its feedback.
 * Number inputs may be undefined while empty; the two violations are independent
 * so fractional values above the limit still retain both existing reasons. */
export function purchaseQuantityValidity(quantity:number|undefined,limit:number):{invalid:boolean;overLimit:boolean}{
 return {
  invalid:typeof quantity!=='number'||!Number.isInteger(quantity)||quantity<1,
  overLimit:typeof quantity==='number'&&quantity>limit,
 };
}
