type SharedSelection={product_id:string;variant_id:string};
type PublicProjection={id:string;variants:readonly {id:string}[]};

/** A recipient saves a currently projected item into their own default list;
 * preserve the exact shared reference and never target the source list. */
export function sharedRecipientSavePath(selection:SharedSelection,product?:PublicProjection):string|undefined{
 if(!selection.product_id||!product||product.id!==selection.product_id)return;
 if(selection.variant_id&&!product.variants.some(v=>v.id===selection.variant_id))return;
 return '/engagement/lists/default/items/'+encodeURIComponent(selection.product_id)+(selection.variant_id?'?variant_id='+encodeURIComponent(selection.variant_id):'');
}
