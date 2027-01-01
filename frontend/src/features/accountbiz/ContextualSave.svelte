<script lang="ts">
 import {onMount,tick} from 'svelte';
 import {savedActor,captureSavedActor,isSavedActorCurrent,verifySavedActor} from './saved-account';
 import {mayApplySavedIntent,savedIntentWanted,type SavedActorTicket} from './saved-actor-epoch';
 import {ApiError} from './api';
 import {listingSaveReceipt} from './selection-intent';
 import {savedSelections,refreshListingSelections,signInToSave,setSavedSelection,consumeRestoredSelection} from './selection-saved';
 let {productId,variantId,surface,quantity=1,restored=false,beforeAuthenticate}:{productId:string;variantId?:string;surface:'pdp'|'listing';quantity?:number;restored?:boolean;beforeAuthenticate?:()=>void}=$props();
 let phase=$state<''|'auth'|'back'|'back-other'|'failed'>(''),busy=$state(false),wanted=true,notice=$state(''),active=true;
 let stateKey=$state(''),stateTicket=$state<SavedActorTicket>(),retryTicket:SavedActorTicket|undefined,previousRestore=false,panel=$state<HTMLElement>(),trigger=$state<HTMLButtonElement>();
 let retryFocusController:AbortController|undefined;
 let current=$derived(productId+'|'+(variantId??'')),isSaved=$derived(!!$savedActor.ownerId&&$savedSelections.some(x=>x.productId===productId&&x.variantId===variantId));
 let stateMatches=$derived(stateKey===current&&stateTicket?.ownerId===$savedActor.ownerId&&stateTicket?.generation===$savedActor.generation);
 let shown=$derived(stateMatches?phase:''),shownNotice=$derived(stateMatches?notice:'');
 let left=$state(16),top=$state(16);
 function position(){
  if(!panel||!trigger)return;
  const r=trigger.getBoundingClientRect(),h=panel.offsetHeight,w=panel.offsetWidth;
  left=Math.max(8,Math.min(r.left,window.innerWidth-w-8));
  const above=r.top-8-h,below=r.bottom+8;
  // The anchor can be offscreen after a native modal restores focus/scroll.
  // Clamp either placement candidate; an "above" candidate alone is not bounded.
  const preferred=below+h<=window.innerHeight-8?below:above;
  top=Math.max(8,Math.min(preferred,window.innerHeight-h-8));
 }
 let pdp=$derived(surface==='pdp');
 async function show(next:typeof phase,key:string,ticket=captureSavedActor()){if(!active||key!==current||!isSavedActorCurrent(ticket))return;stateKey=key;stateTicket=ticket;phase=next;await tick();if(active&&key===current&&isSavedActorCurrent(ticket)&&panel&&next){trigger?.scrollIntoView({block:'nearest'});position();panel.focus({preventScroll:true})}}
 function publishNotice(value:string,key:string,ticket:SavedActorTicket){if(!active||key!==current||!isSavedActorCurrent(ticket))return;stateKey=key;stateTicket=ticket;phase='';notice=value}
 $effect(()=>{const returned=restored,key=current;if(returned&&!previousRestore)void show('back',key);previousRestore=returned});
 onMount(()=>{if(surface==='listing'){void refreshListingSelections().catch(()=>{});const ticket=captureSavedActor(),receipt=listingSaveReceipt(consumeRestoredSelection(productId),variantId);if(receipt!=='none')void show(receipt,current,ticket)}window.addEventListener('scroll',position,true);window.addEventListener('resize',position);return()=>{active=false;retryFocusController?.abort();window.removeEventListener('scroll',position,true);window.removeEventListener('resize',position)}});
 function dismiss(){phase='';notice='';if(variantId){trigger?.focus();return}void tick().then(()=>{if(active)trigger?.closest('.catalog-card')?.querySelector<HTMLAnchorElement>('a.photo')?.focus({preventScroll:true})})}
 // A successful retry removes its focused dialog. Restore the originating
 // Save control only while that is still the user's active interaction.
 // Disabling Retry may leave focus on BODY temporarily; an actual outside
 // focus/pointer action, keyboard navigation or route change cancels intent.
 function captureRetryFocus(retry:boolean,key:string,actor:SavedActorTicket){
  const origin=panel,route=location.hash;
  if(!retry||shown!=='failed'||!origin?.contains(document.activeElement))return;
  const ctl=new AbortController();retryFocusController?.abort();retryFocusController=ctl;
  const cancel=()=>ctl.abort();
  const outside=(e:Event)=>{const target=e.target;
   if(target instanceof Node&&!origin.contains(target)&&!(e.type==='focusin'&&(target===document.body||target===document.documentElement)))cancel()};
  const navigation=(e:KeyboardEvent)=>{if(e.key==='Tab'||e.key==='Escape')cancel()};
  document.addEventListener('focusin',outside,{capture:true,signal:ctl.signal});
  document.addEventListener('pointerdown',outside,{capture:true,signal:ctl.signal});
  document.addEventListener('keydown',navigation,{capture:true,signal:ctl.signal});
  window.addEventListener('hashchange',cancel,{signal:ctl.signal});
  return {current:()=>{const focus=document.activeElement;
    return !ctl.signal.aborted&&active&&key===current&&isSavedActorCurrent(actor)&&location.hash===route&&(!focus||focus===document.body||focus===document.documentElement||origin.contains(focus))},
   dispose:()=>{ctl.abort();if(retryFocusController===ctl)retryFocusController=undefined}};
 }
 async function apply(retry=false){
  const pid=productId,vid=variantId,key=current;if(!vid||busy)return;
  const clicked=retry?retryTicket:captureSavedActor();if(!clicked||!isSavedActorCurrent(clicked)){dismiss();return}
  const retryFocus=captureRetryFocus(retry,key,clicked);let saved=false;
  busy=true;notice='';if(!retry){wanted=savedIntentWanted(clicked,isSaved);retryTicket=clicked;}
  try{const verified=await verifySavedActor(clicked);if(!active||current!==key||verified.status==='stale')return;
   if(verified.status==='guest'){if(clicked.ownerId){publishNotice('Tài khoản đã thay đổi. Vui lòng chọn lại thao tác lưu.',key,verified.ticket);return}wanted=true;retryTicket=verified.ticket;await show('auth',key,verified.ticket);return}
   if(!mayApplySavedIntent(clicked,verified.ticket,wanted)){publishNotice('Tài khoản đã thay đổi. Vui lòng chọn lại thao tác lưu.',key,verified.ticket);return}
   const ticket=verified.ticket;retryTicket=ticket;
   if(await setSavedSelection(pid,vid,wanted,ticket)){publishNotice(wanted?'Đã lưu lựa chọn.':'Đã bỏ lưu lựa chọn.',key,ticket);saved=true;}
  }catch(e){const ticket=retryTicket;if(!ticket||!active||current!==key||!isSavedActorCurrent(ticket))return;
   if(e instanceof ApiError&&e.status===401){publishNotice('Phiên đăng nhập cần được xác nhận lại. Vui lòng chọn lại thao tác lưu.',key,ticket);void refreshListingSelections().catch(()=>{})}else await show('failed',key,ticket)}
  finally{
   if(active)busy=false;
   if(saved&&retryFocus){
    await tick();
    if(retryFocus.current()&&trigger?.isConnected&&!trigger.disabled)trigger.focus({preventScroll:true});
   }
   retryFocus?.dispose();
  }
 }
 function authenticate(){if(!variantId||busy||shown!=='auth'||$savedActor.ownerId)return;try{if(surface==='listing')beforeAuthenticate?.();signInToSave(productId,variantId,{quantity})}catch{void show('failed',current)}}
</script>
<div class={['contextual-save',surface]}>
 <button bind:this={trigger} class="trigger" aria-label={shown?'Đóng trạng thái lưu':undefined} aria-pressed={isSaved} aria-expanded={!!shown} disabled={busy||(!variantId&&!shown)} onclick={()=>shown?dismiss():apply()}>{isSaved?'Đã lưu':'Lưu sản phẩm'}</button>
 {#if shown}<div role="dialog" bind:this={panel} class={['save-state',shown]} style:left={left+'px'} style:top={top+'px'} tabindex="-1" aria-label={shown==='auth'?'Đăng nhập để lưu':shown==='back'?'Quay lại sản phẩm':shown==='back-other'?'Đã lưu lựa chọn trước đó':'Chưa thể lưu sản phẩm'} onkeydown={e=>{if(e.key==='Escape'){e.preventDefault();dismiss()}}}>
  {#if shown==='auth'}<small>CHƯA ĐĂNG NHẬP</small><h3>Đăng nhập để lưu</h3><p>Lưu sản phẩm sau khi đăng nhập.</p><div class="choices"><button onclick={authenticate}>Đăng nhập để lưu</button></div>
   <footer>{pdp?'Quay lại đúng trang sản phẩm.':'Giữ lại sản phẩm đang xem.'}</footer>
  {:else if shown==='back'}<small>SAU KHI ĐĂNG NHẬP</small><h3>Quay lại sản phẩm</h3><p>{pdp?'Đã giữ lại sản phẩm đang xem.':'Vị trí xem được giữ nguyên.'}</p><div class="choices"><button class="saved" onclick={dismiss}>Đã lưu</button><a href="#/saved?list=default&manage=1">Đổi danh sách</a></div>
   <footer><span class="long">Đã lưu vào&nbsp;</span><span class="short">Vào&nbsp;</span>Danh sách mặc định.</footer>
  {:else if shown==='back-other'}<small>SAU KHI ĐĂNG NHẬP</small><h3>Đã lưu lựa chọn trước đó</h3><p class="reason">Cấu hình đang hiển thị đã thay đổi.</p><div class="choices"><button class="saved" onclick={dismiss}>Đóng</button><a href="#/saved?list=default&manage=1">Xem danh sách đã lưu</a></div><footer>Không thay đổi lựa chọn hiện tại.</footer>
  {:else}<small>KHÔNG THỂ LƯU</small><h3>Chưa thể lưu sản phẩm.</h3><p class="reason">Sản phẩm vẫn ở đây. Hãy thử lại.</p><div class="choices"><button disabled={busy} onclick={()=>apply(true)}>Thử lại</button></div><footer>Không rời khỏi sản phẩm.</footer>{/if}
 </div>{:else if shownNotice}<small class="save-notice" role="status">{shownNotice}</small>{/if}
</div>
<style>
.contextual-save{position:relative;min-width:0}.contextual-save .trigger,.save-state button,.save-state a{font-family:inherit;cursor:pointer}.trigger{border:1px solid var(--line);border-radius:8px;background:var(--surface);min-height:44px;color:var(--ink);padding:0 16px;font-size:14px}.trigger:disabled{opacity:.6;cursor:not-allowed}.listing .trigger{min-height:36px;color:var(--accent)}
.save-state{z-index:55;position:fixed;width:min(320px,calc(100vw - 16px));max-height:calc(100vh - 16px);overflow:auto;min-height:220px;padding:15px 15px 15px;margin:0;background:var(--subtle);border:1px solid var(--line);border-radius:8px;color:var(--ink);text-align:left;overflow-wrap:anywhere}.pdp .save-state{min-height:230px}.save-state:focus{outline:0}.save-state small,.save-state footer{font:500 13px/18px var(--font-sans,Geist,sans-serif);color:var(--muted)}.save-state h3{font:600 27px/32px var(--font-sans,Geist,sans-serif);letter-spacing:-.6px;margin:10px 0 0}.save-state p{font:400 16px/22px var(--font-sans,Geist,sans-serif);color:var(--muted);margin:0}.choices{display:flex;gap:20px;align-items:center;margin-top:22px}.choices button,.choices a{border-radius:8px;padding:0 13px;min-height:40px;color:var(--surface);background:var(--accent);border:1px solid transparent;text-align:left;font-size:12px;text-decoration:none;display:inline-flex;align-items:center}.auth .choices button{width:164px}.choices .saved{width:110px;color:var(--ink);background:transparent;border-color:var(--line)}.choices a{width:126px;color:var(--accent);background:var(--surface);border-color:var(--line)}.save-state footer{margin-top:16px} .back small,.back footer,.back-other small,.back-other footer{color:#24694d}.back-other h3{font-size:22px;line-height:28px}.back-other .reason{font-size:13px;line-height:18px}.failed{background:#f7eae6;border-color:#eabdb3}.failed small{color:#ad3428}.failed h3{font-size:22px}.failed .reason{font-size:13px}.failed .choices button{min-width:110px}.save-notice{display:block;color:var(--muted);font-size:12px}.short{display:none}
@media(max-width:759px){.save-state,.pdp .save-state{width:min(350px,calc(100vw - 16px));min-height:144px;padding:10px 15px 0}.listing .save-state{max-width:342px}.save-state h3{margin-top:3px;font-size:26px;line-height:32px}.save-state p:not(.reason),.long{display:none}.short{display:inline}.choices{margin-top:0;gap:12px}.auth .choices button{width:160px}.choices .saved{width:100px}.save-state footer{margin-top:10px}.save-state.failed,.pdp .save-state.failed{min-height:180px} .save-state.failed h3,.save-state.back-other h3{font-size:22px;line-height:28px}.failed .choices{margin-top:16px}}
/* Native PDP Save states 1005:10615/10622 and 1005:10629/10635.
   Keep the real scoped dialog and flow; match the vector panel roles and
   relative control anchors, using the existing Geist face. The exported glyphs
   have no font metadata; 28px/600 was calibrated against both title paths. */
.pdp .save-state:is(.auth,.back){border-radius:10px}
.pdp .save-state:is(.auth,.back)>small{display:block;font:500 13px/18px var(--font);letter-spacing:.1px;padding-top:2px}
.pdp .save-state:is(.auth,.back)>h3{font:600 28px/36px var(--font);letter-spacing:-.2px;margin:8px 0 0}
.pdp .save-state:is(.auth,.back)>.choices{flex-wrap:wrap;margin-top:24px}
.pdp .save-state:is(.auth,.back)>footer{font:500 13px/18px var(--font);letter-spacing:.2px;margin-top:19px}
.pdp .save-state.back>small,.pdp .save-state.back>footer{color:var(--success)}
@media(max-width:759px){
 .pdp .save-state:is(.auth,.back)>small{padding-top:3px}
 .pdp .save-state:is(.auth,.back)>h3{margin-top:2px}
 .pdp .save-state:is(.auth,.back)>.choices{margin-top:2px}
 .pdp .save-state:is(.auth,.back)>footer{line-height:16px;margin-top:14px}
}
/* Listing native contextual states 1005:10589/10596 and 10603/10609:
   same title/control anchors as the PDP, with the listing's distinct width,
   helper text and desktop footer position. Keep Wave7 PDP rules untouched. */
.listing .save-state:is(.auth,.back){border-radius:10px}
.listing .save-state:is(.auth,.back)>small{display:block;font:500 13px/18px var(--font);letter-spacing:.1px;padding-top:2px}
.listing .save-state:is(.auth,.back)>h3{font:600 28px/36px var(--font);letter-spacing:-.2px;margin:8px 0 0}
.listing .save-state:is(.auth,.back)>.choices{flex-wrap:wrap;margin-top:24px}
.listing .save-state:is(.auth,.back)>footer{font:500 13px/18px var(--font);letter-spacing:.2px;margin-top:17px}
.listing .save-state.back>small,.listing .save-state.back>footer{color:var(--success)}
/* Direct recoverable Save failures 1015:11293–11296. Source colors,
   text/control anchors and retained native bounds at both surfaces.
   Match the outlined heading width with the bundled Geist face, without
   changing the real failed/Retry state or clipping localized copy. */
.contextual-save .save-state.failed{background:#f8e9e6;border-color:#edc9c4;border-radius:10px}
.contextual-save .save-state.failed>small{display:block;font:500 13px/18px var(--font);color:var(--danger);padding-top:1px}
.contextual-save .save-state.failed>h3{font:600 23px/32px var(--font);letter-spacing:-.3px;margin:8px 0 0}
.contextual-save .save-state.failed>p.reason{font:400 13px/22px var(--font);margin:7px 0 0}
.contextual-save .save-state.failed>.choices{flex-wrap:wrap;margin-top:22px}
.contextual-save .save-state.failed>.choices button{font:var(--label);letter-spacing:.2px}
.contextual-save .save-state.failed>footer{font:500 13px/18px var(--font);margin-top:15px}
@media(max-width:759px){
 .listing .save-state:is(.auth,.back)>small{padding-top:3px}
 .listing .save-state:is(.auth,.back)>h3{margin-top:2px}
 .listing .save-state:is(.auth,.back)>.choices{margin-top:2px}
 .listing .save-state:is(.auth,.back)>footer{line-height:16px;margin-top:14px}
 .contextual-save .save-state.failed>small{padding-top:2px}
 .contextual-save .save-state.failed>h3{line-height:30px;margin-top:6px}
 .contextual-save .save-state.failed>.choices{margin-top:16px}
 .contextual-save .save-state.failed>footer{margin-top:5px}
}
</style>
