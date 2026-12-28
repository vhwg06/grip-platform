# R27 actual Content chooser residual retest

Frozen a20557c7528235cfeb5a12195043c274e2069928, standard isolated local synthetic runtime only, independent actual Chromium at 320/390/720/1440. No save, publication, order, review, outbound, source/dev tests/DB/cache/launcher internals. Admin still shows 0 content after 12 editor navigations.

## Actual functional and targeted layout results

- Empty inventory card unique visible CTA "Tạo nội dung", accessible name "Tạo nội dung từ kho trống", now exactly 160×40 in all four widths. Actual click on this specific card link opens correct /admin/content/new; top-page CTA not substituted. First harness used a strict visible-text accessible name selector and missed the intentionally more specific accessible name; refined test actual card unique link 4/4 PASS.
- Chooser local header neutral background rgb(247,243,237) with normal neutral text rgb(36,33,29), distinct pale filled Cancel pill.
- Desktop 720 header x0,y0,w720,h64, breadcrumb x24,y23; Cancel x610,y13,86×38; panel x24,y92,672 wide. At 1440 header centered w768, panel y92. Mobile390 header x0,y0,w390,h92, breadcrumb x16,y12; Cancel x304,y44,70×38; panel x16,y112,358 wide. At320 same header height92 and panel y112. Matches intended placement and correct header/Cancel structure.
- 12/12 actual keyboard Tab+Enter for all three choices in all four widths, named links reached in 3/4/5 steps, focus solid2px, correct editor headings/routes. No horizontal document overflow at any sampled admin/chooser width.
- Scoped functional and targeted corrections PASS.

## Local corroborated derived crop comparison (not original pixel parity)

Only same already-local specified composite-derived crops; no new retrieval or rasters transferred. Measurements compare actual screenshot/component to derived reference, not direct Figma pixels. 

| Node | Derived size | Actual size | Concrete comparison |
|---|---|---|---|
| 864:4359 | 720×560 | 720×560 card at 1440 | CTA now same 160×40 and exact caption; matched size MAE3.715, exact RGB74.022% (R25 3.962 / 73.883). Structure/positions close; font sizing/weight and neutral tones differ. |
| 876:7502 | 720×620 | 720×678 actual main | Header, Cancel and panel start now align y64/y13/y92. Reference card tops visually y196/318/440; actual y198/320/442 (+2). Panel bottom actual606 vs reference ~588 (+18), full captured main extra 58px, bottom spacing differs. Card descriptions/copy and CTA horizontal placement differ. Unequal size, no pixel metric. |
| 876:7526 | 390×760 | 390×801 actual main | Header h92, Cancel x304/y44/70×38 and panel y112 now align. Reference card tops ~208/370/532 vs actual209/371/533 (+1); panel bottom actual737 vs reference ~735 (+2); captured main extends 41px beyond derived crop, bottom whitespace differs. Header/cancel corrected; description and footer copy/typography differ. Unequal size, no pixel metric. |

These are residual visual differences, not failed supported functional behavior. The actual main can include page composition padding not part of a standalone derived crop. No full Figma parity claim. R25 public filtered-empty nodes were not targeted by this R27 chooser-only rerun. No new confirmed functional defect. 
