<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  type Props = Omit<HTMLInputAttributes, 'value'|'type'> & { value?: string; type?: 'text'|'email'|'password'|'search'|'url'|'tel'; label: string; hideLabel?: boolean; error?: string };
  const autoId = $props.id();
  let { label, hideLabel = false, error = '', value = $bindable(''), id = autoId, type = 'text', class: cls = '', 'aria-describedby': describedBy, ...rest }: Props = $props();
</script>
<div class="field">
  <label for={id} class={hideLabel ? "grip-sr" : undefined}>{label}</label>
  <input {...rest} {id} {type} bind:value class={['input', cls]} aria-invalid={error ? 'true' : undefined}
    aria-describedby={[describedBy, error ? id + '-error' : ''].filter(Boolean).join(' ') || undefined} />
  {#if error}<small id={id + '-error'}>{error}</small>{/if}
</div>
<style>
  .field { display: grid; gap: 6px; min-width: 0; } label, small { font: var(--label); }
  .input { background: var(--surface); border: 1px solid var(--line); width: 100%; min-width: 0; height: 52px; border-radius: var(--radius-control); color: var(--ink); font: var(--body); padding: 0 18px; }
  .input:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .input:read-only,.input:disabled { background: var(--subtle); color: var(--muted); }
  .input[aria-invalid=true] { outline: 2px solid var(--danger); outline-offset: -2px; } small { color: var(--danger); }
</style>
