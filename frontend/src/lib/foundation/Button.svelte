<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';
  type Props = Omit<HTMLButtonAttributes, 'children'> & { children: Snippet; variant?: 'primary'|'secondary'|'ghost'; compact?: boolean };
  let { children, variant = 'primary', compact = false, type = 'button', class: cls = '', ...rest }: Props = $props();
</script>
<button {...rest} {type} class={['button', variant, compact && 'compact', cls]}>{@render children()}</button>
<style>
  .button { min-height: 48px; padding: 0 24px; border-radius: var(--radius-control); display: inline-flex; align-items: center; justify-content: center; gap: 8px; border: 1px solid transparent; background: var(--accent); color: var(--surface); font: var(--label); letter-spacing: .2px; }
  .secondary { background: var(--surface); border-color: var(--line); color: var(--ink); } .ghost { color: var(--accent); background: transparent; }
  .compact { min-height: 40px; padding: 0 16px; }
  .button:enabled:hover { border-color: var(--muted); } .button:enabled:active { border-color: var(--ink); }
  .button:focus-visible { color: var(--ink); background: var(--surface); outline: 2px solid var(--accent); outline-offset: -2px; }
  .button:disabled { background: var(--subtle); color: var(--muted); border-color: transparent; }
</style>
