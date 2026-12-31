<script lang="ts">
 import {onDestroy} from 'svelte';import {resolveRoute} from '../../lib/router.js';
 import {runAuthContinuations,createContinuationGuard} from './auth-continuation';import {authContinuationNotice} from './auth-continuation-notice';
 import './account-visual.css';
 import {defaultSignInChrome} from '../../lib/default-sign-in-chrome';
 import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte';
 import {resumeSave} from './saved';import {resumeCartSave} from './cart-save';import {resumeSavedSelection} from './selection-saved'; import { LIVE, ApiError, messageOf } from './api'; import { localReturnPath, signIn, startDemo, viewer } from './session';
 let { returnTo=null,path='' }: {returnTo?:string|null;path?:string}=$props();
 const signInChrome=$derived(defaultSignInChrome(path));
 let email=$state(''),password=$state(''),reveal=$state(false),busy=$state(false),error=$state('');let active=true,cleanupContinuation=()=>{};
 onDestroy(()=>{active=false;cleanupContinuation()});
 async function continueAfterSignIn(back:string,ownerId:string,origin:string){
  const guard=createContinuationGuard(()=>active&&$viewer?.id===ownerId&&resolveRoute(location.hash).path===origin);
  const unsubscribe=viewer.subscribe(person=>{if(person?.id!==ownerId)guard.invalidate()});
  const routeChanged=(event:HashChangeEvent)=>{try{if(resolveRoute(new URL(event.newURL).hash).path!==origin)guard.invalidate()}catch{guard.invalidate()}};
  window.addEventListener('hashchange',routeChanged);
  const cleanup=()=>{unsubscribe();window.removeEventListener('hashchange',routeChanged)};cleanupContinuation=cleanup;
  try{const failed=await runAuthContinuations(back,[{kind:'saved-list',run:resumeSave},{kind:'cart-save',run:resumeCartSave},{kind:'product-save',run:resumeSavedSelection}],guard.check);
   if(!guard.check())return;
   authContinuationNotice.set(failed.length?{path:resolveRoute(back).path,ownerId,failed}:null);
   location.hash=back;
  }finally{cleanup();cleanupContinuation=()=>{}}
 }
 async function submit(e:SubmitEvent){e.preventDefault(); if(busy)return;error='';busy=true;const back=localReturnPath(returnTo),origin=resolveRoute(location.hash).path;
  try{let owner:string;try{owner=(await signIn(email,password)).id}catch(e){error=e instanceof ApiError&&e.status===401?'Email hoặc mật khẩu chưa đúng.':messageOf(e);return}
   await continueAfterSignIn(back,owner,origin);
  }finally{busy=false;password=''}}
 async function demo(){if(busy)return;busy=true;error='';try{const back=localReturnPath(returnTo),origin=resolveRoute(location.hash).path;startDemo();const owner=$viewer?.id;if(owner)await continueAfterSignIn(back,owner,origin)}finally{busy=false}}
</script>
<section class={["ab auth-grid",signInChrome&&"focused-sign-in"]}>
 <aside class="auth-context panel subtle"><h2>Tài khoản của tôi</h2><p>Dùng thông tin đã lưu và xem đơn hàng nhanh hơn.</p><small>GRIP nhớ những dữ liệu ổn định để lần mua sau nhẹ hơn.</small><ul><li>Đơn hàng</li><li>Thông tin giao hàng</li><li>Thông tin cá nhân</li></ul></aside>
 <div class="auth-card panel"><a class="link auth-back" href={signInChrome?.desktop.backHref??"#/catalog"}>{signInChrome?.desktop.backLabel??"← Quay lại"}</a><h1>Đăng nhập</h1>
 <form onsubmit={LIVE?submit:e=>{e.preventDefault();void demo()}}>
 <div class="auth-email"><Input label="Email" type="email" required={LIVE} disabled={!LIVE} placeholder="Nhập email" maxlength={254} bind:value={email} autocomplete={LIVE?'email':'off'}/></div>
 <div class="auth-pass"><Input label="Mật khẩu" type={reveal?'text':'password'} required={LIVE} disabled={!LIVE} placeholder="Nhập mật khẩu" minlength={1} maxlength={256} bind:value={password} autocomplete={LIVE?'current-password':'off'}/>
 {#if LIVE}<button class="link auth-reveal" type="button" aria-label={reveal?'Ẩn mật khẩu':'Hiện mật khẩu'} onclick={()=>reveal=!reveal}>{reveal?'Ẩn':'Hiện'}</button>{/if}</div>
 {#if error}<p class="auth-note warning" role="alert">{error}</p>{:else if !LIVE}<p class="auth-note muted">Bản demo trên thiết bị này. Không nhập thông tin đăng nhập thật.</p>{/if}
 {#if LIVE}<p class="auth-mobile-help muted">Thông tin đã lưu sẽ có sẵn sau khi đăng nhập.</p>{/if}
 <div class="auth-submit"><Button type="submit" disabled={busy}>{LIVE?(busy?'Đang xử lý…':'Đăng nhập'):'Dùng tài khoản demo'}</Button></div>
 </form></div>
</section>
