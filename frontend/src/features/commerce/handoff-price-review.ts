import type {QuoteSnapshot,HandoffQuotedLine} from './checkout-state';

type HandoffPriceSnapshot=Pick<QuoteSnapshot,'handoff'|'lines'>;
type HandoffPriceChange={key:string;name:string;variantLabel:string;quotedUnitVnd:number;currentUnitVnd:number};
const nonblank=(value:unknown):value is string=>typeof value==='string'&&value.trim().length>0;
const vnd=(value:unknown):value is number=>typeof value==='number'&&Number.isSafeInteger(value)&&value>=0;
const quantity=(value:unknown):value is number=>typeof value==='number'&&Number.isSafeInteger(value)&&value>0;
function selectionKey(row:Pick<HandoffQuotedLine,'product_id'|'variant_id'>):string|undefined {
 if(!row||!nonblank(row.product_id)||!nonblank(row.variant_id))return;
 return JSON.stringify([row.product_id,row.variant_id]);
}

/** Explain only price changes proven by the existing accepted handoff lines
 * and the current bound quote. These base unit prices are not promotional
 * totals and this projection never changes quote arithmetic or consent. */
export function handoffUnitPriceChanges(
 snapshot:HandoffPriceSnapshot|null|undefined,bound:boolean
):HandoffPriceChange[]|undefined {
 if(!bound||snapshot?.handoff?.revalidation_required!==true)return;
 const quoted=snapshot.handoff.lines,current=snapshot.lines;
 if(!Array.isArray(quoted)||!Array.isArray(current)||!quoted.length||quoted.length!==current.length)return;
 const original=new Map<string,HandoffQuotedLine>();
 for(const line of quoted){
  const key=selectionKey(line);
  if(!key||original.has(key)||!quantity(line.quantity)||!vnd(line.quoted_unit_price_vnd))return;
  original.set(key,line);
 }
 const seen=new Set<string>(),changes:HandoffPriceChange[]=[];
 for(const line of current){
  const key=selectionKey(line);
  if(!key||seen.has(key)||!quantity(line.quantity)||!vnd(line.unit_price_vnd)||
   !nonblank(line.name)||typeof line.variant_label!=='string')return;
  const agreed=original.get(key);
  if(!agreed||agreed.quantity!==line.quantity)return;
  seen.add(key);
  if(agreed.quoted_unit_price_vnd!==line.unit_price_vnd)changes.push({
   key,name:line.name,variantLabel:line.variant_label,
   quotedUnitVnd:agreed.quoted_unit_price_vnd,currentUnitVnd:line.unit_price_vnd
  });
 }
 return changes;
}
