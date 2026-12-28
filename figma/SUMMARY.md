# Page 1 individual frame exports

Source: **GRIP-Website Design**, Page 1 `514:557` — 01 — GRIP Design System / Validated Foundations.

## Totals

- Screen frames selected: **246** (live scan expected 246).
- State frames selected: **271** (live scan expected 271).
- Foundation direct child frames: **7**.
- Overlay/Other direct surfaces: **79**.
- Total selected export targets: **603**.
- Exported: **600** (600 SVG, 0 PDF fallback).
- Reused from the previous export: **140**; newly fetched from Figma: **460**.
- Failed: **3**; skipped: **39** (31 Use Case wrapper boards and 8 empty placeholders).
- Screen/State scan cross-check: **7,459 FRAME nodes** total; **517 of 517 Screen/State IDs matched**, with **0 nested Screen/State frames** retained and parent IDs recorded.
- Exported files size: **889,305,354 bytes (848.11 MiB)**.
- Total output directory size: **890,521,234 bytes (849.27 MiB)**.

## Per-folder counts

| Folder | Screen | State | Foundation | Overlay/Other | Exported | Reused | Newly fetched | Failed | Skipped | Exported bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `00-foundation/` | 0 | 0 | 7 | 0 | 7 | 7 | 0 | 0 | 0 | 4,501,403 |
| `01-module-catalog-admin/` | 8 | 14 | 0 | 67 | 86 | 0 | 86 | 3 | 3 | 22,473,786 |
| `02-module-account/` | 30 | 62 | 0 | 0 | 92 | 5 | 87 | 0 | 3 | 14,430,288 |
| `03-module-content/` | 24 | 40 | 0 | 0 | 64 | 0 | 64 | 0 | 6 | 145,494,692 |
| `04-module-catalog-public/` | 4 | 38 | 0 | 0 | 42 | 6 | 36 | 0 | 1 | 502,593,930 |
| `05-module-checkout/` | 6 | 48 | 0 | 0 | 54 | 26 | 28 | 0 | 2 | 19,359,199 |
| `06-module-order/` | 78 | 0 | 0 | 0 | 78 | 8 | 70 | 0 | 3 | 20,106,865 |
| `07-module-aftersales/` | 50 | 0 | 0 | 0 | 50 | 36 | 14 | 0 | 8 | 12,644,425 |
| `08-module-engagement/` | 16 | 63 | 0 | 10 | 89 | 14 | 75 | 0 | 3 | 129,780,900 |
| `09-module-business-solutions/` | 30 | 6 | 0 | 0 | 36 | 36 | 0 | 0 | 2 | 11,916,480 |
| `10-standalone/` | 0 | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 8 | 6,003,386 |

## Failures and PDF fallbacks

Failed nodes:
- `806:818` Mobile popup: Pack record / Create and edit / 390: SVG: Failed to export node. This node may not have any visible layers.; PDF: Failed to export node. This node may not have any visible layers.
- `808:886` Mobile tab content / Reusable records / Inactive: SVG: Failed to export node. This node may not have any visible layers.; PDF: Failed to export node. This node may not have any visible layers.
- `818:1147` Mobile popup: Attribute option / Edit metadata / 390: SVG: Failed to export node. This node may not have any visible layers.; PDF: Failed to export node. This node may not have any visible layers.

PDF fallback nodes:
- None.

## Scope and provenance

- The 31 full `Use Case:` boards remain preserved in `C:\Users\hien.vm.CMCTI\code\figma-exports\grip-website-design`; their individual child frames are exported here.
- Page 2 (`1144:89`, approximately 7,347 frames) was excluded.
- Page 1 stayed active. Discovery used `scan_nodes_by_types`, `get_design_context`, and `get_node`; exports used `get_screenshot` with SVG, with one PDF fallback attempt only after SVG retries failed.
- The previous export directory was read only. Metadata/token/style files and valid individual SVGs were copied into this directory.
- The eight empty 100x100 `Frame` placeholders and 31 giant wrapper boards are listed as skipped in `meta/manifest.json`; tiny layout subframes and the system icon component were outside the selected target rules.
