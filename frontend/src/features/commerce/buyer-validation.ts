/** Existing checkout formatting + order lookup's normalized ASCII digit range.
 *  No country-specific prefix or address-length rules are invented. */
export function validBuyerPhone(raw:string):boolean {
  const value=raw.trim();
  const digits=value.replace(/[^0-9]/g,'');
  return value.length<=24 && /^[0-9 +]+$/.test(value) && digits.length>=7 && digits.length<=18;
}
export type BuyerFieldErrors={name:string;email:string;phone:string;address:string;zone:string;service:string;slot:string;assembly:string};
