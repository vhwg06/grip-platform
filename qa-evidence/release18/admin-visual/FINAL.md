# R18 Catalog Admin independent actual deeper QA + 22-frame structural review

Exact frozen release `55a00de9599e76e471f3a9f96f5267ade9c29db0`, tree `cb1c98380a9d649ac4618d1ded7ae6ac0b71e21e`. Actual independent local UI + normal HTTP against permitted fake-data catalog and role fixtures. No source code/dev tests/DB/Redis/launcher internals, production, real customer/order/payment/email/outbound. Source identities: 22 Catalog Admin direct SVG manifest entries matched owner-pinned /figma source. **Direct native SVG bytes not materialized** after separate transfer review denial; no retry/workaround by QA. Visual comparison below uses previous private corroborated native composite view geometry/semantics, not fresh direct SVG rendering/pixel equivalence. No source originals, personal identifiers, private asset IDs, detailed payloads committed.

## Functional current exact
**17/17 actual checks PASS**:
1. Normal UI create omits optional warranty summary, admin null, Draft private guest404.
2–3. Empty Draft at both 1440/390 exactly one Save and one disabled Publish.
4. Normal observed incomplete publish command refuses 422 PRODUCT_NOT_PUBLISHABLE with MISSING_PRIMARY_MEDIA, NO_SALE_READY_VARIANT, DEFAULT_VARIANT_REQUIRED; Draft unchanged and private.
5. Genuine `Xem điều kiện đăng bán` opens dedicated blocked state with all actual structured issue codes and disabled publish; normal back to edit.
6. Three actual gallery thumbnails and normal `Sửa ảnh` disclosure; fixed Pack/200mm measurement present, technical definition and fixed edit disclosures reachable. Real typed option groups and four compact variant rows, two selected context bulk action.
7–9. Actual normal private preview dedicated: default Sage / 3 chỗ, real positive price and SKU; click actual Than / 3 chỗ, distinct real SKU visible in both customer display and `Dữ liệu đang xem`; Than / 2 chỗ inactive gives choice-specific unavailable, `Chưa có giá`, `Chưa có SKU`, no stale SKU/price; shared product image/content still visible. Draft remains private.
10. Ready actual 8/8, one Save and enabled publish.
11. Normal real mobile publish confirmation => published and guest detail200.
12–15. Active default lifecycle summary hides editor as intended; actual explicit `Chỉnh sửa sản phẩm` opens one visible warranty textarea. Normal Save one PUT, revision advances; exact Vietnamese summary in admin and public model, actual PDP warranty disclosure shows it. Repeat explicit Edit, normal clear Save => admin and public null, old text absent. Historical developer test assuming direct textarea in Active summary is not confirmed product defect; actual workflow independently passes.
16–17. Ordinary terminal archive confirm retains admin record, guest404, no enabled republish. Actual terminal summary visible.
**BULK005 additional exact PASS**: current row-specific three overrides selected through actual UI, valid/invalid/valid same synthetic product-gallery rule returns updated / INVALID_VARIANT_MEDIA_ASSIGNMENT / updated, actual three browser gallery GET arrays exactly equal expected (two updated order/primary and failed prior unchanged), old revision 409. At 320/390/768/1440 document width equals viewport; no out-of-bounds controls; Tab enters actual named image input. Older QA helper counted four nested FIELDSETs now because of new parent grouping; observed three actual leaf override fieldsets and all row readback exact. Offline corrected original helper's expected body ID using actual GET path. No product fail inferred. No additional unverified mutation.

## Visual 22 source-corrob rows (actual R18 native viewport; doc heights)
| Source ID | Source native | R18 actual and residual |
|---|---|---|
| 742:1206 | 1440×840 | List doc926, title top 120, dark Add, compact menu, B2B card actual, aligned rows. R17 improvement retained; source compact filter/title/B2B spacing residual. |
| 790:90 | 390×1120 | List doc1322, title top108 vs source compact header ≈24; actual first card ~330 vs source≈198, spaced cards/status top-right and B2B CTA. Residual vertical positioning. |
| 743:1257 | 1440×2240 | Actual ready 4 variants, 2 groups, 3 images, selected2 doc3085 (no selection2816), correct basic→images thumbnail grid→selection chips→compact variant table→fixed info. Source quick-info/scope rail and smaller gallery/bulk context rail; actual below-fold bulk info. |
| 744:1386 | 390×2260 | Ready selected doc3819 (no selection3550); real gallery, grouped option chips, compact rows/expandable SKU; source all four rows+information+bottom publish in frame, current native frame ends at start of variants; top publish rather than source bottom status/action. |
| 744:1460 | 1440×1636 | Empty Draft doc2217, actual images before options/variants, genuine add controls and collapsed extra data; source more compact empty illustration/control emphasis and publication summary. |
| 790:92 | 390×1790 | Empty Draft doc3625; actual top controls, correct content order; source compact header and fewer persistent form/rail blocks. |
| 744:1504 | 1440×1040 | Focused blocked doc1087, real issue rows/repair actions and right publication rail; structurally close. Current header/title offsets and semantic code/count presentation differ. |
| 790:93 | 390×1220 | Focused blocked doc1559, three red issue cards and disabled publication; source compact recovery state, publication rail partly below native frame. |
| 744:1545 | 1440×960 | Dedicated default preview doc1088, left mock with correct default SKU/price and chip selection, right current data/ready. Source starts higher, heading/spacing and action height differ. |
| 790:94 | 390×1200 | Default preview doc1923; source current-data panel within frame around lower third, actual customer/gallery/option blocks fill first1200 and panel below. Material structure improvement, mobile height residual. |
| 790:39 | 1440×960 | Resolved doc1088, actual selected Than/3 distinct SKU and live data panel; same header/height residual. |
| 792:349 | 390×1200 | Resolved doc1923, same mobile below-fold current-data panel. |
| 815:953 | 1440×960 | Unavailable doc1032, genuine no price/no SKU, selected choice/current data and fallback shared image; same contextual offsets. |
| 815:1000 | 390×1200 | Unavailable doc1771, actual honest choice state, current-data panel below native frame. |
| 757:2139 | 1440×1080 | Active summary doc1127, actual status/default price/SKU/public choices, safe edit entry, red terminal action; structurally close. Source compact header and four safe edit shortcuts vs generic open editor. |
| 790:95 | 390×1150 | Active summary doc1242, actual header with explicit Edit/Preview and red terminal button, real default and public options; source status action placement/copy and safe update shortcuts residual. |
| 757:2162 | 1440×880 | Discontinued doc927, actual terminal retained default/price/SKU/slug/readable reference; source compact header/back. Structurally close, minor offsets and extra optional read-only data/preview actions. |
| 790:96 | 390×1150 | Discontinued doc1179, actual status/terminal reference cards; source compact header difference. |
| 756:2008 | 1440×980 | Current selected Pack editor doc1127, actual six-tab list then fullwidth edit form, source simultaneous split group/selected detail panel. Remaining layout gap. |
| 790:91 | 390×900 | Current actual attributes doc1241, separate option tab1137; source compact grouped cards with inline enum option rows, current first record y873 and six tabs/filter. Remaining layout gap. |
| 1057:1327 | 1440×1280 | Actual generic empty Promotions list/filter/create; source coupon and auto-discount destination tabs/workflow CTA cards, price boundary note. Structural gap unchanged. |
| 1057:1328 | 390×1360 | Same actual generic list rather than source stacked workflow destination cards; header title328 vs source ~120. |

All 22 actual native-width states compared structurally against earlier corroborated derived references; direct source native comparison remains explicitly blocked by transfer policy. R18 meaningfully closes prior architecture mismatches (progressive authoring order; dedicated data-aware preview, readiness, active/terminal state), but not full source alignment. Highest visual residuals: mobile preview height/current data below fold, editor scope/right rail, compact mobile/header/CTA placement, references+promotions destination. No whole release, all-functionality or Figma pixel acceptance claim.

Independent QA current captures/report retained. No new confirmed scoped functional defect. Parent/admin developer notified.