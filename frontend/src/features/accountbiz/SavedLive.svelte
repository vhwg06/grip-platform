<script lang="ts">
 import {savedLoadFailure,showSavedEmpty} from './saved-load-state';
 import './saved-hub.css';
 import {resolveRoute} from '../../lib/router.js';
 import {onMount,onDestroy,tick,untrack} from 'svelte'; import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {addSavedToCart} from './saved-cart';import {copyShareLink} from './share-clipboard';import {api,ApiError,messageOf} from './api';import {viewer} from './session';import {savedActor,captureSavedActor,isSavedActorCurrent,verifySavedActor} from './saved-account';import type {SavedActorTicket} from './saved-actor-epoch';import {refreshSaved} from './saved';import {refreshSavedSelections} from './selection-saved';import {sharedRecipientSavePath} from './shared-recipient-save';
 import {savedProjection,type SavedProduct} from './product-projection';import {formatPrice,type Offer} from '../storefront/catalog';import {fetchOffers} from '../storefront/repository';import {savedOfferTargets,savedOfferForSelection,fetchSavedOfferBatches,nextSavedOfferExpiry,unexpiredSavedOffers} from './saved-offers';import {savedPurchaseState} from './saved-purchase-state';
 import {configurationWithoutPack,packName,packCompositionLabel} from '../commerce/purchase-labels';
 import {savedListNameInput,savedListNameText} from './saved-list-name';
 import {savedPdpHref} from '../storefront/saved-pdp-selection';
 import {canAssignSavedSelection,canAssignOwnerSavedSelection} from './saved-list-assignment';
 import {createSavedWriteVisit,ownerSavedRoute,canRefreshSavedOwner,confirmedRedirectMessage,savedNameAction,sameSavedNameAction,type SavedRedirectReceipt,type SavedWriteVisit,type SavedNameAction} from './saved-write-visit';
 type Selection={product_id:string;variant_id:string};type List={id:string;name:string;is_default:boolean;share_ref:string|null;items:string[];selections:Selection[]};
 let {url}:{url:URL}=$props();let selectedId=$derived(url.searchParams.get('list')??'default'),share=$derived(url.searchParams.get('share'));
 let lists=$state<List[]>([]),listTicket=$state<SavedActorTicket>(),remote=$state<{name:string;selections:Selection[]}|null>(null),remoteToken=$state<string|null>(null);
 let ownedLists=$derived(listTicket?.ownerId===$savedActor.ownerId&&listTicket?.generation===$savedActor.generation&&!!$savedActor.ownerId?lists:[]),linked=$derived(ownedLists.find(l=>l.id===selectedId));
 let manage=$state(false),expanded=$state(false);
 const writeVisit=createSavedWriteVisit();let redirectReceipt:SavedRedirectReceipt<SavedActorTicket>|undefined;let mutationError=$state('');
 const renderedRoute=()=>url.pathname+url.search;
 const rawMatchesRendered=(raw:string)=>resolveRoute(raw).path===renderedRoute();
 let nameFormIntent:{action:SavedNameAction;visit:SavedWriteVisit;actor:SavedActorTicket}|undefined;
 const currentNameAction=(kind:string,ownerId:string|undefined)=>savedNameAction(kind,{ownerId,ownerRoute:ownerSavedRoute(location.hash),share,remoteReady:!!remote&&remoteToken===share,selectedId,linked,ownedIds:ownedLists.map(l=>l.id)});
 function beginNameAction(kind:string){const ticket=captureSavedActor(),action=currentNameAction(kind,ticket.ownerId);if(busy||uiActorGeneration!==ticket.generation||!isSavedActorCurrent(ticket)||!rawMatchesRendered(location.hash)||!action)return false;nameFormIntent={action,visit:writeVisit.capture(location.hash),actor:ticket};return true;}
 let createTrigger=$state<HTMLButtonElement>(),createPanel=$state<HTMLDivElement>();
 let nameError=$state('');
 async function openCreate(){if(busy||loading||share||!beginNameAction('create'))return;mode='create';title='';nameError='';const opened=nameFormIntent;await tick();if(opened&&nameFormIntent===opened&&isSavedActorCurrent(opened.actor)&&writeVisit.current(opened.visit,location.hash)&&rawMatchesRendered(location.hash))createPanel?.querySelector('input')?.focus();}
 async function closeCreate(){if(busy)return;nameFormIntent=undefined;mode='';title='';nameError='';await tick();createTrigger?.focus();}
 let renameTrigger=$state<HTMLButtonElement>(),renamePanel=$state<HTMLDivElement>();
 function currentRenameVisit(intent:NonNullable<typeof nameFormIntent>){return active&&isSavedActorCurrent(intent.actor)&&writeVisit.current(intent.visit,location.hash)&&rawMatchesRendered(location.hash)}
 async function openRename(){
  if(busy||loading||!beginNameAction('rename'))return;
  mode='rename';nameError='';title=linked?.name??'';const opened=nameFormIntent;
  await tick();if(opened&&nameFormIntent===opened&&currentRenameVisit(opened))renamePanel?.querySelector('input')?.focus();
 }
 async function closeRename(){
  if(busy||mode!=='rename')return;const opened=nameFormIntent,trigger=renameTrigger;
  nameFormIntent=undefined;mode='';title='';nameError='';
  await tick();if(opened&&currentRenameVisit(opened)&&trigger?.isConnected&&!trigger.disabled&&document.activeElement===document.body)trigger.focus();
 }
 let shareTrigger=$state<HTMLButtonElement>(),copyNotice=$state(''),copyBusy=$state(false);
 function openShare(){if(busy||loading||!linked||share)return;copyNotice='';mode='share';}
 async function closeShare(){if(busy)return;mode='';copyNotice='';await tick();shareTrigger?.focus();}
 async function copyCurrentShare(){
  const target=linked,ticket=captureSavedActor();if(!target?.share_ref||share||busy||copyBusy||!ticket.ownerId)return;
  copyBusy=true;copyNotice='';
  try{const clipboard=typeof navigator!=='undefined'?navigator.clipboard:undefined;
   const ok=await copyShareLink(location.href,target.share_ref,clipboard?.writeText?text=>clipboard.writeText(text):undefined);
   if(active&&isSavedActorCurrent(ticket)&&mode==='share'&&linked?.id===target.id&&linked.share_ref===target.share_ref)copyNotice=ok?'Đã sao chép liên kết.':'Không thể sao chép liên kết trong trình duyệt này. Bạn vẫn có thể mở liên kết chỉ đọc.';
  }finally{copyBusy=false;}
 }
 let deleteTrigger=$state<HTMLButtonElement>(),deleteCancel=$state<HTMLButtonElement>();
 async function openDelete(){if(busy||loading||!linked||linked.is_default)return;mode='delete';await tick();deleteCancel?.focus();}
 async function closeDelete(){if(busy)return;mode='';await tick();deleteTrigger?.focus();}
 async function confirmDelete(){const target=linked;if(!target||target.is_default||mode!=='delete'||busy)return;
  await mutate(async redirect=>{await api(base+'/'+encodeURIComponent(target.id),'DELETE');redirect('/saved')},'Đã xóa danh sách.');
 }
 $effect(()=>{void selectedId;manage=url.searchParams.get('manage')==='1';const raw=location.hash,arrival=writeVisit.capture(raw);expanded=false;mode='';nameFormIntent=undefined;nameError='';mutationError='';
  const receipt=redirectReceipt,actorMatches=!!receipt&&isSavedActorCurrent(receipt.actor),rendered=rawMatchesRendered(raw);
  if(receipt&&actorMatches&&receipt.route===raw&&receipt.visit===arrival.visit&&!rendered){note='';return}
  redirectReceipt=undefined;note=confirmedRedirectMessage(receipt,arrival,actorMatches&&rendered);});
 let inventory=$state<SavedProduct[]>([]),projectionReady=$state(false),loadRetry=$state(false),started=$state(false),busy=$state(false),loading=$state(true),error=$state(''),mode=$state(''),title=$state(''),note=$state(''),seq=0;let active=true,uiActorGeneration=untrack(()=>$savedActor.generation);
 onDestroy(()=>{active=false;seq++});
 $effect(()=>{const generation=$savedActor.generation;if(generation!==uiActorGeneration){uiActorGeneration=generation;redirectReceipt=undefined;nameFormIntent=undefined;mutationError='';mode='';title='';nameError='';note='';copyNotice='';manage=false;expanded=false}});
 let currentOffers=$state(new Map<string,Offer>());
 let selections=$derived(share?remote?.selections??[]:linked?.selections??[]),visible=$derived(projectionReady?selections.map(i=>{const p=inventory.find(p=>p.id===i.product_id),selected=p?.variants.find(v=>v.id===i.variant_id),offer=savedOfferForSelection(i,p,currentOffers),purchaseState=savedPurchaseState(p,i.variant_id);return {...i,p,selected,offer,purchaseState,sourceListId:linked?.id,sourceGeneration:listTicket?.generation,image:selected?.image||p?.image,choice:configurationWithoutPack(selected?.label,selected?.pack),pack:packName(selected?.pack),composition:packCompositionLabel(selected?.pack,selected?.pack_details)}}):[]);
 // Owner's saved selection references are already authorized by the private list.
 // When Catalog no longer projects the product, never infer a title, SKU or image.
 const savedReference=(p:string,v:string)=>'Sản phẩm '+p+(v?' · Biến thể '+v:'');
 const base='/engagement/lists', itemPath=(l:string,p:string,v:string)=>base+'/'+encodeURIComponent(l)+'/items/'+encodeURIComponent(p)+(v?'?variant_id='+encodeURIComponent(v):'');
 async function load(token:string|null,ticket=captureSavedActor()){const v=++seq,current=()=>active&&v===seq&&share===token&&isSavedActorCurrent(ticket);loading=true;error='';remote=null;remoteToken=null;projectionReady=false;loadRetry=false;inventory=[];let listLoaded=false,projectionStarted=false;
  if(!token&&!ticket.ownerId){lists=[];listTicket=undefined;loading=false;return}try{
  if(!token){const verified=await verifySavedActor(ticket);if(!current()||verified.status!=='signed-in'||verified.ticket.generation!==ticket.generation)return}
  const result=token?await api<{name:string;selections:Selection[]}>('/engagement/shared/'+encodeURIComponent(token)):await api<List[]>(base);
  if(!current())return;listLoaded=true;if(Array.isArray(result)){lists=result;listTicket=ticket;await refreshSaved()}else{remote=result;remoteToken=token}
  if(!current())return;projectionStarted=true;
  const items=Array.isArray(result)?result.flatMap(l=>l.items):result.selections.map(i=>i.product_id);const found=await savedProjection(items,true);
  if(current()){inventory=found;projectionReady=true}
 }catch(e){if(current()){
  const outcome=savedLoadFailure({share:!!token,listLoaded,projectionStarted,status:e instanceof ApiError?e.status:undefined,fallback:messageOf(e)});
  loadRetry=outcome.retry;error=outcome.message
 }}finally{if(current())loading=false}}
 onMount(()=>{writeVisit.observe(location.hash);const observe=(e:HashChangeEvent)=>{const i=e.newURL.indexOf('#');writeVisit.observe(i>=0?e.newURL.slice(i):'')};window.addEventListener('hashchange',observe);started=true;return()=>window.removeEventListener('hashchange',observe)});
 $effect(()=>{if(started)void load(share,$savedActor)});
 // Offers are optional current commerce data for this displayed list only, not saved membership or a price promise.
 $effect(()=>{currentOffers=new Map();if(!projectionReady)return;const targets=savedOfferTargets(selections,inventory);if(!targets.length)return;const ctl=new AbortController();
  void fetchSavedOfferBatches(targets,fetchOffers,ctl.signal).then(result=>{if(!ctl.signal.aborted)currentOffers=result}).catch(()=>{});return()=>ctl.abort()});
 $effect(()=>{const snapshot=currentOffers,now=Date.now(),expiry=nextSavedOfferExpiry(snapshot,now);if(expiry===undefined)return;const timer=setTimeout(()=>{if(currentOffers===snapshot)currentOffers=unexpiredSavedOffers(snapshot,Date.now())},Math.min(2_147_483_647,Math.max(1,expiry-now)));return()=>clearTimeout(timer)});
 async function mutate(fn:(redirect:(path:string)=>void)=>Promise<unknown>,msg='Đã lưu thay đổi.'){
  const ticket=captureSavedActor(),visit=writeVisit.capture(location.hash),rendered=renderedRoute(),wasShared=!!share;
  const actorCurrent=()=>active&&isSavedActorCurrent(ticket),current=()=>actorCurrent()&&renderedRoute()===rendered&&rawMatchesRendered(location.hash)&&writeVisit.current(visit,location.hash);
  if(busy||!ticket.ownerId||uiActorGeneration!==ticket.generation||!current())return;
  let redirected=false,acknowledged=false;
  const redirect=(path:string)=>{acknowledged=true;if(!current())return;const route='#'+path;if(route===visit.route){note=msg;return}redirected=true;redirectReceipt={route,visit:visit.visit+1,actor:ticket,message:msg};location.hash=path};
  busy=true;error='';mutationError='';note='';
  try{
   await fn(redirect);acknowledged=true;
   if(!actorCurrent())return;
   // The write is acknowledged. Its separate readback may fail without making the write unconfirmed.
   if(current()){mode='';note=msg}
   if(canRefreshSavedOwner(actorCurrent(),ownerSavedRoute(location.hash),!share,redirected&&wasShared))await load(null,ticket);
  }catch(e){if(current()){if(acknowledged){note=msg;error=messageOf(e)}else mutationError=messageOf(e)}}finally{busy=false}
 }
 async function add(p:SavedProduct,v:string){const ticket=captureSavedActor(),current=()=>active&&isSavedActorCurrent(ticket);if(busy||!current()||!selections.some(s=>s.product_id===p.id&&s.variant_id===v))return;busy=true;error='';note='';try{await addSavedToCart(p.slug,p.id,v);if(current())note='Đã thêm lựa chọn vào giỏ hàng.'}catch(e){if(current())error=e instanceof Error?e.message:messageOf(e)}finally{busy=false}}
 async function assignSavedItem(sourceId:string|undefined,sourceGeneration:number|undefined,productId:string,variantId:string,dest:string){
  const ticket=captureSavedActor(),source=linked;
  if(!active||share||busy||loading||!projectionReady||!ticket.ownerId||!isSavedActorCurrent(ticket)||uiActorGeneration!==ticket.generation||sourceGeneration!==ticket.generation||listTicket?.ownerId!==ticket.ownerId||listTicket?.generation!==ticket.generation)return;
  const selection={product_id:productId,variant_id:variantId},p=inventory.find(row=>row.id===productId);
  if(!canAssignOwnerSavedSelection(selection,p,sourceId,source,dest,ownedLists))return;
  const path=itemPath(dest,productId,variantId);
  await mutate(()=>api(path,'PUT'),'Đã thêm vào danh sách.');
 }
 async function saveSharedItem(productId:string,variantId:string){
  const ticket=captureSavedActor(),current=()=>active&&isSavedActorCurrent(ticket);if(!share||!$viewer||!ticket.ownerId||!current()||busy||loading||!projectionReady)return;
  const selection=remote?.selections.find(s=>s.product_id===productId&&s.variant_id===variantId),p=inventory.find(row=>row.id===productId);
  const path=selection&&sharedRecipientSavePath(selection,p);if(!path)return;
  busy=true;error='';note='';try{await api(path,'PUT');if(current()){note='Đã lưu sản phẩm vào danh sách của bạn.';await Promise.allSettled([refreshSaved(),refreshSavedSelections()]);}}catch(e){if(current())error=messageOf(e)}finally{busy=false}
 }
 async function submitName(e:SubmitEvent){e.preventDefault();const ticket=captureSavedActor(),intent=nameFormIntent,action=currentNameAction(mode,ticket.ownerId);
  if(busy||!intent||!action||uiActorGeneration!==ticket.generation||!isSavedActorCurrent(intent.actor)||!writeVisit.current(intent.visit,location.hash)||!rawMatchesRendered(location.hash)||!sameSavedNameAction(intent.action,action))return;
  const input=savedListNameInput(title);
  if(!input.ok){nameError=input.message;const form=e.currentTarget as HTMLFormElement;await tick();if(active&&form.isConnected&&isSavedActorCurrent(ticket)&&writeVisit.current(intent.visit,location.hash)&&rawMatchesRendered(location.hash))form.querySelector<HTMLInputElement>('input[name="saved-list-name"]')?.focus();return;}
  nameError='';const name=input.name,openedPanel=action.kind==='rename'?renamePanel:undefined,trigger=renameTrigger;
  let restoreFocus=!!openedPanel?.contains(document.activeElement);
  const focusMoved=(event:FocusEvent)=>{if(event.target instanceof Node&&event.target!==document.body&&!openedPanel?.contains(event.target))restoreFocus=false};
  if(restoreFocus)document.addEventListener('focusin',focusMoved);
  try{
   await mutate(async redirect=>{
    if(action.kind==='create'){const created=await api<{id:string}>(base,'POST',{name});redirect('/saved?list='+created.id)}
    else if(action.kind==='copy'){const created=await api<{id:string}>('/engagement/shared/'+encodeURIComponent(action.share)+'/copy','POST',{name});redirect('/saved?list='+created.id)}
    else{await api(base+'/'+encodeURIComponent(action.id),'PATCH',{name})}
   });
   if(action.kind==='rename'&&mode===''){await tick();if(restoreFocus&&currentRenameVisit(intent)&&trigger?.isConnected&&!trigger.disabled&&document.activeElement===document.body)trigger.focus()}
  }finally{if(openedPanel)document.removeEventListener('focusin',focusMoved)}
 }
</script>
<section class="ab saved-hub">
 <header class="hub-head"><h1>{share?'Danh sách được chia sẻ':'Đã lưu'}</h1>
 {#if !share}<button bind:this={createTrigger} class="create" aria-expanded={mode==='create'} disabled={busy||loading} onclick={openCreate}>+ Tạo danh sách</button>{/if}
 <p>{#if share}Người nhận chỉ xem được các sản phẩm trong danh sách.{:else}<span class="desktop-copy">Lưu sản phẩm để quay lại khi bạn sẵn sàng mua.</span><span class="mobile-copy">Lưu sản phẩm để xem lại sau.</span>{/if}</p></header>
 {#if loading}<p aria-busy="true">Đang tải danh sách…</p>{/if}{#if error}<p class="warning" role="alert">{error}</p>{#if loadRetry}<button class="link" disabled={loading||busy} onclick={()=>void load(share)}>Thử lại</button>{/if}{/if}{#if mutationError}<p class="warning" role="alert">{mutationError}</p>{/if}
 <div class={['hub-layout',{shared:!!share}]}>{#if !share}<nav class="hub-rail" aria-label="Danh sách"><h3>Danh sách của bạn</h3>
 {#each ownedLists as l}<a href={'#/saved?list='+encodeURIComponent(l.id)} aria-current={l.id===selectedId?'page':undefined}><span>{l.is_default?'Đã lưu':l.name}</span><small>{l.selections.length} sản phẩm</small></a>{/each}
 <p>Danh sách mới là riêng tư cho đến khi bạn bật chia sẻ.</p></nav>{/if}
 <div class="hub-body">
 {#if (share?remote:linked)}<header class="list-head"><div><h2><span class="mobile-copy">Sản phẩm trong&nbsp;</span>{share?remote?.name:linked?.is_default?'Đã lưu':linked?.name}</h2><small>{selections.length} sản phẩm</small></div>
 {#if linked&&!share}<button class="action" aria-expanded={manage} onclick={()=>manage=!manage}>{manage?'Đóng quản lý':'Xem danh sách'}</button>
 {:else if remote&&$viewer}<Button variant="secondary" onclick={()=>{if(beginNameAction('copy')){mode='copy';nameError='';title=(remote?.name??'Danh sách')+' (bản sao)'}}}>Sao chép danh sách</Button>{:else if remote}<a href={'#/account/sign-in?returnTo='+encodeURIComponent('/saved?share='+share)} class="cta secondary">Đăng nhập để sao chép danh sách</a>{/if}</header>{/if}
 {#if manage&&linked&&!share}<div class="row list-management"><button bind:this={shareTrigger} class="link" aria-expanded={mode==='share'} disabled={busy||loading} onclick={openShare}>Chia sẻ</button>{#if !linked.is_default}<button bind:this={renameTrigger} class="link" aria-expanded={mode==='rename'} disabled={busy||loading} onclick={openRename}>Đổi tên</button><button bind:this={deleteTrigger} class="link" aria-expanded={mode==='delete'} disabled={busy||loading} onclick={openDelete}>Xóa danh sách</button>{/if}</div>{/if}
 {#if mode==='create'&&!share}<div bind:this={createPanel} role="dialog" tabindex="-1" aria-modal="false" aria-labelledby="create-list-heading" aria-describedby="create-list-privacy" class="saved-create-panel saved-state-panel" onkeydown={e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();void closeCreate();}}}>
 <small class="state-eyebrow">TẠO DANH SÁCH</small><h2 id="create-list-heading">Tạo danh sách mới</h2>
 <p class="state-helper">Tên danh sách giúp bạn gom sản phẩm theo ý định.</p>
 <form class="create-list-form" novalidate onsubmit={submitName}>
  <div class="create-name-field"><Input label="Tên danh sách" name="saved-list-name" required bind:value={title} error={nameError} oninput={()=>nameError=''} disabled={busy}/></div>
  {#if nameError}<p class="grip-sr" role="alert">{nameError}</p>{/if}
  <small id="create-list-privacy" class="state-privacy">Riêng tư theo mặc định</small>
  <div class="create-list-actions"><button type="button" disabled={busy} onclick={closeCreate}>Hủy</button><button type="submit" disabled={busy||!savedListNameText(title)}>Tạo danh sách</button></div>
 </form></div>
 {:else if mode==='rename'&&linked&&!share&&!linked.is_default}<div bind:this={renamePanel} role="dialog" tabindex="-1" aria-modal="false" aria-labelledby="rename-list-heading" class="saved-rename-dialog" onkeydown={e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();void closeRename();}}}>
 <h3 id="rename-list-heading" aria-label="Đổi tên danh sách">ĐỔI TÊN</h3>
 <form class="rename-list-form" novalidate onsubmit={submitName}>
  <div class="rename-name-field"><Input label="Tên danh sách" name="saved-list-name" required bind:value={title} error={nameError} oninput={()=>nameError=''} disabled={busy}/></div>
  {#if nameError}<p class="grip-sr" role="alert">{nameError}</p>{/if}
  <button class="rename-submit" type="submit" disabled={busy}><span class="desktop-copy">Lưu thay đổi</span><span class="mobile-copy">Lưu</span></button>
  <button class="rename-cancel" type="button" disabled={busy} onclick={closeRename}>Hủy</button>
 </form></div>
 {:else if mode==='copy'}<form class="panel subtle stack" novalidate onsubmit={submitName}><Input label="Tên danh sách" name="saved-list-name" required bind:value={title} error={nameError} oninput={()=>nameError=''}/>{#if nameError}<p class="grip-sr" role="alert">{nameError}</p>{/if}<div class="row"><Button type="submit" disabled={busy}>Lưu</Button><Button variant="secondary" onclick={()=>{nameFormIntent=undefined;mode='';nameError=''}}>Hủy</Button></div></form>
 {:else if mode==='delete'&&linked&&!linked.is_default}<div role="dialog" tabindex="-1" aria-modal="false" aria-labelledby="delete-list-heading" aria-describedby="delete-list-description" class="saved-delete-dialog" onkeydown={e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();void closeDelete();}}}>
 <small class="delete-eyebrow">XÓA DANH SÁCH</small><h3 id="delete-list-heading">Xóa danh sách “{linked.name}”?</h3>
 <p id="delete-list-description">Sản phẩm không bị xóa khỏi Catalog.</p>
 <div class="delete-actions"><button bind:this={deleteCancel} disabled={busy} onclick={closeDelete}>Hủy</button><button disabled={busy} onclick={confirmDelete}>Xóa danh sách</button></div>
 </div>
 {:else if mode==='share'&&linked}<section aria-labelledby="share-panel-heading" class={['saved-share-panel',{'share-enabled':!!linked.share_ref}]}>
 <h3 id="share-panel-heading">{linked.share_ref?'Đã bật chia sẻ':'Chia sẻ danh sách'}</h3>
 <p class="share-intro">{linked.share_ref?'Người có liên kết có thể xem danh sách.':'Danh sách riêng tư. Hiện chỉ mình bạn xem được.'}</p>
 {#if linked.share_ref}<div class="share-explanation"><p>Họ không thể đổi tên, thêm hoặc xóa sản phẩm.</p><small>Nguồn chia sẻ không chuyển quyền sở hữu.</small></div>
 <div class="share-primary-actions"><button class="copy-share" disabled={busy||copyBusy} onclick={copyCurrentShare}>Sao chép liên kết</button><button class="revoke-share" disabled={busy} onclick={()=>mutate(()=>api(base+'/'+linked!.id+'/share','PUT',{enabled:false}),'Đã thu hồi liên kết.')}>Thu hồi liên kết</button></div>
 <p class="copy-feedback" role="status">{copyNotice}</p>
 <div class="share-secondary-actions"><a class="link" href={'#/saved?share='+linked.share_ref}>Mở liên kết chỉ đọc</a><button class="link" disabled={busy} onclick={closeShare}>Đóng</button></div>
 {:else}<div class="share-explanation"><p>Chia sẻ chỉ mở quyền xem danh sách.</p><small>Bạn có thể tắt liên kết bất kỳ lúc nào.</small></div>
 <div class="share-primary-actions"><button class="enable-share" disabled={busy} onclick={()=>mutate(()=>api(base+'/'+linked!.id+'/share','PUT',{enabled:true}),'Đã bật chia sẻ. Mở cài đặt chia sẻ để lấy liên kết.')}>Bật chia sẻ chỉ đọc</button></div>
 <div class="share-secondary-actions"><button class="link" disabled={busy} onclick={closeShare}>Đóng</button></div>{/if}
 </section>{/if}
 
 {#if showSavedEmpty(selections.length,loading,error,mode)}
 {#if linked&&!share}<section aria-labelledby="empty-list-heading" class="saved-empty-panel saved-state-panel">
  <h2 id="empty-list-heading">{linked.is_default?'Danh sách đã lưu':linked.name}</h2>
  <small class="state-eyebrow">{linked.is_default?'DANH SÁCH MẶC ĐỊNH':'DANH SÁCH CÓ TÊN'}</small>
  <p class="empty-state-title">{linked.is_default?'Chưa có sản phẩm đã lưu':'Chưa có sản phẩm trong danh sách này'}</p>
  <p class="state-helper">{linked.is_default?'Lưu sản phẩm từ Catalog để giữ lại ý định mua.':'Thêm sản phẩm từ cửa hàng vào danh sách “'+linked.name+'”.'}</p>
  <small class="state-privacy">{linked.share_ref?'Danh sách đang cho phép xem bằng liên kết.':linked.is_default?'Danh sách riêng tư theo mặc định.':'Danh sách có tên này riêng tư cho đến khi bạn bật chia sẻ.'}</small>
  <a class="empty-list-cta" href="#/catalog">Khám phá sản phẩm</a>
 </section>{:else}<p>Danh sách trống. <a class="link" href="#/catalog">Khám phá danh mục</a></p>{/if}
 {/if}
 <div class={['hub-cards',{expanded:expanded||manage||!!share}]}>{#each visible as {product_id,variant_id,p,selected,offer,purchaseState,sourceListId,sourceGeneration,image,choice,pack,composition} (product_id+'|'+variant_id)}<article>
 {#if p}
 <a class="photo" href={savedPdpHref(p.id,p.slug,variant_id)} aria-label={'Xem '+p.name}>{#if image}<img src={image} alt={p.name}/>{:else}<span>Chưa có ảnh</span>{/if}</a>
 <div class="card-copy"><h3>{p.name}</h3><p>{p.description}</p>{#if !variant_id||selected}{#if offer}<strong>Giá ưu đãi: {formatPrice(offer.effective)}</strong><small>Giá thường: <s>{formatPrice(offer.base)}</s> · Tiết kiệm {formatPrice(offer.base-offer.effective)}</small>{:else}<strong>{!variant_id&&p.variants.length>1?'Giá mặc định: ':''}{formatPrice(selected?.price_vnd??p.price)}</strong>{/if}{/if}<div class="card-bottom"><small>{p.variants.length} lựa chọn</small><a href={savedPdpHref(p.id,p.slug,variant_id)}>Xem chi tiết</a></div>
 {#if variant_id}{#if selected}{#if choice}<small>Biến thể: {choice}</small>{/if}{#if pack}<small>Quy cách: {pack+(composition?' · '+composition:'')}</small>{/if}{#if purchaseState==='unavailable'}<small>Biến thể: Hiện chưa thể mua</small>{/if}{:else}<small>Biến thể: Không còn khả dụng</small>{/if}{:else if purchaseState==='unavailable'}<small>Sản phẩm hiện chưa thể mua</small>{:else if purchaseState==='requires-options'}<small>Chọn tùy chọn ở trang sản phẩm trước khi thêm vào giỏ.</small>{:else if purchaseState==='missing'}<small>Chưa có lựa chọn khả dụng</small>{/if}</div>
 {:else}<h3>Sản phẩm không còn khả dụng</h3><small>Không thể mua sản phẩm này từ danh mục hiện tại.</small>
 {#if !share&&linked}<small class="saved-reference">Tham chiếu đã lưu: {savedReference(product_id,variant_id)}</small>{/if}{/if}
 {#if manage||share}<div class="stack sm">{#if p}{#if purchaseState==='can-attempt'}<Button disabled={busy} onclick={()=>add(p,variant_id)}>Thêm vào giỏ hàng</Button>{/if}
 {/if}
 {#if share&&$viewer&&sharedRecipientSavePath({product_id,variant_id},p)}<Button variant="secondary" disabled={busy||loading} onclick={()=>saveSharedItem(product_id,variant_id)}>Lưu vào danh sách của tôi</Button>{/if}
 {#if !share&&linked}<button class="link" aria-label={!p?'Xóa khỏi danh sách: '+savedReference(product_id,variant_id):undefined} disabled={busy} onclick={()=>mutate(()=>api(itemPath(linked!.id,product_id,variant_id),'DELETE'),'Đã xóa lựa chọn khỏi danh sách.')}>Xóa khỏi danh sách</button>
 {#if ownedLists.length>1}{#if canAssignSavedSelection({product_id,variant_id},p)}<label>Thêm vào danh sách khác<select disabled={busy||loading} onchange={e=>{const dest=e.currentTarget.value;e.currentTarget.value='';if(dest)void assignSavedItem(sourceListId,sourceGeneration,product_id,variant_id,dest)}}><option value="">Chọn danh sách</option>{#each ownedLists.filter(l=>l.id!==linked?.id) as l}<option value={l.id}>{l.name}</option>{/each}</select></label>{:else}<small>Không thể thêm lựa chọn này vào danh sách khác từ Catalog hiện tại.</small>{/if}{/if}{/if}
 </div>{/if}
 </article>{/each}</div>
 {#if !share&&!manage}<button class="action more desktop-copy" hidden={visible.length<=2} aria-expanded={expanded} onclick={()=>expanded=!expanded}>{expanded?'Thu gọn':'+ '+(visible.length-2)+' sản phẩm khác'}</button><button class="action more mobile-copy" hidden={visible.length<=1} aria-expanded={expanded} onclick={()=>expanded=!expanded}>{expanded?'Thu gọn':'+ '+(visible.length-1)+' sản phẩm khác'}</button>{/if}
 </div></div><small aria-live="polite">{note}</small></section>
