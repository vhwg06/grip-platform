type Selection={product_id:string;variant_id:string};
type PublicProduct={id:string;defaultVariantId:string;variants:readonly {id:string;available?:boolean}[]};
type SourceList={id:string;selections:readonly Selection[]};

/** Match the current public-ready Catalog membership policy, not stock or cart eligibility.
 * Model-only references require a ready default but must stay model-only when saved. */
export function canAssignSavedSelection(selection:Selection,product?:PublicProduct):boolean{
 if(!selection.product_id||!product||product.id!==selection.product_id)return false;
 const variantId=selection.variant_id||product.defaultVariantId;
 return !!variantId&&product.variants.some(v=>v.id===variantId);
}

/** The action must still refer to the current linked owner list and an owned destination. */
export function canAssignOwnerSavedSelection(selection:Selection,product:PublicProduct|undefined,sourceId:string|undefined,source:SourceList|undefined,dest:string,ownedLists:readonly {id:string}[]):boolean{
 return !!sourceId&&!!source&&source.id===sourceId&&!!dest&&dest!==sourceId
  &&ownedLists.some(l=>l.id===sourceId)&&ownedLists.some(l=>l.id===dest)
  &&source.selections.some(s=>s.product_id===selection.product_id&&s.variant_id===selection.variant_id)
  &&canAssignSavedSelection(selection,product);
}
