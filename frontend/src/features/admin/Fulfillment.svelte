<script lang="ts">
 import {untrack} from 'svelte';import {Button,StatusBadge} from '../../lib/foundation';import {staff} from './request';
 type Line={line_id?:string;name:string};type Group={id:string;label:string;method:string;slot:string;status:string;version:number;allocations:{line_id:string;quantity:number}[];events:{event:string;slot:string;created_at:string}[]};
 type Data={groups:Group[];history:{status:string;created_at:string}[]};
 let {id,status,lines=[],readOnly=false,refresh}:{id:string;status:string;lines?:Line[];readOnly?:boolean;refresh?:()=>void}=$props();
 let d=$state<Data>({groups:[],history:[]}),loading=$state(false),busy=$state(false),err=$state(''),msg=$state(''),gid=$state(''),act=$state(''),qty=$state<Record<string,number>>({});
 const labels:Record<string,string>={preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng nhận',completed:'Hoàn thành',cancelled:'Đã hủy',created:'Đã tạo',split:'Đã tách nhóm',rescheduled:'Đã đổi lịch',pending:'Chờ xác nhận',confirmed:'Đã xác nhận',shipping:'Đang giao',delivered:'Đã giao'};
 let seq=0;
 async function load(key:string){const n=++seq;loading=true;err='';gid='';try{const v=await staff<Data>('orders/'+encodeURIComponent(key)+'/fulfillment');if(n===seq)d=v;}catch(e){if(n===seq)err=(e as Error).message;}finally{if(n===seq)loading=false;}}
 $effect(()=>{const key=id;untrack(()=>{void load(key);});});
 const lineName=(key:string)=>lines.find(x=>x.line_id===key)?.name||key;
 function next(g:Group){if(!['pending','confirmed','shipping'].includes(status))return '';return g.status==='preparing'?(g.method==='pickup'?'ready':'in_transit'):['in_transit','ready'].includes(g.status)?'completed':'';}
 function choose(g:Group,a:string){gid=g.id;act=a;qty={};err='';msg='';}
 async function apply(g:Group){if(busy||gid!==g.id)return;const split=act==='split';const items=g.allocations.filter(a=>qty[a.line_id]>0).map(a=>({line_id:a.line_id,quantity:qty[a.line_id]}));
 if(split&&(!items.length||items.some(x=>!Number.isSafeInteger(x.quantity)||x.quantity>g.allocations.find(y=>y.line_id===x.line_id)!.quantity)||items.reduce((n,a)=>n+a.quantity,0)>=g.allocations.reduce((n,a)=>n+a.quantity,0))){err='Chọn số lượng hợp lệ và giữ ít nhất một sản phẩm trong nhóm gốc.';return;}
 busy=true;err='';try{d=await staff<Data>('orders/'+encodeURIComponent(id)+'/fulfillments/'+encodeURIComponent(g.id)+'/'+(split?'split':'transition'),'POST',{version:g.version,...(split?{items}:{status:act})});gid='';msg='Đã cập nhật nhóm giao nhận.';refresh?.();}catch(e){err=(e as Error).message;}finally{busy=false;}}
</script>
<section class="panel"><h2>Nhóm giao nhận</h2>{#if err}<p class="error-msg" role="alert">{err} <button class="textlink" onclick={()=>load(id)}>Tải lại</button></p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if loading}<p role="status">Đang tải nhóm giao nhận…</p>{:else}{#each d.groups as g,i (g.id)}<article class="variant"><h3>Nhóm {i+1} · {g.label}</h3><StatusBadge>{labels[g.status]??g.status}</StatusBadge><p>Lịch hẹn: {g.slot}</p>{#each g.allocations as a}<p>{lineName(a.line_id)} × {a.quantity}</p>{/each}
<details><summary>Lịch sử nhóm</summary>{#each g.events as e}<p>{labels[e.event]??e.event} · {new Date(e.created_at).toLocaleString('vi-VN')}</p>{/each}</details>
{#if !readOnly}<div class="actions">{#if g.status==='preparing'&&['pending','confirmed'].includes(status)&&g.allocations.reduce((n,a)=>n+a.quantity,0)>1}<Button compact variant="secondary" onclick={()=>choose(g,'split')}>Tách nhóm</Button>{/if}{#if next(g)}<Button compact variant="secondary" onclick={()=>choose(g,next(g))}>{labels[next(g)]}</Button>{/if}</div>
{#if gid===g.id}<div class="preview"><h3>{act==='split'?'Tách sản phẩm sang nhóm mới':'Xác nhận: '+labels[act]}</h3>{#if act==='split'}{#each g.allocations as a}<label>{lineName(a.line_id)} · tối đa {a.quantity}<input type="number" min="0" max={a.quantity} step="1" bind:value={qty[a.line_id]}/></label>{/each}{/if}<div class="actions"><Button compact disabled={busy} onclick={()=>apply(g)}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>gid=''}>Hủy</Button></div></div>{/if}{/if}</article>{:else}<p>Chưa có nhóm giao nhận.</p>{/each}
<details><summary>Lịch sử đơn hàng</summary>{#each d.history as h}<p>{labels[h.status]??h.status} · {new Date(h.created_at).toLocaleString('vi-VN')}</p>{/each}</details>{/if}</section>
