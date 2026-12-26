<script lang="ts">
  import type { Snippet } from 'svelte';
  let { children, tone = 'neutral' }: { children: Snippet; tone?: 'neutral'|'accent'|'success'|'danger'|'bestseller' } = $props();
</script>
<span class={['badge', tone]}>{@render children()}</span>
<style>
  .badge { display: inline-flex; align-items: center; min-height: 24px; padding: 2px 8px; border-radius: 3px; color: var(--muted); background: var(--subtle); font: 500 12px/18px var(--font); }
  .accent { background: transparent; color: var(--accent); } .success { color: var(--success); }
  .danger { color: var(--danger); } .bestseller { color: #44513d; background: #dfe7de; }
</style>
