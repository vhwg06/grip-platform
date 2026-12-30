/** Shopper-safe ProductModel measurement projection; optional and separate
 * from fixed attributes, selected SKU, inventory and selling Pack. */
export type OverallLength={value:number;unit:'mm'};
export type ProductMeasurements={overallLength:OverallLength|null};
export function overallLengthText(measurements?:ProductMeasurements|null):string|null{
 const v=measurements?.overallLength;
 return v&&typeof v.value==='number'&&Number.isFinite(v.value)&&v.value>=0&&v.unit==='mm'?String(v.value)+' mm':null;
}
