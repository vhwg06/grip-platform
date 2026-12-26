<script lang="ts">
 import MembershipLive from './MembershipLive.svelte'; import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte'; import {LIVE} from './api';
 type Role='owner'|'admin'|'member';
 let members=$state<{name:string;role:Role}[]>([{name:'Minh Anh',role:'owner'},{name:'Hà Linh',role:'admin'},{name:'Đức Anh',role:'member'}]);
 let owner=$derived(members[0]?.role==='owner'); let newEmail=$state(''),invites=$state<string[]>([]),mode=$state(''),selected=$state(''),announce=$state('');
 function act(action:string,name:string){mode=action;selected=name;announce=''}
 function apply(){if(LIVE||!owner)return;
  if(mode==='remove')members=members.filter(m=>m.name!==selected);
  else if(mode==='role')members=members.map(m=>m.name===selected?{...m,role:m.role==='admin'?'member':'admin'}:m);
  else if(mode==='transfer')members=members.map(m=>({...m,role:m.name===selected?'owner':m.role==='owner'?'admin':m.role}));
  mode='';announce='Đã cập nhật trong phiên demo.'}
</script>
{#if LIVE}<MembershipLive/>
{:else}<h1>Doanh nghiệp của tôi</h1><div class="panel stack"><h2>GRIP Studio</h2><p class="muted">Hồ sơ doanh nghiệp mẫu · {owner?'Chủ sở hữu':'Thành viên (chỉ đọc)'}</p><a href="#/business" class="link">Xem yêu cầu tư vấn</a></div>
 <div class="wide"><section class="panel stack"><h3>Thành viên</h3>{#each members as m}<div class="line-item between"><div><strong>{m.name}</strong><br/><small>{m.role==='owner'?'Chủ sở hữu':m.role==='admin'?'Quản trị viên':'Thành viên'}</small></div>
 {#if owner&&m.role!=='owner'}<div class="row"><button class="link" onclick={()=>act('role',m.name)}>Đổi vai trò</button><button class="link" onclick={()=>act('remove',m.name)}>Xóa</button><button class="link" onclick={()=>act('transfer',m.name)}>Chuyển quyền</button></div>{/if}</div>{/each}</section>
 <aside class="panel stack"><h3>Lời mời đang chờ</h3>{#each invites as email}<span>{email}</span>{:else}<p class="muted">Chưa có lời mời.</p>{/each}
 {#if owner}<form class="stack sm" onsubmit={(e)=>{e.preventDefault();if(newEmail.trim()&&!invites.includes(newEmail.trim()))invites=[...invites,newEmail.trim()];newEmail='';announce='Đã thêm lời mời mẫu. Không có email nào được gửi.'}}><Input label="Email thành viên (demo)" type="email" bind:value={newEmail} required/><Button compact type="submit">Mời thành viên</Button></form>{/if}</aside></div>
 {#if mode}<section class="panel stack" aria-label="Xác nhận"><h3>{mode==='transfer'?'Chuyển quyền sở hữu':mode==='role'?'Đổi vai trò':'Xóa thành viên'}: {selected}?</h3><div class="row"><Button onclick={apply}>Xác nhận</Button><Button variant="secondary" onclick={()=>mode=''}>Hủy</Button></div></section>{/if}
 <p aria-live="polite">{announce}</p>
{/if}
