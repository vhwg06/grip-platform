import type {ApiLine} from './api';
export interface HistoricalAllocation {line_id:string;quantity:number}

/** Group allocation quantities and labels come only from the immutable
 * purchased line referred to by line_id, never the current Catalog. */
export function historicalAllocationLabel(items:readonly ApiLine[],allocation:HistoricalAllocation):string{
 const line=items.find(l=>l.line_id===allocation.line_id);
 if(!line)return 'Chi tiết dòng sản phẩm đã mua chưa khả dụng × '+allocation.quantity;
 const choice=line.variant_label?.trim()||(line.variant_id?'Biến thể: '+line.variant_id:'');
 const sku=line.sku?.trim();
 const pack=line.pack?.trim();
 const parts=[line.name,choice,sku?'SKU: '+sku:''];
 if(pack&&!choice.includes(pack))parts.push(pack);
 return parts.filter(Boolean).join(' · ')+' × '+allocation.quantity;
}
