<script lang="ts">
 import {onMount,type Snippet} from 'svelte';
 let {title,description,compactDescription,consequence,confirmLabel,cancelLabel='Hủy',tone='dark',kind='member',busy=false,disabled=false,error='',onCancel,onConfirm,children}:{
  title:string;description:string;compactDescription?:string;consequence?:string;confirmLabel:string;cancelLabel?:string;tone?:'dark'|'danger'|'soft-danger';kind?:'address'|'member'|'role';
  busy?:boolean;disabled?:boolean;error?:string;onCancel:()=>void;onConfirm:()=>void;children?:Snippet
 }=$props();
 const uid=$props.id();
 let dialog:HTMLDialogElement;let cancelButton:HTMLButtonElement;
 onMount(()=>{
  const opener=document.activeElement instanceof HTMLElement?document.activeElement:null;
  const fallback=opener?.closest('.account-page')?.querySelector<HTMLElement>('[data-account-confirm-focus]')??null;
  dialog.showModal();cancelButton.focus();
  return ()=>{
   if(dialog.open)dialog.close();
   queueMicrotask(()=>{
    if(document.querySelector('dialog[open]'))return;
    if(opener?.isConnected&&!opener.hasAttribute('disabled'))opener.focus({preventScroll:true});
    else if(fallback?.isConnected)fallback.focus({preventScroll:true});
   });
  };
 });
 function cancel(e?:Event){e?.preventDefault();if(!busy)onCancel()}
</script>
<dialog bind:this={dialog} class={['account-confirm',kind]} aria-labelledby={uid+'-title'} aria-describedby={uid+'-description'+(consequence?' '+uid+'-consequence':'')} oncancel={cancel}>
 <div class="confirm-body">
  <h2 id={uid+'-title'}>{title}</h2>
  <p id={uid+'-description'}>{#if compactDescription}<span class="description-full">{description}</span><span class="description-compact">{compactDescription}</span>{:else}{description}{/if}</p>
  {#if consequence}<p id={uid+'-consequence'}>{consequence}</p>{/if}
  {#if children}{@render children()}{/if}
  {#if error}<p class="confirm-error" role="alert">{error}</p>{/if}
 </div>
 <div class="confirm-actions">
  <button class="confirm-cancel" bind:this={cancelButton} type="button" disabled={busy} onclick={() => cancel()}>{cancelLabel}</button>
  <button class={['confirm-action',tone]} type="button" disabled={busy||disabled} onclick={onConfirm}>{busy?'Đang xử lý…':confirmLabel}</button>
 </div>
</dialog>
<style>
 dialog.account-confirm{box-sizing:border-box;border:1px solid var(--line);border-radius:8px;width:min(624px,calc(100vw - 48px));max-width:624px;min-height:min(472px,calc(100dvh - 48px));max-height:calc(100dvh - 48px);padding:44px 39px 46px;background:var(--surface);color:var(--ink);margin:auto;overflow:auto;text-align:left}
 dialog.account-confirm[open]{display:flex;flex-direction:column;justify-content:space-between;gap:36px}
 dialog.account-confirm::backdrop{background:rgba(36,33,29,.88)}
 .confirm-body{display:grid;gap:18px;overflow-wrap:anywhere}
 .description-compact{display:none}
 dialog h2{font-size:24px;line-height:30px;margin:0}
 dialog p{font-size:15px;line-height:22px;margin:0;color:var(--muted)}
 dialog .confirm-error{color:var(--danger)}
 .confirm-actions{display:flex;justify-content:flex-end;gap:20px;flex-wrap:wrap}
 .confirm-actions button{border:1px solid var(--line);border-radius:8px;min-height:44px;padding:10px 24px;min-width:140px;font:var(--label);color:var(--ink);background:var(--surface);cursor:pointer}
 .confirm-actions .dark{background:var(--ink);color:var(--surface);border-color:var(--ink)}
 .confirm-actions .danger{background:#a3392c;color:#fff;border-color:#a3392c}
 .confirm-actions .soft-danger{background:#f5e6e0;color:#a32e24;border-color:#e9b7ae}
 .confirm-actions button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
 .confirm-actions button:disabled{opacity:.55;cursor:not-allowed}
 dialog.member,dialog.role{max-width:520px;min-height:min(480px,calc(100dvh - 48px))}
 dialog.role{background:#f4f0ea;min-height:0}
 dialog.role .confirm-actions{display:grid;grid-template-columns:1fr;gap:8px}
 dialog.role .confirm-action{order:-1}
 @media(max-width:800px){
  dialog.account-confirm{width:calc(100vw - 48px);min-height:min(400px,calc(100dvh - 48px));padding:32px 23px 20px;gap:24px}
  dialog h2{font-size:22px;line-height:28px}
  dialog p{font-size:13px;line-height:19px}
  dialog.address .confirm-actions{display:grid;grid-template-columns:1fr;gap:8px}
  dialog.address .confirm-cancel{border-color:transparent}
  dialog.address .confirm-actions button{width:100%;min-width:0;min-height:48px}
  dialog.member{width:min(390px,calc(100vw - 24px));min-height:min(540px,calc(100dvh - 48px));padding:44px 23px}
  dialog.member .confirm-actions{display:grid;grid-template-columns:1fr 1.55fr;gap:16px}
  dialog.member .confirm-actions button{min-width:0;padding:8px 12px}
  dialog.role{width:min(390px,calc(100vw - 24px));min-height:0;padding:32px 23px}
 }
 /* Address confirmation only: native 838:1450 (720×560) and 840:2147 (390×600).
    A narrow desktop frame still uses the inline desktop actions. Keep true native modal behavior. */
 dialog.account-confirm.address::backdrop{background:var(--ink)}
 dialog.address .confirm-actions .danger{background:var(--danger);border-color:var(--danger)}
 dialog.address .confirm-body{gap:6px}
 dialog.address .confirm-body :global(p){font-size:14px;line-height:22px;color:var(--muted);margin:0}
 dialog.address .confirm-body .confirm-error{color:var(--danger)}
 @media(min-width:640px){
  dialog.account-confirm.address{width:min(624px,calc(100vw - 48px));min-height:min(472px,calc(100dvh - 48px));padding:48px 47px 93px 39px}
  dialog.address h2{font-size:24px;line-height:30px;margin-bottom:18px}
  dialog.address .confirm-actions{display:flex;justify-content:flex-end;gap:20px}
  dialog.address .confirm-actions button{width:auto;min-width:0;min-height:44px}
  dialog.address .confirm-actions .confirm-cancel{width:140px;border-color:var(--line)}
  dialog.address .confirm-actions .confirm-action{width:144px}
 }
 @media(max-width:639px){
  dialog.account-confirm.address{padding:32px 23px 5px}
  dialog.address h2{margin-bottom:14px}
  dialog.address .confirm-body :global(p){font-size:13px;line-height:19px}
  dialog.address .description-full{display:none}
  dialog.address .description-compact{display:inline}
  dialog.address .confirm-body :global(p + p){margin-top:8px}
 }
 /* Role choice native desktop reference: keep a true modal with viewport
    margins, but allow both complete choice cards on one row. Mobile and
    the address/member confirmation variants keep their existing layout. */
 @media(min-width:640px){
  dialog.account-confirm.role{width:min(688px,calc(100vw - 32px));max-width:688px;padding-inline:23px}
  dialog.role :global(.member-role-options){grid-template-columns:minmax(0,15fr) minmax(0,16fr);gap:20px}
  dialog.role :global(.member-role-choice){min-width:0}
 }
</style>
