<script lang="ts">
 import { onMount } from 'svelte';
 import './feature.css';
 import { LIVE, ApiError, messageOf } from './api';
 import {canShowDegradedPublicReviews} from './public-review-session';
 import { viewer, refreshViewer } from './session';
 import Auth from './Auth.svelte'; import Profile from './Profile.svelte'; import SavedLive from './SavedLive.svelte';import Saved from './Saved.svelte'; import Business from './Business.svelte'; import BusinessLive from './BusinessLive.svelte'; import Reviews from './Reviews.svelte';
 import Button from '../../lib/foundation/Button.svelte';
 let {path}:{path:string} = $props();
 let ready=$state(false), error=$state(''),sessionErrorStatus=$state<number|undefined>();
 let url=$derived(new URL(path,'https://grip.local')), route=$derived(url.pathname);
 let auth=$derived(['/account/sign-in','/account/register','/login','/register'].includes(route));
 let shared=$derived(url.searchParams.has('share') && (route==='/saved'||route==='/account/saved'));
 let saved=$derived(['/saved','/account/saved','/engagement','/engagement/saved'].some(x=>route===x || route.startsWith(x+'/')));
 let business=$derived(route==='/business'||route.startsWith('/business/'));
 let reviews=$derived(route.startsWith('/engagement/reviews'));
 async function init(){ready=false;error='';sessionErrorStatus=undefined;try{await refreshViewer()}catch(e){error=messageOf(e);sessionErrorStatus=e instanceof ApiError?e.status:undefined}finally{ready=true}}
 onMount(()=>{void init()});
</script>
{#if !ready}<section class="ab" aria-busy="true">Đang tải tài khoản…</section>
{:else if error}<section class="ab stack" role="alert"><h1>Chưa thể tải tài khoản</h1><p>{error}</p><Button onclick={init}>Thử lại</Button></section>
 {#if LIVE&&canShowDegradedPublicReviews(route,sessionErrorStatus)}{#key url.searchParams.get('product')}<Reviews {url} publicOnly={true}/>{/key}{/if}
{:else if auth || (!$viewer && !shared && !reviews)}<Auth {path} returnTo={url.searchParams.get('returnTo') ?? (auth?null:path)}/>
{:else if reviews}{#key url.searchParams.get('product')}<Reviews {url}/>{/key}
{:else if saved}{#if LIVE}<SavedLive {url}/>{:else}<Saved {url}/>{/if}
{:else if business}{#if LIVE}<BusinessLive {url}/>{:else}<Business {url}/>{/if}
{:else if $viewer}<Profile {url} person={$viewer}/>
{/if}
