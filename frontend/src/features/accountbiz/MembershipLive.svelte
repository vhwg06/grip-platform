<script lang="ts">
 import AccountConfirm from './AccountConfirm.svelte';
 import { onMount } from 'svelte';import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {viewer} from './session';import {ApiError,messageOf} from './api';import * as mem from './membership';
 let businesses=$state<mem.Business[]>([]), inbox=$state<mem.Invite[]>([]), detail=$state<mem.BusinessDetail|null>(null);
 let name=$state(''),email=$state(''),inviteRole=$state<'admin'|'member'>('member'), action=$state(''),target=$state<mem.Member|null>(null),role=$state<'admin'|'member'>('member'),err=$state(''),note=$state(''),busy=$state(false),loading=$state(true);
 let chooserOpen=$state(false),selectedId=$state('');
 const roleLabel=(role:mem.BusinessRole)=>role==='owner'?'Chủ sở hữu':role==='admin'?'Quản trị viên':'Thành viên';
 let current=$derived(detail?.business),manage=$derived(current?.status==='active'&&current.role!=='member');
 async function load(){const [bs,inv]=await Promise.all([mem.myBusinesses(),mem.membershipsInbox()]);businesses=bs;inbox=inv;
  const chosen=$viewer&&mem.readContext($viewer.id,bs);detail=chosen?await mem.businessDetail(chosen.id):null;}
 async function work(fn:()=>Promise<unknown>,success='Đã cập nhật.'):Promise<boolean>{if(busy)return false;busy=true;err='';note='';try{await fn();await load();action='';target=null;note=success;return true;}catch(e){note='';err=messageOf(e);return false}finally{busy=false}}
 async function sendInvitation(e:SubmitEvent){e.preventDefault();const id=current?.id,recipient=email.trim().toLowerCase();if(!id||busy)return;
  const ok=await work(async()=>{try{await mem.inviteMember(id,recipient,inviteRole)}catch(e){if(e instanceof ApiError&&e.status===409&&detail?.invitations.some(i=>i.email.trim().toLowerCase()===recipient)){throw new ApiError(409,'Email này đã có lời mời đang chờ.')}throw e}},'Đã tạo lời mời trong ứng dụng.');
  if(ok)email='';
 }
 onMount(()=>{void load().then(()=>{if(businesses.length>1&&businesses.some(b=>b.status==='active')){selectedId=current?.id??'';chooserOpen=true}}).catch(e=>err=messageOf(e)).finally(()=>loading=false)});
 async function continueContext(){if(busy||!$viewer||!businesses.some(b=>b.id===selectedId&&b.status==='active'))return;
  busy=true;err='';note='';try{const next=await mem.businessDetail(selectedId);if(next.business.status!=='active')throw Error('Doanh nghiệp không hoạt động.');mem.chooseContext($viewer.id,selectedId);detail=next;chooserOpen=false;}catch(e){err=messageOf(e)}finally{busy=false}}
 function openChooser(){selectedId=current?.id??'';err='';note='';chooserOpen=true}

 function ask(key:string,m?:mem.Member){if(busy)return;err='';note='';action=key;target=m??null;role=m?.role==='admin'?'member':'admin';if(key==='rename')name=current?.name??'';}
 function cancelConfirm(){if(busy)return;action='';target=null;err='';note=''}
 async function confirm(){if(!current||busy)return;const id=current.id;
  if((action==='role'||action==='remove')&&(!manage||!target||target.role==='owner'))return;
  if(action==='role'&&target&&role!==target.role)await work(()=>mem.changeRole(id,target!.account_id,role));
 else if(action==='remove'&&target)await work(()=>mem.removeMember(id,target!.account_id));
 else if(action==='transfer'&&target&&target.role!=='owner'&&current.role==='owner')await work(()=>mem.transferOwner(id,target!.account_id),'Đã chuyển quyền. Vai trò cũ được đổi thành Quản trị viên.');
 else if(action==='deactivate'&&current.role==='owner')await work(()=>mem.deactivateBusiness(id),'Đã ngừng hoạt động doanh nghiệp.');}
</script>
{#if chooserOpen}
<section class="membership-context-chooser stack" aria-labelledby="context-title">
 <header class="stack sm"><h1 id="context-title">Chọn doanh nghiệp</h1><p class="muted">Tài khoản của bạn có nhiều doanh nghiệp.</p></header>
 {#if err}<p role="alert" class="warning">{err}</p>{/if}
 <fieldset class="context-options"><legend>Ngữ cảnh hiện tại</legend>
 {#each businesses as b (b.id)}
 <label class={['context-choice',{chosen:selectedId===b.id,inactive:b.status!=='active'}]}>
 <input type="radio" name="business-context" value={b.id} bind:group={selectedId} disabled={b.status!=='active'||busy}/>
 <span><strong>{b.name}</strong><small>{b.status==='active'?'Đang hoạt động · Vai trò '+roleLabel(b.role):'Không hoạt động · Không thể chọn cho mua hàng'}</small></span>
 {#if selectedId===b.id}<small class="selected-text">Đang chọn</small>{/if}
 </label>{/each}</fieldset>
 <p class="muted context-note">Chỉ áp dụng cho ngữ cảnh đang xem, không phải bộ chuyển đổi toàn cục.</p>
 <Button class="context-continue" disabled={!selectedId||busy} onclick={continueContext}>Tiếp tục</Button>
</section>
{:else}
<h1 tabindex="-1" data-account-confirm-focus>Doanh nghiệp của tôi</h1>
{#if loading}<p aria-busy="true">Đang tải thành viên…</p>{/if}
{#if err&&action!=='role'&&action!=='remove'}<p role="alert" class="warning">{err}</p>{/if}
{#if inbox.length}<section class="panel stack"><h2>Lời mời dành cho bạn</h2>{#each inbox as i}<div class="between"><p><strong>{i.business_name??'Doanh nghiệp gửi lời mời'}</strong><br/>{i.role==='admin'?'Quản trị viên':'Thành viên'} · Hết hạn {new Date(i.expires_at).toLocaleDateString('vi-VN')}</p><div class="row"><Button compact disabled={busy} onclick={()=>work(()=>mem.resolveInvitation(i.id,true),'Đã tham gia doanh nghiệp.')}>Chấp nhận</Button><Button compact variant="secondary" disabled={busy} onclick={()=>work(()=>mem.resolveInvitation(i.id,false),'Đã từ chối lời mời.')}>Từ chối</Button></div></div>{/each}</section>{/if}
{#if businesses.length>1&&businesses.some(b=>b.status==='active')}<Button variant="secondary" onclick={openChooser}>Chọn doanh nghiệp</Button>{/if}
{#if detail&&current}<article class="panel stack"><div class="between"><h2>{current.name}</h2><span class="pill">{current.role==='owner'?'Chủ sở hữu':current.role==='admin'?'Quản trị viên':'Thành viên'}</span></div><a href="#/business" class="link">Mở yêu cầu và báo giá</a>{#if manage}<button class="link" onclick={()=>ask('rename')}>Đổi tên doanh nghiệp</button>{/if}</article>
<div class="wide"><section class="panel stack"><h3>Thành viên</h3>{#each detail.members as m (m.account_id)}<div class="between line-item"><div><strong>{m.display_name}</strong><br/><small>{m.role==='owner'?'Chủ sở hữu':m.role==='admin'?'Quản trị viên':'Thành viên'}</small></div>{#if manage&&m.role!=='owner'}<div class="row"><button class="link" onclick={()=>ask('role',m)}>Đổi vai trò</button><button class="link" onclick={()=>ask('remove',m)}>Xóa</button>{#if current.role==='owner'}<button class="link" onclick={()=>ask('transfer',m)}>Chuyển quyền</button>{/if}</div>{/if}</div>{/each}</section>
{#if manage}<aside class="panel stack"><h3>Lời mời đang chờ</h3>{#each detail.invitations as i}<p>{i.email} · {roleLabel(i.role)}</p>{:else}<p class="muted">Chưa có lời mời.</p>{/each}
<form class="stack" onsubmit={sendInvitation}><Input label="Email người nhận" type="email" required bind:value={email}/><label>Vai trò<select bind:value={inviteRole}><option value="member">Thành viên</option><option value="admin">Quản trị viên</option></select></label><Button type="submit" disabled={busy}>Mời thành viên</Button><small>Người nhận xem lời mời sau khi đăng nhập; không gửi email tự động.</small></form>
</aside>{/if}</div>
{#if current.role==='owner'&&current.status==='active'}<button class="link" onclick={()=>ask('deactivate')}>Ngừng hoạt động doanh nghiệp</button>{/if}
{:else if !loading}<p class="muted">{businesses.length?'Chọn một doanh nghiệp đang hoạt động để tiếp tục.':'Chưa có hồ sơ doanh nghiệp.'}</p>{/if}
{#if action==='rename'&&current}<form class="panel stack" onsubmit={e=>{e.preventDefault();if(current)void work(()=>mem.renameBusiness(current!.id,name.trim()))}}><Input label="Tên doanh nghiệp" required maxlength={180} bind:value={name}/><div class="row"><Button type="submit" disabled={busy}>Lưu</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></form>
{:else if action==='create'}<form class="panel stack" onsubmit={e=>{e.preventDefault();void work(async()=>{const b=await mem.createBusiness(name.trim());if($viewer)mem.chooseContext($viewer.id,b.id)},'Đã tạo doanh nghiệp.')}}><Input label="Tên doanh nghiệp mới" required maxlength={180} bind:value={name}/><div class="row"><Button type="submit" disabled={busy}>Tạo doanh nghiệp</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></form>
{:else if action==='remove'&&target}<AccountConfirm kind="member" tone="soft-danger" title="Xóa thành viên?" description={target.display_name+' sẽ không còn quyền truy cập doanh nghiệp.'} confirmLabel="Xóa thành viên" {busy} disabled={!manage||target.role==='owner'} error={err} onCancel={cancelConfirm} onConfirm={confirm}><p class="member-confirm-note">Tài khoản cá nhân và lịch sử đơn hàng không bị xóa.</p><p class="member-confirm-warning">Chủ sở hữu không thể bị xóa trong phiên bản này.</p></AccountConfirm>
{:else if action==='role'&&target}<AccountConfirm kind="role" title="Đổi vai trò thành viên" description="Cập nhật vai trò trong doanh nghiệp này." confirmLabel="Xác nhận đổi vai trò" {busy} disabled={!manage||target.role==='owner'||role===target.role} error={err} onCancel={cancelConfirm} onConfirm={confirm}>
 <div class="member-role-target"><strong>{target.display_name}</strong><small>Vai trò hiện tại: {roleLabel(target.role)}</small></div>
 <fieldset class="member-role-options"><legend>Vai trò mới</legend>
 {#each ['admin','member'] as option}<label class={['member-role-choice',{selected:role===option}]}><input type="radio" name="new-member-role" value={option} bind:group={role} disabled={busy}/><span><strong>{option==='admin'?'Quản trị viên (Admin)':'Thành viên (Member)'}</strong><small>{role===option?'Đang chọn':'Có thể chọn'}</small></span></label>{/each}
 </fieldset>
 <p class="member-confirm-note">Chủ sở hữu không đổi vai trò trực tiếp. Chuyển quyền sở hữu là bước riêng.</p>
 <p class="member-role-impact">Sau khi xác nhận:<br/>{target.display_name} thành {roleLabel(role)}.</p>
 <p class="member-confirm-note">Chủ sở hữu và Quản trị viên có thể đổi vai trò Quản trị viên/Thành viên.</p>
 </AccountConfirm>
{:else if action}<div class="panel stack"><h3>{action==='transfer'?'Chuyển quyền sở hữu':'Ngừng hoạt động doanh nghiệp'}{target?' · '+target.display_name:''}?</h3>
{#if action==='transfer'}<p>Bạn sẽ trở thành Quản trị viên sau khi chuyển quyền.</p>{:else if action==='deactivate'}<p>Không thể dùng doanh nghiệp này để đặt hàng mới.</p>{/if}
<div class="row"><Button disabled={busy} onclick={confirm}>Xác nhận</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></div>
{:else}<Button variant="secondary" onclick={()=>{name='';ask('create')}}>Tạo hồ sơ doanh nghiệp</Button>{/if}
{#if note&&!err}<p role="status">{note}</p>{/if}

{/if}
