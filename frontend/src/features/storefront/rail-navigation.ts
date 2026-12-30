/** Fractional scroll positions at the ends should not leave a phantom rail arrow. */
export function categoryRailAvailability(scrollLeft:number,clientWidth:number,scrollWidth:number){
 const end=Math.max(0,scrollWidth-clientWidth);
 if(clientWidth<=0||end<=1)return {back:false,forward:false};
 return {back:scrollLeft>1,forward:scrollLeft<end-1};
}
