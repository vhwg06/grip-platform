<script lang="ts">
 import {onMount,untrack} from 'svelte';import {staff} from './request';import {Input,StatusBadge} from '../../lib/foundation';
 let {id=''}:{id?:string}=$props();type B={id:string;name:string;status:string;member_count?:number};type D={business:B;members?:{id?:string;name?:string;display_name?:string;role:string}[]};
 // Staff display only: business-member roles are not internal GRIP staff permissions.
 const businessStatus=(status:string)=>status==='active'?'Hoạt động':status==='inactive'?'Ngừng hoạt động':'Chưa rõ trạng thái';
 const businessRole=(role:string)=>role==='owner'?'Chủ sở hữu':role==='admin'?'Quản trị viên':role==='member'?'Thành viên':'Vai trò chưa xác định';
 let rows=$state<B[]>([]),detail=$state<D|null>(null),q=$state(''),error=$state(''),ready=$state(false),loading=$state(false);let seq=0;
 async function load(k:string){const n=++seq;loading=true;error='';detail=null;try{if(k){const d=await staff<D>('membership/businesses/'+encodeURIComponent(k));if(n===seq)detail=d;}else{const r=await staff<B[]>('membership/businesses');if(n===seq)rows=r;}}catch(e){error=(e as Error).message;}finally{if(n===seq)loading=false;}}
 onMount(()=>{ready=true;});$effect(()=>{const k=id;if(ready)untrack(()=>{void load(k);});});
</script>
<div class="admin-page"><a class="back" href={id?'#/admin/membership':'#/admin/products'}>← {id?'Doanh nghiệp':'Sản phẩm'}</a><h1>{detail?.business.name||'Doanh nghiệp'}</h1>{#if detail}<StatusBadge>{businessStatus(detail.business.status)}</StatusBadge>{/if}<p class="muted">Hồ sơ doanh nghiệp và thành viên · chỉ đọc</p>
{#if error}<p role="alert" class="error-msg">{error}</p>{/if}{#if loading}<p>Đang tải…</p>{:else if !id}<Input label="Tìm doanh nghiệp" type="search" placeholder="Tên doanh nghiệp" bind:value={q}/>{#each rows.filter(b=>b.name.toLowerCase().includes(q.toLowerCase())) as b}<article class="queue-row"><div><a class="row-name" href={'#/admin/membership/'+b.id}>{b.name}</a><small>{b.member_count??0} thành viên</small></div><StatusBadge>{businessStatus(b.status)}</StatusBadge><a href={'#/admin/membership/'+b.id}>Chi tiết</a></article>{:else}<p class="empty">Không có doanh nghiệp phù hợp.</p>{/each}
{:else if detail}<section class="panel"><h2>Thành viên</h2>{#each detail.members||[] as m}<p>{m.display_name||m.name||'Thành viên'} · {businessRole(m.role)}</p>{:else}<p class="muted">Không có thành viên để hiển thị.</p>{/each}</section>{/if}</div>
