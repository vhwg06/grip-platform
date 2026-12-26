<script lang="ts">
 import {onMount} from 'svelte';import {isLive,apiBase} from '../../lib/api-config';import {Input,Button} from '../../lib/foundation';import Products from './Products.svelte';
 import {createAdminApi,ApiError} from './adminApi';import Workbench from './Workbench.svelte';import {areas,type Area} from './workbench';import Operations from './Operations.svelte';
 import BusinessAdmin from './BusinessAdmin.svelte';import Promotions from './Promotions.svelte';import LiveReviews from './LiveReviews.svelte';import MembershipAdmin from './MembershipAdmin.svelte';
 import References from './References.svelte';
 import LiveAccounts from './LiveAccounts.svelte';import {staff} from './request';import './admin.css';
 let {path}:{path:string}=$props();const api=createAdminApi(apiBase);let checked=$state(!isLive),authenticated=$state(!isLive),loading=$state(false),gateError=$state(''),token=$state(''),staffRole=$state('admin');
 const parts=$derived(path.split('?')[0].split('/').filter(Boolean)),area=$derived(parts[1]||'products'),id=$derived(decode(parts[2]||''));
 function decode(x:string){try{return decodeURIComponent(x);}catch{return x;}}
 async function check(){if(!isLive)return;checked=false;gateError='';try{const s=await staff<{role:string}>('session');staffRole=s.role;authenticated=true;}catch(e){authenticated=false;if(!(e instanceof ApiError&&e.status===401))gateError=(e as Error).message;}finally{checked=true;}}
 async function login(){if(loading||!token.trim())return;loading=true;gateError='';try{await api.login(token);await check();}catch(e){gateError=(e as Error).message;}finally{token='';loading=false;}}
 async function logout(){loading=true;try{await api.logout();authenticated=false;}catch(e){gateError=(e as Error).message;}finally{loading=false;}}
 onMount(()=>{void check();});
</script>
{#if !checked}<section class="admin-access"><p role="status">Đang kiểm tra phiên quản trị…</p></section>
{:else if !authenticated}<section class="admin-access"><h1>Đăng nhập quản trị</h1><p>Phiên này chỉ dành cho người vận hành.</p>{#if gateError}<p role="alert" class="error-msg">{gateError}</p>{/if}
<form onsubmit={(e)=>{e.preventDefault();void login();}}><Input type="password" autocomplete="current-password" label="Mã truy cập quản trị" required bind:value={token}/><Button disabled={loading} type="submit">Đăng nhập</Button></form></section>
{:else}
<div class="admin-mode">{#if isLive}Phiên quản trị <button onclick={logout} disabled={loading}>Đăng xuất</button>{:else}Dữ liệu demo trên thiết bị này{/if}</div>
{#if gateError}<p role="alert">{gateError}</p>{/if}
{#if area==='products'}<Products {path} live={isLive} {api} unauthorized={()=>authenticated=false}/>
{:else if area==='references'}<References {id}/>
{:else if area==='promotions'}<Promotions {id}/>
{:else if area==='business'}<BusinessAdmin {id}/>
{:else if area==='orders'||area==='checkout'||area==='aftersales'}<Operations {area} {id}/>
{:else if (area==='customers'||area==='access')&&isLive}<LiveAccounts {id} {area} {staffRole}/>
{:else if area==='reviews'&&isLive}<LiveReviews/>
{:else if area==='membership'&&isLive}<MembershipAdmin {id}/>
{:else if area==='membership'&&!isLive}<section class="admin-page"><a class="back" href="#/admin/products">← Sản phẩm</a><h1>Hồ sơ doanh nghiệp</h1><p>Danh sách thành viên dùng dữ liệu từ API quản trị. Mở chế độ live để tra cứu.</p></section>
{:else if Object.hasOwn(areas,area)&&!isLive}<Workbench area={area as Area} {id}/>
{:else}<section class="admin-page"><a class="back" href="#/admin/products">← Sản phẩm</a><h1>{Object.hasOwn(areas,area)?areas[area as Area].title:'Không tìm thấy màn hình'}</h1><p>{isLive&&Object.hasOwn(areas,area)?'API cho nghiệp vụ này chưa được kết nối. Không có thao tác nào được thực hiện.':'Đường dẫn quản trị không hợp lệ.'}</p></section>{/if}
{/if}
