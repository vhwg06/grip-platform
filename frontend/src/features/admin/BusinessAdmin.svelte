<script lang="ts">
 import {onMount,untrack} from 'svelte';
 import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {isLive} from '../../lib/api-config';import {staff} from './request';import {money} from './catalog';
 import {displayStatus,displayChannel} from '../accountbiz/business-labels';
 import {requests,issueDemoQuote,statusName,type BusinessRequest} from '../accountbiz/business';import {products} from '../storefront/catalog';
 import {businessSelectionLabel,businessLineLabel,businessUnitLabel} from '../accountbiz/business-pack';import type {Line,PackDetails} from '../accountbiz/b2b-api';
 type Option={id:string;name:string;label:string;sku?:string;pack?:string;pack_details?:PackDetails|null;price:number;productId:string;variantId:string};
 type StaffRequest={id:string;status:string;summary?:string;requirements?:string;budget_note?:string;preferred_contact?:string;business_name?:string;acting_display_name?:string;company?:string;contact_name?:string;email?:string;brief?:string;quote?:BusinessRequest['quote']};
 type Proposal={id:string;summary:string;version?:number;status:string;notes?:string;lines?:Line[]};
 type Quote={id:string;proposal_id:string;total_vnd?:number;status:string;valid_until?:string|null;lines?:Line[]};
 type BDetail={request:StaffRequest;proposals:Proposal[];quotations:Quote[];consultations:{id:string;channel:string;notes:string;outcome:string}[];revisions?:{id:string;note:string}[];handoff:null|{id:string;order_id:string|null}};
 const reqName=(r?:StaffRequest)=>r?.business_name||r?.company||r?.summary||'Chi tiết yêu cầu';
 const queue=(s:string)=>['proposal_shared','quotation_issued','quoted','revision_submitted'].includes(s)?'waiting':['accepted','declined','purchased','completed','closed'].includes(s)?'done':'working';
 const tabs=[['all','Tất cả'],['working','Đang làm'],['waiting','Chờ khách'],['done','Hoàn tất']];
 const queueTitle:Record<string,string>={all:'Cần xử lý',working:'Cần xử lý',waiting:'Chờ khách',done:'Hoàn tất'};
 let {id=''}:{id?:string}=$props();
 let list=$state<StaffRequest[]>([]),detail=$state<BDetail|null>(null),opts=$state<Option[]>([]),q=$state(''),tab=$state('all'),selection=$state(''),catalogQuery=$state(''),qty=$state(1),summary=$state(''),proposalNotes=$state(''),channel=$state('async'),notes=$state(''),outcome=$state(''),until=$state(''),proposal=$state(''),draftLines=$state<{option:Option;qty:number}[]>([]),error=$state(''),notice=$state(''),ready=$state(false),busy=$state(false),loading=$state(false),editingDraft=$state(false),editingQuote=$state(false),showHistory=$state(false);
 let publication=$state<{kind:'proposal'|'quotation';id:string}|null>(null);
 let rows:StaffRequest[]=$derived(isLive?list:$requests),row=$derived(detail?.request||rows.find(x=>x.id===id));
 let shown=$derived(rows.filter(x=>(tab==='all'||queue(x.status)===tab)&&(!q||[x.id,reqName(x),x.acting_display_name,x.contact_name,x.summary].join(' ').toLowerCase().includes(q.trim().toLowerCase()))));
 let waitingCount=$derived(rows.filter(x=>queue(x.status)==='waiting').length),total=$derived(draftLines.reduce((a,l)=>a+l.qty*l.option.price,0));
 let filteredOptions=$derived(opts.filter(o=>[o.name,o.label,o.sku,o.pack].join(' ').toLocaleLowerCase('vi').includes(catalogQuery.trim().toLocaleLowerCase('vi'))));
 let editable=$derived(!isLive||!!row&&['submitted','consulting','revision_requested'].includes(row.status));
 let currentDraft=$derived(detail?.proposals.filter(p=>p.status==='draft').at(-1)),shared=$derived(detail?.proposals.filter(p=>p.status==='shared').at(-1)),draftQuote=$derived(detail?.quotations.filter(p=>p.status==='draft').at(-1)),latestQuote=$derived(detail?.quotations.at(-1));
 let nextVersion=$derived(currentDraft?.version??Math.max(0,...(detail?.proposals??[]).map(p=>p.version??0))+1);
 let stage=$derived(showHistory?'history':editable?(currentDraft&&!editingDraft?'saved':'builder'):row?.status==='proposal_shared'?(draftQuote&&!editingQuote?'quote-saved':'quote-builder'):latestQuote?'issued':'history');
 let stageTitle=$derived(stage==='builder'?'Phương án v'+nextVersion+': Bản nháp':stage==='saved'?'Phương án v'+(currentDraft?.version??nextVersion)+': Đã lưu':stage==='quote-builder'?'Báo giá: Bản nháp':stage==='quote-saved'?'Báo giá: Đã lưu':stage==='issued'?'Báo giá: '+(latestQuote?.status==='issued'?'Đã phát hành':displayStatus(latestQuote?.status??'')):reqName(row));
 let seq=0;
 async function load(k:string){const n=++seq;loading=true;error='';detail=null;draftLines=[];proposal='';notes='';summary='';proposalNotes='';outcome='';until='';catalogQuery='';editingDraft=false;editingQuote=false;showHistory=false;
  try{if(isLive){if(!k){const v=await staff<StaffRequest[]>('business/requests');if(n===seq)list=v;}
    else{const [d,all]=await Promise.all([staff<BDetail>('business/requests/'+encodeURIComponent(k)),staff<{id:string;name:string;price_vnd:number;status:string;variants:{id:string;label:string;sku?:string;pack?:string;pack_details?:PackDetails|null;price_vnd?:number;active?:boolean}[]}[]>('products')]);if(n!==seq)return;detail=d;proposal=d.proposals?.filter(p=>p.status==='shared').at(-1)?.id||'';opts=all.filter(p=>p.status==='published').flatMap(p=>p.variants.filter(v=>v.active!==false&&(v.price_vnd??p.price_vnd)>0).map(v=>({id:p.id+'/'+v.id,productId:p.id,variantId:v.id,name:p.name,label:v.label,sku:v.sku,pack:v.pack,pack_details:v.pack_details,price:v.price_vnd??p.price_vnd})));}}
   else opts=products.map(p=>({id:p.id,productId:p.id,variantId:'',name:p.name,label:'',pack:'',price:p.price}));
   if(n===seq)selection=opts[0]?.id||'';
  }catch(e){if(n===seq)error=(e as Error).message;}finally{if(n===seq)loading=false;}
 }
 onMount(()=>{ready=true;});$effect(()=>{const k=id;if(ready)untrack(()=>{notice='';publication=null;void load(k);});});
 function add(){const option=opts.find(p=>p.id===selection);if(!option||!Number.isInteger(qty)||qty<1||qty>99){error='Chọn phiên bản và số lượng từ 1 đến 99.';return;}const old=draftLines.find(l=>l.option.id===option.id);if(old&&old.qty+qty>99){error='Một dòng tối đa 99 sản phẩm.';return;}draftLines=old?draftLines.map(l=>l===old?{...l,qty:l.qty+qty}:l):[...draftLines,{option,qty}];error='';}
 function openDraft(p:Proposal){summary=p.summary;proposalNotes=p.notes??'';error='';const lines=[];for(const l of p.lines??[]){const option=opts.find(o=>o.productId===l.product_id&&o.variantId===l.variant_id);if(!option){error='Một lựa chọn trong bản nháp không còn bán; hãy thay thế lựa chọn đó.';continue}lines.push({option,qty:l.quantity})}draftLines=lines;editingDraft=true;showHistory=false;}
 function editQuote(q:Quote){proposal=q.proposal_id;if(q.valid_until){const d=new Date(q.valid_until);until=new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}editingQuote=true;showHistory=false;}
 const date=(v?:string|null)=>v?new Date(v).toLocaleDateString('vi-VN'):'Không đặt thời hạn';
 async function action(a:'consultation'|'proposal'|'quotation'){
  if(!row||busy)return;const target=id;busy=true;error='';notice='';try{
   if(a==='consultation'){if(!notes.trim()||!outcome.trim())throw Error('Nhập ghi chú và kết quả tư vấn.');await staff('business/requests/'+encodeURIComponent(target)+'/consultation','POST',{channel,notes,outcome});}
   if(a==='proposal'){if(!draftLines.length||!summary.trim())throw Error('Nhập tóm tắt và chọn ít nhất một phiên bản.');if(isLive)await staff('business/requests/'+encodeURIComponent(target)+'/proposal','POST',{summary,items:draftLines.map(l=>({product_id:l.option.productId,variant_id:l.option.variantId,quantity:l.qty})),notes:proposalNotes,draft:true});else issueDemoQuote(target,draftLines.map(l=>({name:businessSelectionLabel(l.option.name,l.option.label,l.option.pack),quantity:l.qty,unit_price_vnd:l.option.price})),0);}
   if(a==='quotation'){if(!proposal)throw Error('Chọn đề xuất đã lưu.');await staff('business/requests/'+encodeURIComponent(target)+'/quotation','POST',{proposal_id:proposal,valid_until:until?new Date(until).toISOString():null,draft:true});}
   if(id===target){notice=a==='proposal'&&isLive?'Đã lưu đề xuất nháp riêng tư.':a==='quotation'?'Đã lưu báo giá nháp, chưa gửi khách.':'Đã lưu cập nhật.';await load(target);}
  }catch(e){if(id===target)error=(e as Error).message;}finally{busy=false;}
 }
 async function publish(){if(!publication||busy)return;const target=id,p=publication;busy=true;error='';notice='';try{
   await staff('business/requests/'+encodeURIComponent(target)+'/'+p.kind+'/'+encodeURIComponent(p.id)+'/'+(p.kind==='proposal'?'share':'issue'),'POST',{});
   if(id===target){publication=null;notice=p.kind==='proposal'?'Đã chia sẻ đề xuất.':'Đã phát hành báo giá.';await load(target);}
  }catch(e){if(id===target)error=(e as Error).message;}finally{busy=false;}
 }
</script>
<div class={["biz-admin",id&&"biz-detail"]} data-design-reference={id?'1106:712 1106:720 1106:795 1106:815 1166:881 1167:1248':'1106:674 1106:682 1143:2 1143:48 1143:25 1143:68'}>
 {#if !id}
  <header class="biz-heading"><h1>Yêu cầu doanh nghiệp</h1><p>Hiểu nhu cầu, chuẩn bị phương án và gửi báo giá.</p></header>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="queue-search"><Input hideLabel label="Tìm doanh nghiệp" placeholder="Tìm theo doanh nghiệp / mã yêu cầu" type="search" bind:value={q}/></div>
  <section class="queue-summary" aria-label="Trạng thái yêu cầu"><h2>{queueTitle[tab]}</h2><div class="queue-tabs" aria-label="Lọc yêu cầu">{#each tabs as [k,n]}<button aria-pressed={tab===k} onclick={()=>tab=k}>{n}</button>{/each}</div><p class="queue-count" aria-live="polite">{shown.length} yêu cầu{#if tab==='all'} · {waitingCount} chờ khách{/if}</p></section>
  {#if loading}<p role="status">Đang tải yêu cầu…</p>{:else}<div class="queue-list">
  {#each shown as r (r.id)}<article class="biz-row"><div class="row-info"><p class="reference">{reqName(r)} · {r.id}</p><h3>{r.summary||r.brief||'Yêu cầu doanh nghiệp'}</h3><p class="muted">{statusName(r.status)}</p>{#if r.requirements||r.brief}<p class="row-detail">{r.requirements||r.brief}</p>{/if}</div><a class="gold-link" href={'#/admin/business/'+r.id}>{queue(r.status)==='working'?'Mở phương án':'Xem yêu cầu'}</a></article>{:else}<p class="warm">Không có yêu cầu phù hợp.</p>{/each}
  </div>{/if}
 {:else}
  <a class="biz-back" href="#/admin/business">Quay lại yêu cầu doanh nghiệp</a>
  {#if loading}<h1>Yêu cầu doanh nghiệp</h1><p role="status">Đang tải…</p>{:else if row}
   <header class="biz-heading detail-title"><h1>{stageTitle}</h1><p>{reqName(row)}{row.summary?' · '+row.summary:''}</p><small>Mã yêu cầu: {row.id}</small></header>
   {#if error}<p class="error" role="alert">{error}</p>{/if}{#if notice&&stage!=='saved'&&stage!=='issued'}<p class="notice" role="status">{notice}</p>{/if}
   {#if stage==='builder'}
    <section class="context warm compact-context"><div class="context-main"><p class="eyebrow">Yêu cầu khách hàng</p><h2>{reqName(row)}</h2><p class="ownership-note">Business Solutions giữ phương án; Account giữ ngữ cảnh doanh nghiệp.</p></div><details class="request-context-details"><summary>Xem nội dung yêu cầu · {statusName(row.status)}</summary><div class="context-facts">{#if row.requirements||row.brief}<p>{row.requirements||row.brief}</p>{/if}{#if row.acting_display_name||row.contact_name}<small>{row.acting_display_name||row.contact_name}{row.preferred_contact||row.email?' · '+(row.preferred_contact||row.email):''}</small>{/if}{#if row.budget_note}<p>{row.budget_note}</p>{/if}</div></details></section>
    <div class="biz-panels builder">
     <section class="work-panel catalog-picker"><h2>Thêm sản phẩm từ Catalog</h2><p class="muted">Tìm theo tên sản phẩm hoặc SKU.</p><Input hideLabel label="Tìm sản phẩm hoặc SKU" type="search" placeholder="Tìm sản phẩm hoặc SKU" bind:value={catalogQuery}/>
      <div class="catalog-options" aria-label="Sản phẩm trong Catalog">{#each filteredOptions as o (o.id)}<button class="catalog-choice" aria-pressed={selection===o.id} onclick={()=>selection=o.id}><span><strong>{o.name}</strong><small>{[o.label,o.pack,o.sku?'SKU '+o.sku:''].filter(Boolean).join(' · ')}</small></span><span class="choice-price">{money(o.price)}</span></button>{:else}<p class="muted">Không tìm thấy phiên bản phù hợp.</p>{/each}</div>
      <div class="picker-fields"><label>Phiên bản đang bán<select bind:value={selection}>{#each opts as o}<option value={o.id}>{businessSelectionLabel(o.name,o.label,o.pack)} · {money(o.price)} {businessUnitLabel(o.pack,o.pack_details)}</option>{/each}</select></label><label>Số lượng<input type="number" min="1" max="99" bind:value={qty}/></label></div>
      <Button disabled={!opts.length||busy} onclick={add}>Thêm vào đề xuất</Button>
     </section>
     <section class="work-panel proposal-panel"><h2>{isLive?'Sản phẩm trong phương án':'Đề xuất sản phẩm'}</h2>{#if !isLive}<p class="section-subtitle">Sản phẩm trong phương án</p>{/if}<Input label="Tóm tắt đề xuất" bind:value={summary}/>
      <div class="proposal-lines">{#each draftLines as l,i}<article class="proposal-line"><div><strong>{businessSelectionLabel(l.option.name,l.option.label,l.option.pack)}</strong><p>{l.option.pack?businessLineLabel({name:'',label:'',pack:l.option.pack,pack_details:l.option.pack_details,quantity:l.qty}).replace(/^ · /,''):'Số lượng: '+l.qty} · {money(l.qty*l.option.price)}{#if l.option.sku} · SKU {l.option.sku}{/if}</p></div><button class="quiet" onclick={()=>draftLines=draftLines.filter((_,j)=>i!==j)}>Bỏ</button></article>{:else}<p class="muted">Chưa có sản phẩm trong phương án.</p>{/each}</div>
      {#if isLive}<label>Ghi chú phương án<textarea rows="3" maxlength="3000" bind:value={proposalNotes}></textarea></label>{/if}
      <div class="proposal-footer"><p><strong>Tổng dự kiến: {money(total)}</strong></p><Button disabled={busy||!draftLines.length} onclick={()=>action('proposal')}>{isLive?'Lưu đề xuất nháp':'Gửi báo giá demo'}</Button>{#if currentDraft}<Button variant="secondary" onclick={()=>editingDraft=false}>Quay lại bản đã lưu</Button>{/if}</div>
     </section>
    </div>
   {:else if stage==='saved'&&currentDraft}
    <section class="work-panel confirmation-panel proposal-saved-panel"><h2 class="success-title">Đã lưu bản nháp</h2>{#if notice}<p class="notice stage-notice" role="status">{notice}</p>{/if}<span class="status-label">Nháp riêng tư</span><h3>{currentDraft.summary}</h3>{#each currentDraft.lines??[] as l}<p>{businessLineLabel(l)}</p>{/each}{#if currentDraft.notes}<p class="muted">{currentDraft.notes}</p>{/if}<p class="muted">Catalog giữ sản phẩm và khả năng bán; Business Solutions giữ phương án.</p>
     <div class="stage-actions"><Button variant="secondary" disabled={busy} onclick={()=>openDraft(currentDraft!)}>Sửa bản nháp</Button><Button disabled={busy} onclick={()=>publication={kind:'proposal',id:currentDraft!.id}}>Chia sẻ đề xuất</Button></div>
    </section>
   {:else if stage==='quote-builder'}
    <div class="biz-panels quote-grid"><section class="work-panel"><h2>Phương án đã chia sẻ</h2>{#if shared}<h3>{shared.summary}</h3>{#each shared.lines??[] as l}<p>{businessLineLabel(l)}</p>{/each}{/if}</section><section class="work-panel"><h2>Phát hành báo giá</h2><label>Phiên bản đề xuất<select bind:value={proposal}><option value="">Chọn đề xuất</option>{#each (detail?.proposals??[]).filter(p=>p.status==='shared') as p}<option value={p.id}>{p.summary}</option>{/each}</select></label><label>Hiệu lực đến<input type="datetime-local" bind:value={until}/></label><Button disabled={busy||!proposal} onclick={()=>action('quotation')}>Lưu báo giá nháp</Button></section></div>
   {:else if stage==='quote-saved'&&draftQuote}
    <div class="biz-panels quote-grid"><section class="work-panel confirmation-panel"><h2>Đã lưu báo giá nháp</h2><p>Báo giá nháp{draftQuote.total_vnd!=null?' · '+money(draftQuote.total_vnd):''}</p>{#each draftQuote.lines??[] as l}<p>{businessLineLabel(l)} · {money(l.quantity*l.quoted_unit_price_vnd)}</p>{/each}<p class="muted">Chưa gửi khách hàng.</p><div class="stage-actions"><Button variant="secondary" disabled={busy} onclick={()=>editQuote(draftQuote!)}>Sửa báo giá nháp</Button><Button disabled={busy} onclick={()=>publication={kind:'quotation',id:draftQuote!.id}}>Phát hành báo giá</Button></div></section><section class="work-panel warm"><h2>Báo giá nháp</h2><p class="muted">Hiệu lực đến: {date(draftQuote.valid_until)}</p>{#if draftQuote.total_vnd!=null}<p><strong>Tổng: {money(draftQuote.total_vnd)}</strong></p>{/if}</section></div>
   {:else if stage==='issued'&&latestQuote}
    <div class="biz-panels quote-grid issued-grid"><section class="work-panel confirmation-panel"><h2 class={{'success-title':latestQuote.status==='issued'}}>{latestQuote.status==='issued'?'Đã phát hành báo giá':displayStatus(latestQuote.status)}</h2>{#if notice}<p class="notice stage-notice" role="status">{notice}</p>{/if}{#each latestQuote.lines??[] as l}<p>{businessLineLabel(l)} · {money(l.quantity*l.quoted_unit_price_vnd)}</p>{/each}<p class="muted">Catalog giữ sản phẩm và khả năng bán; Business Solutions giữ phương án.</p><div class="stage-actions"><Button onclick={()=>showHistory=true}>Theo dõi phản hồi khách</Button></div></section><section class="work-panel warm"><h2>Báo giá</h2><p class={{"issued-status":latestQuote.status==='issued'}}>{displayStatus(latestQuote.status)}</p><p class="reference">Mã báo giá: {latestQuote.id}</p><p class="muted">Hiệu lực đến: {date(latestQuote.valid_until)}</p>{#if latestQuote.total_vnd!=null}<p><strong>Tổng: {money(latestQuote.total_vnd)}</strong></p>{/if}<p class="muted">{latestQuote.status==='issued'?'Khách có thể xem và phản hồi trên trang yêu cầu.':statusName(row.status)}</p><Button variant="secondary" onclick={()=>showHistory=true}>Xem lịch sử yêu cầu</Button></section></div>
   {/if}
   {#if publication}<section class="work-panel publish-confirm" aria-label="Xác nhận phát hành"><h2>{publication.kind==='proposal'?'Chia sẻ đề xuất nháp này với khách hàng?':'Phát hành báo giá nháp này cho khách hàng?'}</h2><p>Khách sẽ thấy phiên bản này; việc phát hành không tự động đặt đơn hàng.</p><div class="stage-actions"><Button disabled={busy} onclick={publish}>Xác nhận</Button><Button variant="secondary" onclick={()=>publication=null}>Hủy</Button></div></section>{/if}
   {#if stage==='history'}<div class="work-panel request-history"><h2>{reqName(row)}</h2><p>{statusName(row.status)}</p><p>{row.requirements||row.brief}</p>{#if row.acting_display_name||row.contact_name}<p>{row.acting_display_name||row.contact_name} · {row.preferred_contact||row.email}</p>{/if}{#if row.budget_note}<p>{row.budget_note}</p>{/if}{#each detail?.revisions||[] as revision}<p>Khách yêu cầu điều chỉnh: {revision.note}</p>{/each}{#if detail?.handoff?.order_id}<a href={'#/admin/orders/'+detail.handoff.order_id}>Xem đơn hàng đã đặt</a>{/if}{#if showHistory}<Button variant="secondary" onclick={()=>showHistory=false}>Quay lại phương án / báo giá</Button>{/if}</div>{/if}
   {#if isLive&&(stage==='builder'||stage==='history')}<section class="work-panel consultation"><h2>Tư vấn</h2>{#each detail?.consultations||[] as c}<p>{displayChannel(c.channel)} · {c.notes} · {c.outcome}</p>{/each}{#if editable}<details class="consult-record"><summary>Ghi nhận tư vấn</summary><div class="form-fields"><label>Kênh<select bind:value={channel}><option value="async">Tin nhắn</option><option value="online">Trực tuyến</option><option value="offline">Trực tiếp</option></select></label><Input label="Ghi chú" bind:value={notes}/><Input label="Kết quả" bind:value={outcome}/></div><Button disabled={busy} onclick={()=>action('consultation')}>Lưu buổi tư vấn</Button></details>{/if}</section>{/if}
   {#if isLive&&stage==='history'}<section class="work-panel history"><h2>Lịch sử đề xuất và báo giá</h2>{#each detail?.proposals||[] as p}<article class="proposal-line"><div><strong>Phiên bản {p.version} · {p.summary}</strong><p>{displayStatus(p.status)}</p>{#each p.lines||[] as l}<p>{businessLineLabel(l)}</p>{/each}</div></article>{/each}{#each detail?.quotations||[] as quote}<article class="proposal-line"><div><strong>Báo giá · {displayStatus(quote.status)}</strong><p>{quote.total_vnd!=null?money(quote.total_vnd):''}</p>{#each quote.lines||[] as l}<p>{businessLineLabel(l)}</p>{/each}</div></article>{/each}</section>{:else if isLive}<button class="quiet history-link" onclick={()=>showHistory=true}>Xem yêu cầu và lịch sử</button>{/if}
   {#if !isLive&&row.quote}<section class="work-panel"><h2>Báo giá đã phát hành</h2>{#each row.quote.items as i}<p>{i.name} × {i.quantity} · {money(i.unit_price_vnd*i.quantity)}</p>{/each}</section>{/if}
  {:else}<h1>Yêu cầu doanh nghiệp</h1>{#if error}<p role="alert" class="error">{error}</p>{:else}<p class="warm">Không tìm thấy yêu cầu.</p>{/if}{/if}
 {/if}
</div>
<style>
 .biz-admin{max-width:1440px;margin:auto;padding:16px 64px 80px;min-height:calc(100vh - 94px);color:var(--ink);background:var(--surface);overflow-wrap:anywhere}
 .biz-heading{margin:0 0 36px}.biz-heading h1,.biz-admin>h1{font:var(--page-heading);margin:0 0 6px;letter-spacing:-.02em}.biz-heading p{margin:0;color:var(--muted)}.biz-heading small{color:var(--muted);display:block;font-size:12px;margin-top:4px}
 .queue-search{width:min(360px,100%);margin-bottom:16px}.queue-search :global(input){background:var(--subtle);min-height:44px;height:44px}
 .queue-summary{display:grid;grid-template-columns:minmax(130px,172px) minmax(0,1fr) auto;align-items:start;gap:16px 24px;min-height:86px;padding:20px 24px;background:var(--subtle);border:1px solid var(--line);border-radius:12px}
 h2{font:600 20px/26px var(--font);margin:0 0 16px}.queue-summary h2{font:600 18px/24px var(--font);margin:0}.queue-tabs{display:flex;flex-wrap:wrap;gap:6px 24px}.queue-tabs button{font:var(--label);border:none;padding:4px 0;background:transparent;color:var(--muted)}.queue-tabs button[aria-pressed=true]{color:var(--accent);font-weight:600;text-decoration:underline;text-underline-offset:4px}
 .queue-count{color:var(--accent);font:var(--label);margin:4px 0 0}.queue-list{display:grid;gap:16px;margin-top:40px}.biz-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(180px,208px);gap:24px;align-items:center;min-height:184px;border:1px solid var(--line);border-radius:12px;padding:24px 64px 24px 24px;background:var(--surface)}.reference{font:var(--label);color:var(--accent);overflow-wrap:anywhere;margin:0 0 12px}.row-info h3{font:600 20px/26px var(--font);margin:16px 0 8px}.row-info .muted{margin:0 0 12px}.row-detail{font-size:13px;line-height:18px;color:var(--muted);margin:0;white-space:pre-line}.gold-link{min-height:44px;display:flex;align-items:center;justify-content:flex-start;padding:10px 16px;text-decoration:none;border-radius:8px;background:var(--accent);color:var(--surface);font:var(--label)}
 .biz-back,.quiet{color:var(--accent);font:var(--label);background:transparent;border:0;padding:0;text-decoration:underline;text-underline-offset:3px}.biz-detail{padding-top:8px}.biz-back{display:inline-block;margin-bottom:18px}.detail-title{margin-bottom:24px}
 .warm,.work-panel{background:var(--canvas);border:1px solid var(--line);border-radius:12px;padding:24px}.warm{background:var(--subtle)}.context{margin-bottom:36px;padding:20px}.context h2{font:600 16px/22px var(--font);margin:0 0 4px}.context p{margin:4px 0;color:var(--muted);white-space:pre-line}.context .eyebrow{color:var(--ink);font-weight:600}.context small{font-size:13px;color:var(--muted)}
 .biz-panels{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.02fr);gap:40px;align-items:stretch}.quote-grid{grid-template-columns:minmax(0,1.85fr) minmax(0,1fr);gap:32px}.work-panel{min-width:0;margin:0 0 24px}.work-panel.warm{background:var(--subtle)}.builder>.work-panel{min-height:620px;display:flex;flex-direction:column}
 .work-panel p{margin:8px 0 16px}.muted,.work-panel small,.section-subtitle{color:var(--muted);font-size:14px}.catalog-options{display:grid;gap:12px;max-height:438px;overflow:auto;min-height:0;margin:24px 0}.catalog-choice{display:flex;text-align:left;justify-content:space-between;gap:12px;align-items:center;padding:16px;min-height:82px;background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow-wrap:anywhere}.catalog-choice[aria-pressed=true]{border-color:var(--accent);background:var(--subtle)}.catalog-choice strong,.catalog-choice small{display:block}.catalog-choice strong{font-size:15px}.catalog-choice small{font-size:12px;margin-top:6px}.choice-price{flex:none;color:var(--accent);font:var(--label)}.picker-fields{display:grid;grid-template-columns:minmax(0,1fr) 100px;gap:12px;margin-bottom:12px}.work-panel label{display:grid;gap:6px;font:var(--label);margin-bottom:12px;min-width:0}.work-panel select,.work-panel input[type=number],.work-panel input[type=datetime-local],.work-panel textarea{width:100%;min-width:0;max-width:100%;padding:12px;background:var(--surface);border:1px solid var(--line);border-radius:8px;font:var(--body)}
 .proposal-lines{margin:12px 0 24px}.proposal-line{border-bottom:1px solid var(--line);padding:20px 0;display:flex;justify-content:space-between;gap:16px;align-items:start}.proposal-line .quiet{flex:none;white-space:nowrap}.proposal-line p{color:var(--muted);font-size:14px;margin:6px 0}.proposal-footer{margin-top:auto;padding-top:20px}.proposal-footer :global(button){margin:0 8px 8px 0}
 .confirmation-panel{max-width:832px;min-height:430px;padding:24px}.quote-grid .confirmation-panel{max-width:none}.confirmation-panel h2.success-title{color:#48652c}.confirmation-panel h3{font:600 17px/23px var(--font);margin:20px 0 8px}.status-label{font:var(--label);color:var(--accent)}.stage-actions{display:flex;flex-wrap:wrap;gap:12px;margin-top:38px}.stage-actions :global(button){min-width:180px}.publish-confirm{margin-top:16px;max-width:832px}.history-link{display:inline-block;margin:8px 0 20px}.consultation,.request-history,.history{margin-top:24px}.form-fields{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.notice,.error{padding:0;margin:0 0 12px;color:var(--success);font:var(--label)}.error{padding:12px 16px;background:var(--subtle);border-radius:8px;color:var(--danger)}.consult-record summary{cursor:pointer;color:var(--accent);font:var(--label);margin:12px 0}
 @media(max-width:760px){.biz-admin{padding:16px 24px 56px}.biz-detail{padding-top:8px}.queue-search :global(input){background:var(--surface);border-radius:0}.biz-heading h1,.biz-admin>h1{font-size:28px;line-height:34px}.biz-heading p{font-size:14px;line-height:20px}.biz-heading{margin-bottom:36px}.queue-summary{grid-template-columns:minmax(0,1fr);gap:8px;padding:16px;min-height:116px}.queue-summary h2{font-size:16px}.queue-tabs{grid-row:3;gap:8px 18px}.queue-count{grid-row:2;color:var(--muted);margin:0}.queue-list{margin-top:32px}.biz-row{grid-template-columns:minmax(0,1fr);gap:12px;padding:16px;min-height:0}.row-info h3{font-size:19px;margin:16px 0 10px}.gold-link{width:100%}.biz-panels,.quote-grid{grid-template-columns:minmax(0,1fr);gap:12px}.builder>.work-panel{min-height:0}.work-panel,.warm{padding:16px}.context{padding:16px;margin-bottom:36px}.catalog-options{margin:16px 0;max-height:360px}.catalog-choice{padding:12px;gap:8px;flex-wrap:wrap}.choice-price{flex:0 1 auto}.confirmation-panel{min-height:400px;padding:24px}.stage-actions{flex-direction:column;align-items:stretch;margin-top:32px}.stage-actions :global(button){width:100%;min-width:0}.form-fields{grid-template-columns:minmax(0,1fr)}.picker-fields{grid-template-columns:minmax(0,1fr) 82px}.proposal-footer :global(button){width:100%;margin-right:0}}

 /* Direct native proposal builder 1106:712/720, saved 1106:795/815,
    issued 1166:881/1167:1248. Extra actual controls and UUIDs remain readable. */
 .biz-detail{padding-top:0}.biz-detail .biz-back{margin-bottom:12px}
 .biz-detail .detail-title{margin-bottom:28px}
 .biz-detail .detail-title small{overflow-wrap:anywhere}
 .biz-detail .compact-context{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px 24px;align-items:start;min-height:96px;background:#f0ebe2;padding:16px 20px;margin-bottom:36px}
 .context-main{display:grid;gap:3px;min-width:0}
 .compact-context .eyebrow,.compact-context h2,.compact-context .ownership-note{margin:0}
 .compact-context .eyebrow{font-size:14px;line-height:20px}
 .compact-context h2{font-size:16px;line-height:22px}
 .compact-context .ownership-note{font-size:13px;line-height:19px}
 .request-context-details{min-width:0;margin-top:4px;color:var(--muted)}
 .request-context-details summary{cursor:pointer;color:var(--accent);font:var(--label);padding:6px 0}
 .request-context-details[open]{grid-column:1/-1}
 .context-facts{padding-top:6px;border-top:1px solid var(--line)}
 .context-facts p{font-size:14px;line-height:20px}
 .biz-detail .builder{grid-template-columns:minmax(0,560fr) minmax(0,712fr)}
 .builder>.work-panel{min-height:690px;background:#f4f0ea}
 .builder .work-panel h2{margin:0 0 12px}
 .builder .catalog-picker>p{margin:0 0 18px}
 .catalog-picker :global(input[type=search]){height:48px;font-size:14px}
 .catalog-picker .catalog-options{max-height:308px;gap:16px;margin:24px 0 16px}
 .catalog-picker .catalog-choice{min-height:92px;padding:16px}
 .builder .picker-fields{gap:12px;margin-bottom:8px}
 .builder .work-panel label{margin-bottom:8px}
 .builder .work-panel select,.builder .work-panel input[type=number]{padding:9px 12px;min-height:44px}
 .builder .catalog-picker :global(button.primary),.builder .proposal-footer :global(button){min-height:44px;justify-content:flex-start}
 .builder .proposal-panel :global(.field input){height:48px}
 .builder .proposal-lines{margin:8px 0 16px}
 .builder .proposal-line{padding:14px 0;gap:12px}
 .builder .proposal-line strong{font-size:15px;line-height:21px}
 .builder .proposal-line p{font-size:13px;line-height:19px;margin:4px 0}
 .builder .proposal-panel textarea{min-height:76px;height:76px}
 .builder .proposal-footer{padding-top:16px}
 .builder .proposal-footer p{margin:4px 0 12px}
 .biz-detail .consultation{margin-top:12px;padding:16px}
 .biz-detail .consultation h2{margin-bottom:6px;font-size:18px}
 .biz-detail .consultation .consult-record summary{margin:4px 0}
 .biz-detail .proposal-saved-panel,.biz-detail .issued-grid>.work-panel{background:#f4f0ea}
 .biz-detail .proposal-saved-panel,.biz-detail .issued-grid .confirmation-panel{display:flex;flex-direction:column;align-items:flex-start;gap:12px;min-height:430px}
 .biz-detail .proposal-saved-panel h2,.biz-detail .issued-grid h2,.biz-detail .proposal-saved-panel h3{margin:0}
 .biz-detail .proposal-saved-panel p,.biz-detail .issued-grid .confirmation-panel p{margin:0;font-size:14px;line-height:20px}
 .biz-detail .stage-notice{color:var(--success);font-size:13px;line-height:18px}
 .biz-detail .proposal-saved-panel .stage-actions{display:grid;grid-template-columns:minmax(0,200px);gap:12px;width:100%;margin-top:24px}
 .biz-detail .proposal-saved-panel .stage-actions :global(button),.biz-detail .issued-grid :global(button){min-height:44px;justify-content:flex-start;padding-inline:16px}
 .biz-detail .proposal-saved-panel .stage-actions :global(button:first-child){width:190px;min-width:0}
 .biz-detail .proposal-saved-panel .stage-actions :global(button:last-child){width:200px;min-width:0}
 .biz-detail .issued-grid{grid-template-columns:minmax(0,832fr) minmax(0,448fr);gap:32px}
 .biz-detail .issued-grid .confirmation-panel .stage-actions{margin-top:28px}
 .biz-detail .issued-grid>.work-panel.warm{background:#f0ebe2}
 .biz-detail .issued-grid .issued-status{color:#48652c}
 .biz-detail .issued-grid .work-panel.warm{display:flex;flex-direction:column;align-items:stretch;gap:10px}
 .biz-detail .issued-grid .work-panel.warm p{margin:0;font-size:14px;line-height:20px;overflow-wrap:anywhere}
 .biz-detail .issued-grid .work-panel.warm :global(button){margin-top:auto}
 @media(min-width:761px){.biz-detail .detail-title p{display:inline}.biz-detail .detail-title small{display:inline;margin-left:12px}}
 @media(max-width:760px){
  .biz-detail .detail-title{margin-bottom:22px}
  .biz-detail .compact-context{grid-template-columns:minmax(0,1fr);gap:4px;padding:14px 16px;margin-bottom:28px}
  .context-main{gap:2px}.compact-context .ownership-note{font-size:12px;line-height:17px}
  .request-context-details{margin:0}.request-context-details summary{padding:4px 0}
  .biz-detail .builder,.biz-detail .issued-grid{grid-template-columns:minmax(0,1fr);gap:12px}
  .builder>.work-panel{min-height:0;padding:15px;margin-bottom:20px}
  .builder .work-panel h2{font-size:18px;line-height:24px;margin-bottom:10px}
  .builder .catalog-picker>p{font-size:13px;line-height:18px;margin-bottom:14px}
  .catalog-picker :global(input[type=search]){height:44px}
  .catalog-picker .catalog-options{max-height:270px;gap:12px;margin:18px 0 12px}
  .catalog-picker .catalog-choice{min-height:82px;padding:12px 15px}
  .builder .proposal-panel :global(.field input){height:44px}
  .builder .proposal-line{padding:10px 0}
  .builder .proposal-line p{font-size:13px;line-height:18px}
  .builder .proposal-footer{padding-top:10px}
  .biz-detail .proposal-saved-panel,.biz-detail .issued-grid .confirmation-panel{min-height:500px;padding:23px;gap:12px}
  .biz-detail .proposal-saved-panel .stage-actions{grid-template-columns:minmax(0,1fr);margin-top:24px}
  .biz-detail .proposal-saved-panel .stage-actions :global(button:first-child),.biz-detail .proposal-saved-panel .stage-actions :global(button:last-child){width:100%}
  .biz-detail .issued-grid>.work-panel.warm{min-height:430px}
  .biz-detail .issued-grid .stage-actions{width:100%}
 }

 /* Native stage-specific anchoring. Required request UUID and real content can
    add height on narrow screens; do not overlap or remove them. */
 .biz-detail .proposal-saved-panel{gap:8px}
 .biz-detail .proposal-saved-panel .stage-actions{margin-top:20px}
 .biz-detail .issued-grid .confirmation-panel{padding-bottom:79px}
 .biz-detail .issued-grid .confirmation-panel .stage-actions{margin-top:auto}
 .biz-detail .issued-grid .confirmation-panel .stage-actions :global(button){width:200px;min-width:200px}
 @media(min-width:761px){
  .biz-detail:has(.builder) .detail-title{margin-bottom:21px}
  .biz-detail .compact-context{padding-block:14px}
  .biz-detail:has(.proposal-saved-panel) .detail-title,.biz-detail:has(.issued-grid) .detail-title{margin-bottom:37px}
 }
 @media(max-width:760px){
  .biz-detail:has(.builder) .detail-title{margin-bottom:14px}
  .biz-detail:has(.proposal-saved-panel) .detail-title,.biz-detail:has(.issued-grid) .detail-title{margin-bottom:18px}
  .compact-context .context-main{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 8px}
  .compact-context .context-main .ownership-note{flex-basis:100%}
  .biz-detail .issued-grid .confirmation-panel{padding-bottom:129px}
  .biz-detail .issued-grid .confirmation-panel .stage-actions :global(button){width:100%;min-width:0}
 }
</style>

