<script lang="ts">
 import {untrack} from 'svelte';import {Button} from '../../lib/foundation';import {staff} from './request';
 let {id,disabled=false,onChange}:{id:string;disabled?:boolean;onChange:()=>void}=$props();
 type Status='new'|'hot'|'bestseller'|'';type State={revision:number;status:Exclude<Status,''>|null};
 let status=$state<Status>(''),revision=$state(0),err=$state(''),msg=$state(''),busy=$state(false),loaded=$state(false);
 const route=(key:string)=>'products/'+encodeURIComponent(key)+'/merchandising';
 let seq=0;async function load(key:string){const n=++seq;try{const x=await staff<State>(route(key));if(n===seq){status=x.status??'';revision=x.revision;loaded=true;err='';}}catch(e){if(n===seq)err=(e as Error).message;}}
 $effect(()=>{const k=id;untrack(()=>{void load(k);});});
 async function save(){if(busy)return;busy=true;err='';try{const x=await staff<State>(route(id),'PUT',{revision,status:status||null});revision=x.revision;msg='Đã lưu nhãn sản phẩm.';onChange();}catch(e){err=(e as Error).message;}finally{busy=false;}}
</script>
<section class="panel"><h3>Nhãn trưng bày</h3><p class="muted">Không phải khuyến mãi hay giá giảm. Hiển thị nhãn đã chọn trên thẻ sản phẩm.</p>{#if err}<p role="alert" class="error-msg">{err} <button class="textlink" onclick={()=>load(id)}>Tải lại</button></p>{/if}{#if msg}<p role="status">{msg}</p>{/if}{#if loaded}<label>Nhãn<select disabled={disabled} bind:value={status}><option value="">Không có nhãn</option><option value="new">Mới</option><option value="hot">Nổi bật</option><option value="bestseller">Bán chạy</option></select></label>{#if !disabled}<Button compact variant="secondary" disabled={busy} onclick={save}>Lưu nhãn</Button>{/if}{/if}</section>
