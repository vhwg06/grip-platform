<script lang="ts">
 import {onMount,untrack} from 'svelte'; import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {areas,makeWorkbench,type Area,type WorkflowEntry} from './workbench';
 let {area,id=''}:{area:Area;id?:string}=$props();
 let repo:ReturnType<typeof makeWorkbench>,rows=$state<WorkflowEntry[]>([]),error=$state(''),notice=$state(''),q=$state(''),status=$state(''),choice=$state(''),reason=$state(''),ready=$state(false);
 let name=$state(''),kind=$state(''),detail=$state(''),editing=$state(false),def=$derived(areas[area]),found=$derived(rows.find(x=>x.id===id));
 const display=$derived(rows.filter(r=>(!status||r.status===status)&&(!q||[r.id,r.name,r.detail].join(' ').toLocaleLowerCase('vi').includes(q.trim().toLocaleLowerCase('vi')))));
 onMount(()=>{ready=true;});
 function reload(section:Area,key:string){try{repo=makeWorkbench(section,localStorage);rows=repo.list();const x=rows.find(t=>t.id===key);name=x?.name||'';kind=x?.kind||areas[section].kinds[0];detail=x?.detail||'';choice='';reason='';error='';editing=key==='new';}catch(e){error=(e as Error).message;}}
 $effect(()=>{const s=area,k=id;if(ready)untrack(()=>reload(s,k));});
 function save(){try{const r=repo.save({id:id==='new'?undefined:id,name,kind,detail});notice='Đã lưu bản ghi.';editing=false;rows=repo.list();location.hash='/admin/'+area+'/'+r.id;}catch(e){error=(e as Error).message;}}
 function apply(){try{repo.transition(id,choice,reason);rows=repo.list();choice='';reason='';error='';notice='Đã cập nhật trạng thái.';}catch(e){error=(e as Error).message;}}
</script>
<div class="admin-page">
 <a class="back" href={id?'#/admin/'+area:'#/admin/products'}>← {id?def.title:'Sản phẩm'}</a>
 <div class="page-head"><div><h1>{id?(found?.name||def.add||def.title):def.title}</h1><p class="muted">{def.subtitle}</p></div>{#if !id&&def.add}<a class="action" href={'#/admin/'+area+'/new'}>{def.add}</a>{/if}</div>
 {#if error}<p class="error-msg" role="alert">{error}</p>{/if}{#if notice}<p role="status" class="success-msg">{notice}</p>{/if}
 {#if !id}
 <div class="filter-bar"><Input label="Tìm kiếm" type="search" hideLabel placeholder="Tìm theo tên hoặc mã…" bind:value={q}/><label><span class="grip-sr">Trạng thái</span><select bind:value={status}><option value="">Tất cả trạng thái</option>{#each Object.entries(def.status) as [k,s]}<option value={k}>{s}</option>{/each}</select></label><span class="count">{display.length} kết quả</span></div>
 {#each display as r (r.id)}<article class="queue-row"><div><a class="row-name" href={'#/admin/'+area+'/'+r.id}>{r.name}</a><small>{r.kind}</small></div><StatusBadge>{def.status[r.status]}</StatusBadge><a href={'#/admin/'+area+'/'+r.id}>Xem chi tiết</a></article>{:else}<p class="empty">Không có kết quả phù hợp.</p>{/each}
 {:else if editing && (found||id==='new'&&def.add)}
 <form class="panel" onsubmit={(e)=>{e.preventDefault();save();}}><div class="form-grid"><Input label="Tên hiển thị" required bind:value={name}/><label>Loại<select bind:value={kind}>{#each def.kinds as k}<option>{k}</option>{/each}</select></label>
 <label class="span-two">Chi tiết<textarea rows="4" bind:value={detail}></textarea></label></div><div class="actions"><Button type="submit">Lưu thay đổi</Button><a href={'#/admin/'+area}>Hủy</a></div></form>
 {:else if found}
 <div class="editor-grid"><section class="panel"><h2>Thông tin</h2><p><StatusBadge>{def.status[found.status]}</StatusBadge> · {found.kind}</p><p>{found.detail||'Chưa có mô tả.'}</p>{#if area!=='reviews' && area!=='access'}<Button compact variant="secondary" onclick={()=>editing=true}>Chỉnh sửa</Button>{/if}
 <h3>Lịch sử</h3>{#each [...found.history].reverse() as h}<p>{new Date(h.date).toLocaleString('vi-VN')} · {h.event}</p>{:else}<p class="muted">Chưa có thay đổi trong phiên demo.</p>{/each}</section>
 <aside class="panel"><h2>Thao tác</h2>{#each def.actions[found.status]||[] as a}<Button compact variant="secondary" onclick={()=>{choice=a.to;reason='';}}>{a.label}</Button>{:else}<p class="muted">Không có thao tác tiếp theo.</p>{/each}
 {#if choice}<div class="confirmation"><p>Xác nhận chuyển sang “{def.status[choice]}”?</p>{#if def.actions[found.status].find(x=>x.to===choice)?.reason}<Input label="Lý do" bind:value={reason}/>{/if}<div class="actions"><Button compact onclick={apply}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>choice=''}>Hủy</Button></div></div>{/if}</aside></div>
 {:else}<p class="empty">Không tìm thấy bản ghi.</p>{/if}
</div>
