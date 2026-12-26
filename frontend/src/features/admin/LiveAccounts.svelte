<script lang="ts">
 import {onMount,untrack} from 'svelte';import {staff} from './request';import {Input,Button,StatusBadge} from '../../lib/foundation';
 type Profile={id:string;email:string;display_name:string;phone:string;status:string;addresses?:{id:string;label?:string;address?:string;address_line?:string;is_primary?:boolean}[]};
 type Principal={actor_id:string;role:string;source:string;mutable:boolean};
 let {id='',area,staffRole}:{id?:string;area:'customers'|'access';staffRole:string}=$props();
 let value=$state<Profile|null>(null),rows=$state<Profile[]>([]),roles=$state<Principal[]>([]),name=$state(''),phone=$state(''),q=$state(''),filter=$state(''),edit=$state(false),confirm=$state(false),busy=$state(false),error=$state(''),notice=$state(''),ready=$state(false);let generation=0;
 let canEdit=$derived(staffRole==='admin'),visible=$derived(rows.filter(p=>!filter||p.status===filter));
 async function load(){const n=++generation;busy=true;error='';edit=false;confirm=false;value=null;try{
 if(area==='access'){const v=await staff<Principal[]>('principals');if(n===generation)roles=v;}
 else if(id){const v=await staff<Profile>('accounts/'+encodeURIComponent(id));if(n===generation){value=v;name=v.display_name;phone=v.phone||'';}}
 else {const v=await staff<Profile[]>('accounts?q='+encodeURIComponent(q));if(n===generation)rows=v;}
 }catch(e){if(n===generation)error=(e as Error).message;}finally{if(n===generation)busy=false;}}
 onMount(()=>{ready=true;});$effect(()=>{const k=id,a=area;if(ready)untrack(()=>{q='';void load();});});
 async function save(status=false){if(!value||!canEdit||busy)return;busy=true;error='';try{value=await staff<Profile>('accounts/'+encodeURIComponent(id)+(status?'/status':''),'PATCH',status?{status:value.status==='active'?'disabled':'active'}:{display_name:name,phone});edit=false;confirm=false;notice='Đã cập nhật tài khoản.';}catch(e){error=(e as Error).message;}finally{busy=false;}}
</script>
<div class="admin-page"><a class="back" href={id?'#/admin/customers':'#/admin/products'}>← {id?'Khách hàng':'Sản phẩm'}</a><h1>{area==='access'?'Quyền truy cập quản trị':id?value?.display_name||'Hồ sơ khách hàng':'Khách hàng'}</h1>
{#if error}<p class="error-msg" role="alert">{error}</p>{/if}{#if notice}<p class="success-msg" role="status">{notice}</p>{/if}
{#if area==='access'}<p class="muted">Tài khoản vận hành được cấu hình ngoài giao diện. Danh sách chỉ đọc.</p>{#each roles as r}<article class="queue-row"><b>{r.actor_id}</b><StatusBadge>{r.role==='admin'?'Quản trị':'Hỗ trợ'}</StatusBadge></article>{/each}
{:else if !id}<form class="filter-bar" onsubmit={(e)=>{e.preventDefault();void load();}}><Input hideLabel label="Tìm khách hàng" type="search" bind:value={q} placeholder="Tìm theo tên, email hoặc điện thoại"/><label><span class="grip-sr">Trạng thái</span><select bind:value={filter}><option value="">Tất cả</option><option value="active">Hoạt động</option><option value="disabled">Đã vô hiệu hóa</option></select></label><Button compact type="submit" disabled={busy}>Tìm kiếm</Button></form>
 {#each visible as p}<article class="queue-row"><div><a class="row-name" href={'#/admin/customers/'+p.id}>{p.display_name}</a><small>{p.email}</small></div><StatusBadge>{p.status==='active'?'Hoạt động':'Đã vô hiệu hóa'}</StatusBadge><a href={'#/admin/customers/'+p.id}>Xem hồ sơ</a></article>{:else}<p class="empty">{busy?'Đang tải…':'Không tìm thấy khách hàng.'}</p>{/each}
{:else if value}<section class="panel"><h2>Thông tin tài khoản</h2><p>{value.email} · {value.status==='active'?'Hoạt động':'Đã vô hiệu hóa'}</p>
 {#if edit}<form onsubmit={(e)=>{e.preventDefault();void save();}}><div class="form-grid"><Input required label="Tên hiển thị" bind:value={name}/><Input label="Điện thoại" bind:value={phone}/></div><div class="actions"><Button compact type="submit" disabled={busy}>Lưu</Button><Button compact variant="ghost" onclick={()=>edit=false}>Hủy</Button></div></form>
 {:else}<p>{value.phone||'Chưa có số điện thoại.'}</p>{#if canEdit}<div class="actions"><Button compact variant="secondary" onclick={()=>edit=true}>Chỉnh sửa</Button><Button compact variant="secondary" onclick={()=>confirm=true}>{value.status==='active'?'Vô hiệu hóa':'Kích hoạt lại'}</Button></div>{/if}{/if}
 {#if confirm}<div class="confirmation"><p>Thay đổi trạng thái có thể làm hết hạn phiên đăng nhập của khách hàng.</p><Button compact disabled={busy} onclick={()=>save(true)}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>confirm=false}>Hủy</Button></div>{/if}
 <h3>Địa chỉ giao hàng đã lưu</h3>{#each value.addresses||[] as a}<p>{a.label||'Địa chỉ'} · {a.address||a.address_line||''} {a.is_primary?'· mặc định':''}</p>{:else}<p class="muted">Chưa có địa chỉ.</p>{/each}</section>{:else}<p>{busy?'Đang tải…':'Không tìm thấy tài khoản.'}</p>{/if}</div>
