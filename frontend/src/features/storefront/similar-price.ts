/** An authoritative starting price is separate from the selected/default selling price.
 * The default is itself in the public-ready set, so the minimum cannot exceed it. */
export function validatedStartingPrice(value:unknown,defaultPrice:number,variantCount?:number):number|undefined{
 if(typeof value!=='number'||!Number.isSafeInteger(value)||value<=0||!Number.isSafeInteger(defaultPrice)||defaultPrice<=0||value>defaultPrice)return;
 if(variantCount!==undefined&&(!Number.isSafeInteger(variantCount)||variantCount<1||(variantCount===1&&value!==defaultPrice)))return;
 return value;
}
export function similarPriceDisplay(defaultPrice:number,startingPrice:unknown,variantCount?:number):{amount:number;kind:'starting'|'default'|'exact'}{
 const minimum=validatedStartingPrice(startingPrice,defaultPrice,variantCount);
 if(variantCount===1)return {amount:defaultPrice,kind:'exact'};
 return minimum===undefined?{amount:defaultPrice,kind:'default'}:{amount:minimum,kind:'starting'};
}
