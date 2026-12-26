<script lang="ts">
  import Checkout from './Checkout.svelte';
  import Orders from './Orders.svelte';
  import Aftersales from './Aftersales.svelte';
  import { makeOrderApi } from './api';
  import './commerce.css';
  let {path='/cart'}:{path?:string}=$props();
  import {isLive,apiBase} from '../../lib/api-config';
  const api=isLive?makeOrderApi(apiBase):null;
  const pathname=$derived(path.split('?')[0].replace(/\/$/,'').replace(/^\/order(?=\/|$)/,'/orders').replace(/^\/(?:returns|support)(?=\/|$)/,'/aftersales'));
</script>
{#if pathname.startsWith('/orders')}
  <Orders {api} path={pathname}/>
{:else if pathname.startsWith('/aftersales')}
  <Aftersales {api} path={pathname}/>
{:else}
  <Checkout {api} path={pathname}/>
{/if}
