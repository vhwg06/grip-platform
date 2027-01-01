<script lang="ts">
 import './account-visual.css';import AccountConfirm from './AccountConfirm.svelte';
 import {addressWriteThenRefresh} from './address-write-refresh';
 import {accountProfileInput,accountAddressInput} from './account-field-validation';
 import {credentialChangeErrors} from './credential-change-validation';
 import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte';
 import {savedSelections,refreshSavedSelections} from './selection-saved';import {myBusinesses,type Business} from './membership';import { onMount,tick } from 'svelte'; import * as data from './account-data'; import {viewer} from './session';
 import {api,LIVE, ApiError, messageOf } from './api'; import { signOut, type Person } from './session'; import { savedIds,refreshSaved } from './saved';import {orders as demoOrders} from '../commerce/cart';import {statusLabel} from '../commerce/order-view';import {orderPagePath,mergeOrderPage,RECENT_ORDER_SIZE,type OrderPage} from '../commerce/order-pagination';import {formatPrice} from '../storefront/catalog';
 import { loadValue, saveValue, isRecord } from './storage';
 import Membership from './Membership.svelte';
 let {url,person}:{url:URL;person:Person}=$props();
 let navOpen=$state(false);
 let section=$derived(url.pathname.split('/')[2]||'overview');
 const sections = [['overview','Tổng quan'],['orders','Đơn hàng'],['delivery','Thông tin giao hàng'],['saved','Đã lưu'],['personal','Thông tin cá nhân'],['security','Đăng nhập & bảo mật'],['membership','Doanh nghiệp']];
 const hrefFor=(slug:string)=>slug==='overview'?'#/account':slug==='orders'?'#/orders':'#/account/'+slug;
 type Address={id:string; label:string; contact:string; address:string; primary:boolean};
 const seed:Address[]=[{id:'home',label:'Nhà',contact:'Minh Anh · 0900 000 001',address:'Địa chỉ mẫu tại Thành phố Hồ Chí Minh',primary:true},{id:'office',label:'Văn phòng',contact:'Minh Anh · 0900 000 001',address:'Địa chỉ văn phòng mẫu tại Hà Nội',primary:false}];
 const valid=(x:unknown):x is Address[]=>Array.isArray(x)&&x.length<=100&&x.every(v=>isRecord(v)&&['id','label','contact','address'].every(k=>typeof v[k]==='string')&&typeof v.primary==='boolean');
 let addresses=$state<Address[]>(LIVE?[]:loadValue('grip:v1:demo-delivery',seed,valid));
 let addressesLoading=$state(LIVE),addressesError=$state(''),addressMessage=$state('');
 async function loadAddresses(){addressesLoading=true;addressesError='';try{addresses=await data.getAddresses()}catch(e){addressesError=messageOf(e)}finally{addressesLoading=false}}

 type RecentOrder={id:string;code:string;status:string;total_vnd:number;created_at:string};
 let liveOrders=$state<RecentOrder[]>([]),orderErr=$state(''),orderPending=$state(LIVE),orderNonce=$state(0);
 // Revalidating the same viewer must not restart the bounded overview request.
 const orderOwner=$derived(person.id);
 $effect(()=>{
   const route=section,account=orderOwner;void orderNonce;
   liveOrders=[];orderErr='';
   if(!LIVE||route!=='overview'){orderPending=false;return}
   let current=true;orderPending=true;
   void api<OrderPage<RecentOrder>>(orderPagePath(RECENT_ORDER_SIZE)).then(page=>{
     if(current&&person.id===account)liveOrders=mergeOrderPage([],page,null,RECENT_ORDER_SIZE).orders;
   }).catch(e=>{if(current)orderErr=messageOf(e)}).finally(()=>{if(current)orderPending=false});
   return ()=>{current=false};
 });
 let previewOrders=$derived(LIVE?liveOrders.slice(0,2):$demoOrders.slice(0,2).map(o=>({id:o.id,code:o.id,status:o.status,total_vnd:o.total,created_at:o.createdAt})));
 let oldPassword=$state(''),newPassword=$state(''),editCredential=$state(false),securityNote=$state(''),credentialAttempted=$state(false),credentialActionError=$state('');
 let credentialErrors=$derived(credentialChangeErrors(oldPassword,newPassword));
 function clearCredentialDraft(){oldPassword='';newPassword='';credentialAttempted=false;}
 function toggleCredentialEdit(){if(busy)return;clearCredentialDraft();credentialActionError='';securityNote='';editCredential=!editCredential;}
 const credentialOwner=$derived(person.id);
 let credentialVisit=0;
 // A credential acknowledgement belongs only to its original account visit.
 // Refreshing the same account's viewer object must not reset this editor.
 $effect(()=>{void section;void credentialOwner;credentialVisit++;editCredential=false;clearCredentialDraft();credentialActionError='';securityNote='';return()=>{credentialVisit++;};});
 async function changePassword(e:SubmitEvent){
  e.preventDefault();if(!LIVE||busy)return;credentialAttempted=true;credentialActionError='';securityNote='';
  if(credentialErrors.current||credentialErrors.next){
   const form=e.currentTarget as HTMLFormElement;await tick();form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();return;
  }
  const owner=credentialOwner,visit=credentialVisit;
  const current=()=>section==='security'&&credentialOwner===owner&&credentialVisit===visit;
  busy=true;
  try{await api('/me/password','POST',{current_password:oldPassword,new_password:newPassword});if(current()){editCredential=false;securityNote='Đã đổi mật khẩu và cập nhật phiên đăng nhập.';}}
  catch(e){
   if(!current())return;
   clearCredentialDraft();
   let message=messageOf(e);
   // This endpoint uses 401 for both wrong current credentials and expired
   // sessions. Only a fresh read of the same owner proves the former.
   if(e instanceof ApiError&&e.status===401){
    try{const verified=await api<Pick<Person,'id'>>('/me');
     message=verified?.id===owner?'Mật khẩu hiện tại chưa đúng. Vui lòng thử lại.':'Phiên đăng nhập đã thay đổi. Vui lòng đăng nhập lại.';
    }catch(check){if(!(check instanceof ApiError&&check.status===401))message='Chưa xác nhận được phiên đăng nhập. Vui lòng thử lại.';}
   }
   if(current())credentialActionError=message;
  }finally{busy=false;if(current())clearCredentialDraft();}
 }
 let businesses=$state<Business[]>([]),activeBusinesses=$derived(businesses.filter(b=>b.status==='active'));
 let currentAddress=$derived(addresses.find(x=>x.primary));
 let nickname=$state(''),phone=$state(''),personEdit=$state(false),profileMsg=$state(''),profileActionError=$state(''),actionError=$state('');
 let demoProfile=$state(loadValue('grip:v1:demo-personal',{name:'Minh Anh',phone:''},(x:unknown):x is {name:string;phone:string}=>isRecord(x)&&typeof x.name==='string'&&typeof x.phone==='string'));
 let liveProfile=$state<data.ProfileDto|null>(null),busy=$state(false);
 let profileLoading=$state(LIVE),profileError=$state('');
 async function loadProfile(){profileLoading=true;profileError='';try{liveProfile=await data.getProfile()}catch(e){profileError=messageOf(e)}finally{profileLoading=false}}

 let display=$derived(LIVE?liveProfile?.display_name??person.display_name:demoProfile.name);
 onMount(()=>{void refreshSaved().catch(e=>actionError=messageOf(e));void refreshSavedSelections().catch(e=>actionError=messageOf(e));if(LIVE){
   void myBusinesses().then(bs=>businesses=bs).catch(e=>actionError=messageOf(e));
   void loadProfile();void loadAddresses()}});
 let addressEditor=$state<'add'|'edit'|'delete'|''>(''),addressId=$state(''),label=$state(''),contact=$state(''),address=$state(''),primary=$state(false);
 const resetAddress=()=>{addressEditor='';addressId='';actionError='';};
 function openAddress(action:'add'|'edit'|'delete',a?:Address){if(busy)return;addressMessage='';addressEditor=action;addressId=a?.id??'';label=a?.label??'';contact=a?.contact??'';address=a?.address??'';primary=a?.primary??!addresses.length;actionError='';}
 function saveAddresses(next:Address[]){if(LIVE)return;let marked=false;addresses=next.map(a=>{const p=a.primary&&!marked;if(p)marked=true;return {...a,primary:p}});saveValue('grip:v1:demo-delivery',$state.snapshot(addresses));}
 async function persistAddressChange(write:()=>Promise<unknown>,success:string){
  busy=true;actionError='';addressMessage='';
  try{
   const result=await addressWriteThenRefresh(write,data.getAddresses,()=>{
    resetAddress();addressMessage=success;
    // The old list/default no longer represents canonical saved state. Retry
    // only its read if this follow-up refresh is unavailable.
    addresses=[];addressesLoading=true;addressesError='';
   });
   if(result.status==='write-unconfirmed'){actionError=messageOf(result.error);return;}
   if(result.status==='written')addresses=result.data;
   else addressesError='Chưa tải được danh sách địa chỉ sau khi cập nhật. '+messageOf(result.error);
  }finally{busy=false;addressesLoading=false;}
 }
 async function saveAddress(e:SubmitEvent){e.preventDefault();if(busy)return;
  if(LIVE){
   const input=accountAddressInput(label,contact,address);
   if(!input.ok){actionError=input.message;return}
   const target=addressId,fields={...input.fields,primary};
   await persistAddressChange(()=>target?data.editAddress(target,fields):data.createAddress(fields),'Đã lưu địa chỉ.');return
  }
  if(!label.trim()||!contact.trim()||!address.trim()){actionError='Nhập tên, người nhận và địa chỉ.';return}
  const entry={id:addressId||crypto.randomUUID(),label:label.trim(),contact:contact.trim(),address:address.trim(),primary};
  const other=addresses.filter(a=>a.id!==entry.id).map(a=>primary?{...a,primary:false}:a);saveAddresses([...other,entry]);resetAddress();}
 async function removeCurrent(){if(busy||addressEditor!=='delete'||!addressId)return;
  const target=addressId;
  if(LIVE){await persistAddressChange(()=>data.deleteAddress(target),'Đã xóa địa chỉ.');return;}
  busy=true;try{saveAddresses(addresses.filter(a=>a.id!==target));resetAddress()}catch(e){actionError=messageOf(e)}finally{busy=false}}
 async function makePrimary(a:Address){if(busy)return;
  if(LIVE){const target=a.id,fields={label:a.label,contact:a.contact,address:a.address,primary:true};
   await persistAddressChange(()=>data.editAddress(target,fields),'Đã cập nhật địa chỉ mặc định.');return;}
  busy=true;try{saveAddresses(addresses.map(x=>({...x,primary:x.id===a.id})))}catch(e){actionError=messageOf(e)}finally{busy=false}}
 function editProfile(){nickname=display;phone=LIVE?liveProfile?.phone??'':demoProfile.phone;profileMsg='';profileActionError='';personEdit=true;}
 function cancelProfileEdit(){if(busy)return;profileActionError='';personEdit=false;}
 async function saveProfile(e:SubmitEvent){e.preventDefault();if(busy)return;profileMsg='';profileActionError='';
  const input=accountProfileInput(nickname,phone);
  if(LIVE&&!input.ok){profileActionError=input.message;return;}
  if(!LIVE&&!nickname.trim()){profileActionError='Vui lòng nhập họ tên.';return;}
  busy=true;try{if(LIVE&&input.ok){liveProfile=await data.setProfile(input.fields.display_name,input.fields.phone);viewer.set(liveProfile)}else{demoProfile={name:nickname.trim(),phone:phone.trim()};saveValue('grip:v1:demo-personal',$state.snapshot(demoProfile))}personEdit=false;profileMsg='Đã lưu thay đổi.'}catch(e){profileActionError=messageOf(e)}finally{busy=false}
 }
 async function logout(){try{await signOut();savedIds.set([]);savedSelections.set([]);location.replace('#/account/sign-in');}catch(e){actionError=messageOf(e)}}
</script>
<section class={['ab account-page',{overview:section==='overview'}]}>
 <div class="account-grid">
 <div class="account-mobile-nav"><a href="#/account">← Tài khoản</a><button type="button" aria-expanded={navOpen} aria-controls="account-navigation" onclick={()=>navOpen=!navOpen}>Các mục tài khoản {navOpen?'−':'+'}</button></div>
 <nav class={['nav',{expanded:navOpen}]} id="account-navigation" aria-label="Tài khoản"><strong style="padding:8px 24px">Tài khoản của tôi</strong>
 {#each sections as s}<a href={hrefFor(s[0])} class={{active:section===s[0]}} aria-current={section===s[0]?'page':undefined} onclick={()=>navOpen=false}>{s[1]}</a>{/each}
 <button onclick={logout}>Đăng xuất</button></nav>
 <article class="stack">
 {#if section==='overview'}
  <header class="stack sm"><h1>Tài khoản của tôi</h1><p class="muted">Thông tin và hoạt động của bạn tại GRIP.</p></header>
  <div class="wide overview-grid"><div class="stack overview-left"><h2 class="greeting">Xin chào, {display}</h2><div class="panel stack recent-orders"><h3>Đơn hàng gần đây</h3>{#if orderPending}<small>Đang tải đơn hàng…</small>{:else if orderErr}<p role="alert">{orderErr}</p><Button compact variant="secondary" onclick={()=>orderNonce++}>Thử lại đơn hàng</Button>{:else}{#each previewOrders as o}<div class="line-item stack sm"><strong>{o.code}</strong><small>{new Date(o.created_at).toLocaleDateString('vi-VN')} · {formatPrice(o.total_vnd)} · {Object.hasOwn(statusLabel,o.status)?statusLabel[o.status]:'Trạng thái chưa xác định'}</small><a href={'#/orders/'+o.id} class="link">Xem chi tiết</a></div>{:else}<p class="muted">Bạn chưa có đơn hàng.</p>{/each}{/if}<a class="link" href="#/orders">Xem đơn hàng của tôi</a></div>
  <div class="panel between saved-shortcut"><div><h3>Đã lưu</h3><small>{$savedIds.length+$savedSelections.length} lựa chọn trong danh sách</small></div><a class="link" href="#/account/saved">Mở danh sách</a></div></div>
  <aside class="stack overview-aside"><div class="panel stack sm delivery-summary"><h3>Thông tin giao hàng</h3>{#if addressesLoading}<small role="status">Đang tải thông tin giao hàng…</small>{:else if addressesError}<small role="alert">Chưa tải được thông tin giao hàng.</small>{:else if currentAddress}<strong>{currentAddress.label}</strong><small>{currentAddress.contact}</small><p>{currentAddress.address}</p>{:else}<p class="muted">Chưa có địa chỉ hiển thị.</p>{/if}<a class="link" href="#/account/delivery">Quản lý địa chỉ</a></div>
   <div class="panel stack sm personal-summary"><h3>Thông tin cá nhân</h3><p>{display}</p><small>{person.email}</small><a class="link" href="#/account/personal">Quản lý</a></div>
   <div class="panel stack sm business-summary"><h3>Doanh nghiệp</h3>{#if !LIVE}<strong>GRIP Studio</strong><small>Chủ sở hữu · Dữ liệu mẫu</small>{:else if activeBusinesses.length===1}<strong>{activeBusinesses[0].name}</strong><small>{activeBusinesses[0].role==='owner'?'Chủ sở hữu':activeBusinesses[0].role==='admin'?'Quản trị viên':'Thành viên'}</small>{:else if activeBusinesses.length>1}<p>{activeBusinesses.length} doanh nghiệp hoạt động</p>{:else}<small>Chưa có doanh nghiệp đang hoạt động.</small>{/if}<a class="link" href="#/account/membership">Quản lý doanh nghiệp</a><a class="link" href="#/business">Yêu cầu tư vấn và báo giá</a></div></aside></div>
 {:else if section==='delivery'}
  <h1 class="account-detail-heading" tabindex="-1" data-account-confirm-focus>Thông tin giao hàng</h1>
  {#if addressMessage}<p role="status">{addressMessage}</p>{/if}
  {#if addressEditor==='delete'}<AccountConfirm kind="address" tone="danger" title="Xóa thông tin giao hàng?" description={'Thông tin '+label+' sẽ bị xóa khỏi các lần mua sau.'} compactDescription={label+' sẽ không còn dùng cho lần mua sau.'} confirmLabel="Xóa thông tin" {busy} error={actionError} onCancel={resetAddress} onConfirm={removeCurrent} consequence="Đơn hàng đã tạo sẽ không thay đổi."/>{/if}
  {#if addressEditor&&addressEditor!=='delete'}
  <form class="panel stack" onsubmit={saveAddress}><h2>{addressEditor==='add'?'Thêm địa chỉ':'Chỉnh sửa địa chỉ'}</h2><Input label="Tên địa chỉ" bind:value={label} required maxlength={LIVE?undefined:60} disabled={busy}/><Input label="Người nhận và liên hệ" bind:value={contact} required maxlength={LIVE?undefined:120} disabled={busy}/><label>Địa chỉ<textarea bind:value={address} required maxlength={LIVE?undefined:300} disabled={busy}></textarea></label>
   <label style="display:flex;align-items:center"><input type="checkbox" bind:checked={primary} disabled={busy}/> Đặt làm mặc định</label><div class="row"><Button type="submit" disabled={busy}>Lưu địa chỉ</Button><Button variant="secondary" disabled={busy} onclick={resetAddress}>Hủy</Button></div></form>
  {#if addressEditor==='add'}<p class="muted account-future-note delivery-add-future-note">Thông tin này có thể dùng cho các lần mua sau.</p>{/if}
  {:else if addressesLoading}<p aria-busy="true" role="status">Đang tải thông tin giao hàng…</p>
  {:else if addressesError}<div class="panel stack"><p role="alert">{addressesError}</p><Button variant="secondary" onclick={loadAddresses}>Thử lại thông tin giao hàng</Button></div>
  {:else if !addresses.length}
   <div class="delivery-empty stack">
    <div class="delivery-empty-group">
     <div class="delivery-empty-copy stack"><h2>Bạn chưa lưu thông tin giao hàng.</h2><p class="muted">Thêm thông tin để lần sau không phải nhập lại.</p></div>
     <Button class="delivery-empty-add" disabled={busy} onclick={()=>openAddress('add')}>Thêm địa chỉ</Button>
    </div>
    <p class="muted account-future-note">Thông tin này có thể dùng cho các lần mua sau.</p>
   </div>
  {:else}<p class="muted">Quản lý địa chỉ nhận hàng. {LIVE?'':'Chỉ dùng thông tin mẫu trong bản demo.'}</p>
   {#each addresses as a (a.id)}<div class="panel between"><div class="stack sm"><h3>{a.label}</h3>{#if a.primary}<span class="pill">Mặc định</span>{/if}<small>{a.contact}</small><p>{a.address}</p></div><div class="stack sm">{#if !a.primary}<button type="button" class="link" onclick={()=>makePrimary(a)} disabled={busy}>Đặt mặc định</button>{/if}<button type="button" class="link" disabled={busy} onclick={()=>openAddress('edit',a)}>Chỉnh sửa</button><button type="button" class="link" disabled={busy} onclick={()=>openAddress('delete',a)}>Xóa</button></div></div>{/each}
   <Button disabled={busy} onclick={()=>openAddress('add')}>Thêm địa chỉ</Button>{/if}
 {:else if section==='personal'}
  <header class="stack sm account-detail-heading"><h1>Thông tin cá nhân</h1><p class="muted">Xem và chỉnh sửa thông tin của tài khoản.</p></header>
  {#if profileLoading}<p aria-busy="true" role="status">Đang tải thông tin cá nhân…</p>
  {:else if profileError}<div class="panel stack"><p role="alert">{profileError}</p><Button variant="secondary" onclick={loadProfile}>Thử lại thông tin cá nhân</Button></div>
  {:else if personEdit}<form class="panel stack" onsubmit={saveProfile}><Input label="Họ tên" bind:value={nickname} required maxlength={LIVE?undefined:120}/><Input label="Số điện thoại" type="tel" bind:value={phone} maxlength={LIVE?undefined:24}/><div class="row"><Button type="submit" disabled={busy}>Lưu thay đổi</Button><Button variant="secondary" disabled={busy} onclick={cancelProfileEdit}>Hủy</Button></div>{#if profileActionError}<p class="warning" role="alert">{profileActionError}</p>{/if}</form>
  {:else}<div class="personal-read-first stack">
   <dl class="personal-rows"><div class="personal-row"><dt>Họ tên</dt><dd>{display}</dd></div><div class="personal-row"><dt>Email</dt><dd>{person.email}</dd></div><div class="personal-row"><dt>Số điện thoại</dt><dd>{(LIVE?liveProfile?.phone:demoProfile.phone)||'Chưa có'}</dd></div></dl>
   <Button class="personal-edit" variant="secondary" onclick={editProfile}>Chỉnh sửa thông tin</Button>
   <p class="muted account-future-note">Các thay đổi chỉ áp dụng cho những lần mua sau. Đơn hàng đã tạo không thay đổi.</p>
  </div>{/if}
  <small aria-live="polite">{profileMsg}</small>
 {:else if section==='security'}<h1>Đăng nhập &amp; bảo mật</h1><div class="panel stack sm"><h3>Mật khẩu</h3><p>••••••••</p>{#if LIVE}<button class="link" disabled={busy} aria-expanded={editCredential} onclick={toggleCredentialEdit}>Đổi mật khẩu</button>{/if}</div>
  {#if editCredential&&LIVE}<form class="panel stack" onsubmit={changePassword} novalidate><Input label="Mật khẩu hiện tại" type="password" bind:value={oldPassword} required autocomplete="current-password" disabled={busy} error={credentialAttempted?credentialErrors.current:''}/><Input label="Mật khẩu mới (12–128 byte)" type="password" bind:value={newPassword} required autocomplete="new-password" disabled={busy} error={credentialAttempted?credentialErrors.next:''}/><Button type="submit" disabled={busy}>Lưu mật khẩu mới</Button></form>{/if}{#if credentialActionError}<p class="warning" role="alert">{credentialActionError}</p>{/if}<p aria-live="polite">{securityNote}</p><div class="panel between"><div><h3>Đăng xuất</h3><p class="muted">Kết thúc phiên trên thiết bị này.</p></div><Button variant="secondary" onclick={logout}>Đăng xuất</Button></div>
 {:else if section==='membership'}<Membership/>
 {:else}<h1>Không tìm thấy mục tài khoản</h1><a href="#/account">Quay lại tổng quan</a>{/if}
 {#if actionError&&addressEditor!=='delete'}<p class="warning" role="alert">{actionError}</p>{/if}
 </article></div>
</section>
