<script lang="ts">
 import {onMount} from 'svelte';import {isLive,apiBase} from '../../lib/api-config';import {Input,Button} from '../../lib/foundation';import Products from './Products.svelte';
 import {createAdminApi,ApiError} from './adminApi';import Workbench from './Workbench.svelte';import {areas,type Area} from './workbench';import Operations from './Operations.svelte';
 import BusinessAdmin from './BusinessAdmin.svelte';import Promotions from './Promotions.svelte';import LiveReviews from './LiveReviews.svelte';import MembershipAdmin from './MembershipAdmin.svelte';
 import References from './References.svelte';
 import StaffAccess from './StaffAccess.svelte';
 import LiveAccounts from './LiveAccounts.svelte';import {staff} from './request';import './admin.css';
 let {path}:{path:string}=$props();const api=createAdminApi(apiBase);let checked=$state(!isLive),authenticated=$state(!isLive),loading=$state(false),gateError=$state(''),token=$state(''),staffEmail=$state(''),staffPassword=$state(''),tokenMode=$state(false),staffRole=$state('admin');
 const parts=$derived(path.split('?')[0].split('/').filter(Boolean)),area=$derived(parts[1]||'products'),id=$derived(decode(parts[2]||''));
 const nav=[['products','Sản phẩm'],['references','Danh mục & thuộc tính'],['promotions','Khuyến mãi'],['orders','Đơn hàng'],['checkout','Checkout'],['aftersales','Hậu mãi'],['business','Business Solutions'],['customers','Khách hàng'],['membership','Doanh nghiệp'],['reviews','Đánh giá'],['content','Nội dung'],['access','Quyền truy cập']];
 function decode(x:string){try{return decodeURIComponent(x);}catch{return x;}}
 async function check(){if(!isLive)return;checked=false;gateError='';try{const s=await staff<{role:string}>('session');staffRole=s.role;authenticated=true;window.dispatchEvent(new Event('grip-staff-session-changed'));if(s.role==='support'&&area!=='customers')location.hash='/admin/customers';}catch(e){authenticated=false;window.dispatchEvent(new Event('grip-staff-session-changed'));if(!(e instanceof ApiError&&e.status===401))gateError=(e as Error).message;}finally{checked=true;}}
 async function login(){if(loading||tokenMode&&!token.trim()||!tokenMode&&(!staffEmail.trim()||!staffPassword))return;loading=true;gateError='';try{if(tokenMode)await api.login(token);else await staff('session','POST',{email:staffEmail.trim(),password:staffPassword});await check();}catch(e){gateError=(e as Error).message;}finally{token='';staffPassword='';loading=false;}}
 async function logout(){loading=true;try{await api.logout();authenticated=false;window.dispatchEvent(new Event('grip-staff-session-changed'));}catch(e){gateError=(e as Error).message;}finally{loading=false;}}
 onMount(()=>{void check();});
</script>
{#if !checked}<section class="admin-access"><h1>Quản trị</h1><p role="status">Đang kiểm tra phiên quản trị…</p></section>
{:else if !authenticated}<section class="admin-access"><h1>Đăng nhập quản trị</h1><p>Phiên này chỉ dành cho người vận hành.</p>{#if gateError}<p role="alert" class="error-msg">{gateError}</p>{/if}
<form onsubmit={(e)=>{e.preventDefault();void login();}}>{#if tokenMode}<Input type="password" autocomplete="current-password" label="Mã truy cập quản trị" required bind:value={token}/>{:else}<Input label="Email quản trị" type="email" required autocomplete="username" bind:value={staffEmail}/><Input label="Mật khẩu quản trị" type="password" required autocomplete="current-password" bind:value={staffPassword}/>{/if}<Button variant="ghost" onclick={()=>{tokenMode=!tokenMode;token="";staffPassword="";}}>{tokenMode?"Đăng nhập bằng email":"Dùng mã thiết lập quản trị"}</Button><Button disabled={loading} type="submit">Đăng nhập</Button></form></section>
{:else}
{#snippet adminTools()}
<div class="admin-mode">{#if isLive}Phiên quản trị <button onclick={logout} disabled={loading}>Đăng xuất</button>{:else}Dữ liệu demo trên thiết bị này{/if}</div>
<nav class="admin-navigation" aria-label="Nghiệp vụ quản trị">{#each nav.filter(([key])=>!isLive||staffRole==='admin'||key==='customers') as [key,label]}<a href={'#/admin/'+key} aria-current={area===key?'page':undefined}>{label}</a>{/each}</nav>
{/snippet}
{#if area==='business'||area==='products'}<details class="business-tools"><summary>Menu quản trị</summary>{@render adminTools()}</details>{:else}{@render adminTools()}{/if}
{#if gateError}<p role="alert">{gateError}</p>{/if}
{#if isLive&&staffRole==='support'&&area!=='customers'}<section class="admin-page"><h1>Không có quyền truy cập</h1><p>Nhân viên hỗ trợ chỉ được xem hồ sơ khách hàng.</p><a href="#/admin/customers">Xem khách hàng</a></section>
{:else if area==='products'}<Products {path} live={isLive} {api} unauthorized={()=>{authenticated=false;window.dispatchEvent(new Event('grip-staff-session-changed'));}}/>
{:else if area==='references'}<References {id}/>
{:else if area==='promotions'}<Promotions {id}/>
{:else if area==='business'}<BusinessAdmin {id}/>
{:else if area==='orders'||area==='checkout'||area==='aftersales'}<Operations {area} {id}/>
{:else if area==='access'&&isLive}<StaffAccess {id}/>
{:else if area==='customers'&&isLive}<LiveAccounts {id} {area} {staffRole}/>
{:else if area==='reviews'&&isLive}<LiveReviews/>
{:else if area==='membership'&&isLive}<MembershipAdmin {id}/>
{:else if area==='membership'&&!isLive}<section class="admin-page"><a class="back" href="#/admin/products">← Sản phẩm</a><h1>Hồ sơ doanh nghiệp</h1><p>Danh sách thành viên dùng dữ liệu từ API quản trị. Mở chế độ live để tra cứu.</p></section>
{:else if Object.hasOwn(areas,area)&&!isLive}<Workbench area={area as Area} {id}/>
{:else}<section class="admin-page"><a class="back" href="#/admin/products">← Sản phẩm</a><h1>{Object.hasOwn(areas,area)?areas[area as Area].title:'Không tìm thấy màn hình'}</h1><p>{isLive&&Object.hasOwn(areas,area)?'API cho nghiệp vụ này chưa được kết nối. Không có thao tác nào được thực hiện.':'Đường dẫn quản trị không hợp lệ.'}</p></section>{/if}
{/if}

<style>.business-tools{max-width:1440px;margin:auto;padding:0 clamp(24px,4.45vw,64px);background:var(--surface);color:var(--muted);font:var(--label)}.business-tools summary{cursor:pointer;text-align:right;padding:7px 0;color:var(--accent)}.business-tools :global(.admin-navigation){padding:8px 0;gap:8px 16px}.business-tools :global(.admin-mode){padding:4px 0}</style>
