/** Only the backend-derived per-Variant readiness is authoritative here.
 * Neither the lifecycle badge, price nor inventory can substitute for it. */
export function variantSaleReadinessLabel(value?:boolean):string{
 if(value===true)return 'Đủ điều kiện bán';
 if(value===false)return 'Chưa đủ điều kiện bán';
 return 'Chưa có kết quả kiểm tra';
}
