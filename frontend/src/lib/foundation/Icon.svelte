<script lang="ts">
  import { iconUrls, type IconName } from './icons';
  let { name, label = '', size = 24 }: { name: IconName; label?: string; size?: number } = $props();
</script>
<img class="grip-icon" src={iconUrls[name]} alt={label} width={size} height={size} draggable="false" />
<style>.grip-icon { display: inline-block; flex: none; object-fit: contain; vertical-align: middle; }</style>
