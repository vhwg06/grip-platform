import {get,writable} from 'svelte/store';
import {LIVE,api,ApiError} from './api';
import {viewer,refreshViewer,localReturnPath} from './session';
import {demoSelections,removeDemoSelection} from './cart-save';
import {saveValue} from './storage';
type Selection={productId:string;variantId:string};
type DefaultList={id:string;selections:{product_id:string;variant_id:string}[]};
const pendingKey='grip:v1:pending-exact-save';
export const savedSelections=writable<Selection[]>([]);
if(!LIVE)demoSelections.subscribe(items=>savedSelections.set(items));
const selected=(p:string,v:string)=>get(savedSelections).some(s=>s.productId===p&&s.variantId===v);

export async function refreshSavedSelections(){
 if(!LIVE){savedSelections.set(get(viewer)?get(demoSelections):[]);return}
 try{const rows=await api<DefaultList[]>('/engagement/lists');savedSelections.set((rows.find(r=>r.id==='default')?.selections??[]).filter(s=>s.variant_id).map(s=>({productId:s.product_id,variantId:s.variant_id})))}
 catch(e){if(e instanceof ApiError&&e.status===401){savedSelections.set([]);return}throw e}
}
function remember(p:string,v:string){
 const back=localReturnPath(location.hash.slice(1));
 try{sessionStorage.setItem(pendingKey,JSON.stringify({p,v,back,at:Date.now()}))}catch{throw Error('Đăng nhập rồi thử lại để lưu lựa chọn này.')}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
}
async function mutate(p:string,v:string,remove:boolean){
 if(LIVE){await api('/engagement/lists/default/items/'+encodeURIComponent(p)+'?variant_id='+encodeURIComponent(v),remove?'DELETE':'PUT');await refreshSavedSelections()}
 else if(remove)removeDemoSelection(p,v);
 else demoSelections.update(items=>{const next=items.some(x=>x.productId===p&&x.variantId===v)?items:[...items,{productId:p,variantId:v}];saveValue('grip:v1:demo-saved-selections',next);return next});
}
export async function toggleSavedSelection(productId:string,variantId:string){
 if(!productId||!variantId)throw Error('Vui lòng chọn đầy đủ biến thể.');
 try{if(!await refreshViewer()){remember(productId,variantId);return};await refreshSavedSelections();await mutate(productId,variantId,selected(productId,variantId));}
 catch(e){if(e instanceof ApiError&&e.status===401){remember(productId,variantId);return}throw e}
}
export async function resumeSavedSelection(back:string){try{const raw=sessionStorage.getItem(pendingKey);sessionStorage.removeItem(pendingKey);if(!raw)return;
 const item=JSON.parse(raw);if(item.back!==back||typeof item.p!=='string'||typeof item.v!=='string'||typeof item.at!=='number'||item.at>Date.now()||Date.now()-item.at>900000)return;
 await mutate(item.p,item.v,false);
 }catch(e){if(e instanceof SyntaxError)return;throw e}}
