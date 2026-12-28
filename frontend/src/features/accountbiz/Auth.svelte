<script lang="ts">
 import './account-visual.css';
 import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte';
 import {resumeSave} from './saved';import {resumeCartSave} from './cart-save';import {resumeSavedSelection} from './selection-saved'; import { LIVE, ApiError, messageOf } from './api'; import { localReturnPath, signIn, startDemo } from './session';
 let { returnTo=null }: {returnTo?:string|null}=$props();
 let email=$state(''),password=$state(''),reveal=$state(false),busy=$state(false),error=$state('');
 async function submit(e:SubmitEvent){e.preventDefault(); if(busy)return;error='';busy=true;const back=localReturnPath(returnTo);
  try{await signIn(email,password);await resumeSave(back);await resumeCartSave(back);await resumeSavedSelection(back);location.hash=back;}
  catch(e){error=e instanceof ApiError&&e.status===401?'Email hoặc mật khẩu chưa đúng.':messageOf(e)}finally{busy=false;password=''}}
 async function demo(){const back=localReturnPath(returnTo);startDemo();await resumeSave(back);await resumeCartSave(back);await resumeSavedSelection(back);location.hash=back;}
</script>
<section class="ab auth-grid">
 <aside class="auth-context panel subtle"><h2>Tài khoản của tôi</h2><p>Dùng thông tin đã lưu và xem đơn hàng nhanh hơn.</p><small>GRIP nhớ những dữ liệu ổn định để lần mua sau nhẹ hơn.</small><ul><li>Đơn hàng</li><li>Thông tin giao hàng</li><li>Thông tin cá nhân</li></ul></aside>
 <div class="auth-card panel"><a class="link auth-back" href="#/catalog">← Quay lại</a><h1>Đăng nhập</h1>
 <form onsubmit={LIVE?submit:e=>{e.preventDefault();void demo()}}>
 <div class="auth-email"><Input label="Email" type="email" required={LIVE} disabled={!LIVE} placeholder="Nhập email" maxlength={254} bind:value={email} autocomplete={LIVE?'email':'off'}/></div>
 <div class="auth-pass"><Input label="Mật khẩu" type={reveal?'text':'password'} required={LIVE} disabled={!LIVE} placeholder="Nhập mật khẩu" minlength={1} maxlength={256} bind:value={password} autocomplete={LIVE?'current-password':'off'}/>
 {#if LIVE}<button class="link auth-reveal" type="button" aria-label={reveal?'Ẩn mật khẩu':'Hiện mật khẩu'} onclick={()=>reveal=!reveal}>{reveal?'Ẩn':'Hiện'}</button>{/if}</div>
 {#if error}<p class="auth-note warning" role="alert">{error}</p>{:else if !LIVE}<p class="auth-note muted">Bản demo trên thiết bị này. Không nhập thông tin đăng nhập thật.</p>{/if}
 {#if LIVE}<p class="auth-mobile-help muted">Thông tin đã lưu sẽ có sẵn sau khi đăng nhập.</p>{/if}
 <div class="auth-submit"><Button type="submit" disabled={busy}>{LIVE?(busy?'Đang xử lý…':'Đăng nhập'):'Dùng tài khoản demo'}</Button></div>
 </form></div>
</section>
