<script lang="ts">
 import {onDestroy,untrack} from 'svelte';import {Button} from '../../lib/foundation';import {staff} from './request';
 import {mediaScopeCurrent,readMediaSnapshot,productGalleryAcknowledged,variantGalleryAcknowledged,moveMediaItem,toggleVariantAssignment,setMediaPrimary,type MediaEditScope,type Gallery,type VariantGallery} from './mediaEditorState';
 let {id,variantId='',disabled=false,onChange}:{id:string;variantId?:string;disabled?:boolean;onChange:(result:Gallery|VariantGallery)=>void}=$props();
 let gallery=$state<Gallery>({revision:0,media:[]}),variant=$state<VariantGallery>({revision:0,images:[]}),editing=$state<string[]>([]),busy=$state(false),error=$state(''),notice=$state(''),loaded=$state(false),loading=$state(true),seq=0,saveSeq=0,routeGeneration=0,alive=true;
 const prefix=(key:string)=>'products/'+encodeURIComponent(key)+'/';
 const variantRoute=(k:string,v:string)=>prefix(k)+'typed-variants/'+encodeURIComponent(v)+'/gallery';
 const scope=(k:string,v:string):MediaEditScope=>({productId:k,variantId:v,generation:routeGeneration});
 const currentScope=(captured:MediaEditScope)=>mediaScopeCurrent(captured,id,variantId,routeGeneration,alive);
 async function load(k:string,v:string){
  const captured=scope(k,v);if(!currentScope(captured))return;
  const n=++seq;const current=()=>currentScope(captured)&&seq===n;
  loaded=false;loading=true;error='';notice='';
  try{
   const snapshot=await readMediaSnapshot(()=>staff<Gallery>(prefix(k)+'gallery'),v?()=>staff<VariantGallery>(variantRoute(k,v)):null,current);
   if(!snapshot||!current())return;
   gallery=snapshot.gallery;variant=snapshot.variant??{revision:0,images:[]};editing=[];loaded=true;
  }catch(e){if(current())error=(e as Error).message;}
  finally{if(current())loading=false;}
 }
 onDestroy(()=>{alive=false;routeGeneration++;seq++;saveSeq++;});
 $effect(()=>{const k=id,v=variantId;untrack(()=>{routeGeneration++;saveSeq++;busy=false;editing=[];notice='';void load(k,v);});});
 function toggle(mid:string,on:boolean){variant.images=toggleVariantAssignment(variant.images,mid,on);}
 function edit(mid:string){editing=editing.includes(mid)?editing.filter(x=>x!==mid):[...editing,mid];}
 function add(){const mid=crypto.randomUUID();gallery.media=[...gallery.media,{id:mid,path:'',alt:'',primary_image:!gallery.media.length}];editing=[...editing,mid];}
 const safe=(v:string)=>v.startsWith('/')&&!v.startsWith('//')&&!v.includes('\\')&&!v.split('/').includes('..');
 async function save(){
  if(busy||!loaded||loading||disabled)return;
  const k=id,v=variantId,captured=scope(k,v),readGeneration=seq,ticket=++saveSeq;
  const currentSave=()=>currentScope(captured)&&saveSeq===ticket;
  const currentAck=()=>currentSave()&&seq===readGeneration;
  busy=true;error='';notice='';
  try{
   if(v){
    const revision=variant.revision,images=$state.snapshot(variant.images);
    const next=await staff<VariantGallery>(variantRoute(k,v),'PUT',{revision,images});
    if(!currentAck())return;
    if(!variantGalleryAcknowledged(revision,images,next)){loaded=false;error='Chưa xác nhận được ảnh phiên bản đã lưu. Tải lại để kiểm tra.';return;}
    variant=next;gallery={...gallery,revision:next.revision};notice='Đã lưu ảnh.';editing=[];onChange(next);
   }else{
    const revision=gallery.revision,media=$state.snapshot(gallery.media);
    const next=await staff<Gallery>(prefix(k)+'gallery','PUT',{revision,media});
    if(!currentAck())return;
    if(!productGalleryAcknowledged(revision,media,next)){loaded=false;error='Chưa xác nhận được thư viện đã lưu. Tải lại để kiểm tra.';return;}
    gallery=next;notice='Đã lưu ảnh.';editing=[];onChange(next);
   }
  }catch(e){if(currentAck())error=(e as Error).message;}
  finally{if(currentSave())busy=false;}
 }
</script>
<section class="panel media-editor"><div class="media-heading"><h3>{variantId?'Ảnh phiên bản':'Thư viện ảnh sản phẩm'}</h3>{#if loaded&&!variantId}<small>{gallery.media.length} ảnh · theo thứ tự</small>{/if}</div>{#if error}<p role="alert" class="error-msg">{error} <button class="textlink" disabled={busy} onclick={()=>load(id,variantId)}>Tải lại</button></p>{/if}{#if notice}<p role="status">{notice}</p>{/if}
{#if loaded}{#if variantId}<p class="muted">Chọn ảnh từ thư viện sản phẩm. Nếu không có ảnh riêng, giao diện dùng ảnh sản phẩm.</p><div class="variant-photos">{#each gallery.media as m}<label class="check">{#if safe(m.path)}<img src={m.path} alt=""/>{/if}<input type="checkbox" checked={variant.images.some(x=>x.media_id===m.id)} disabled={disabled||busy} onchange={e=>toggle(m.id,e.currentTarget.checked)}/> {m.alt||m.path}</label>{/each}</div>
{#each variant.images as m,i}<div class="queue-row"><span>{gallery.media.find(x=>x.id===m.media_id)?.alt||m.media_id}</span><div class="actions"><Button compact variant="secondary" disabled={disabled||busy} onclick={()=>variant.images=setMediaPrimary(variant.images,m.media_id,x=>x.media_id)}>{m.primary_image?'Ảnh chính':'Đặt ảnh chính'}</Button><Button compact variant="ghost" disabled={i===0||disabled||busy} onclick={()=>variant.images=moveMediaItem(variant.images,i,-1)}>↑</Button><Button compact variant="ghost" disabled={i===variant.images.length-1||disabled||busy} onclick={()=>variant.images=moveMediaItem(variant.images,i,1)}>↓</Button></div></div>{/each}
{:else}
 <p class="muted">Ảnh chính và ảnh bổ sung, sắp theo thứ tự đã lưu.</p>
 <div class="media-grid">{#each gallery.media as m,i (m.id)}<article class="media-card">
 {#if safe(m.path)}<img class="media-card-image" src={m.path} alt={m.alt}/>{:else}<div class="media-placeholder">Chưa có ảnh</div>{/if}
 <strong>{m.alt||'Ảnh '+(i+1)}</strong>{#if m.primary_image}<span class="primary-label">Ảnh chính</span>{/if}
 {#if !disabled}<div class="card-controls"><button type="button" class="textlink" aria-expanded={editing.includes(m.id)} disabled={busy} title="Chỉnh sửa, đặt ảnh chính hoặc sắp xếp" onclick={()=>edit(m.id)}>{editing.includes(m.id)?'Đóng sửa ảnh':'Sửa ảnh'}</button>{#if editing.includes(m.id)}{#if !m.primary_image}<button type="button" class="textlink" disabled={busy} onclick={()=>gallery.media=setMediaPrimary(gallery.media,m.id,x=>x.id)}>Đặt ảnh chính</button>{/if}<button type="button" class="textlink" disabled={i===0||busy} aria-label={'Di chuyển ảnh '+(i+1)+' lên'} onclick={()=>gallery.media=moveMediaItem(gallery.media,i,-1)}>↑</button><button type="button" class="textlink" disabled={i===gallery.media.length-1||busy} aria-label={'Di chuyển ảnh '+(i+1)+' xuống'} onclick={()=>gallery.media=moveMediaItem(gallery.media,i,1)}>↓</button><button type="button" class="textlink danger" disabled={busy} onclick={()=>gallery.media=gallery.media.filter(x=>x.id!==m.id)}>Bỏ ảnh</button>{/if}</div>{/if}
 {#if editing.includes(m.id)}<div class="media-fields"><label>Đường dẫn ảnh {i+1}<input disabled={disabled||busy} bind:value={m.path}/></label><label>Chú thích<input disabled={disabled||busy} bind:value={m.alt}/></label></div>{/if}
 </article>{:else}<p class="muted">Chưa có thư viện ảnh riêng.</p>{/each}</div>
 {/if}
{#if !disabled}<div class="actions media-actions">{#if !variantId}<Button compact variant="secondary" disabled={busy} onclick={add}>Thêm ảnh</Button>{/if}<Button compact disabled={busy} onclick={save}>Lưu thư viện ảnh</Button></div>{/if}{:else if loading}<p role="status">Đang tải thư viện…</p>{:else}<p role="status">Chưa đọc được thư viện ảnh. Tải lại trước khi tiếp tục.</p>{/if}</section>
<style>
 .media-heading{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}.media-heading h3{margin:0!important}.media-heading small{color:var(--muted)}
 .media-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(148px,100%),1fr));gap:16px;margin:16px 0}.media-card{min-width:0;overflow-wrap:anywhere}.media-card-image,.media-placeholder{display:block;width:100%;aspect-ratio:1;max-height:168px;object-fit:cover;border-radius:8px;background:var(--subtle)}.media-placeholder{display:grid;place-items:center;color:var(--muted);font:var(--label)}.media-card strong{display:block;font:var(--label);margin:8px 0 4px;line-height:15px}.primary-label{font:var(--label);color:var(--accent)}
 .card-controls{display:flex;gap:8px 12px;flex-wrap:wrap;margin:6px 0 10px}.card-controls button{min-height:28px;text-align:left}.card-controls button:disabled{opacity:.5}.media-fields{padding:8px 0;display:grid;gap:8px}
 .variant-photos{display:flex;gap:10px;flex-wrap:wrap}.variant-photos label{flex-wrap:wrap}.variant-photos img{width:48px;height:44px;object-fit:cover;border-radius:4px}
 @media(max-width:760px){.media-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.media-card-image,.media-placeholder{max-height:128px}.media-card:has(.media-fields){grid-column:1/-1}.media-card:has(.media-fields) .media-card-image{max-width:128px}}
</style>

